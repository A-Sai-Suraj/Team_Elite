import hashlib
import json
import logging
import re
import time
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.core.cache import cache_service
from app.core.config import settings
from app.models.entities import Department, Document, DocumentChunk, FAQCache
from app.services.rag.embeddings import cosine_similarity, embedding_service, lexical_overlap_score
from app.services.rag.llm import llm_service
from app.services.routing.classifier import classify_query

logger = logging.getLogger("campusassist.rag")

ABSTENTION_MESSAGE = (
    "I couldn't find sufficient verified information in the available university documents. "
    "Would you like me to forward this query to the appropriate department?"
)

CONFLICT_MESSAGE = (
    "I found potentially conflicting information across multiple active university documents for this query. "
    "To avoid giving you an inaccurate answer, I am abstaining from issuing a definitive response. "
    "Please verify directly with the relevant department or escalate this query as a support ticket."
)


def _is_chunk_currently_valid(doc: Document, today: date) -> bool:
    if doc.status != "active":
        return False
    if doc.effective_date and doc.effective_date > today:
        return False
    if doc.expiry_date and doc.expiry_date < today:
        return False
    return True


def _extract_dates_and_amounts(text: str) -> set[str]:
    dates = re.findall(
        r"\b\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t|tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}\b",
        text,
        re.I,
    )
    amounts = re.findall(r"(?:₹|INR|Rs\.?)\s*[\d,]+", text, re.I)
    return {re.sub(r"\s+", " ", d.lower().strip()) for d in dates + amounts}


def _detect_conflict(top_chunks: list[dict[str, Any]]) -> bool:
    """
    Detect if two *different* active documents in the same version group or
    with very similar high relevance scores state conflicting dates/amounts.
    """
    if len(top_chunks) < 2:
        return False
    c1 = top_chunks[0]
    for c2 in top_chunks[1:4]:
        if c2["document_id"] == c1["document_id"]:
            continue
        if c2["version_group_id"] == c1["version_group_id"]:
            # Same document family with two active versions — genuine conflict!
            return True
        if (
            c1["department_id"]
            and c1["department_id"] == c2["department_id"]
            and c1["score"] >= 0.45
            and c2["score"] >= 0.45
            and abs(c1["score"] - c2["score"]) <= settings.RAG_CONFLICT_THRESHOLD
        ):
            vals1 = _extract_dates_and_amounts(c1["content"])
            vals2 = _extract_dates_and_amounts(c2["content"])
            if vals1 and vals2 and vals1.isdisjoint(vals2):
                # Check if both sentences talk about deadline / fee amount
                kw = r"\b(deadline|last date|due date|tuition fee|payable|amount)\b"
                if re.search(kw, c1["content"], re.I) and re.search(kw, c2["content"], re.I):
                    return True
    return False


def retrieve_relevant_chunks(
    db: Session,
    *,
    campus_id: str,
    query: str,
    top_k: int = settings.RAG_TOP_K,
) -> list[dict[str, Any]]:
    """
    Campus-isolated semantic retrieval over active, non-expired document chunks.
    Uses native pgvector ordering on PostgreSQL and hybrid cosine+lexical ranking
    everywhere for high precision and recall.
    """
    today = date.today()
    query_embedding = embedding_service.embed_text(query, task_type="RETRIEVAL_QUERY")

    candidates: list[tuple[DocumentChunk, Document]] = []

    if not settings.is_sqlite:
        try:
            rows = (
                db.query(DocumentChunk, Document)
                .join(Document, DocumentChunk.document_id == Document.id)
                .filter(
                    DocumentChunk.campus_id == campus_id,
                    Document.campus_id == campus_id,
                    Document.status == "active",
                    DocumentChunk.status == "active",
                )
                .order_by(DocumentChunk.embedding.cosine_distance(query_embedding))
                .limit(top_k * 4)
                .all()
            )
            candidates = list(rows)
        except Exception as exc:
            logger.warning("pgvector query fallback triggered: %s", exc)
            candidates = []

    if not candidates:
        rows = (
            db.query(DocumentChunk, Document)
            .join(Document, DocumentChunk.document_id == Document.id)
            .filter(
                DocumentChunk.campus_id == campus_id,
                Document.campus_id == campus_id,
                Document.status == "active",
                DocumentChunk.status == "active",
            )
            .all()
        )
        candidates = list(rows)

    scored: list[dict[str, Any]] = []
    for chunk, doc in candidates:
        if not _is_chunk_currently_valid(doc, today):
            continue
        vec_score = cosine_similarity(query_embedding, chunk.embedding)
        lex_score = lexical_overlap_score(query, f"{doc.title} {chunk.content}")
        title_lex = lexical_overlap_score(query, doc.title)
        # Hybrid relevance score: combines vector similarity with lexical overlap
        score = min(1.0, (0.50 * vec_score) + (0.40 * lex_score) + (0.10 * title_lex))
        if score <= 0.05:
            continue
        scored.append(
            {
                "chunk_id": chunk.id,
                "document_id": doc.id,
                "version_group_id": doc.version_group_id,
                "document_title": doc.title,
                "filename": doc.filename,
                "department_id": doc.department_id,
                "page_number": chunk.page_number,
                "content": chunk.content,
                "score": round(float(score), 4),
                "status": doc.status,
                "version": doc.version,
                "effective_date": doc.effective_date.isoformat() if doc.effective_date else None,
                "expiry_date": doc.expiry_date.isoformat() if doc.expiry_date else None,
                "download_url": f"{settings.API_V1_PREFIX}/documents/{doc.id}/download",
            }
        )

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k]


def _build_citations(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for ch in chunks[:4]:
        key = (ch["document_id"], ch["page_number"])
        if key in seen:
            continue
        seen.add(key)
        excerpt = re.sub(r"\s+", " ", ch["content"]).strip()
        if len(excerpt) > 260:
            excerpt = excerpt[:257].rstrip() + "..."
        citations.append(
            {
                "document_id": ch["document_id"],
                "document_title": ch["document_title"],
                "filename": ch["filename"],
                "page_number": ch["page_number"],
                "excerpt": excerpt,
                "score": ch["score"],
                "status": ch["status"],
                "version": ch["version"],
                "effective_date": ch.get("effective_date"),
                "expiry_date": ch.get("expiry_date"),
                "download_url": ch["download_url"],
            }
        )
    return citations


def run_rag_query(
    db: Session,
    *,
    campus_id: str,
    query: str,
    use_cache: bool = True,
) -> dict[str, Any]:
    """
    End-to-end RAG execution with:
    - Redis / memory cache lookup (campus-scoped)
    - Campus-isolated retrieval excluding expired/archived/superseded docs
    - Confidence thresholding & hallucination prevention
    - Conflict detection across active documents
    - Smart department suggestion for escalation
    """
    start = time.perf_counter()
    cache_key = cache_service.make_query_key(campus_id, query)
    query_hash = hashlib.sha256(f"{campus_id}:{' '.join(query.lower().strip().split())}".encode("utf-8")).hexdigest()[:64]

    if use_cache:
        cached = cache_service.get(cache_key)
        if cached:
            cached["cache_hit"] = True
            cached["latency_ms"] = int((time.perf_counter() - start) * 1000)
            return cached

    departments = db.query(Department).filter(Department.campus_id == campus_id, Department.is_active == True).all()
    routing = classify_query(query, departments)

    try:
        chunks = retrieve_relevant_chunks(db, campus_id=campus_id, query=query)
    except Exception as exc:
        logger.error("Vector retrieval failure: %s", exc)
        return {
            "answer": (
                "Document search is temporarily unavailable. I cannot verify an answer right now. "
                "Please try again shortly or escalate this query to the appropriate department."
            ),
            "citations": [],
            "retrieval_score": 0.0,
            "abstained": True,
            "conflict_detected": False,
            "degraded_mode": True,
            "suggested_department": routing["department_name"],
            "cache_hit": False,
            "provider_mode": "degraded_retrieval_error",
            "latency_ms": int((time.perf_counter() - start) * 1000),
        }

    top_score = chunks[0]["score"] if chunks else 0.0

    # Hallucination prevention: abstain below threshold
    if not chunks or top_score < settings.RAG_SIMILARITY_THRESHOLD:
        result = {
            "answer": ABSTENTION_MESSAGE,
            "citations": [],
            "retrieval_score": top_score,
            "abstained": True,
            "conflict_detected": False,
            "degraded_mode": False,
            "suggested_department": routing["department_name"],
            "cache_hit": False,
            "provider_mode": llm_service.mode,
            "latency_ms": int((time.perf_counter() - start) * 1000),
        }
        return result

    # Conflict detection between active documents
    if _detect_conflict(chunks):
        citations = _build_citations(chunks[:3])
        result = {
            "answer": CONFLICT_MESSAGE,
            "citations": citations,
            "retrieval_score": top_score,
            "abstained": True,
            "conflict_detected": True,
            "degraded_mode": False,
            "suggested_department": routing["department_name"],
            "cache_hit": False,
            "provider_mode": llm_service.mode,
            "latency_ms": int((time.perf_counter() - start) * 1000),
        }
        return result

    # Generate grounded answer
    answer, degraded = llm_service.generate(query, chunks)
    citations = _build_citations(chunks)
    latency_ms = int((time.perf_counter() - start) * 1000)

    result = {
        "answer": answer,
        "citations": citations,
        "retrieval_score": top_score,
        "abstained": False,
        "conflict_detected": False,
        "degraded_mode": degraded,
        "suggested_department": routing["department_name"],
        "cache_hit": False,
        "provider_mode": llm_service.mode,
        "latency_ms": latency_ms,
    }

    if use_cache and not degraded:
        doc_ids = list({c["document_id"] for c in citations})
        cache_service.set(
            cache_key,
            result,
            ttl_seconds=settings.CACHE_TTL_SECONDS,
            campus_id=campus_id,
            document_ids=doc_ids,
        )
        # Mirror to persistent FAQ cache table
        try:
            existing = db.query(FAQCache).filter(
                FAQCache.campus_id == campus_id, FAQCache.query_hash == query_hash
            ).first()
            expires = datetime.now(timezone.utc) + timedelta(seconds=settings.CACHE_TTL_SECONDS)
            if existing:
                existing.hit_count += 1
                existing.answer = answer
                existing.citations_json = json.dumps(citations)
                existing.retrieval_score = top_score
                existing.expires_at = expires
            else:
                db.add(
                    FAQCache(
                        campus_id=campus_id,
                        query_hash=query_hash,
                        normalized_query=" ".join(query.lower().strip().split()),
                        answer=answer,
                        citations_json=json.dumps(citations),
                        retrieval_score=top_score,
                        source_document_ids_json=json.dumps(doc_ids),
                        expires_at=expires,
                    )
                )
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.warning("Could not persist FAQ cache row: %s", exc)

    return result

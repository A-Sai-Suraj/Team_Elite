import json
import logging
import re
from datetime import date, datetime
from typing import Optional

import pymupdf  # PyMuPDF
from sqlalchemy.orm import Session

from app.core.cache import cache_service
from app.core.config import settings
from app.models.entities import Deadline, Document, DocumentChunk, FAQCache
from app.services.rag.embeddings import embedding_service

logger = logging.getLogger("campusassist.documents")


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf_pages(file_path: str) -> list[tuple[int, str]]:
    """Extract cleaned text from each page of a PDF, preserving 1-based page numbers."""
    pages: list[tuple[int, str]] = []
    doc = pymupdf.open(file_path)
    try:
        for idx, page in enumerate(doc, start=1):
            raw = page.get_text("text") or ""
            cleaned = clean_text(raw)
            if cleaned:
                pages.append((idx, cleaned))
    finally:
        doc.close()
    return pages


def chunk_page_text(
    text: str,
    chunk_size: int = settings.CHUNK_SIZE,
    overlap: int = settings.CHUNK_OVERLAP,
) -> list[str]:
    """Split text into overlapping chunks respecting paragraph/sentence boundaries."""
    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    chunks: list[str] = []
    start = 0
    length = len(text)
    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            # Prefer breaking on paragraph, newline, or sentence boundary
            for sep in ("\n\n", "\n", ". ", "; ", " "):
                pos = text.rfind(sep, start + int(chunk_size * 0.5), end)
                if pos != -1:
                    end = pos + len(sep)
                    break
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= length:
            break
        start = max(end - overlap, start + 1)
    return chunks


_DATE_PATTERNS = [
    # e.g., 15 January 2027, 20 Feb 2027
    re.compile(
        r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*[,\s]+(\d{4})\b",
        re.I,
    ),
    # e.g., January 15, 2027
    re.compile(
        r"\b(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+(\d{1,2})[,\s]+(\d{4})\b",
        re.I,
    ),
    # e.g., 2027-01-15
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
]

_MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def _parse_date_from_line(line: str) -> Optional[date]:
    for i, pat in enumerate(_DATE_PATTERNS):
        m = pat.search(line)
        if not m:
            continue
        try:
            if i == 0:
                day, mon, yr = int(m.group(1)), _MONTH_MAP[m.group(2).lower()[:3]], int(m.group(3))
                return date(yr, mon, day)
            if i == 1:
                mon, day, yr = _MONTH_MAP[m.group(1).lower()[:3]], int(m.group(2)), int(m.group(3))
                return date(yr, mon, day)
            if i == 2:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
    return None


def extract_deadlines_from_pages(
    db: Session,
    document: Document,
    pages: list[tuple[int, str]],
) -> int:
    """
    Lightweight Option C extractor: identifies lines mentioning deadlines/last dates
    and creates Deadline rows linked to the supporting document and page.
    """
    created = 0
    seen_titles: set[str] = set()
    req_doc_candidates = []
    for _, text in pages:
        for line in text.splitlines():
            if re.search(r"(required documents|documents required|attach|enclose|receipt|id card|income certificate|marksheet)", line, re.I):
                cleaned = re.sub(r"^[\s•\-*\d.]+", "", line).strip()
                if 6 <= len(cleaned) <= 120:
                    req_doc_candidates.append(cleaned)

    for page_num, text in pages:
        for line in text.splitlines():
            if not re.search(r"(deadline|last date|due date|final date|closes on|submission by|payable by)", line, re.I):
                continue
            parsed_date = _parse_date_from_line(line)
            if not parsed_date:
                continue
            clean_line = re.sub(r"^[\s•\-*]+", "", line).strip()
            title = clean_line[:110]
            if ":" in clean_line and len(clean_line.split(":")[0]) <= 80:
                title = clean_line.split(":")[0].strip()
            if title.lower() in seen_titles:
                continue
            seen_titles.add(title.lower())

            category = "General"
            if re.search(r"fee|tuition|payment", document.title + " " + clean_line, re.I):
                category = "Accounts"
            elif re.search(r"hostel|room|mess", document.title + " " + clean_line, re.I):
                category = "Hostel"
            elif re.search(r"scholarship|aid|waiver", document.title + " " + clean_line, re.I):
                category = "Scholarships"
            elif re.search(r"exam|result|hall ticket", document.title + " " + clean_line, re.I):
                category = "Examinations"
            elif re.search(r"transport|bus|pass", document.title + " " + clean_line, re.I):
                category = "Transport"
            elif re.search(r"registration|course|enroll", document.title + " " + clean_line, re.I):
                category = "Academics"
            elif re.search(r"attendance|condonation", document.title + " " + clean_line, re.I):
                category = "Attendance"

            dl = Deadline(
                campus_id=document.campus_id,
                department_id=document.department_id,
                document_id=document.id,
                title=title,
                description=clean_line[:400],
                due_date=parsed_date,
                category=category,
                required_documents_json=json.dumps(req_doc_candidates[:4]),
                source_page=page_num,
                is_active=(document.status == "active"),
            )
            db.add(dl)
            created += 1
            if created >= 5:
                return created
    return created


def ingest_document(db: Session, document: Document, supersede_previous: bool = False) -> int:
    """
    Full ingestion pipeline:
    PDF -> Page Extraction -> Cleaning -> Chunking -> Embedding -> DB Storage -> Cache Invalidation.
    """
    if supersede_previous:
        # Mark older active versions in the same version group as superseded
        old_docs = (
            db.query(Document)
            .filter(
                Document.campus_id == document.campus_id,
                Document.version_group_id == document.version_group_id,
                Document.id != document.id,
                Document.status == "active",
            )
            .all()
        )
        for old in old_docs:
            old.status = "superseded"
            db.query(DocumentChunk).filter(DocumentChunk.document_id == old.id).update(
                {"status": "superseded"}
            )
            db.query(Deadline).filter(Deadline.document_id == old.id).update(
                {"is_active": False}
            )
            cache_service.invalidate_document(old.id, old.campus_id)

    pages = extract_pdf_pages(document.file_path)
    document.page_count = len(pages) if pages else 0

    # Remove existing chunks for idempotency
    db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete()
    db.query(Deadline).filter(Deadline.document_id == document.id).delete()

    chunk_index = 0
    for page_num, page_text in pages:
        for piece in chunk_page_text(page_text):
            emb = embedding_service.embed_text(
                f"{document.title}\n{piece}", task_type="RETRIEVAL_DOCUMENT"
            )
            chunk = DocumentChunk(
                document_id=document.id,
                campus_id=document.campus_id,
                department_id=document.department_id,
                chunk_index=chunk_index,
                page_number=page_num,
                content=piece,
                token_count=len(piece.split()),
                version=document.version,
                status=document.status,
                effective_date=document.effective_date,
                expiry_date=document.expiry_date,
                embedding=emb,
                metadata_json=json.dumps({
                    "title": document.title,
                    "filename": document.filename,
                    "embedding_mode": embedding_service.mode,
                }),
            )
            db.add(chunk)
            chunk_index += 1

    # Extract proactive deadlines (Option C)
    if document.status == "active":
        extract_deadlines_from_pages(db, document, pages)

    # Clear DB FAQ cache for this campus when documents change
    db.query(FAQCache).filter(FAQCache.campus_id == document.campus_id).delete()
    db.commit()
    cache_service.invalidate_campus(document.campus_id)

    logger.info(
        "Ingested document %s (v%s): %d pages, %d chunks",
        document.title,
        document.version,
        document.page_count,
        chunk_index,
    )
    return chunk_index


def sync_document_status_to_chunks(db: Session, document: Document) -> None:
    """Propagate status/effective/expiry edits to chunks, deadlines, and invalidate caches."""
    db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).update(
        {
            "status": document.status,
            "effective_date": document.effective_date,
            "expiry_date": document.expiry_date,
            "department_id": document.department_id,
        }
    )
    db.query(Deadline).filter(Deadline.document_id == document.id).update(
        {"is_active": document.status == "active"}
    )
    db.query(FAQCache).filter(FAQCache.campus_id == document.campus_id).delete()
    db.commit()
    cache_service.invalidate_document(document.id, document.campus_id)

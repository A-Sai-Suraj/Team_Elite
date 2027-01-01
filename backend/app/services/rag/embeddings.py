import hashlib
import logging
import math
import re
from typing import Iterable, Optional

import numpy as np

from app.core.config import settings

logger = logging.getLogger("campusassist.embeddings")

_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "as", "into",
    "and", "or", "but", "if", "then", "than", "that", "this", "these", "those",
    "it", "its", "my", "your", "our", "their", "i", "we", "you", "they", "me",
    "what", "when", "where", "which", "who", "whom", "how", "why", "can", "could",
    "do", "does", "did", "will", "would", "should", "may", "might", "please", "tell",
    "about", "give", "need", "want", "know", "get", "have", "has", "had",
}

_SYNONYMS = {
    "fees": ["fee", "tuition", "payment", "dues", "semester", "challan", "installment"],
    "fee": ["fees", "tuition", "payment", "dues", "challan", "installment"],
    "deadline": ["due", "date", "last", "schedule", "cut-off", "cutoff", "submission"],
    "hostel": ["accommodation", "dorm", "room", "allotment", "housing", "mess", "warden"],
    "scholarship": ["financial", "aid", "stipend", "waiver", "merit", "fellowship", "grant"],
    "attendance": ["absent", "present", "shortage", "medical", "condonation", "leave", "correction"],
    "exam": ["examination", "test", "midsem", "endsem", "hall", "ticket", "result", "grade", "marksheet"],
    "examination": ["exam", "midsem", "endsem", "result", "grade", "marksheet", "transcript"],
    "transport": ["bus", "shuttle", "pass", "commute", "route", "vehicle", "parking"],
    "registration": ["register", "enroll", "course", "subject", "add", "drop", "credit"],
    "apply": ["application", "form", "submit", "procedure", "process", "steps"],
}


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    out = []
    for w in words:
        if len(w) <= 1 or w in _STOPWORDS:
            continue
        # light stemming for common plural/suffixes
        if len(w) > 4 and w.endswith("ing"):
            stem = w[:-3]
        elif len(w) > 4 and w.endswith("ed"):
            stem = w[:-2]
        elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            stem = w[:-1]
        else:
            stem = w
        out.append(w)
        if stem != w:
            out.append(stem)
    return out


class EmbeddingService:
    """
    Generates dense vector embeddings for chunks and queries.
    - Uses Google Gemini Embedding API (`text-embedding-004`) when GEMINI_API_KEY is configured.
    - Falls back cleanly to a deterministic signed-feature-hashing semantic vector
      with domain synonym expansion when running offline / without API credentials.
    """

    def __init__(self) -> None:
        self.dim = settings.EMBEDDING_DIMENSION
        self._client = None
        if settings.is_gemini_configured:
            try:
                from google import genai  # type: ignore

                self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
                logger.info("Initialized Gemini Embedding client (%s)", settings.GEMINI_EMBEDDING_MODEL)
            except Exception as exc:
                logger.warning("Gemini client init failed (%s); using local embeddings.", exc)
                self._client = None

    @property
    def mode(self) -> str:
        return "gemini" if self._client is not None else "local_semantic_hash"

    def embed_text(self, text: str, task_type: str = "RETRIEVAL_DOCUMENT") -> list[float]:
        if self._client is not None:
            try:
                from google.genai import types  # type: ignore

                resp = self._client.models.embed_content(
                    model=settings.GEMINI_EMBEDDING_MODEL,
                    contents=text[:8000],
                    config=types.EmbedContentConfig(output_dimensionality=self.dim),
                )
                if hasattr(resp, "embeddings") and resp.embeddings:
                    vec = list(resp.embeddings[0].values)
                    if len(vec) == self.dim:
                        return [float(x) for x in vec]
            except Exception as exc:
                logger.warning("Gemini embed_content failed (%s); falling back to local embedding.", exc)
        return self._local_embed(text)

    def embed_batch(self, texts: Iterable[str]) -> list[list[float]]:
        return [self.embed_text(t) for t in texts]

    def _local_embed(self, text: str) -> list[float]:
        vec = np.zeros(self.dim, dtype=np.float32)
        tokens = tokenize(text)
        if not tokens:
            return vec.tolist()

        # Unigrams + synonym expansion
        for tok in tokens:
            self._hash_add(vec, tok, 1.0)
            for syn in _SYNONYMS.get(tok, ()):
                self._hash_add(vec, syn, 0.45)

        # Bigrams for phrase matching (e.g., "fee deadline", "attendance correction")
        for i in range(len(tokens) - 1):
            bg = f"{tokens[i]}_{tokens[i + 1]}"
            self._hash_add(vec, bg, 0.65)

        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec.tolist()

    def _hash_add(self, vec: np.ndarray, feature: str, weight: float) -> None:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        h = int.from_bytes(digest, "little")
        idx = h % self.dim
        sign = 1.0 if ((h >> 32) & 1) == 0 else -1.0
        vec[idx] += sign * weight


def cosine_similarity(a: Optional[list[float]], b: Optional[list[float]]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    va = np.asarray(a, dtype=np.float32)
    vb = np.asarray(b, dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    sim = float(np.dot(va, vb) / denom)
    return max(0.0, min(1.0, sim))


def lexical_overlap_score(query: str, content: str) -> float:
    q_toks = set(tokenize(query))
    if not q_toks:
        return 0.0
    # Include synonym expansion for query recall
    expanded = set(q_toks)
    for t in q_toks:
        for syn in _SYNONYMS.get(t, ()):
            expanded.add(syn)
    c_toks = set(tokenize(content))
    if not c_toks:
        return 0.0
    direct = len(q_toks & c_toks) / max(len(q_toks), 1)
    exp = len(expanded & c_toks) / max(len(q_toks), 1)
    return min(1.0, 0.7 * direct + 0.3 * min(exp, 1.0))


embedding_service = EmbeddingService()

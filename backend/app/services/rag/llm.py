import logging
import re
from typing import Any

from app.core.config import settings
from app.services.rag.embeddings import tokenize

logger = logging.getLogger("campusassist.llm")

SYSTEM_PROMPT = """You are CampusAssist AI, an official university helpdesk assistant.
You must answer strictly using ONLY the verified university document excerpts provided below.

CRITICAL RULES:
1. Never invent, assume, or extrapolate university policies, fees, dates, deadlines, or contacts.
2. Never use general world knowledge to fill gaps in missing university policy.
3. Never make independent eligibility, academic, financial-aid, or disciplinary decisions.
4. Always cite the document title and page number inline using the format: [Document Title, p. X].
5. If the excerpts do not contain enough verified information to answer the question clearly, respond with:
   "I couldn't find sufficient verified information in the available university documents. Would you like me to forward this query to the appropriate department?"
6. Keep answers concise, structured with bullet points when helpful, and neutral in tone.
"""


class GroundedLLMService:
    """
    Generates retrieval-grounded answers using Google Gemini API.
    If GEMINI_API_KEY is not configured or Gemini fails, provides deterministic
    extractive synthesis from retrieved chunks (never hallucinates or uses outside knowledge).
    """

    def __init__(self) -> None:
        self._client = None
        if settings.is_gemini_configured:
            try:
                from google import genai  # type: ignore

                self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
                logger.info("Initialized Gemini Chat client (%s)", settings.GEMINI_CHAT_MODEL)
            except Exception as exc:
                logger.warning("Gemini chat init failed (%s); using grounded extractive fallback.", exc)
                self._client = None

    @property
    def mode(self) -> str:
        return "gemini" if self._client is not None else "grounded_extractive_fallback"

    def generate(self, query: str, chunks: list[dict[str, Any]]) -> tuple[str, bool]:
        """
        Returns (answer_text, degraded_mode).
        degraded_mode is True only if Gemini API was configured and errored at runtime.
        """
        if self._client is not None:
            try:
                context_blocks = []
                for idx, ch in enumerate(chunks, start=1):
                    context_blocks.append(
                        f"--- SOURCE {idx}: {ch['document_title']} (v{ch['version']}, Page {ch['page_number']}, "
                        f"Effective: {ch.get('effective_date') or 'N/A'}) ---\n{ch['content']}"
                    )
                prompt = (
                    f"{SYSTEM_PROMPT}\n\n"
                    f"VERIFIED DOCUMENT EXCERPTS:\n\n" + "\n\n".join(context_blocks) + "\n\n"
                    f"STUDENT QUESTION: {query}\n\n"
                    f"ANSWER:"
                )
                resp = self._client.models.generate_content(
                    model=settings.GEMINI_CHAT_MODEL,
                    contents=prompt,
                )
                text = (getattr(resp, "text", None) or "").strip()
                if text:
                    return text, False
            except Exception as exc:
                logger.error("Gemini generation error (%s); falling back to extractive answer.", exc)
                return self._extractive_answer(query, chunks), True

        return self._extractive_answer(query, chunks), False

    def _extractive_answer(self, query: str, chunks: list[dict[str, Any]]) -> str:
        """
        Builds a concise, strictly grounded answer directly from the highest-scoring
        retrieved document sentences with inline source citations.
        """
        if not chunks:
            return (
                "I couldn't find sufficient verified information in the available university documents. "
                "Would you like me to forward this query to the appropriate department?"
            )

        q_tokens = set(tokenize(query))
        scored_sentences: list[tuple[float, str, str, int]] = []
        seen: set[str] = set()

        for rank, ch in enumerate(chunks[:4]):
            doc_title = ch["document_title"]
            page = ch["page_number"]
            raw_text = re.sub(r"\s+", " ", ch["content"]).strip()
            # Split into sentences / bullet lines cleanly
            parts = re.split(r"(?<=[.!?])\s+|\s+•\s+|\s+-\s+(?=[A-Z])", raw_text)
            for part in parts:
                sent = part.strip(" -•\t\r\n")
                if len(sent) < 25:
                    continue
                norm = sent.lower()
                if norm in seen:
                    continue
                seen.add(norm)
                s_tokens = set(tokenize(sent))
                overlap = len(q_tokens & s_tokens) / max(len(q_tokens), 1)
                # Boost sentences containing dates, amounts, steps, emails, or key numbers
                info_bonus = 0.0
                if re.search(r"\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)|\d{4}|₹|INR|Rs\.?|\d+%)\b", sent, re.I):
                    info_bonus += 0.18
                if re.search(r"@[\w.-]+\.\w+|portal|deadline|submit|required|contact|form", sent, re.I):
                    info_bonus += 0.10
                score = (overlap * 0.7) + (ch["score"] * 0.3) + info_bonus - (rank * 0.03)
                scored_sentences.append((score, sent, doc_title, page))

        scored_sentences.sort(key=lambda x: x[0], reverse=True)
        top = scored_sentences[:4]

        if not top:
            top_chunk = chunks[0]
            excerpt = top_chunk["content"].strip()[:360]
            return (
                f"Based on the verified university documents:\n\n"
                f"- {excerpt} [{top_chunk['document_title']}, p. {top_chunk['page_number']}]\n\n"
                f"*(Note: Generated from retrieved document excerpts. Configure `GEMINI_API_KEY` on the backend for full Gemini synthesis.)*"
            )

        primary = chunks[0]
        lines = [
            f"Based on **{primary['document_title']}** (v{primary['version']}) and related campus notices:",
            "",
        ]
        for _, sent, title, page in top:
            lines.append(f"- {sent} **[{title}, p. {page}]**")

        lines.append("")
        lines.append(
            "Please refer to the linked PDF citation below for complete official instructions. "
            "If you need department-specific review or an exception, you can escalate this query as a support ticket."
        )
        return "\n".join(lines)


llm_service = GroundedLLMService()

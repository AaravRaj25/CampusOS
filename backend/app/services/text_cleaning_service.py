"""
Text Cleaning Service.

Stage 3 of the ingestion pipeline. Normalizes raw extracted text:
unicode normalization, whitespace collapsing, paragraph preservation.
Consumes PDFExtractionService's raw output and produces a cleaned
PDFExtractionResult with the same shape.
"""

from __future__ import annotations

import logging
import re
import unicodedata

from app.schemas.chunk import PageText, PDFExtractionResult

logger = logging.getLogger(__name__)


def _clean_page_text(raw_text: str) -> str:
    """
    Normalize a single page's raw text.

    - NFKC unicode normalization (collapses visually-identical characters
      like ligatures/full-width forms to a canonical form).
    - Collapses runs of horizontal whitespace (spaces/tabs), not newlines.
    - Strips each line individually.
    - Collapses 3+ consecutive newlines to exactly 2, which removes PDF
      layout noise while preserving paragraph breaks.
    """
    if not raw_text or not raw_text.strip():
        return ""

    text = unicodedata.normalize("NFKC", raw_text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean(raw_result: PDFExtractionResult, document_id: str) -> PDFExtractionResult:
    """
    Clean every page of a raw PDFExtractionResult.

    Args:
        raw_result: Output of pdf_extraction_service.extract().
        document_id: For logging context only.

    Returns:
        A new PDFExtractionResult with cleaned text throughout.
    """
    cleaned_pages: list[PageText] = []
    cleaned_full_parts: list[str] = []

    for page in raw_result.pages:
        cleaned_text = _clean_page_text(page.text)
        cleaned_pages.append(PageText(page=page.page, text=cleaned_text))
        if cleaned_text:
            cleaned_full_parts.append(cleaned_text)

    cleaned_full_text = "\n\n".join(cleaned_full_parts).strip()

    logger.info(
        "Text cleaning complete | document_id=%s | pages=%s | chars=%s",
        document_id, raw_result.page_count, len(cleaned_full_text),
    )

    return PDFExtractionResult(
        page_count=raw_result.page_count,
        text=cleaned_full_text,
        pages=cleaned_pages,
    )

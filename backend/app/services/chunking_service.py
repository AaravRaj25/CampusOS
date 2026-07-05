"""
Chunking Service.

Stage 4 of the ingestion pipeline. Splits cleaned text into overlapping,
fixed-size chunks suitable for embedding, tracking which page each
chunk primarily belongs to (needed later for citation/traceability in
retrieval).
"""

from __future__ import annotations

import logging
from bisect import bisect_right
from typing import List, Tuple

from app.core.config import settings
from app.core.exceptions import ChunkingError
from app.schemas.chunk import PDFExtractionResult, TextChunk

logger = logging.getLogger(__name__)


def _build_page_offset_index(cleaned: PDFExtractionResult) -> Tuple[str, List[int]]:
    """
    Concatenate all pages into one string (joined by "\\n\\n") and record
    the starting character offset of each page, so any character
    position in the full text can be mapped back to a page number.
    """
    parts: List[str] = []
    offsets: List[int] = []
    cursor = 0

    for page in cleaned.pages:
        offsets.append(cursor)
        parts.append(page.text)
        cursor += len(page.text) + 2  # account for the "\n\n" joiner

    return "\n\n".join(parts), offsets


def _offset_to_page(offset: int, page_start_offsets: List[int]) -> int:
    """Map a character offset in the full text back to a 1-indexed page number."""
    idx = bisect_right(page_start_offsets, offset) - 1
    return max(idx, 0) + 1


def chunk_text(
    cleaned: PDFExtractionResult,
    document_id: str,
    chunk_size_chars: int | None = None,
    overlap_chars: int | None = None,
) -> List[TextChunk]:
    """
    Produce overlapping text chunks from cleaned document text.

    Args:
        cleaned: Output of text_cleaning_service.clean().
        document_id: For logging context only.
        chunk_size_chars: Overrides settings.chunk_size_chars if provided.
        overlap_chars: Overrides settings.chunk_overlap_chars if provided.

    Returns:
        List of TextChunk, ordered by position in the document.

    Raises:
        ChunkingError: If there is no text to chunk, or chunking produces
            zero chunks from non-empty input.
    """
    size = chunk_size_chars or settings.chunk_size_chars
    overlap = overlap_chars if overlap_chars is not None else settings.chunk_overlap_chars

    if overlap >= size:
        raise ValueError("overlap_chars must be smaller than chunk_size_chars")

    if not cleaned.text or not cleaned.text.strip():
        raise ChunkingError("Cannot chunk empty cleaned text.")

    full_text, page_start_offsets = _build_page_offset_index(cleaned)

    chunks: List[TextChunk] = []
    step = size - overlap
    position = 0
    chunk_index = 0
    text_length = len(full_text)

    while position < text_length:
        end = min(position + size, text_length)
        chunk_str = full_text[position:end].strip()

        if chunk_str:
            midpoint = position + (end - position) // 2
            page_number = _offset_to_page(midpoint, page_start_offsets)
            chunks.append(
                TextChunk(chunk_index=chunk_index, page=page_number, text=chunk_str, char_count=len(chunk_str))
            )
            chunk_index += 1

        if end == text_length:
            break
        position += step

    logger.info(
        "Chunking complete | document_id=%s | chunks=%s | chunk_size=%s | overlap=%s",
        document_id, len(chunks), size, overlap,
    )

    if not chunks:
        raise ChunkingError("Chunking produced zero chunks from non-empty text.")

    return chunks

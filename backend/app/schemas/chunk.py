"""
Internal (non-API) pipeline schemas.

These are not exposed to clients through any route — they're the data
contracts passed between pipeline stages (extraction -> cleaning ->
chunking -> embedding -> vector store), which keeps each service's
function signatures explicit and type-checked instead of passing
around raw dicts/tuples.
"""

from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class PageText(BaseModel):
    """Text belonging to a single page of a document."""

    page: int = Field(..., ge=1)
    text: str = Field(default="")


class PDFExtractionResult(BaseModel):
    """Output of PDFExtractionService / TextCleaningService."""

    page_count: int = Field(..., ge=0)
    text: str = Field(default="")
    pages: List[PageText] = Field(default_factory=list)


class TextChunk(BaseModel):
    """A single chunk of cleaned text, ready for embedding."""

    chunk_index: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    text: str
    char_count: int = Field(..., ge=0)


class EmbeddedChunk(BaseModel):
    """A TextChunk paired with its embedding vector."""

    chunk: TextChunk
    vector: List[float]

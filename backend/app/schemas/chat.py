"""
Pydantic schemas for the RAG chat endpoint.

Kept separate from document.py because the chat feature has its own
request/response shape and will grow independently (e.g. conversation
history, source citations, confidence scores).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Body sent by the client to POST /chat/query."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="The question to answer from the user's indexed documents.",
    )
    document_ids: list[uuid.UUID] | None = Field(
        default=None,
        description=(
            "Optional list of document UUIDs to restrict retrieval to. "
            "If omitted, all of the user's indexed documents are searched."
        ),
    )
    top_k: int | None = Field(
        default=None,
        ge=1,
        le=20,
        description="Number of chunks to retrieve. Defaults to settings.rag_top_k.",
    )


class SourceChunk(BaseModel):
    """One retrieved chunk cited as a source in the answer."""

    document_id: uuid.UUID
    filename: str
    page: int
    chunk_index: int
    text_preview: str = Field(description="First 300 chars of the chunk text.")
    relevance_score: float = Field(
        description="Distance score from ChromaDB (lower = more relevant)."
    )


class ChatResponse(BaseModel):
    """Returned by POST /chat/query."""

    question: str
    answer: str
    sources: list[SourceChunk]
    documents_searched: int
    chunks_retrieved: int
    created_at: datetime

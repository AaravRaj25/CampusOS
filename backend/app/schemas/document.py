"""
Pydantic schemas for the Document resource.

storage_path is intentionally absent from every response schema —
it's an internal implementation detail and must never be sent to clients.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.document import DocumentStatus


class DocumentResponse(BaseModel):
    """Returned immediately after a successful upload (status = uploaded)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    content_type: str
    status: DocumentStatus
    page_count: int | None
    chunk_count: int | None
    created_at: datetime


class DocumentStatusResponse(BaseModel):
    """Returned by GET /{id}/status — tracks pipeline progress."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: DocumentStatus
    page_count: int | None
    chunk_count: int | None
    error_message: str | None


class DocumentListResponse(BaseModel):
    """Returned by GET /documents/ — full library for the current user."""

    documents: list[DocumentResponse]
    total: int


class DocumentDeleteResponse(BaseModel):
    """Returned by DELETE /{id}."""

    message: str
    document_id: uuid.UUID

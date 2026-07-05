"""
Document ORM model.

Uses dialect-agnostic types (UUIDType, plain SQLAlchemy Enum) so the
model works on both SQLite (local dev) and PostgreSQL (production).

DocumentStatus uses a native Python enum for type safety throughout
the application. SQLAlchemy stores it as a VARCHAR on SQLite and a
native ENUM type on PostgreSQL — the difference is invisible to all
code above the model layer.
"""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base
from app.database.types import UUIDType


class DocumentStatus(str, enum.Enum):
    """
    Pipeline stage for a document.

    Lifecycle:  UPLOADED → EXTRACTING_TEXT → CLEANING_TEXT → CHUNKING
                → EMBEDDING → INDEXING → COMPLETED
                (FAILED can be reached from any stage)
    """

    UPLOADED = "uploaded"
    EXTRACTING_TEXT = "extracting_text"
    CLEANING_TEXT = "cleaning_text"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    INDEXING = "indexing"
    COMPLETED = "completed"
    FAILED = "failed"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)

    # Enum stored as VARCHAR on SQLite, native ENUM on PostgreSQL.
    # name= is intentionally omitted so SQLite doesn't try to create a PG type.
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus, native_enum=False),
        nullable=False,
        default=DocumentStatus.UPLOADED,
    )

    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    chunk_count: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"<Document id={self.id} filename={self.filename} status={self.status}>"

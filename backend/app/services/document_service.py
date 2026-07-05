"""
Document business logic.

Routes call into here. No DB queries, no filesystem access, and no
HTTP concepts live anywhere else — this module is the single authority
on document lifecycle (create, read, list, delete).
"""

from __future__ import annotations

import logging
import uuid

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentStatus
from app.services import storage_service, vector_store_service

logger = logging.getLogger(__name__)


class DocumentNotFoundError(Exception):
    pass


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

def create_document(db: Session, owner_id: uuid.UUID, file: UploadFile) -> Document:
    """
    Persist an uploaded file to storage and create its Document DB row.

    Does NOT run the ingestion pipeline — the route kicks that off as
    a BackgroundTask immediately after calling this function.

    Raises:
        UnsupportedFileTypeError, FileTooLargeError — propagated from
        storage_service.save_upload_file.
    """
    storage_path, content_type = storage_service.save_upload_file(file, owner_id)

    document = Document(
        owner_id=owner_id,
        filename=file.filename or "document.pdf",
        content_type=content_type,
        storage_path=storage_path,
        status=DocumentStatus.UPLOADED,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    logger.info(
        "Document created | document_id=%s | owner_id=%s | filename=%s",
        document.id, owner_id, document.filename,
    )
    return document


# ---------------------------------------------------------------------------
# Read (single)
# ---------------------------------------------------------------------------

def get_document_by_id(
    db: Session,
    document_id: uuid.UUID,
    owner_id: uuid.UUID,
) -> Document:
    """
    Fetch one document scoped to its owner.

    Returns the same 404 whether the document doesn't exist OR belongs
    to a different user, to avoid leaking other users' document IDs.

    Raises:
        DocumentNotFoundError
    """
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.owner_id == owner_id)
        .first()
    )
    if document is None:
        raise DocumentNotFoundError(f"Document {document_id} not found.")
    return document


# ---------------------------------------------------------------------------
# Read (list)
# ---------------------------------------------------------------------------

def list_documents(db: Session, owner_id: uuid.UUID) -> list[Document]:
    """Return all documents belonging to the given user, newest first."""
    return (
        db.query(Document)
        .filter(Document.owner_id == owner_id)
        .order_by(Document.created_at.desc())
        .all()
    )


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------

def delete_document(
    db: Session,
    document_id: uuid.UUID,
    owner_id: uuid.UUID,
) -> Document:
    """
    Delete a document: removes the file from disk, wipes its vectors from
    ChromaDB, and deletes the DB row.

    Returns the deleted document (for the response body) before removing it.

    Raises:
        DocumentNotFoundError — if the document doesn't exist or belongs
        to a different user.
    """
    document = get_document_by_id(db, document_id, owner_id)

    # 1. Remove from vector store (idempotent — safe if not yet indexed).
    try:
        vector_store_service.delete_document(str(document_id))
    except Exception:  # noqa: BLE001
        logger.warning(
            "Vector delete failed (non-fatal) | document_id=%s", document_id
        )

    # 2. Remove file from disk.
    storage_service.delete_file(document.storage_path)

    # 3. Remove DB row.
    db.delete(document)
    db.commit()

    logger.info(
        "Document deleted | document_id=%s | owner_id=%s | filename=%s",
        document_id, owner_id, document.filename,
    )
    return document


# ---------------------------------------------------------------------------
# Reprocess (manual retry trigger)
# ---------------------------------------------------------------------------

def reprocess_document(
    db: Session,
    document_id: uuid.UUID,
    owner_id: uuid.UUID,
) -> Document:
    """
    Reset a FAILED document back to UPLOADED so the caller can queue it
    for another pipeline run. Clears any stored error message.

    Raises:
        DocumentNotFoundError
        ValueError — if the document is not in FAILED status.
    """
    document = get_document_by_id(db, document_id, owner_id)

    if document.status != DocumentStatus.FAILED:
        raise ValueError(
            f"Only FAILED documents can be reprocessed. "
            f"Current status: {document.status.value}"
        )

    document.status = DocumentStatus.UPLOADED
    document.error_message = None
    document.page_count = None
    document.chunk_count = None
    db.commit()
    db.refresh(document)

    logger.info(
        "Document reset for reprocessing | document_id=%s | owner_id=%s",
        document_id, owner_id,
    )
    return document

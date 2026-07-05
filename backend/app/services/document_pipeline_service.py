"""
Document Processing Pipeline — Orchestrator.

Wires together every stage:
    StorageService -> PDFExtractionService -> TextCleaningService
    -> ChunkingService -> EmbeddingService -> VectorStoreService

Each stage advances Document.status and is retried up to
settings.pipeline_max_retries times on transient failure before the
document is marked FAILED.

Runs inside FastAPI's BackgroundTasks, which means:
  - It executes AFTER the HTTP response has been sent.
  - The request's DB session (from get_db) is already closed.
  - We open our own SessionLocal and own its lifecycle.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Callable, TypeVar

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    ChunkingError,
    CorruptedPDFError,
    EmbeddingError,
    EmptyPDFError,
    EncryptedPDFError,
    NoExtractableTextError,
    PDFFileNotFoundError,
    VectorStoreError,
)
from app.database.connection import SessionLocal
from app.models.document import Document, DocumentStatus
from app.services import (
    chunking_service,
    embedding_service,
    pdf_extraction_service,
    storage_service,
    text_cleaning_service,
    vector_store_service,
)

logger = logging.getLogger(__name__)

T = TypeVar("T")

_KNOWN_PIPELINE_EXCEPTIONS = (
    PDFFileNotFoundError,
    CorruptedPDFError,
    EncryptedPDFError,
    EmptyPDFError,
    NoExtractableTextError,
    ChunkingError,
    EmbeddingError,
    VectorStoreError,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _set_status(
    db: Session,
    document: Document,
    status: DocumentStatus,
    error_message: str | None = None,
) -> None:
    document.status = status
    document.error_message = error_message
    db.commit()


def _run_with_retry(
    fn: Callable[[], T],
    stage_name: str,
    document_id: str,
    max_retries: int,
) -> T:
    """
    Execute `fn` up to `max_retries + 1` times (1 initial attempt +
    `max_retries` retries) with a brief exponential back-off.

    Returns the result of the first successful call.
    Re-raises the last exception if all attempts fail.
    """
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt < max_retries:
                wait = 2 ** attempt          # 1s, 2s, ...
                logger.warning(
                    "Stage %s failed (attempt %d/%d) | document_id=%s | "
                    "retrying in %ds | error=%s",
                    stage_name, attempt + 1, max_retries + 1,
                    document_id, wait, exc,
                )
                time.sleep(wait)
            else:
                logger.error(
                    "Stage %s exhausted retries | document_id=%s | error=%s",
                    stage_name, document_id, exc,
                )
    raise last_exc  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Core pipeline
# ---------------------------------------------------------------------------

def run_pipeline(db: Session, document_id: uuid.UUID) -> None:
    """
    Execute the full ingestion pipeline for one document.

    Never raises — all failures are caught, logged, and persisted as
    DocumentStatus.FAILED with an error_message, because there is no
    HTTP caller to propagate an exception to.
    """
    document = db.query(Document).filter(Document.id == document_id).first()
    if document is None:
        logger.error("Pipeline aborted: document not found | document_id=%s", document_id)
        return

    max_retries = settings.pipeline_max_retries
    pipeline_start = time.perf_counter()
    doc_id_str = str(document.id)

    try:
        # --- Stage 1: Resolve file path (no retry needed — pure path math) ---
        file_path = storage_service.get_absolute_path(document.storage_path)

        # --- Stage 2: PDF Extraction ---
        _set_status(db, document, DocumentStatus.EXTRACTING_TEXT)
        t = time.perf_counter()
        raw_result = _run_with_retry(
            lambda: pdf_extraction_service.extract(
                file_path=file_path,
                document_id=doc_id_str,
                filename=document.filename,
            ),
            stage_name="extraction",
            document_id=doc_id_str,
            max_retries=max_retries,
        )
        logger.info(
            "Stage complete: extraction | document_id=%s | pages=%s | duration_s=%.3f",
            doc_id_str, raw_result.page_count, time.perf_counter() - t,
        )

        # --- Stage 3: Text Cleaning ---
        _set_status(db, document, DocumentStatus.CLEANING_TEXT)
        t = time.perf_counter()
        cleaned_result = _run_with_retry(
            lambda: text_cleaning_service.clean(raw_result, document_id=doc_id_str),
            stage_name="cleaning",
            document_id=doc_id_str,
            max_retries=max_retries,
        )
        document.page_count = cleaned_result.page_count
        db.commit()
        logger.info(
            "Stage complete: cleaning | document_id=%s | duration_s=%.3f",
            doc_id_str, time.perf_counter() - t,
        )

        # --- Stage 4: Chunking ---
        _set_status(db, document, DocumentStatus.CHUNKING)
        t = time.perf_counter()
        chunks = _run_with_retry(
            lambda: chunking_service.chunk_text(cleaned_result, document_id=doc_id_str),
            stage_name="chunking",
            document_id=doc_id_str,
            max_retries=max_retries,
        )
        document.chunk_count = len(chunks)
        db.commit()
        logger.info(
            "Stage complete: chunking | document_id=%s | chunks=%s | duration_s=%.3f",
            doc_id_str, len(chunks), time.perf_counter() - t,
        )

        # --- Stage 5: Embedding ---
        _set_status(db, document, DocumentStatus.EMBEDDING)
        t = time.perf_counter()
        embedded_chunks = _run_with_retry(
            lambda: embedding_service.embed_chunks(chunks, document_id=doc_id_str),
            stage_name="embedding",
            document_id=doc_id_str,
            max_retries=max_retries,
        )
        logger.info(
            "Stage complete: embedding | document_id=%s | duration_s=%.3f",
            doc_id_str, time.perf_counter() - t,
        )

        # --- Stage 6: Vector Store Indexing ---
        _set_status(db, document, DocumentStatus.INDEXING)
        t = time.perf_counter()
        _run_with_retry(
            lambda: vector_store_service.index_document(doc_id_str, embedded_chunks),
            stage_name="indexing",
            document_id=doc_id_str,
            max_retries=max_retries,
        )
        logger.info(
            "Stage complete: indexing | document_id=%s | duration_s=%.3f",
            doc_id_str, time.perf_counter() - t,
        )

        # --- Done ---
        _set_status(db, document, DocumentStatus.COMPLETED)
        logger.info(
            "Pipeline COMPLETED | document_id=%s | filename=%s | pages=%s | "
            "chunks=%s | total_s=%.3f",
            doc_id_str, document.filename, document.page_count,
            document.chunk_count, time.perf_counter() - pipeline_start,
        )

    except _KNOWN_PIPELINE_EXCEPTIONS as exc:
        logger.error(
            "Pipeline FAILED (known) | document_id=%s | error=%s", doc_id_str, exc,
        )
        _set_status(db, document, DocumentStatus.FAILED, error_message=str(exc))

    except Exception as exc:  # noqa: BLE001
        logger.exception(
            "Pipeline FAILED (unexpected) | document_id=%s", doc_id_str,
        )
        _set_status(
            db, document, DocumentStatus.FAILED,
            error_message=f"Unexpected error: {exc}",
        )


# ---------------------------------------------------------------------------
# Background task entry point
# ---------------------------------------------------------------------------

def run_document_pipeline_task(document_id: uuid.UUID) -> None:
    """
    Entry point handed to FastAPI's BackgroundTasks.add_task().

    Opens a fresh DB session scoped to this background execution —
    independent of the original request's session, which is already
    closed by the time this runs.
    """
    db = SessionLocal()
    try:
        run_pipeline(db, document_id)
    finally:
        db.close()

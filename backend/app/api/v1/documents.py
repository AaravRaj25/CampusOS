"""
Document routes.

Convention: every route does exactly three things:
  1. Validate the request (FastAPI + Pydantic).
  2. Call into document_service (or document_pipeline_service).
  3. Translate domain exceptions into HTTP responses.

No business logic, no DB queries, no filesystem access here.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.core.exceptions import FileTooLargeError, UnsupportedFileTypeError
from app.database.deps import get_db
from app.models.user import User
from app.schemas.document import (
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentStatusResponse,
)
from app.services import document_service
from app.services.document_pipeline_service import run_document_pipeline_task

router = APIRouter(prefix="/documents", tags=["documents"])


# ---------------------------------------------------------------------------
# POST /documents/upload
# ---------------------------------------------------------------------------

@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a PDF",
    description=(
        "Upload a PDF (max 20 MB). Returns immediately with status=uploaded. "
        "The ingestion pipeline (extract → clean → chunk → embed → index) "
        "runs asynchronously. Poll GET /{id}/status to track progress."
    ),
)
def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    try:
        document = document_service.create_document(
            db, owner_id=current_user.id, file=file
        )
    except UnsupportedFileTypeError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)
        ) from exc
    except FileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)
        ) from exc

    # Fire the pipeline without blocking the HTTP response.
    background_tasks.add_task(run_document_pipeline_task, document.id)

    return document


# ---------------------------------------------------------------------------
# GET /documents/
# ---------------------------------------------------------------------------

@router.get(
    "/",
    response_model=DocumentListResponse,
    summary="List your documents",
    description="Returns all documents for the authenticated user, newest first.",
)
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    docs = document_service.list_documents(db, owner_id=current_user.id)
    return DocumentListResponse(documents=docs, total=len(docs))


# ---------------------------------------------------------------------------
# GET /documents/{document_id}/status
# ---------------------------------------------------------------------------

@router.get(
    "/{document_id}/status",
    response_model=DocumentStatusResponse,
    summary="Poll pipeline status",
    description=(
        "Returns the current pipeline stage for the given document. "
        "Poll this after upload until status is 'completed' or 'failed'."
    ),
)
def get_document_status(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentStatusResponse:
    try:
        return document_service.get_document_by_id(
            db, document_id=document_id, owner_id=current_user.id
        )
    except document_service.DocumentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc


# ---------------------------------------------------------------------------
# POST /documents/{document_id}/reprocess
# ---------------------------------------------------------------------------

@router.post(
    "/{document_id}/reprocess",
    response_model=DocumentResponse,
    summary="Retry a failed document",
    description=(
        "Resets a FAILED document to 'uploaded' and re-queues it through "
        "the ingestion pipeline. Returns 409 if the document is not in FAILED state."
    ),
)
def reprocess_document(
    document_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    try:
        document = document_service.reprocess_document(
            db, document_id=document_id, owner_id=current_user.id
        )
    except document_service.DocumentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc

    background_tasks.add_task(run_document_pipeline_task, document.id)
    return document


# ---------------------------------------------------------------------------
# DELETE /documents/{document_id}
# ---------------------------------------------------------------------------

@router.delete(
    "/{document_id}",
    response_model=DocumentDeleteResponse,
    summary="Delete a document",
    description=(
        "Permanently deletes the document file, its vectors from the "
        "vector store, and its database record."
    ),
)
def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentDeleteResponse:
    try:
        document = document_service.delete_document(
            db, document_id=document_id, owner_id=current_user.id
        )
    except document_service.DocumentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc

    return DocumentDeleteResponse(
        message=f"Document '{document.filename}' deleted successfully.",
        document_id=document_id,
    )

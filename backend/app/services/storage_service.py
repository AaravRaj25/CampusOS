"""
Storage Service.

Stage 1 of the ingestion pipeline. Owns all filesystem interaction for
uploaded documents: where files live on disk, how they're named, and
how to resolve a stored path back to an absolute path. Nothing else in
the codebase should touch the filesystem for document files directly.

Swap target for later: if CampusOS moves to S3/GCS, only this module
changes — DocumentService and the pipeline orchestrator are unaffected
since they only deal with the relative `storage_path` string.
"""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import FileTooLargeError, UnsupportedFileTypeError

logger = logging.getLogger(__name__)

_ALLOWED_CONTENT_TYPES = {"application/pdf"}


def _owner_dir(owner_id: uuid.UUID) -> Path:
    return Path(settings.storage_dir) / str(owner_id)


def save_upload_file(file: UploadFile, owner_id: uuid.UUID) -> tuple[str, str]:
    """
    Persist an uploaded file to disk under a per-owner directory.

    Args:
        file: The incoming FastAPI UploadFile.
        owner_id: UUID of the user who owns this document.

    Returns:
        (storage_path, content_type) where storage_path is a path
        relative to settings.storage_dir, suitable for storing in the
        Document row (keeps the DB portable across environments where
        the absolute storage root differs).

    Raises:
        UnsupportedFileTypeError: If the content type is not an allowed type.
        FileTooLargeError: If the file exceeds settings.max_upload_size_mb.
    """
    content_type = file.content_type or ""
    if content_type not in _ALLOWED_CONTENT_TYPES:
        raise UnsupportedFileTypeError(
            f"Unsupported content type '{content_type}'. Only PDF uploads are supported."
        )

    max_bytes = settings.max_upload_size_mb * 1024 * 1024

    owner_dir = _owner_dir(owner_id)
    owner_dir.mkdir(parents=True, exist_ok=True)

    safe_filename = Path(file.filename or "document.pdf").name  # strip any path components
    unique_name = f"{uuid.uuid4()}_{safe_filename}"
    destination = owner_dir / unique_name

    bytes_written = 0
    try:
        with destination.open("wb") as out_file:
            while chunk := file.file.read(1024 * 1024):
                bytes_written += len(chunk)
                if bytes_written > max_bytes:
                    out_file.close()
                    destination.unlink(missing_ok=True)
                    raise FileTooLargeError(
                        f"File exceeds the {settings.max_upload_size_mb}MB upload limit."
                    )
                out_file.write(chunk)
    finally:
        file.file.close()

    relative_path = str(Path(str(owner_id)) / unique_name)

    logger.info(
        "File stored | owner_id=%s | filename=%s | bytes=%s | storage_path=%s",
        owner_id, safe_filename, bytes_written, relative_path,
    )

    return relative_path, content_type


def get_absolute_path(storage_path: str) -> Path:
    """Resolve a relative storage_path (as saved on the Document row) to an absolute Path."""
    return Path(settings.storage_dir) / storage_path


def delete_file(storage_path: str) -> None:
    """Delete a stored file from disk. Silently no-ops if it's already gone."""
    path = get_absolute_path(storage_path)
    path.unlink(missing_ok=True)

"""
PDF Extraction Service.

Stage 2 of the ingestion pipeline. Extracts RAW, page-wise text from a
stored PDF using PyMuPDF (fitz). Deliberately does NOT clean/normalize
text — that is TextCleaningService's job (stage 3), so each stage has
exactly one responsibility.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

import fitz  # PyMuPDF

from app.core.exceptions import (
    CorruptedPDFError,
    EmptyPDFError,
    EncryptedPDFError,
    NoExtractableTextError,
    PDFFileNotFoundError,
)
from app.schemas.chunk import PageText, PDFExtractionResult

logger = logging.getLogger(__name__)


def extract(file_path: Path, document_id: str, filename: str) -> PDFExtractionResult:
    """
    Extract raw, page-wise text from a PDF file on disk.

    Args:
        file_path: Absolute path to the stored PDF file.
        document_id: Owning document's ID, for logging only.
        filename: Original filename, for logging only.

    Returns:
        PDFExtractionResult with raw per-page and concatenated full text.

    Raises:
        PDFFileNotFoundError: The file does not exist on disk.
        EncryptedPDFError: The PDF is password-protected and cannot be opened.
        CorruptedPDFError: The PDF cannot be parsed.
        EmptyPDFError: The PDF has zero pages.
        NoExtractableTextError: The PDF has pages but no extractable text
            (typically a scanned/image-only PDF).
    """
    if not file_path.exists() or not file_path.is_file():
        logger.error("PDF file not found | document_id=%s | path=%s", document_id, file_path)
        raise PDFFileNotFoundError(f"File not found at path: {file_path}")

    start_time = time.perf_counter()

    try:
        # fitz.Document supports the context manager protocol, guaranteeing
        # the file handle is closed even if extraction fails partway through.
        with fitz.open(str(file_path)) as pdf:
            if pdf.is_encrypted and not pdf.authenticate(""):
                logger.error(
                    "Encrypted PDF cannot be read | document_id=%s | filename=%s",
                    document_id, filename,
                )
                raise EncryptedPDFError("PDF is password-protected and could not be authenticated.")

            page_count = pdf.page_count
            if page_count == 0:
                logger.error("Empty PDF (0 pages) | document_id=%s | filename=%s", document_id, filename)
                raise EmptyPDFError("PDF contains zero pages.")

            pages: list[PageText] = []
            full_text_parts: list[str] = []
            has_any_text = False

            for index in range(page_count):
                page = pdf.load_page(index)
                raw_page_text = page.get_text("text") or ""
                pages.append(PageText(page=index + 1, text=raw_page_text))
                if raw_page_text.strip():
                    has_any_text = True
                    full_text_parts.append(raw_page_text)
                del page  # avoid holding page objects longer than needed

            if not has_any_text:
                logger.error(
                    "No extractable text (likely scanned/image PDF) | document_id=%s | filename=%s | pages=%s",
                    document_id, filename, page_count,
                )
                raise NoExtractableTextError(
                    "PDF has no extractable text. It may be a scanned/image-only document."
                )

            duration = time.perf_counter() - start_time
            logger.info(
                "Raw PDF extraction complete | document_id=%s | filename=%s | pages=%s | duration_s=%.3f",
                document_id, filename, page_count, duration,
            )

            return PDFExtractionResult(
                page_count=page_count,
                text="\n\n".join(full_text_parts),
                pages=pages,
            )

    except (EncryptedPDFError, EmptyPDFError, NoExtractableTextError):
        raise
    except fitz.FileDataError as exc:
        logger.error("Corrupted PDF | document_id=%s | filename=%s | error=%s", document_id, filename, exc)
        raise CorruptedPDFError(f"PDF file is corrupted or malformed: {exc}") from exc
    except RuntimeError as exc:
        logger.error(
            "PDF could not be opened (RuntimeError) | document_id=%s | filename=%s | error=%s",
            document_id, filename, exc,
        )
        raise CorruptedPDFError(f"PDF file could not be opened: {exc}") from exc

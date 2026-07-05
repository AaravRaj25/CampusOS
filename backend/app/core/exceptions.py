"""
Centralized exception definitions and FastAPI handler registration.

Domain exceptions are defined here so they can be imported by any
service without creating circular imports. The HTTP translation of these
exceptions always happens in the route layer, never in services.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("campusos")


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled exception on %s %s", request.method, request.url)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )


# ---------------------------------------------------------------------------
# Document upload validation
# ---------------------------------------------------------------------------

class UnsupportedFileTypeError(Exception):
    """Raised when an uploaded file's content type is not allowed."""


class FileTooLargeError(Exception):
    """Raised when an uploaded file exceeds settings.max_upload_size_mb."""


# ---------------------------------------------------------------------------
# PDF extraction (pdf_extraction_service)
# ---------------------------------------------------------------------------

class PDFExtractionError(Exception):
    """Base class for all PDF extraction failures."""


class PDFFileNotFoundError(PDFExtractionError):
    """Raised when the stored PDF file cannot be located on disk."""


class CorruptedPDFError(PDFExtractionError):
    """Raised when the PDF cannot be parsed / is malformed."""


class EncryptedPDFError(PDFExtractionError):
    """Raised when the PDF is password-protected and cannot be read."""


class EmptyPDFError(PDFExtractionError):
    """Raised when the PDF contains zero pages."""


class NoExtractableTextError(PDFExtractionError):
    """Raised when the PDF has pages but no extractable text (e.g. scanned)."""


# ---------------------------------------------------------------------------
# Later pipeline stages
# ---------------------------------------------------------------------------

class PipelineStageError(Exception):
    """Base class for errors raised by any post-extraction pipeline stage."""

    def __init__(self, stage: str, message: str) -> None:
        self.stage = stage
        self.message = message
        super().__init__(f"[{stage}] {message}")


class ChunkingError(PipelineStageError):
    def __init__(self, message: str) -> None:
        super().__init__(stage="chunking", message=message)


class EmbeddingError(PipelineStageError):
    def __init__(self, message: str) -> None:
        super().__init__(stage="embedding", message=message)


class VectorStoreError(PipelineStageError):
    def __init__(self, message: str) -> None:
        super().__init__(stage="indexing", message=message)


# ---------------------------------------------------------------------------
# RAG (retrieval_service, rag_service)
# ---------------------------------------------------------------------------

class RAGError(Exception):
    """Base class for RAG-layer failures."""


class NoIndexedDocumentsError(RAGError):
    """Raised when a user has no indexed documents to search against."""


class RetrievalError(RAGError):
    """Raised when the vector store query fails."""


class AnswerGenerationError(RAGError):
    """Raised when the LLM call to synthesize an answer fails."""

"""
Embedding Service.

Stage 5 of the ingestion pipeline. Converts text chunks into vector
embeddings using a local sentence-transformers model. The model is
loaded once per process (thread-safe lazy singleton) to avoid paying
the multi-second load cost on every document processed.
"""

from __future__ import annotations

import logging
import threading
from typing import List

from app.core.config import settings
from app.core.exceptions import EmbeddingError
from app.schemas.chunk import EmbeddedChunk, TextChunk

logger = logging.getLogger(__name__)

_model = None
_model_lock = threading.Lock()


def _get_model():
    """Lazily load and cache the sentence-transformers model (double-checked locking)."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                from sentence_transformers import SentenceTransformer  # local import: heavy dep

                logger.info("Loading embedding model | model=%s", settings.embedding_model_name)
                _model = SentenceTransformer(settings.embedding_model_name)
    return _model


def embed_chunks(chunks: List[TextChunk], document_id: str) -> List[EmbeddedChunk]:
    """
    Generate embeddings for every chunk.

    Args:
        chunks: Output of chunking_service.chunk_text().
        document_id: For logging context only.

    Returns:
        List of EmbeddedChunk (chunk + vector), same order as input.

    Raises:
        EmbeddingError: If inference fails, input is empty, or the
            embedding count doesn't match the chunk count.
    """
    if not chunks:
        raise EmbeddingError("No chunks provided for embedding.")

    model = _get_model()
    texts = [c.text for c in chunks]

    try:
        vectors = model.encode(
            texts,
            batch_size=settings.embedding_batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
        ).tolist()
    except Exception as exc:  # noqa: BLE001
        raise EmbeddingError(f"Embedding inference failed: {exc}") from exc

    if len(vectors) != len(chunks):
        raise EmbeddingError(
            f"Embedding count mismatch: got {len(vectors)} vectors for {len(chunks)} chunks."
        )

    logger.info(
        "Embedding complete | document_id=%s | chunks=%s | dimension=%s",
        document_id, len(chunks), model.get_sentence_embedding_dimension(),
    )

    return [EmbeddedChunk(chunk=chunk, vector=vector) for chunk, vector in zip(chunks, vectors)]

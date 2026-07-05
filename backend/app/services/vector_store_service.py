"""
Vector Store Service.

Stage 6 (final) of the ingestion pipeline. Persists embedded chunks
into a ChromaDB collection for later semantic retrieval by the RAG
layer. The client is a lazy, thread-safe singleton (same pattern as
embedding_service) since opening a PersistentClient repeatedly is
wasteful.

Swap target for later: if CampusOS moves to pgvector/Pinecone/Qdrant,
only this module changes.
"""

from __future__ import annotations

import logging
import threading
from typing import List

from app.core.config import settings
from app.core.exceptions import VectorStoreError
from app.schemas.chunk import EmbeddedChunk

logger = logging.getLogger(__name__)

_client = None
_client_lock = threading.Lock()


def _get_collection():
    """Lazily initialize the ChromaDB persistent client + collection (double-checked locking)."""
    global _client
    if _client is None:
        with _client_lock:
            if _client is None:
                import chromadb  # local import: heavy dep

                logger.info("Initializing vector store | path=%s", settings.vector_store_dir)
                _client = chromadb.PersistentClient(path=settings.vector_store_dir)
    return _client.get_or_create_collection(name=settings.vector_store_collection)


def index_document(document_id: str, embedded_chunks: List[EmbeddedChunk]) -> int:
    """
    Replace any existing vectors for this document and store new ones.

    Idempotent: safe to call again for the same document_id (e.g. a
    manual reprocess) without producing duplicate vectors.

    Args:
        document_id: Owning document's ID (string form).
        embedded_chunks: Output of embedding_service.embed_chunks().

    Returns:
        Number of vectors stored.

    Raises:
        VectorStoreError: If indexing fails or input is empty.
    """
    if not embedded_chunks:
        raise VectorStoreError("No embedded chunks provided for indexing.")

    collection = _get_collection()

    try:
        # Idempotency: clear any vectors from a previous run of this document.
        collection.delete(where={"document_id": document_id})
    except Exception as exc:  # noqa: BLE001
        logger.debug("No prior vectors to delete | document_id=%s | detail=%s", document_id, exc)

    try:
        ids = [f"{document_id}:{ec.chunk.chunk_index}" for ec in embedded_chunks]
        embeddings = [ec.vector for ec in embedded_chunks]
        documents = [ec.chunk.text for ec in embedded_chunks]
        metadatas = [
            {"document_id": document_id, "page": ec.chunk.page, "chunk_index": ec.chunk.chunk_index}
            for ec in embedded_chunks
        ]

        collection.upsert(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)
    except Exception as exc:  # noqa: BLE001
        raise VectorStoreError(f"Failed to upsert vectors: {exc}") from exc

    logger.info("Vector indexing complete | document_id=%s | vectors=%s", document_id, len(ids))
    return len(ids)


def delete_document(document_id: str) -> None:
    """Remove all vectors previously stored for a document (used on document deletion)."""
    try:
        collection = _get_collection()
        collection.delete(where={"document_id": document_id})
    except Exception as exc:  # noqa: BLE001
        logger.debug("Vector delete no-op | document_id=%s | detail=%s", document_id, exc)

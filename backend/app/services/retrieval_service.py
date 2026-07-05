"""
Retrieval Service — semantic search over the vector store.

Sits between the RAG orchestrator and ChromaDB. Responsible for:
  - Embedding the user's question using the same model used during
    ingestion (critical — mismatched embedding spaces break retrieval).
  - Querying ChromaDB, optionally filtered to a specific subset of
    document_ids (for "search only within these documents").
  - Returning structured RetrievedChunk objects with metadata.

This is deliberately NOT the same as vector_store_service, which only
handles write operations (index / delete). Keeping reads here means
the RAG layer never imports vector_store_service directly, and swapping
the vector store backend only requires touching these two files.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass

from app.core.config import settings
from app.core.exceptions import NoIndexedDocumentsError, RetrievalError
from app.services.embedding_service import _get_model  # reuse the same lazy singleton
from app.services.vector_store_service import _get_collection

logger = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    """One chunk returned from the vector store, with its metadata."""

    chunk_id: str           # ChromaDB id  e.g. "doc-uuid:3"
    document_id: str
    page: int
    chunk_index: int
    text: str
    distance: float         # ChromaDB L2 distance; lower = more similar


def retrieve(
    question: str,
    owner_document_ids: list[str],
    top_k: int | None = None,
    filter_document_ids: list[str] | None = None,
) -> list[RetrievedChunk]:
    """
    Embed `question` and return the top-k most semantically similar
    chunks from the user's indexed documents.

    Args:
        question:             The user's raw question string.
        owner_document_ids:   All document IDs belonging to this user
                              (used to build the ChromaDB `where` filter
                              so users can never retrieve each other's
                              chunks — enforced at the vector DB level).
        top_k:                How many chunks to return. Defaults to
                              settings.rag_top_k.
        filter_document_ids:  If provided, restrict search to this
                              subset of owner_document_ids.

    Returns:
        List of RetrievedChunk, sorted by distance ascending (most
        relevant first).

    Raises:
        NoIndexedDocumentsError: If the user has no indexed documents.
        RetrievalError:          If the vector store query fails.
    """
    k = top_k or settings.rag_top_k

    # Determine the effective search scope.
    if filter_document_ids:
        search_ids = [d for d in filter_document_ids if d in owner_document_ids]
    else:
        search_ids = owner_document_ids

    if not search_ids:
        raise NoIndexedDocumentsError(
            "No indexed documents found. Upload and wait for at least one "
            "document to reach 'completed' status before querying."
        )

    # Embed the question using the exact same model as ingestion.
    model = _get_model()
    try:
        query_vector: list[float] = model.encode(
            [question],
            show_progress_bar=False,
            convert_to_numpy=True,
        ).tolist()[0]
    except Exception as exc:  # noqa: BLE001
        raise RetrievalError(f"Failed to embed question: {exc}") from exc

    # Query ChromaDB, filtered to this user's documents.
    collection = _get_collection()
    where_filter: dict = {"document_id": {"$in": search_ids}}

    try:
        results = collection.query(
            query_embeddings=[query_vector],
            n_results=min(k, len(search_ids) * 50),  # cap at a safe upper bound
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as exc:  # noqa: BLE001
        raise RetrievalError(f"Vector store query failed: {exc}") from exc

    ids = results.get("ids", [[]])[0]
    texts = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    chunks: list[RetrievedChunk] = []
    for chunk_id, text, meta, dist in zip(ids, texts, metadatas, distances):
        chunks.append(
            RetrievedChunk(
                chunk_id=chunk_id,
                document_id=meta.get("document_id", ""),
                page=int(meta.get("page", 0)),
                chunk_index=int(meta.get("chunk_index", 0)),
                text=text,
                distance=float(dist),
            )
        )

    logger.info(
        "Retrieval complete | question_len=%d | searched_docs=%d | returned=%d",
        len(question), len(search_ids), len(chunks),
    )
    return chunks

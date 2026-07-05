"""
RAG Service — Retrieval-Augmented Generation orchestrator.

Sits above retrieval_service and the OpenAI client. Responsible for:
  1. Resolving which document IDs the current user is allowed to search.
  2. Calling retrieval_service.retrieve() to get relevant chunks.
  3. Building a grounded prompt (context + question).
  4. Calling the OpenAI Chat Completions API.
  5. Returning a structured ChatResponse with answer + cited sources.

Why OpenAI here and sentence-transformers for embeddings?
  - Local embeddings (sentence-transformers) for ingestion keeps costs
    near-zero for document processing and avoids hitting rate limits
    when indexing large batches.
  - GPT-4o-mini for answer synthesis gives much better instruction
    following and citation quality than a small local LLM at very low
    cost (~$0.0002 per query at typical context sizes).

If settings.openai_api_key is empty the service raises AnswerGenerationError
immediately with a clear message rather than failing silently.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AnswerGenerationError, NoIndexedDocumentsError, RetrievalError
from app.models.document import Document, DocumentStatus
from app.schemas.chat import ChatResponse, SourceChunk
from app.services import retrieval_service

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
You are CampusOS, an AI academic assistant. Answer the student's question using \
ONLY the context passages provided below. Each passage is labelled with its \
source document and page number.

Rules:
- Base your answer strictly on the provided context. Do not use outside knowledge.
- If the context does not contain enough information to answer, say so clearly.
- Cite the source document and page number for every key claim.
- Use clear, well-structured prose suitable for a student studying the topic.
- Do not repeat the question back to the student.
"""


def _build_context_block(chunks: list[retrieval_service.RetrievedChunk], filename_map: dict[str, str]) -> str:
    """Format retrieved chunks into a numbered context block for the prompt."""
    parts: list[str] = []
    for i, chunk in enumerate(chunks, start=1):
        fname = filename_map.get(chunk.document_id, "Unknown document")
        parts.append(
            f"[{i}] Source: {fname}, Page {chunk.page}\n{chunk.text}"
        )
    return "\n\n---\n\n".join(parts)


def _get_openai_client():
    """Lazy import so OpenAI SDK is only required if the RAG endpoint is called."""
    if not settings.openai_api_key:
        raise AnswerGenerationError(
            "OpenAI API key is not configured. "
            "Set OPENAI_API_KEY in your .env to enable chat."
        )
    try:
        from openai import OpenAI  # noqa: PLC0415
        return OpenAI(api_key=settings.openai_api_key)
    except ImportError as exc:
        raise AnswerGenerationError(
            "openai package is not installed. Run: pip install openai"
        ) from exc


def answer_question(
    db: Session,
    owner_id: uuid.UUID,
    question: str,
    document_ids: list[uuid.UUID] | None = None,
    top_k: int | None = None,
) -> ChatResponse:
    """
    Run the full RAG pipeline for one question.

    Args:
        db:           Active SQLAlchemy session.
        owner_id:     UUID of the authenticated user.
        question:     The student's question.
        document_ids: Optional subset of documents to restrict search to.
        top_k:        Number of chunks to retrieve.

    Returns:
        ChatResponse with answer text and cited source chunks.

    Raises:
        NoIndexedDocumentsError: No indexed documents found for this user.
        RetrievalError:          Vector store query failed.
        AnswerGenerationError:   OpenAI call failed or key missing.
    """
    # --- 1. Resolve this user's indexed document IDs ---
    indexed_docs: list[Document] = (
        db.query(Document)
        .filter(
            Document.owner_id == owner_id,
            Document.status == DocumentStatus.COMPLETED,
        )
        .all()
    )

    if not indexed_docs:
        raise NoIndexedDocumentsError(
            "You have no indexed documents yet. Upload a PDF and wait for "
            "processing to complete before asking questions."
        )

    owner_doc_id_strs = [str(d.id) for d in indexed_docs]
    filename_map = {str(d.id): d.filename for d in indexed_docs}

    # Validate any caller-supplied document_ids are owned by this user.
    filter_id_strs: list[str] | None = None
    if document_ids:
        filter_id_strs = [
            str(did) for did in document_ids
            if str(did) in owner_doc_id_strs
        ]
        if not filter_id_strs:
            raise NoIndexedDocumentsError(
                "None of the specified document IDs belong to you or are indexed."
            )

    # --- 2. Retrieve relevant chunks ---
    chunks = retrieval_service.retrieve(
        question=question,
        owner_document_ids=owner_doc_id_strs,
        top_k=top_k,
        filter_document_ids=filter_id_strs,
    )

    if not chunks:
        # Return a graceful "no relevant content" response rather than an error.
        return ChatResponse(
            question=question,
            answer=(
                "I couldn't find relevant information in your documents to "
                "answer this question. Try rephrasing, or upload more material."
            ),
            sources=[],
            documents_searched=len(owner_doc_id_strs),
            chunks_retrieved=0,
            created_at=datetime.now(timezone.utc),
        )

    # --- 3. Build the grounded prompt ---
    context_block = _build_context_block(chunks, filename_map)
    user_message = f"Context:\n\n{context_block}\n\nQuestion: {question}"

    # --- 4. Call OpenAI ---
    client = _get_openai_client()
    try:
        completion = client.chat.completions.create(
            model=settings.openai_model,
            max_tokens=settings.openai_max_tokens,
            temperature=settings.openai_temperature,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )
        answer_text = completion.choices[0].message.content or ""
    except Exception as exc:  # noqa: BLE001
        logger.exception("OpenAI call failed")
        raise AnswerGenerationError(f"Answer generation failed: {exc}") from exc

    # --- 5. Build source citations ---
    sources: list[SourceChunk] = []
    for chunk in chunks:
        sources.append(
            SourceChunk(
                document_id=uuid.UUID(chunk.document_id),
                filename=filename_map.get(chunk.document_id, "Unknown"),
                page=chunk.page,
                chunk_index=chunk.chunk_index,
                text_preview=chunk.text[:300],
                relevance_score=chunk.distance,
            )
        )

    logger.info(
        "RAG answer generated | owner_id=%s | question_len=%d | "
        "sources=%d | model=%s",
        owner_id, len(question), len(sources), settings.openai_model,
    )

    return ChatResponse(
        question=question,
        answer=answer_text,
        sources=sources,
        documents_searched=len(owner_doc_id_strs),
        chunks_retrieved=len(chunks),
        created_at=datetime.now(timezone.utc),
    )

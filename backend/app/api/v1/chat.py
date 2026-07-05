"""
Chat routes — RAG-powered Q&A over the user's indexed documents.

Single endpoint: POST /chat/query
Thin route: validates input, calls rag_service, translates exceptions.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.core.exceptions import (
    AnswerGenerationError,
    NoIndexedDocumentsError,
    RetrievalError,
)
from app.database.deps import get_db
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services import rag_service

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post(
    "/query",
    response_model=ChatResponse,
    summary="Ask a question about your documents",
    description=(
        "Runs RAG over your indexed PDFs: embeds the question, retrieves "
        "the most relevant chunks from ChromaDB, then asks GPT-4o-mini to "
        "synthesise a grounded answer with source citations. "
        "At least one document must have status='completed' before querying."
    ),
)
def query(
    body: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    try:
        return rag_service.answer_question(
            db=db,
            owner_id=current_user.id,
            question=body.question,
            document_ids=body.document_ids,
            top_k=body.top_k,
        )
    except NoIndexedDocumentsError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except RetrievalError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Retrieval failed: {exc}",
        ) from exc
    except AnswerGenerationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Answer generation failed: {exc}",
        ) from exc

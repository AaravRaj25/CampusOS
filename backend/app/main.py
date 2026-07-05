"""
Application entrypoint.

Run locally with:
    uvicorn app.main:app --reload

Or via Docker Compose (see docker-compose.yml at the repo root).
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging

configure_logging()

app = FastAPI(
    title=settings.project_name,
    version="0.1.0",
    description="AI Operating System for Students — backend API",
)

# CORS: wide open for local dev. Tighten this to your actual frontend
# origin before deploying (Day 9).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok", "service": settings.project_name}

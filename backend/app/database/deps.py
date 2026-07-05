"""
FastAPI dependency for database sessions.

Each request gets its own SQLAlchemy session, which is closed
automatically once the request finishes (success or failure).
"""

from typing import Generator

from sqlalchemy.orm import Session

from app.database.connection import SessionLocal


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

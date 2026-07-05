"""
Database connection setup.

Defines the SQLAlchemy engine, session factory, and declarative base.
Models import `Base` from here; routes/services get a session via
`get_db` (see app/database/deps.py).

Dialect differences handled here
---------------------------------
PostgreSQL
  - pool_pre_ping=True  → drops stale connections before use.
  - No extra connect_args needed.

SQLite (local dev)
  - connect_args={"check_same_thread": False} → required because FastAPI
    runs handlers on multiple threads but SQLite connections are not
    thread-safe by default.
  - pool_pre_ping omitted → not meaningful for file-based SQLite.
  - StaticPool used so all threads share the same in-process connection
    (avoids "table not found" surprises during testing).

Neither branch changes the Session or Base API, so the rest of the
codebase is completely unaffected.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings


def _build_engine():
    if settings.is_sqlite:
        return create_engine(
            settings.database_url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    # PostgreSQL (and any other dialect)
    return create_engine(settings.database_url, pool_pre_ping=True)


engine = _build_engine()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Single declarative base for the entire application."""
    pass

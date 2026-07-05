"""
Dialect-agnostic custom SQLAlchemy types.

UUIDType
---------
PostgreSQL has a native UUID column type (16 bytes, fast, indexed well).
SQLite has no UUID type; the standard workaround is to store UUIDs as
CHAR(36) strings.

This TypeDecorator handles both:
  - On PostgreSQL: delegates to the native postgresql.UUID type.
  - On SQLite (and everything else): stores as CHAR(36) and round-trips
    through uuid.UUID in Python so the model layer always sees a proper
    uuid.UUID object, never a raw string.

Why a TypeDecorator and not just use String everywhere?
  Using String(36) on PostgreSQL works but loses the DB-level UUID type,
  which means worse index performance and no automatic validation at the
  DB layer. TypeDecorator lets us keep native UUID on PG while being
  transparent on SQLite.

Usage in models:
    from app.database.types import UUIDType
    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=uuid.uuid4)
"""

from __future__ import annotations

import uuid

from sqlalchemy import Dialect, String, types
from sqlalchemy.dialects.postgresql import UUID as PG_UUID


class UUIDType(types.TypeDecorator):
    """
    Platform-independent UUID type.

    - PostgreSQL → native UUID column
    - All other dialects (SQLite, MySQL, ...) → CHAR(36) stored as str
    """

    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect: Dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect: Dialect):
        """Python → DB: always send a string so SQLite is happy."""
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return str(value) if dialect.name != "postgresql" else value
        # Accept raw strings (e.g. from URL path params that were pre-validated).
        return str(uuid.UUID(str(value)))

    def process_result_value(self, value, dialect: Dialect):
        """DB → Python: always return a uuid.UUID object."""
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return value
        return uuid.UUID(str(value))

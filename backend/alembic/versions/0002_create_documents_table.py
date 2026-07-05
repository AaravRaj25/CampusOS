"""create documents table

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-02

Dialect notes
-------------
UUID columns:   PostgreSQL → native UUID; SQLite → CHAR(36).
Status column:  PostgreSQL → native ENUM type (document_status);
                SQLite    → VARCHAR (SQLite has no enum type; the
                            constraint is enforced at the Python layer
                            by DocumentStatus(str, enum.Enum)).

The postgresql ENUM type must be created before the table and dropped
after it during downgrade. On SQLite we skip both steps entirely.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_STATUS_VALUES = (
    "uploaded",
    "extracting_text",
    "cleaning_text",
    "chunking",
    "embedding",
    "indexing",
    "completed",
    "failed",
)


def _uuid_col(name: str, **kwargs) -> sa.Column:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import UUID as PG_UUID
        col_type = PG_UUID(as_uuid=True)
    else:
        col_type = sa.String(36)
    return sa.Column(name, col_type, **kwargs)


def _status_col() -> sa.Column:
    """
    Status column — native ENUM on PostgreSQL, VARCHAR on SQLite.
    The VARCHAR length (50) is generous enough for any future status value.
    """
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
        col_type = PG_ENUM(*_STATUS_VALUES, name="document_status", create_type=False)
    else:
        col_type = sa.String(50)
    return sa.Column("status", col_type, nullable=False, server_default="uploaded")


def upgrade() -> None:
    bind = op.get_bind()

    # Create the PostgreSQL enum type first (no-op on SQLite).
    if bind.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
        pg_enum = PG_ENUM(*_STATUS_VALUES, name="document_status")
        pg_enum.create(bind, checkfirst=True)

    op.create_table(
        "documents",
        _uuid_col("id", primary_key=True, nullable=False),
        _uuid_col("owner_id", nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("storage_path", sa.String(length=1024), nullable=False),
        _status_col(),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("chunk_count", sa.Integer(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index(
        op.f("ix_documents_owner_id"), "documents", ["owner_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_documents_owner_id"), table_name="documents")
    op.drop_table("documents")

    # Drop the PostgreSQL enum type after the table is gone (no-op on SQLite).
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
        pg_enum = PG_ENUM(*_STATUS_VALUES, name="document_status")
        pg_enum.drop(bind, checkfirst=True)

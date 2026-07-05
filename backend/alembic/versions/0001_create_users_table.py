"""create users table

Revision ID: 0001
Revises:
Create Date: 2026-06-30

Dialect notes
-------------
UUID columns:   PostgreSQL → native UUID; SQLite → CHAR(36).
                Resolved by _uuid_col() which inspects the active dialect
                at migration time.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _uuid_col(name: str, **kwargs) -> sa.Column:
    """
    Return a UUID column compatible with the currently active dialect.
    PostgreSQL gets a native UUID; everything else gets CHAR(36).
    """
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import UUID as PG_UUID
        col_type = PG_UUID(as_uuid=True)
    else:
        col_type = sa.String(36)
    return sa.Column(name, col_type, **kwargs)


def upgrade() -> None:
    op.create_table(
        "users",
        _uuid_col("id", primary_key=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

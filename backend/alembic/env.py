"""
Alembic environment script.

Pulls the database URL from app.core.config.settings (single source of
truth). Imports app.models so autogenerate sees every model's metadata.

SQLite compatibility
--------------------
SQLite does not support ALTER TABLE natively (you can't add/drop columns
or constraints after creation). Alembic's "batch mode" rewrites the
table in a compatible way: it creates a new table, copies data, drops
the old one, and renames the new one. We enable this whenever the active
dialect is SQLite.

  render_as_batch=True  is passed to context.configure() for SQLite.

PostgreSQL runs in the normal (non-batch) mode.
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import settings
from app.database.connection import Base
import app.models  # noqa: F401  — registers all models on Base.metadata

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# True for SQLite, False for PostgreSQL/anything else.
_USE_BATCH = settings.is_sqlite


def run_migrations_offline() -> None:
    """
    Run migrations without a live DB connection.
    Used by `alembic upgrade --sql` to emit raw SQL.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=_USE_BATCH,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Run migrations with a live DB connection (the normal case).
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=_USE_BATCH,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

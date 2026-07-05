"""
Importing all models here ensures Alembic's autogenerate can discover
them via `app.database.connection.Base.metadata` without needing each
new model file to be manually wired into env.py.
"""

from app.models.user import User  # noqa: F401
from app.models.document import Document  # noqa: F401

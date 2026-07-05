"""
Pydantic schemas for the User resource.

Kept deliberately separate from the SQLAlchemy model:
- UserCreate / UserLogin: what the client sends us.
- UserResponse: what we send back. Notably has no hashed_password field,
  so it's structurally impossible to accidentally leak it through this
  schema even if a route is sloppy about what it returns.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str | None
    is_active: bool
    created_at: datetime

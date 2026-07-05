"""
Schemas for the token returned by /login and /signup, and the payload
encoded inside the JWT itself.
"""

from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str  # user id, stored as a string inside the JWT
    exp: int

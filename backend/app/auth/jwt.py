"""
JWT creation and verification.

`create_access_token` is intentionally generic — it takes a subject
(usually the user id) and encodes it with an expiry. Keeping this
separate from any "refresh token" logic now means we can add refresh
tokens later (Day 11+) without touching this function's contract.
"""

from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError

from app.core.config import settings


def create_access_token(subject: str, expires_minutes: int | None = None) -> str:
    expire_minutes = expires_minutes or settings.access_token_expire_minutes
    expire = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)

    to_encode = {"sub": subject, "exp": expire}
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict | None:
    """
    Returns the decoded payload, or None if the token is invalid/expired.
    Callers are responsible for turning a None into a 401.
    """
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.jwt_algorithm]
        )
        return payload
    except JWTError:
        return None

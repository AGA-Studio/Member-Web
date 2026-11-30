"""Password hashing with Argon2id and JWT creation/decoding."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from core.config import settings

# Argon2Hasher uses the Argon2id variant by default.
password_hash = PasswordHash((Argon2Hasher(),))


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(
    *, user_id: int, role: str, business_id: int | None, expires_delta: timedelta | None = None
) -> str:
    """The token carries the user's business: the only valid source of `business_id`.

    `jti` is a unique id per token, so a single session can be revoked on logout.
    `iat` keeps the fraction of a second: a token issued just before a password
    change must compare as older than the change (`token_predates_password_change`).
    """
    now = datetime.now(UTC)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload = {
        "sub": str(user_id),
        "role": role,
        "business_id": business_id,
        "iat": now.timestamp(),
        "exp": expire,
        "jti": uuid4().hex,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def token_predates_password_change(
    issued_at: float | None, password_changed_at: datetime | None
) -> bool:
    """True when the token was issued before the user's last password change.

    A token without `iat` comes from before this check existed, so it is older
    than any recorded change.
    """
    if password_changed_at is None:
        return False
    if issued_at is None:
        return True
    changed = password_changed_at
    if changed.tzinfo is None:  # SQLite returns naive datetimes; they are stored in UTC.
        changed = changed.replace(tzinfo=UTC)
    return issued_at < changed.timestamp()


def decode_access_token(token: str) -> dict:
    """Raises jwt.InvalidTokenError if the token is invalid or expired."""
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])

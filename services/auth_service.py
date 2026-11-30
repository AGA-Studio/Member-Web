"""Authentication rules that need the database.

- Token revocation on logout (H2).
- Failed-login limit per email (H4).
- Password changes, which close the sessions opened with the old password.
"""

from datetime import UTC, datetime, timedelta

from fastapi import status
from sqlmodel import Session, delete

from core.config import settings
from core.errors import ApiError, ErrorCode
from core.security import hash_password, verify_password
from models.login_attempt_model import LoginAttempt
from models.revoked_token_model import RevokedToken
from models.user_model import User


def revoke_token(session: Session, jti: str, expires_at: datetime) -> None:
    """Invalidate one token (logout). Idempotent: revoking twice is harmless."""
    purge_expired_revocations(session)
    if session.get(RevokedToken, jti) is None:
        session.add(RevokedToken(jti=jti, expires_at=expires_at))
    session.commit()


def is_token_revoked(session: Session, jti: str) -> bool:
    return session.get(RevokedToken, jti) is not None


def purge_expired_revocations(session: Session) -> None:
    """Expired tokens are rejected by their signature anyway; drop their rows."""
    session.exec(delete(RevokedToken).where(RevokedToken.expires_at < datetime.now(UTC)))


# --- Failed-login limit (H4) -----------------------------------------------------


def _now() -> datetime:
    # A function (not datetime.now inline) so tests can move the clock.
    return datetime.now(UTC)


def _lockout() -> timedelta:
    return timedelta(minutes=settings.login_lockout_minutes)


def login_retry_after(session: Session, email: str) -> int | None:
    """Seconds until `email` may try again, or None if it is not locked."""
    attempt = session.get(LoginAttempt, email)
    if attempt is None or attempt.locked_until is None:
        return None
    remaining = (attempt.locked_until - _now()).total_seconds()
    return max(1, int(remaining) + 1) if remaining > 0 else None


def register_failed_login(session: Session, email: str) -> None:
    """Count one failure; lock the email once it reaches `login_max_attempts`."""
    now = _now()
    # Rows nobody touched within the window carry no information anymore.
    session.exec(
        delete(LoginAttempt).where(
            LoginAttempt.last_failed_at < now - _lockout(), LoginAttempt.email != email
        )
    )
    attempt = session.get(LoginAttempt, email)
    if attempt is None:
        attempt = LoginAttempt(email=email, last_failed_at=now)
    elif now - attempt.last_failed_at > _lockout():
        # Old failures (or an expired lock) no longer count.
        attempt.failed_count = 0
        attempt.locked_until = None

    attempt.failed_count += 1
    attempt.last_failed_at = now
    if attempt.failed_count >= settings.login_max_attempts:
        attempt.locked_until = now + _lockout()
    session.add(attempt)
    session.commit()


def clear_failed_logins(session: Session, email: str) -> None:
    """A correct password resets the counter."""
    attempt = session.get(LoginAttempt, email)
    if attempt is not None:
        session.delete(attempt)
        session.commit()


# --- Password changes ------------------------------------------------------------


def set_password(user: User, new_password: str) -> None:
    """Hash the new password and stamp the change: older tokens stop working
    (`core/security.token_predates_password_change`). The caller commits."""
    user.hashed_password = hash_password(new_password)
    user.password_changed_at = _now()


def change_own_password(
    session: Session, user: User, current_password: str, new_password: str
) -> User:
    """The session user changes their own password, proving they know the current one.

    Wrong guesses count toward the same per-email lock as the login (H4), so an
    open session cannot be used to guess the password: 400
    `current_password_invalid`, and once locked 429 `login_locked`.
    """
    retry_after = login_retry_after(session, user.email)
    if retry_after is not None:
        raise ApiError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed attempts. Try again later.",
            code=ErrorCode.LOGIN_LOCKED,
            headers={"Retry-After": str(retry_after)},
        )
    if not verify_password(current_password, user.hashed_password):
        register_failed_login(session, user.email)
        # 400, not 401: the session is fine, and a 401 would log the user out.
        raise ApiError(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
            code=ErrorCode.CURRENT_PASSWORD_INVALID,
        )
    clear_failed_logins(session, user.email)
    set_password(user, new_password)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user

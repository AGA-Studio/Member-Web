"""Business errors with a stable `code` (API contract, section 1.2).

The frontend picks the message to show from `code`, never from the wording of
`detail`, so `detail` can be reworded without breaking it:

    {"detail": "Business suspended", "code": "business_suspended"}

Field validation errors keep FastAPI's default 422 shape (`detail` as a list).
"""

from enum import StrEnum

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse


class ErrorCode(StrEnum):
    INVALID_CREDENTIALS = "invalid_credentials"
    LOGIN_LOCKED = "login_locked"
    BUSINESS_SUSPENDED = "business_suspended"
    IMAGE_INVALID = "image_invalid"
    IMAGE_TOO_LARGE = "image_too_large"
    STORAGE_UNAVAILABLE = "storage_unavailable"
    USER_INACTIVE = "user_inactive"
    NOT_AUTHENTICATED = "not_authenticated"
    EMAIL_TAKEN = "email_taken"
    TIER_INVALID = "tier_invalid"
    CUSTOMER_NOT_FOUND = "customer_not_found"
    AMOUNT_INVALID = "amount_invalid"
    CHECKOUT_NOT_FOUND = "checkout_not_found"
    IDEMPOTENCY_CONFLICT = "idempotency_conflict"
    CUSTOMER_CANCELLED = "customer_cancelled"
    CUSTOMER_EXPIRED = "customer_expired"
    CARD_LINK_NOT_FOUND = "card_link_not_found"
    CARD_EMAIL_RATE_LIMITED = "card_email_rate_limited"
    EMAIL_FAILED = "email_failed"
    WALLET_UNAVAILABLE = "wallet_unavailable"
    RATE_LIMITED = "rate_limited"
    TURNSTILE_FAILED = "turnstile_failed"
    BUSINESS_NOT_FOUND = "business_not_found"
    PLAN_INVALID = "plan_invalid"
    REGISTRATION_CLOSED = "registration_closed"
    LIMIT_REACHED = "limit_reached"
    PLAN_REQUIRED = "plan_required"
    PLAN_CHANGE_CLOSED = "plan_change_closed"
    PLAN_UNCHANGED = "plan_unchanged"
    AI_UNAVAILABLE = "ai_unavailable"
    CURRENT_PASSWORD_INVALID = "current_password_invalid"


class ApiError(HTTPException):
    """An HTTPException that also carries a stable `code` for the frontend."""

    def __init__(
        self,
        status_code: int,
        detail: str,
        code: ErrorCode,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(status_code=status_code, detail=detail, headers=headers)
        self.code = code


def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "code": exc.code},
        headers=exc.headers,
    )


def setup_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, api_error_handler)

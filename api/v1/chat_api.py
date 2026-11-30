"""Router for /api/v1/chat: the admin's read-only assistant (issue #73).

Only the admin, of a business whose plan includes the AI. The business comes
from the token; the logic lives in `services/ai_service.py`.

Usage caps (in memory, reset on every deploy): `AI_RATE_LIMIT_PER_MINUTE`
messages per minute for each user and `AI_RATE_LIMIT_PER_DAY` per day for each
business. Over either one → 429 `rate_limited` with `Retry-After`. Every
attempt that reaches the route counts, answered or not.
"""

from fastapi import APIRouter, Depends, status

from api.v1.dependencies import (
    BusinessId,
    CurrentUser,
    SessionDep,
    require_permission,
    require_plan_feature,
)
from core.config import settings
from core.errors import ApiError, ErrorCode
from core.permissions import Permission
from core.rate_limit import SlidingWindowLimiter
from schemas.chat_schema import ChatReply, ChatSend
from services import ai_service
from services.plan_service import Feature

user_limiter = SlidingWindowLimiter(window_seconds=60)
business_limiter = SlidingWindowLimiter(window_seconds=24 * 60 * 60)


def usage_guard(user: CurrentUser, business_id: BusinessId) -> None:
    """Per-user and per-business caps, checked before the provider is called."""
    wait = user_limiter.hit(f"user:{user.id}", settings.ai_rate_limit_per_minute)
    if wait is None:
        wait = business_limiter.hit(f"business:{business_id}", settings.ai_rate_limit_per_day)
    if wait is not None:
        raise ApiError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many messages to the assistant",
            code=ErrorCode.RATE_LIMITED,
            headers={"Retry-After": str(wait)},
        )


router = APIRouter(
    prefix="/chat",
    tags=["chat"],
    # The permission first: an employee sees 403 for the permission, not a plan to
    # upgrade. The caps last: only an allowed request uses up the quota.
    dependencies=[
        Depends(require_permission(Permission.AI_CHAT)),
        Depends(require_plan_feature(Feature.AI)),
        Depends(usage_guard),
    ],
)


@router.post("/send", response_model=ChatReply)
def send(data: ChatSend, session: SessionDep, business_id: BusinessId) -> ChatReply:
    """One turn: the tab's history in, the reply already written out.

    503 `ai_unavailable` when the assistant is off or the provider fails or is slow.
    """
    return ai_service.chat(session, business_id, data)

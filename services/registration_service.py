"""Public business sign-up (issue #69; wiki, "Registro de negocios: decisión").

One request creates the business, its first admin, three empty tiers and its
plan, in a single transaction: either all of it is written or none of it.

Rules:
- Direct and without manual approval: the business is born `active`. What
  expires is the plan (a trial), never the access (`status`).
- The plan must be in the public list (`is_public`): any of them can be taken by
  the business itself, paid ones included. The payment is simulated, like in the
  panel, so a paid plan is contracted right away and its list price is frozen in
  `businesses.unit_price_cents`; a plan with a trial is not contracted until the
  trial ends. A hidden plan is still 422 `plan_invalid`: it was agreed by hand at
  a special price and only the platform assigns it.
- Three empty tiers (Básico, Plata, Oro): $0 and no benefits. A discount is a
  pricing decision of the business, not ours.
- No email verification in this version (open point of the team).
- Runs as the owner of the tables, without `rls.activate()`, like the login:
  there is no business to scope to until this creates it.
"""

from datetime import timedelta

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from core.errors import ApiError, ErrorCode
from core.security import hash_password
from models.business_model import Business, BusinessStatus
from models.plan_model import Plan
from models.tier_model import Tier, TierFinish
from models.user_model import Role, User
from schemas.registration_schema import RegistrationCreate, RegistrationResponse
from services import plan_service
from services.customer_service import utc_now

DEFAULT_TIERS = [
    ("Básico", TierFinish.BRONZE),
    ("Plata", TierFinish.SILVER),
    ("Oro", TierFinish.GOLD),
]

_email_taken = ApiError(
    status_code=status.HTTP_409_CONFLICT,
    detail="Email already in use",
    code=ErrorCode.EMAIL_TAKEN,
)
_plan_invalid = ApiError(
    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    detail="Plan not available for sign-up",
    code=ErrorCode.PLAN_INVALID,
)


def selectable(plan: Plan | None) -> bool:
    """A plan a new business can take by itself: any public one.

    The payment is simulated (no gateway), so the sign-up contracts a paid plan
    the same way the panel does; a hidden plan was agreed by hand at a special
    price and only the platform assigns it.
    """
    return plan is not None and plan.is_public


def _chosen_plan(session: Session, plan_id: int | None) -> Plan:
    plan = plan_service.default_plan(session) if plan_id is None else session.get(Plan, plan_id)
    if not selectable(plan):
        raise _plan_invalid
    return plan


def _ensure_email_available(session: Session, email: str) -> None:
    """Fast answer for the normal case; the unique index covers the race."""
    if session.exec(select(User).where(User.email == email)).first() is not None:
        raise _email_taken


def register(session: Session, data: RegistrationCreate) -> RegistrationResponse:
    email = data.email.lower()
    plan = _chosen_plan(session, data.plan_id)
    _ensure_email_available(session, email)

    trial_ends_at = utc_now() + timedelta(days=plan.trial_days) if plan.trial_days else None
    # A plan with a trial is not contracted yet and a free one has no price; a
    # paid plan without a trial is contracted at the sign-up (payment simulated),
    # so its list price is frozen here, the same as when the panel assigns it.
    unit_price_cents = plan.price_cents if plan.trial_days == 0 and plan.price_cents else None
    business = Business(
        name=data.business_name,
        status=BusinessStatus.ACTIVE,
        plan_id=plan.id,
        trial_ends_at=trial_ends_at,
        unit_price_cents=unit_price_cents,
    )
    session.add(business)
    try:
        session.flush()
        session.add(
            User(
                business_id=business.id,
                name=data.admin_name,
                email=email,
                hashed_password=hash_password(data.password),
                role=Role.ADMIN,
            )
        )
        for name, finish in DEFAULT_TIERS:
            session.add(Tier(business_id=business.id, name=name, finish=finish, price_cents=0))
        session.commit()
    except IntegrityError:
        # Two sign-ups with the same email at once: the unique index stops the
        # second one, and nothing of it is left behind (H6).
        session.rollback()
        raise _email_taken from None
    session.refresh(business)
    return RegistrationResponse(
        business_id=business.id,
        name=business.name,
        email=email,
        plan=plan.name,
        plan_key=plan.key,
        trial_ends_at=trial_ends_at,
    )

"""DTOs for plans. The catalog is read-only through the API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class PlanResponse(BaseModel):
    """One plan of the catalog. A limit in `null` is unlimited."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    key: str
    name: str
    price_cents: int
    max_customers: int | None
    max_users: int | None
    max_devices: int | None
    history_days: int | None
    images_enabled: bool
    exports_enabled: bool
    branding_enabled: bool
    ai_enabled: bool
    ai_messages_month: int
    trial_days: int
    is_default: bool


class UsageItemResponse(BaseModel):
    """How much of one capacity is in use. `limit` in `null` is unlimited."""

    used: int
    limit: int | None


class PlanUsageResponse(BaseModel):
    customers: UsageItemResponse
    users: UsageItemResponse


class SessionPlanResponse(BaseModel):
    """What the plan of the session's business includes, for `/auth/me` (issue #101).

    Every role sees it, so the frontend locks what the plan leaves out before
    anyone tries. No prices or billing: that is `/plan/summary`, admin only.
    `history_days` and a `limit` in `null` are unlimited. The API still answers
    403 `plan_required` and 409 `limit_reached`: this is only a preview.
    """

    images_enabled: bool
    exports_enabled: bool
    branding_enabled: bool
    ai_enabled: bool
    history_days: int | None
    usage: PlanUsageResponse


class PlanSummaryResponse(BaseModel):
    """The plan a business has right now and how much of it it uses.

    `plan` is the effective plan (an ended trial is the default plan);
    `assigned_plan_key` is the one stored in the business, which may differ.
    """

    plan: PlanResponse
    assigned_plan_key: str | None
    trial_ends_at: datetime | None
    trial_active: bool
    # Agreed monthly price of the business; null when it never had a paid plan.
    unit_price_cents: int | None
    usage: PlanUsageResponse
    # The admin may change the plan from the panel (`PATCH /plan/update`).
    can_change_plan: bool


class PlanUpdate(BaseModel):
    """The plan the admin picks for their own business. Never a `business_id`."""

    plan_id: int

"""Output DTOs for the movement history (API contract, section 6).

A movement is a purchase seen from the history: same id as its receipt. The
purchase is the only movement type of the MVP. There is no register (decision
6): each movement carries the cashier who charged it instead.
"""

from datetime import date, datetime

from pydantic import BaseModel, Field

from models.purchase_model import CardStatus
from schemas.checkout_schema import CustomerRefResponse
from schemas.pagination_schema import PageResponse


class MovementResponse(BaseModel):
    id: int
    created_at: datetime
    customer: CustomerRefResponse
    cashier_name: str
    card_status: CardStatus
    concept: str | None
    amount_cents: int
    discount_percent: float
    discount_cents: int
    cashback_used_cents: int
    total_cents: int
    points_delta: int
    cashback_earned_cents: int


class MovementDayResponse(BaseModel):
    """One UTC calendar day of the filtered set, with no gap for empty days."""

    date: date
    count: int
    collected_cents: int
    discount_cents: int
    cashback_used_cents: int


class MovementTopCustomerResponse(BaseModel):
    """The customers who spent the most in the filtered set."""

    customer_id: int
    code: str
    full_name: str
    count: int
    collected_cents: int


class MovementSummaryResponse(BaseModel):
    """Totals of the whole filtered set, not just the page.

    `daily` and `top_customers` exist so a client can draw a chart or a ranking
    of the whole set without pulling every row: with a few thousand purchases a
    page covers less than a day.
    """

    count: int
    collected_cents: int
    discount_cents: int
    cashback_used_cents: int
    daily: list[MovementDayResponse] = Field(default_factory=list)
    top_customers: list[MovementTopCustomerResponse] = Field(default_factory=list)


class MovementPageResponse(PageResponse[MovementResponse]):
    summary: MovementSummaryResponse

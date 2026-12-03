"""The plan of the business in /auth/me, for every role (issue #101)."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from models import Business, Role
from services import plan_service
from tests.api.test_customer import add_customer, add_tier
from tests.conftest import login

ME = "/api/v1/auth/me"


def set_plan(session: Session, business: Business, key: str) -> None:
    business.plan_id = plan_service.get_by_key(session, key).id
    session.add(business)
    session.commit()


@pytest.fixture
def free_business(session: Session, two_businesses, make_user) -> Business:
    """Business A on the free plan, with a manager and one live card."""
    business = two_businesses["business_a"]
    set_plan(session, business, "free")
    make_user("manager.a@demo.mx", business=business, role=Role.MANAGER)
    tier = add_tier(session, business, "Oro", 0)
    add_customer(session, business, tier, "Laura Méndez", code="MP-AAAA1")
    add_customer(session, business, tier, "Daniela Vega", code="MP-AAAA2", cancelled=True)
    return business


@pytest.mark.parametrize("email", ["admin.a@demo.mx", "manager.a@demo.mx", "employee.a@demo.mx"])
def test_every_role_sees_the_plan(client: TestClient, free_business, email: str) -> None:
    login(client, email)
    plan = client.get(ME).json()["plan"]
    assert plan == {
        "images_enabled": False,
        "exports_enabled": False,
        "branding_enabled": False,
        "ai_enabled": False,
        "history_days": 60,
        # A cancelled card does not count; three active users (admin, employee, manager).
        "usage": {"customers": {"used": 1, "limit": 50}, "users": {"used": 3, "limit": 2}},
    }


def test_no_prices_or_billing(client: TestClient, free_business) -> None:
    login(client, "manager.a@demo.mx")
    plan = client.get(ME).json()["plan"]
    assert set(plan) == {
        "images_enabled",
        "exports_enabled",
        "branding_enabled",
        "ai_enabled",
        "history_days",
        "usage",
    }


def test_unlimited_is_null(client: TestClient, session: Session, two_businesses) -> None:
    login(client, "employee.a@demo.mx")
    plan = client.get(ME).json()["plan"]  # the fixture puts both businesses on "chain"
    chain = plan_service.get_by_key(session, "chain")
    assert plan["history_days"] == chain.history_days
    assert plan["images_enabled"] is True
    assert plan["usage"]["customers"]["limit"] == chain.max_customers


def test_matches_plan_summary(client: TestClient, free_business) -> None:
    login(client, "admin.a@demo.mx")
    me = client.get(ME).json()["plan"]
    summary = client.get("/api/v1/plan/summary").json()
    assert me["usage"] == summary["usage"]
    for key in (
        "images_enabled",
        "exports_enabled",
        "branding_enabled",
        "ai_enabled",
        "history_days",
    ):
        assert me[key] == summary["plan"][key]


def test_platform_has_no_plan(client: TestClient, two_businesses) -> None:
    login(client, "owner@memberplus.mx")
    assert client.get(ME).json()["plan"] is None


def test_each_business_sees_its_own_plan(client: TestClient, session: Session, free_business):
    """Business B stays on the top plan while A is on free: no mix-up."""
    login(client, "employee.b@demo.mx")
    plan = client.get(ME).json()["plan"]
    assert plan["images_enabled"] is True
    assert plan["usage"]["customers"]["used"] == 0

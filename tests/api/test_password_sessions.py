"""A new password closes the sessions opened with the old one (wiki 2.4).

`PATCH /user/{id}/update` with `password` stamps `password_changed_at`; any token
issued before it answers 401. When the admin changes their own password, the
same request renews their cookie so they stay logged in.
"""

from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient
from sqlmodel import Session

from core.config import settings
from core.security import token_predates_password_change
from models import User
from tests.conftest import login

ME = "/api/v1/auth/me"


def update_url(user: User) -> str:
    return f"/api/v1/user/{user.id}/update"


def me_with(client: TestClient, token: str):
    """`/auth/me` with only this Bearer token: the cookie would win over it."""
    client.cookies.clear()
    return client.get(ME, headers={"Authorization": f"Bearer {token}"})


def legacy_token(user: User) -> str:
    """A token as issued before `iat` was added."""
    payload = {
        "sub": str(user.id),
        "role": user.role.value,
        "business_id": user.business_id,
        "exp": datetime.now(UTC) + timedelta(hours=1),
        "jti": "legacy-token",
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


class TestOtherUser:
    def test_old_sessions_of_that_user_are_closed(self, client: TestClient, two_businesses) -> None:
        employee_token = login(client, "employee.a@demo.mx")
        login(client, "admin.a@demo.mx")
        changed = client.patch(
            update_url(two_businesses["employee_a"]), json={"password": "newpassword1"}
        )
        assert changed.status_code == 200
        response = me_with(client, employee_token)
        assert (response.status_code, response.json()["code"]) == (401, "not_authenticated")

    def test_a_login_with_the_new_password_works(self, client: TestClient, two_businesses):
        login(client, "admin.a@demo.mx")
        client.patch(update_url(two_businesses["employee_a"]), json={"password": "newpassword1"})
        client.cookies.clear()
        token = login(client, "employee.a@demo.mx", "newpassword1")
        assert me_with(client, token).status_code == 200

    def test_other_changes_keep_the_sessions(self, client: TestClient, two_businesses) -> None:
        employee_token = login(client, "employee.a@demo.mx")
        login(client, "admin.a@demo.mx")
        client.patch(update_url(two_businesses["employee_a"]), json={"name": "Renamed"})
        assert me_with(client, employee_token).status_code == 200

    def test_only_that_user_loses_their_sessions(self, client: TestClient, two_businesses):
        admin_b_token = login(client, "admin.b@demo.mx")
        admin_a_token = login(client, "admin.a@demo.mx")
        client.patch(update_url(two_businesses["employee_a"]), json={"password": "newpassword1"})
        assert me_with(client, admin_a_token).status_code == 200
        assert me_with(client, admin_b_token).status_code == 200


class TestOwnPassword:
    def test_the_admin_stays_logged_in(self, client: TestClient, two_businesses) -> None:
        login(client, "admin.a@demo.mx")
        response = client.patch(
            update_url(two_businesses["admin_a"]), json={"password": "newpassword1"}
        )
        assert response.status_code == 200
        assert settings.cookie_name in response.cookies
        # The client now holds the renewed cookie.
        assert client.get(ME).status_code == 200

    def test_their_other_sessions_are_closed(self, client: TestClient, two_businesses) -> None:
        other_device = login(client, "admin.a@demo.mx")
        login(client, "admin.a@demo.mx")
        client.patch(update_url(two_businesses["admin_a"]), json={"password": "newpassword1"})
        assert me_with(client, other_device).status_code == 401

    def test_no_new_cookie_without_a_password(self, client: TestClient, two_businesses) -> None:
        login(client, "admin.a@demo.mx")
        response = client.patch(update_url(two_businesses["admin_a"]), json={"name": "Renamed"})
        assert settings.cookie_name not in response.cookies


class TestTokensFromBeforeTheDeploy:
    def test_valid_while_the_password_never_changed(
        self, client: TestClient, two_businesses
    ) -> None:
        assert me_with(client, legacy_token(two_businesses["employee_a"])).status_code == 200

    def test_closed_after_a_change(
        self, client: TestClient, session: Session, two_businesses
    ) -> None:
        employee = two_businesses["employee_a"]
        employee.password_changed_at = datetime.now(UTC)
        session.add(employee)
        session.commit()
        assert me_with(client, legacy_token(employee)).status_code == 401


def test_the_change_date_is_never_exposed(client: TestClient, two_businesses) -> None:
    login(client, "admin.a@demo.mx")
    body = client.patch(
        update_url(two_businesses["employee_a"]), json={"password": "newpassword1"}
    ).json()
    assert "password_changed_at" not in body
    assert "password_changed_at" not in client.get(ME).json()


class TestComparison:
    """`token_predates_password_change`, including SQLite's naive datetimes."""

    changed = datetime(2026, 11, 30, 20, 0, 0, 500_000, tzinfo=UTC)

    def test_never_changed(self) -> None:
        assert token_predates_password_change(None, None) is False
        assert token_predates_password_change(1.0, None) is False

    def test_before_and_after(self) -> None:
        moment = self.changed.timestamp()
        assert token_predates_password_change(moment - 0.1, self.changed) is True
        assert token_predates_password_change(moment, self.changed) is False
        assert token_predates_password_change(moment + 0.1, self.changed) is False

    def test_naive_is_utc(self) -> None:
        naive = self.changed.replace(tzinfo=None)
        assert token_predates_password_change(self.changed.timestamp() - 0.1, naive) is True

    def test_token_without_iat(self) -> None:
        assert token_predates_password_change(None, self.changed) is True

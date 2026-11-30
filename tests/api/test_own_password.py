"""POST /api/v1/user/password/update: every user changes their own password.

No user id in the path: the session user is the only one it can touch. The
current password is required, and wrong guesses count toward the login lock (H4).
"""

import pytest
from fastapi.testclient import TestClient

from core.config import settings
from models import Role
from tests.conftest import DEFAULT_PASSWORD, LOGIN_URL, login

URL = "/api/v1/user/password/update"
ME = "/api/v1/auth/me"


def change(client: TestClient, current: str = DEFAULT_PASSWORD, new: str = "newpassword1"):
    return client.post(URL, json={"current_password": current, "new_password": new})


def can_log_in(client: TestClient, email: str, password: str) -> bool:
    client.cookies.clear()
    return client.post(LOGIN_URL, data={"username": email, "password": password}).is_success


class TestEveryRole:
    @pytest.mark.parametrize(
        "email",
        ["admin.a@demo.mx", "employee.a@demo.mx", "manager.a@demo.mx", "owner@memberplus.mx"],
    )
    def test_changes_their_own(self, client: TestClient, two_businesses, make_user, email):
        make_user("manager.a@demo.mx", business=two_businesses["business_a"], role=Role.MANAGER)
        login(client, email)
        response = change(client)
        assert response.status_code == 200
        assert response.json()["email"] == email
        assert "hashed_password" not in response.json()
        assert not can_log_in(client, email, DEFAULT_PASSWORD)
        assert can_log_in(client, email, "newpassword1")

    def test_without_session_is_401(self, client: TestClient) -> None:
        assert change(client).status_code == 401


class TestSessions:
    def test_this_session_stays_open(self, client: TestClient, two_businesses) -> None:
        login(client, "employee.a@demo.mx")
        response = change(client)
        assert settings.cookie_name in response.cookies
        assert client.get(ME).status_code == 200

    def test_other_devices_are_closed(self, client: TestClient, two_businesses) -> None:
        other_device = login(client, "employee.a@demo.mx")
        login(client, "employee.a@demo.mx")
        change(client)
        client.cookies.clear()
        response = client.get(ME, headers={"Authorization": f"Bearer {other_device}"})
        assert response.status_code == 401

    def test_other_users_keep_their_sessions(self, client: TestClient, two_businesses) -> None:
        admin_token = login(client, "admin.a@demo.mx")
        login(client, "employee.a@demo.mx")
        change(client)
        client.cookies.clear()
        response = client.get(ME, headers={"Authorization": f"Bearer {admin_token}"})
        assert response.status_code == 200
        assert can_log_in(client, "admin.a@demo.mx", DEFAULT_PASSWORD)


class TestCurrentPassword:
    def test_wrong_current_is_400_and_changes_nothing(
        self, client: TestClient, two_businesses
    ) -> None:
        login(client, "employee.a@demo.mx")
        response = change(client, current="wrong-password")
        assert response.status_code == 400
        assert response.json()["code"] == "current_password_invalid"
        # Still logged in: a 400 never ends the session.
        assert client.get(ME).status_code == 200
        assert can_log_in(client, "employee.a@demo.mx", DEFAULT_PASSWORD)

    def test_wrong_guesses_lock_like_the_login(
        self, client: TestClient, two_businesses, monkeypatch
    ) -> None:
        monkeypatch.setattr(settings, "login_max_attempts", 3)
        login(client, "employee.a@demo.mx")
        codes = [change(client, current="wrong-password").status_code for _ in range(3)]
        assert codes == [400, 400, 400]
        locked = change(client)  # even the right password
        assert (locked.status_code, locked.json()["code"]) == (429, "login_locked")
        assert int(locked.headers["Retry-After"]) >= 1

    def test_a_right_change_resets_the_count(
        self, client: TestClient, two_businesses, monkeypatch
    ) -> None:
        monkeypatch.setattr(settings, "login_max_attempts", 3)
        login(client, "employee.a@demo.mx")
        change(client, current="wrong-password")
        change(client, current="wrong-password")
        assert change(client).status_code == 200
        assert change(client, current="wrong-password", new="another-pass1").status_code == 400
        assert change(client, current="newpassword1", new="another-pass1").status_code == 200

    @pytest.mark.parametrize(
        "body",
        [
            {"current_password": DEFAULT_PASSWORD},
            {"new_password": "newpassword1"},
            {"current_password": DEFAULT_PASSWORD, "new_password": "short"},
            {"current_password": DEFAULT_PASSWORD, "new_password": "x" * 129},
            {"current_password": "", "new_password": "newpassword1"},
        ],
    )
    def test_invalid_body_is_422(self, client: TestClient, two_businesses, body) -> None:
        login(client, "employee.a@demo.mx")
        assert client.post(URL, json=body).status_code == 422


def test_inactive_user_cannot_use_it(client: TestClient, session, two_businesses) -> None:
    token = login(client, "employee.a@demo.mx")
    employee = two_businesses["employee_a"]
    employee.is_active = False
    session.add(employee)
    session.commit()
    client.cookies.clear()
    response = client.post(
        URL,
        json={"current_password": DEFAULT_PASSWORD, "new_password": "newpassword1"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403

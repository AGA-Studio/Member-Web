"""Unit tests for core/config.py."""

import pytest
from pydantic import ValidationError

from core.config import SQLITE_FALLBACK_URL, Settings


def make_settings(**overrides) -> Settings:
    # _env_file=None: ignore the developer's .env so tests are deterministic.
    return Settings(_env_file=None, **overrides)


def test_secret_key_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_empty_database_url_falls_back_to_sqlite() -> None:
    assert make_settings(secret_key="k", database_url="").effective_database_url == (
        SQLITE_FALLBACK_URL
    )


def test_database_url_is_used_when_present() -> None:
    url = "postgresql+psycopg://u:p@localhost:5433/db"
    assert make_settings(secret_key="k", database_url=url).effective_database_url == url


def test_cors_origins_are_split_by_comma(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test, http://b.test ,")
    assert make_settings(secret_key="k").cors_origins == ["http://a.test", "http://b.test"]


def test_cors_origins_accept_a_list() -> None:
    assert make_settings(secret_key="k", cors_origins=["http://a.test"]).cors_origins == [
        "http://a.test"
    ]


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in (
        "ALGORITHM",
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        "COOKIE_SECURE",
        "ENVIRONMENT",
        "LOGIN_MAX_ATTEMPTS",
        "LOGIN_LOCKOUT_MINUTES",
    ):
        monkeypatch.delenv(var, raising=False)
    s = make_settings(secret_key="k")
    assert s.algorithm == "HS256"
    assert s.access_token_expire_minutes == 480
    assert s.cookie_name == "access_token"
    assert s.cookie_secure is False
    assert s.environment == "development"
    assert s.login_max_attempts == 5
    assert s.login_lockout_minutes == 15


@pytest.mark.parametrize("field", ["login_max_attempts", "login_lockout_minutes"])
def test_login_limits_must_be_positive(field: str) -> None:
    with pytest.raises(ValidationError):
        make_settings(secret_key="k", **{field: 0})


def test_invalid_environment_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make_settings(secret_key="k", environment="staging")


def test_turnstile_is_off_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("TURNSTILE_ENABLED", "TURNSTILE_SECRET"):
        monkeypatch.delenv(var, raising=False)
    s = make_settings(secret_key="k")
    assert s.turnstile_enabled is False
    assert s.turnstile_secret == ""
    assert s.turnstile_siteverify_url.startswith("https://challenges.cloudflare.com/")


def test_turnstile_hostname_comes_from_the_frontend_url() -> None:
    s = make_settings(secret_key="k", frontend_public_url="https://memberplus.neyzt.org/")
    assert s.turnstile_hostname == "memberplus.neyzt.org"


def test_turnstile_allowed_hosts_is_empty_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TURNSTILE_ALLOWED_HOSTS", raising=False)
    assert make_settings(secret_key="k").turnstile_allowed_hosts == ""


class TestProductionGuard:
    """Wiki "Backend: pendientes" 2.3: production never starts on development values."""

    STRONG_KEY = "x" * 64

    def test_development_accepts_any_key_and_plain_cookie(self) -> None:
        settings = make_settings(secret_key="change-this-key", cookie_secure=False)
        assert settings.environment == "development"

    def test_production_with_strong_key_and_secure_cookie_starts(self) -> None:
        settings = make_settings(
            environment="production", secret_key=self.STRONG_KEY, cookie_secure=True
        )
        assert settings.environment == "production"

    def test_production_refuses_the_example_key(self) -> None:
        with pytest.raises(ValidationError, match="example value"):
            make_settings(
                environment="production", secret_key="change-this-key", cookie_secure=True
            )

    def test_production_refuses_a_short_key(self) -> None:
        with pytest.raises(ValidationError, match="fewer than 32"):
            make_settings(environment="production", secret_key="x" * 31, cookie_secure=True)

    def test_production_accepts_exactly_32_characters(self) -> None:
        make_settings(environment="production", secret_key="x" * 32, cookie_secure=True)

    def test_production_refuses_an_insecure_cookie(self) -> None:
        with pytest.raises(ValidationError, match="COOKIE_SECURE"):
            make_settings(environment="production", secret_key=self.STRONG_KEY, cookie_secure=False)

    def test_reports_every_problem_at_once(self) -> None:
        with pytest.raises(ValidationError) as error:
            make_settings(environment="production", secret_key="short", cookie_secure=False)
        message = str(error.value)
        assert "SECRET_KEY" in message and "COOKIE_SECURE" in message

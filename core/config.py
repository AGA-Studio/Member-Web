"""Application settings, read from the .env file with pydantic-settings."""

from functools import lru_cache
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

SQLITE_FALLBACK_URL = "sqlite:///memberplus.db"
# Production refuses a shorter key: `docs/DEPLOY.md` asks for 64 random characters.
MIN_PRODUCTION_SECRET_KEY_LENGTH = 32
# Keys published in the repo (.env.example, docs): never valid in production.
EXAMPLE_SECRET_KEYS = frozenset({"change-this-key"})


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Member+ API"
    environment: Literal["development", "production"] = "development"

    # Database. Empty = local SQLite fallback.
    database_url: str = ""

    # JWT
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # Login brute-force protection (H4): after this many failed attempts for one
    # email, logins for it are blocked for the lockout time.
    login_max_attempts: int = Field(default=5, ge=1)
    login_lockout_minutes: int = Field(default=15, ge=1)

    # Password for the demo users created by scripts/seed.py. Empty = known demo
    # password, allowed only in development.
    seed_password: str = ""

    # Object storage for images, through the S3 API (RustFS locally, any S3
    # provider in production). Empty endpoint = storage disabled: the API still
    # runs, logo uploads answer 503 and stored logos are reported as null.
    s3_endpoint_url: str = ""
    # Host the browser reaches for signed URLs. Inside Docker the API talks to
    # `http://storage:9000` but the browser needs `http://localhost:9000`.
    s3_public_endpoint_url: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_bucket: str = "memberplus"
    s3_region: str = "us-east-1"
    s3_url_expire_seconds: int = Field(default=3600, ge=60, le=604800)

    # Session cookie
    cookie_name: str = "access_token"
    cookie_secure: bool = False

    # CORS: "http://a,http://b" in the .env
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]

    # Public base of the frontend: the card link is `{frontend_public_url}/tarjeta/<token>`.
    frontend_public_url: str = "http://localhost:3000"

    # Email (card link). Empty SMTP_HOST = no provider: in development the email is
    # logged and kept in memory; in production every send fails (`email_failed`).
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_tls: Literal["none", "starttls", "ssl"] = "starttls"
    smtp_timeout_seconds: float = Field(default=10, gt=0)
    mail_from: str = "no-reply@memberplus.mx"

    # Google Wallet. All of issuer, service account and logo are needed; with any
    # of them empty, the card page hides the button and the endpoint answers 503.
    google_wallet_issuer_id: str = ""
    google_wallet_service_account_json: str = ""
    google_wallet_origins: Annotated[list[str], NoDecode] = []
    google_wallet_logo_url: str = ""

    # Requests per minute and IP to the public card endpoints.
    card_rate_limit_per_minute: int = Field(default=30, ge=1)

    # Public business sign-up (`POST /registration/create`, issue #69). Off by
    # default so nothing opens by accident: production turns it on once the
    # privacy notice (#75) is published. Attempts per hour and IP, valid or not.
    registration_enabled: bool = False
    registration_rate_limit_per_hour: int = Field(default=5, ge=1)

    # The admin changes their own plan (`PATCH /plan/update`). Off by default:
    # the payment is simulated in the frontend, so with it on any admin moves to
    # a paid plan without paying. On only locally and in the demo until the team
    # decides; while off, the platform assigns plans by hand.
    plan_self_service_enabled: bool = False

    # Cloudflare Turnstile on the login. Off in development and CI: the header is
    # ignored. On (production), every login needs a valid `X-Turnstile-Token`.
    turnstile_enabled: bool = False
    turnstile_secret: str = ""
    turnstile_siteverify_url: str = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
    # Extra hostnames accepted by siteverify, comma-separated fnmatch patterns
    # (e.g. `*-memberplus.neyzt.org` for the PR previews). Empty = only
    # `turnstile_hostname`, the hostname of the frontend.
    turnstile_allowed_hosts: str = ""

    # Chat for admins (issue #73): any API compatible with OpenAI's chat/completions.
    # Off by default (development, CI and no internet): the route answers 503
    # `ai_unavailable`. `ai_session_header` is Opencode Go's conversation id;
    # empty for a provider that does not ask for it.
    ai_enabled: bool = False
    ai_base_url: str = "https://opencode.ai/inference/go/v1"
    ai_api_key: str = ""
    ai_model: str = ""
    ai_session_header: str = "x-opencode-session"
    # False when the model cannot call tools: the backend sends the data itself.
    ai_tools_enabled: bool = True
    ai_timeout_seconds: float = Field(default=20, gt=0, le=120)
    ai_max_rounds: int = Field(default=3, ge=1, le=10)
    # Usage caps for `/chat/send`, counted in memory (reset on every deploy):
    # messages per minute for each user and per day for each business.
    ai_rate_limit_per_minute: int = Field(default=10, ge=1)
    ai_rate_limit_per_day: int = Field(default=200, ge=1)

    @model_validator(mode="after")
    def _refuse_development_values_in_production(self) -> Settings:
        """With ENVIRONMENT=production the API does not start on development values.

        A failed start is loud and says what is missing; a weak signing key or
        a cookie sent over plain HTTP would be silent.
        """
        if self.environment != "production":
            return self
        problems = []
        if self.secret_key in EXAMPLE_SECRET_KEYS:
            problems.append("SECRET_KEY is the example value from the repository")
        elif len(self.secret_key) < MIN_PRODUCTION_SECRET_KEY_LENGTH:
            problems.append(
                f"SECRET_KEY has fewer than {MIN_PRODUCTION_SECRET_KEY_LENGTH} characters"
            )
        if not self.cookie_secure:
            problems.append("COOKIE_SECURE must be true")
        if problems:
            raise ValueError("Refusing to start in production: " + "; ".join(problems))
        return self

    @field_validator("cors_origins", "google_wallet_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def effective_database_url(self) -> str:
        return self.database_url or SQLITE_FALLBACK_URL

    @property
    def storage_enabled(self) -> bool:
        return bool(self.s3_endpoint_url and self.s3_access_key and self.s3_secret_key)

    @property
    def effective_s3_public_endpoint_url(self) -> str:
        return self.s3_public_endpoint_url or self.s3_endpoint_url

    @property
    def ai_configured(self) -> bool:
        return self.ai_enabled and bool(self.ai_base_url and self.ai_api_key and self.ai_model)

    @property
    def turnstile_hostname(self) -> str:
        """Hostname the Turnstile widget must have been solved on: the frontend's."""
        return urlsplit(self.frontend_public_url).hostname or ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

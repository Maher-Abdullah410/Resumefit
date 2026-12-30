"""Application settings, loaded from environment variables (or a local .env file)."""
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "ResumeFit API"
    environment: str = "development"

    # Database (PostgreSQL via psycopg 3)
    database_url: str = "postgresql+psycopg://resumefit:resumefit@localhost:5432/resumefit"

    # Gemini (via LangChain)
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"

    # JWT / sessions. The secret has no default on purpose: the app refuses to start without it.
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60          # <= 60 minutes (NFR)
    refresh_token_days: int = 7

    # AES-256-GCM encryption key for resumes, photos, TOTP secrets, and payment proofs at rest
    encryption_key: str | None = None

    # Passwords and lockout
    bcrypt_rounds: int = 12
    max_failed_logins: int = 5
    lockout_minutes: int = 15

    # Email / SMTP
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str = "no-reply@resumefit.local"
    smtp_use_tls: bool = True

    # Payments (Test Mode)
    stripe_secret_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_price_pro_monthly: str | None = None
    stripe_price_pro_yearly: str | None = None
    local_gateway_secret: str = "resumefit-local-safepay-test-secret"

    # Initial admin seed
    admin_email: str | None = None
    admin_password: str | None = None

    # Cookies / CORS / Frontend
    frontend_url: str = "http://localhost:5173"
    cookie_secure: bool = True              # must stay True outside local development
    cors_origins: list[str] = ["http://localhost:5173"]

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        url = v.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://"):]
        return url

    @field_validator("jwt_secret")
    @classmethod
    def secret_must_be_strong(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return v

    @field_validator("access_token_minutes")
    @classmethod
    def token_expiry_within_limit(cls, v: int) -> int:
        if v < 1 or v > 60:
            raise ValueError("ACCESS_TOKEN_MINUTES must be between 1 and 60")
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()

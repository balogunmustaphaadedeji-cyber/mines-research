import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "Mines Research"
    APP_VERSION: str = "3.0.0-pay-per-round"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() in ("1", "true", "yes")

    # SQLite on Render persistent disk (or local ./data)
    DATA_DIR: str = os.getenv("DATA_DIR", "/data")
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite+aiosqlite:////data/mines_research.db",
    )

    JWT_SECRET: str = os.getenv("JWT_SECRET", "change-me-in-production-use-long-random-string")
    JWT_ALGORITHM: str = "HS256"
    # Guest sessions last 30 days; admin sessions are short-lived (2 hours)
    GUEST_JWT_EXPIRE_HOURS: int = 24 * 30
    ADMIN_JWT_EXPIRE_HOURS: int = 2

    # Temporary admin access via environment variable only (never stored in DB)
    ADMIN_CODE: str = os.getenv("ADMIN_CODE", "")

    PAYSTACK_SECRET_KEY: str = os.getenv("PAYSTACK_SECRET_KEY", "")
    PAYSTACK_PUBLIC_KEY: str = os.getenv("PAYSTACK_PUBLIC_KEY", "")
    PAYSTACK_WEBHOOK_SECRET: str = os.getenv("PAYSTACK_WEBHOOK_SECRET", "")
    PAYSTACK_BASE_URL: str = "https://api.paystack.co"
    PAYSTACK_MODE: str = os.getenv("PAYSTACK_MODE", "test")
    PAYMENTS_ENABLED: bool = os.getenv("PAYMENTS_ENABLED", "false").lower() in ("1", "true", "yes")

    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "")
    PAYSTACK_CALLBACK_URL: str = os.getenv("PAYSTACK_CALLBACK_URL", "")

    # Pay-per-round defaults (admin-overridable via app_settings)
    DEFAULT_PRICE_PER_ROUND_KOBO: int = 10_000   # ₦100
    DEFAULT_PRICE_PER_ROUND_NAIRA: int = 100
    DEFAULT_FREE_PREDICTIONS: int = 1
    DEFAULT_HISTORY_RETENTION_HOURS: int = 48
    CURRENCY: str = "NGN"

    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()

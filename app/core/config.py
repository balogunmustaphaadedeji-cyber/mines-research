import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Mines Research v2.1"
    APP_VERSION: str = "2.1.3"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() in ("1", "true", "yes")

    DATA_DIR: str = os.getenv("DATA_DIR", "./data")
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite+aiosqlite:///./data/mines_research.db",
    )

    JWT_SECRET: str = os.getenv("JWT_SECRET", "change-me-in-production-use-long-random-string")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 72

    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "")

    PAYSTACK_SECRET_KEY: str = os.getenv("PAYSTACK_SECRET_KEY", "")
    PAYSTACK_PUBLIC_KEY: str = os.getenv("PAYSTACK_PUBLIC_KEY", "")
    PAYSTACK_WEBHOOK_SECRET: str = os.getenv("PAYSTACK_WEBHOOK_SECRET", "")
    PAYSTACK_BASE_URL: str = "https://api.paystack.co"
    PAYSTACK_MODE: str = os.getenv("PAYSTACK_MODE", "test")
    PAYMENTS_ENABLED: bool = os.getenv("PAYMENTS_ENABLED", "false").lower() in ("1", "true", "yes")

    # Pay-per-round defaults (admin-overridable via app_settings)
    DEFAULT_PRICE_PER_ROUND_KOBO: int = 10_000   # ₦100
    DEFAULT_PRICE_PER_ROUND_NAIRA: int = 100
    DEFAULT_FREE_PREDICTIONS: int = 1
    DEFAULT_HISTORY_RETENTION_HOURS: int = 48
    CURRENCY: str = "NGN"

    MAX_ACCOUNTS_PER_IP_PER_DAY: int = 3
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")

    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY: str = os.getenv("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)


@lru_cache()
def get_settings() -> Settings:
    return Settings()

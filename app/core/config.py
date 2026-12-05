from pydantic_settings import BaseSettings
from functools import lru_cache
from pathlib import Path
import os


class Settings(BaseSettings):
    APP_NAME: str = "Mines Research"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    # On Render, set DATABASE_URL or use persistent disk path
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite+aiosqlite:///./data/mines_research.db"
    )
    # Directory for SQLite file (mounted persistent disk on Render)
    DATA_DIR: str = os.getenv("DATA_DIR", "./data")

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()

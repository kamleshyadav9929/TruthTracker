"""
app/core/config.py
──────────────────
Centralised application settings resolved from environment variables or a
.env file.  A single Settings instance is cached via lru_cache so the file
is only parsed once per process lifetime.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ── Database ──────────────────────────────────────────────────────────
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "truthtracker"

    # ── Task Queue / Cache ────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Security ──────────────────────────────────────────────────────────
    # Change this to a long, random string in production (e.g. `openssl rand -hex 32`)
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION"

    # ── Application ───────────────────────────────────────────────────────
    APP_NAME: str = "TruthTracker API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    """Return the cached Settings singleton."""
    return Settings()

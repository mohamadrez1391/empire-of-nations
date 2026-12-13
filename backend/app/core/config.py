"""Core configuration for Empire of Nations."""
import os
import secrets
import logging
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+aiosqlite:///./db.sqlite3"
    SECRET_KEY: str = "change-me-to-a-random-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days
    DEBUG: bool = True
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:5174", "http://localhost:3000", "http://localhost:3001", "http://localhost:8001"]
    RATE_LIMIT_PER_MINUTE: int = 200
    RATE_LIMIT_AUTH_PER_MINUTE: int = 30
    RATE_LIMIT_ENABLED: bool = True
    MAX_PASSWORD_LENGTH: int = 128
    MIN_PASSWORD_LENGTH: int = 8
    MAX_USERNAME_LENGTH: int = 50
    MAX_NAME_LENGTH: int = 200
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = ""
    REDIS_URL: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


def setup_logging():
    settings = get_settings()
    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    handlers = [logging.StreamHandler()]
    if settings.LOG_FILE:
        handlers.append(logging.FileHandler(settings.LOG_FILE))
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()

"""Application configuration via Pydantic Settings + YAML profile loader."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    database_url: str = "postgresql+asyncpg://jobsearch:jobsearch@localhost:5432/jobsearch"

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Profile YAML
    profile_path: str = "config/profile.yaml"

    # Logging
    log_level: str = "INFO"

    # Scraping
    scrape_request_timeout: int = 30  # seconds
    scrape_max_retries: int = 3
    scrape_max_consecutive_failures: int = 5

    @field_validator("database_url")
    @classmethod
    def validate_db_url(cls, v: str) -> str:
        # Ensure asyncpg driver for async SQLAlchemy
        if v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()


# ── YAML Profile ─────────────────────────────────────────────────────────────

def load_profile(path: str | None = None) -> dict[str, Any]:
    """Load and return the parsed YAML profile."""
    profile_path = Path(path or get_settings().profile_path).resolve()
    # Guard: profile must be a .yaml/.yml file (PROFILE_PATH is operator-controlled, not user HTTP input)
    if profile_path.suffix not in (".yaml", ".yml"):
        raise ValueError("Invalid PROFILE_PATH: must be a .yaml or .yml file")
    if not profile_path.exists():
        # Fallback to example
        example = profile_path.parent / "profile.example.yaml"
        if example.exists():
            profile_path = example
        else:
            return {}
    with profile_path.open() as f:
        data = yaml.safe_load(f) or {}
    return data.get("profile", data)


def get_profile() -> dict[str, Any]:
    """Cached profile loader (re-reads each call so hot-reload works)."""
    return load_profile()

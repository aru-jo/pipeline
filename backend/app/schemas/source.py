"""Source Pydantic schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    source_type: str
    is_enabled: bool
    scrape_interval_minutes: int
    last_run_at: datetime | None
    last_run_status: str
    last_run_jobs_found: int
    last_error_message: str | None
    consecutive_failures: int
    created_at: datetime


class SourceUpdate(BaseModel):
    is_enabled: bool | None = None
    scrape_interval_minutes: int | None = None

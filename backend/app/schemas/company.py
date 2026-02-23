"""Company Pydantic schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CompanyBase(BaseModel):
    name: str
    slug: str
    domain: str | None = None
    logo_url: str | None = None
    size_range: str | None = None
    industry: str | None = None


class CompanyRead(CompanyBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    open_jobs_count: int = 0
    created_at: datetime
    updated_at: datetime

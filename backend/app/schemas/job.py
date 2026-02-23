"""Job Pydantic schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.company import CompanyRead


class JobBase(BaseModel):
    title: str
    url: str
    apply_url: str | None = None
    location_raw: str | None = None
    remote_ok: bool = False
    matches_keywords: bool = False
    matches_location: bool = False
    relevance_score: int | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str | None = None
    is_active: bool = True


class JobListItem(JobBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    source_id: int
    company: CompanyRead
    source_name: str = ""
    first_seen_at: datetime
    last_seen_at: datetime
    application_status: str | None = None


class JobDetail(JobListItem):
    description_html: str | None = None
    description_text: str | None = None
    external_id: str | None = None
    fingerprint: str
    closed_at: datetime | None = None


class JobListResponse(BaseModel):
    items: list[JobListItem]
    total: int
    page: int
    page_size: int
    pages: int

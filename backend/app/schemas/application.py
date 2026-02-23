"""Application Pydantic schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ApplicationEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    from_status: str | None
    to_status: str
    note: str | None
    created_at: datetime


class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    job_title: str = ""
    company_name: str = ""
    status: str
    applied_at: datetime | None
    notes: str | None
    resume_version: str | None
    created_at: datetime
    updated_at: datetime
    events: list[ApplicationEventRead] = []


class ApplicationCreate(BaseModel):
    job_id: int
    status: str = "saved"
    notes: str | None = None


class ApplicationUpdate(BaseModel):
    status: str | None = None
    notes: str | None = None
    resume_version: str | None = None
    applied_at: datetime | None = None

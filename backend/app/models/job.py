"""Job model."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class LocationNormalized(str, enum.Enum):
    SEATTLE = "seattle"
    VANCOUVER = "vancouver"
    BENGALURU = "bengaluru"
    HYDERABAD = "hyderabad"
    CHENNAI = "chennai"
    REMOTE = "remote"
    OTHER = "other"


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    source_id: Mapped[int] = mapped_column(Integer, ForeignKey("sources.id"), nullable=False, index=True)

    # Job details
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    normalized_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    apply_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Location
    location_raw: Mapped[str | None] = mapped_column(String(500), nullable=True)
    remote_ok: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")

    # ATS identifier + dedup
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)

    # Relevance flags
    matches_keywords: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    matches_location: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    relevance_score: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Salary
    salary_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_currency: Mapped[str | None] = mapped_column(String(10), nullable=True)

    # Lifecycle
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true", index=True)

    # Relationships
    company: Mapped[Company] = relationship("Company", back_populates="jobs", lazy="joined")
    source: Mapped[Source] = relationship("Source", back_populates="jobs", lazy="joined")
    application: Mapped[UserApplication | None] = relationship(
        "UserApplication", back_populates="job", uselist=False, lazy="select"
    )

    def __repr__(self) -> str:
        return f"<Job {self.title!r} @ {self.company_id}>"

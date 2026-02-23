"""Source model — tracks each scraper's config and run status."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class SourceType(str, enum.Enum):
    GREENHOUSE = "greenhouse"
    LEVER = "lever"
    AMAZON = "amazon"
    GOOGLE = "google"
    MICROSOFT = "microsoft"
    META = "meta"
    WORKDAY = "workday"
    LINKEDIN = "linkedin"
    NAUKRI = "naukri"
    INSTAHYRE = "instahyre"
    ASHBY = "ashby"
    APPLE = "apple"
    CUSTOM = "custom"


class RunStatus(str, enum.Enum):
    OK = "ok"
    ERROR = "error"
    RUNNING = "running"
    NEVER = "never"


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    source_type: Mapped[str] = mapped_column(
        Enum(SourceType, name="source_type_enum", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    scrape_interval_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)

    # Run tracking
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_run_status: Mapped[str] = mapped_column(
        Enum(RunStatus, name="run_status_enum", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=RunStatus.NEVER.value,
        server_default=RunStatus.NEVER.value,
    )
    last_run_jobs_found: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    last_error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    consecutive_failures: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    jobs: Mapped[list["Job"]] = relationship("Job", back_populates="source", lazy="select")

    def __repr__(self) -> str:
        return f"<Source {self.name!r}>"

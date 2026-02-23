"""User application tracking models."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ApplicationStatus(str, enum.Enum):
    SAVED = "saved"
    APPLIED = "applied"
    INTERVIEWING = "interviewing"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
    IGNORED = "ignored"


class UserApplication(Base):
    __tablename__ = "user_applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(Integer, ForeignKey("jobs.id"), nullable=False, unique=True, index=True)

    status: Mapped[str] = mapped_column(
        Enum(ApplicationStatus, name="application_status_enum", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=ApplicationStatus.SAVED.value,
        server_default=ApplicationStatus.SAVED.value,
        index=True,
    )

    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    resume_version: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    job: Mapped["Job"] = relationship("Job", back_populates="application", lazy="joined")
    events: Mapped[list["ApplicationEvent"]] = relationship(
        "ApplicationEvent", back_populates="application", lazy="select",
        order_by="ApplicationEvent.created_at", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<UserApplication job_id={self.job_id} status={self.status}>"


class ApplicationEvent(Base):
    __tablename__ = "application_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )

    from_status: Mapped[str | None] = mapped_column(
        Enum(ApplicationStatus, name="app_event_from_status_enum", values_callable=lambda x: [e.value for e in x]),
        nullable=True,
    )
    to_status: Mapped[str] = mapped_column(
        Enum(ApplicationStatus, name="app_event_to_status_enum", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    application: Mapped["UserApplication"] = relationship("UserApplication", back_populates="events")

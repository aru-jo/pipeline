"""Company model."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    domain: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ATS tokens (null = not on that ATS)
    greenhouse_board_token: Mapped[str | None] = mapped_column(String(255), nullable=True)
    lever_team: Mapped[str | None] = mapped_column(String(255), nullable=True)
    workday_subdomain: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Company metadata
    size_range: Mapped[str | None] = mapped_column(String(50), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    jobs: Mapped[list["Job"]] = relationship("Job", back_populates="company", lazy="select")

    def __repr__(self) -> str:
        return f"<Company {self.name!r}>"

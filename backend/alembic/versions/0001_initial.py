"""Initial schema

Revision ID: 0001
Revises:
Create Date: 2026-02-18

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision: str = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enums
    h1b_rating = sa.Enum("excellent", "good", "average", "low", "unknown", name="h1b_rating_enum")
    source_type = sa.Enum(
        "greenhouse", "lever", "amazon", "google", "microsoft", "meta",
        "workday", "linkedin", "naukri", "instahyre", "custom",
        name="source_type_enum",
    )
    run_status = sa.Enum("ok", "error", "running", "never", name="run_status_enum")
    location_enum = sa.Enum(
        "seattle", "vancouver", "bengaluru", "hyderabad", "chennai", "remote", "other",
        name="location_enum",
    )
    app_status = sa.Enum(
        "saved", "applied", "interviewing", "offer", "rejected", "withdrawn", "ignored",
        name="application_status_enum",
    )
    app_event_from = sa.Enum(
        "saved", "applied", "interviewing", "offer", "rejected", "withdrawn", "ignored",
        name="app_event_from_status_enum",
    )
    app_event_to = sa.Enum(
        "saved", "applied", "interviewing", "offer", "rejected", "withdrawn", "ignored",
        name="app_event_to_status_enum",
    )

    # companies
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(255), nullable=False),
        sa.Column("domain", sa.String(255), nullable=True),
        sa.Column("logo_url", sa.Text, nullable=True),
        sa.Column("greenhouse_board_token", sa.String(255), nullable=True),
        sa.Column("lever_team", sa.String(255), nullable=True),
        sa.Column("workday_subdomain", sa.String(255), nullable=True),
        sa.Column("h1b_sponsor_rating", h1b_rating, nullable=False, server_default="unknown"),
        sa.Column("h1b_approvals_last_year", sa.Integer, nullable=True),
        sa.Column("h1b_denials_last_year", sa.Integer, nullable=True),
        sa.Column("h1b_enriched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("day1_perm", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("has_india_offices", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("has_canada_offices", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("size_range", sa.String(50), nullable=True),
        sa.Column("industry", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_companies_name", "companies", ["name"])
    op.create_index("ix_companies_slug", "companies", ["slug"], unique=True)
    op.create_index("ix_companies_domain", "companies", ["domain"])

    # sources
    op.create_table(
        "sources",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("source_type", source_type, nullable=False),
        sa.Column("is_enabled", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("scrape_interval_minutes", sa.Integer, nullable=False, server_default="60"),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_run_status", run_status, nullable=False, server_default="never"),
        sa.Column("last_run_jobs_found", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_error_message", sa.Text, nullable=True),
        sa.Column("consecutive_failures", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("name", name="uq_sources_name"),
    )

    # jobs
    op.create_table(
        "jobs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("company_id", sa.Integer, sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("source_id", sa.Integer, sa.ForeignKey("sources.id"), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("normalized_title", sa.String(500), nullable=True),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("apply_url", sa.Text, nullable=True),
        sa.Column("description_html", sa.Text, nullable=True),
        sa.Column("description_text", sa.Text, nullable=True),
        sa.Column("location_raw", sa.String(500), nullable=True),
        sa.Column("location_normalized", location_enum, nullable=False, server_default="other"),
        sa.Column("remote_ok", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("external_id", sa.String(255), nullable=True),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("matches_keywords", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("matches_location", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("salary_min", sa.Integer, nullable=True),
        sa.Column("salary_max", sa.Integer, nullable=True),
        sa.Column("salary_currency", sa.String(10), nullable=True),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
    )
    op.create_index("ix_jobs_company_id", "jobs", ["company_id"])
    op.create_index("ix_jobs_source_id", "jobs", ["source_id"])
    op.create_index("ix_jobs_title", "jobs", ["title"])
    op.create_index("ix_jobs_fingerprint", "jobs", ["fingerprint"], unique=True)
    op.create_index("ix_jobs_location_normalized", "jobs", ["location_normalized"])
    op.create_index("ix_jobs_is_active", "jobs", ["is_active"])

    # user_applications
    op.create_table(
        "user_applications",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("job_id", sa.Integer, sa.ForeignKey("jobs.id"), nullable=False),
        sa.Column("status", app_status, nullable=False, server_default="saved"),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("resume_version", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("job_id", name="uq_user_applications_job_id"),
    )
    op.create_index("ix_user_applications_job_id", "user_applications", ["job_id"])
    op.create_index("ix_user_applications_status", "user_applications", ["status"])

    # application_events
    op.create_table(
        "application_events",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "application_id",
            sa.Integer,
            sa.ForeignKey("user_applications.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("from_status", app_event_from, nullable=True),
        sa.Column("to_status", app_event_to, nullable=False),
        sa.Column("note", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_application_events_application_id", "application_events", ["application_id"])


def downgrade() -> None:
    op.drop_table("application_events")
    op.drop_table("user_applications")
    op.drop_table("jobs")
    op.drop_table("sources")
    op.drop_table("companies")

    for name in [
        "h1b_rating_enum", "source_type_enum", "run_status_enum",
        "location_enum", "application_status_enum",
        "app_event_from_status_enum", "app_event_to_status_enum",
    ]:
        sa.Enum(name=name).drop(op.get_bind(), checkfirst=True)

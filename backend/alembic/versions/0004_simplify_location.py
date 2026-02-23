"""Drop location_normalized enum column and company office flags.

Revision ID: 0004_simplify_location
Revises: 0003_add_ashby_apple_sources
Create Date: 2026-02-21
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_simplify_location"
down_revision = "0003_add_ashby_apple_sources"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("jobs", "location_normalized")
    op.execute("DROP TYPE IF EXISTS location_enum")
    op.drop_column("companies", "has_india_offices")
    op.drop_column("companies", "has_canada_offices")


def downgrade() -> None:
    op.execute(
        "CREATE TYPE location_enum AS ENUM "
        "('seattle', 'vancouver', 'bengaluru', 'hyderabad', 'chennai', 'remote', 'other')"
    )
    op.add_column(
        "jobs",
        sa.Column(
            "location_normalized",
            sa.Enum(
                "seattle", "vancouver", "bengaluru", "hyderabad", "chennai", "remote", "other",
                name="location_enum",
                create_type=False,
            ),
            nullable=False,
            server_default="other",
        ),
    )
    op.add_column(
        "companies",
        sa.Column("has_india_offices", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "companies",
        sa.Column("has_canada_offices", sa.Boolean(), nullable=False, server_default="false"),
    )

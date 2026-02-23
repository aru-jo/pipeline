"""Remove H1B and day1_perm columns from companies table.

Revision ID: 0002_remove_h1b
Revises: 0001_initial
Create Date: 2026-02-18
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_remove_h1b"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("companies", "h1b_sponsor_rating")
    op.drop_column("companies", "h1b_approvals_last_year")
    op.drop_column("companies", "h1b_denials_last_year")
    op.drop_column("companies", "h1b_enriched_at")
    op.drop_column("companies", "day1_perm")
    # Drop the PostgreSQL enum type
    op.execute("DROP TYPE IF EXISTS h1b_rating_enum")


def downgrade() -> None:
    op.execute("CREATE TYPE h1b_rating_enum AS ENUM ('excellent', 'good', 'average', 'low', 'unknown')")
    op.add_column("companies", sa.Column(
        "h1b_sponsor_rating",
        sa.Enum("excellent", "good", "average", "low", "unknown", name="h1b_rating_enum"),
        nullable=False,
        server_default="unknown",
    ))
    op.add_column("companies", sa.Column("h1b_approvals_last_year", sa.Integer(), nullable=True))
    op.add_column("companies", sa.Column("h1b_denials_last_year", sa.Integer(), nullable=True))
    op.add_column("companies", sa.Column("h1b_enriched_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("companies", sa.Column("day1_perm", sa.Boolean(), nullable=False, server_default="false"))

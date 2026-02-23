"""Add relevance_score column to jobs.

Revision ID: 0005_add_relevance_score
Revises: 0004_simplify_location
Create Date: 2026-02-21
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005_add_relevance_score"
down_revision = "0004_simplify_location"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "jobs",
        sa.Column("relevance_score", sa.Integer(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("jobs", "relevance_score")

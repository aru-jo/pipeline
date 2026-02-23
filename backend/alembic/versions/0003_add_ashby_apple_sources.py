"""Add ashby and apple to source_type_enum.

Revision ID: 0003_add_ashby_apple_sources
Revises: 0002_remove_h1b
Create Date: 2026-02-21
"""

from __future__ import annotations

from alembic import op

revision = "0003_add_ashby_apple_sources"
down_revision = "0002_remove_h1b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # PostgreSQL allows adding enum values with IF NOT EXISTS (9.3+)
    op.execute("ALTER TYPE source_type_enum ADD VALUE IF NOT EXISTS 'ashby'")
    op.execute("ALTER TYPE source_type_enum ADD VALUE IF NOT EXISTS 'apple'")


def downgrade() -> None:
    # PostgreSQL does not support removing individual enum values.
    # A full type recreation would be required; left as a no-op for safety.
    pass

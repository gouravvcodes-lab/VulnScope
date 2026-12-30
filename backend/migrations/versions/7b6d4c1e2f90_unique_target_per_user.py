"""Enforce one target URL per user.

Revision ID: 7b6d4c1e2f90
Revises: 2a551db8c87a
"""
from alembic import op


revision = "7b6d4c1e2f90"
down_revision = "2a551db8c87a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # PostgreSQL rejects this constraint if duplicate rows already exist.
    # No existing targets are modified or deleted by this migration.
    op.create_unique_constraint(
        "uq_targets_user_url", "targets", ["user_id", "url"]
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_targets_user_url", "targets", type_="unique"
    )

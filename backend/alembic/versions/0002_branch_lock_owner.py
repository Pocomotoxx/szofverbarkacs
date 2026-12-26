"""Bind branch locks to the authenticated user.

Revision ID: 0002_lock_owner
Revises: 0001_initial_rls
Create Date: 2026-12-26
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0002_lock_owner"
down_revision = "0001_initial_rls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Existing locks have no known owner; they are short-lived, so drop them.
    op.execute("DELETE FROM branch_locks")
    op.add_column(
        "branch_locks",
        sa.Column("holder_user_id", postgresql.UUID(as_uuid=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("branch_locks", "holder_user_id")

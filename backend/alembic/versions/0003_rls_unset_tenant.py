"""Make RLS return no rows (instead of a cast error) when no tenant is bound.

After a transaction-local set_config ends, a pooled connection reports the setting
as an empty string, which cannot be cast to uuid.

Revision ID: 0003_rls_unset
Revises: 0002_lock_owner
Create Date: 2026-12-26
"""

from alembic import op

revision = "0003_rls_unset"
down_revision = "0002_lock_owner"
branch_labels = None
depends_on = None

TABLES = [
    "git_repos",
    "work_orders",
    "work_order_events",
    "artifacts",
    "change_requests",
    "branch_locks",
    "usage_ledger",
]
BOUND = "NULLIF(current_setting('app.current_tenant_id', true), '')::uuid"
UNBOUND = "current_setting('app.current_tenant_id', true)::uuid"


def _set_policy(expression: str) -> None:
    for table in TABLES:
        op.execute(
            f"ALTER POLICY tenant_isolation_policy ON {table} "
            f"USING (tenant_id = {expression}) WITH CHECK (tenant_id = {expression})"
        )


def upgrade() -> None:
    _set_policy(BOUND)


def downgrade() -> None:
    _set_policy(UNBOUND)

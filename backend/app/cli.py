"""Operator commands: `python -m app.cli migrate | create-tenant | create-token`.

`migrate` and `create-tenant` use FACTORY_ADMIN_DATABASE_URL (schema owner). The API
itself connects with FACTORY_DATABASE_URL, a role that Row-Level Security applies to.
"""

import argparse
import asyncio
import re
import uuid
from pathlib import Path

from alembic.config import Config
from sqlalchemy import insert, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import command
from app.core.config import settings
from app.core.security import mint_bearer_token
from app.models.factory import Tenant

ROLE_NAME_PATTERN = r"[a-z_][a-z0-9_]{0,62}"
# Least privilege: the timeline and the cost ledger are append-only for the API.
TABLE_GRANTS = {
    "git_repos": "SELECT, INSERT, UPDATE, DELETE",
    "work_orders": "SELECT, INSERT, UPDATE, DELETE",
    "work_order_events": "SELECT, INSERT",
    "artifacts": "SELECT, INSERT, UPDATE, DELETE",
    "change_requests": "SELECT, INSERT, UPDATE, DELETE",
    "branch_locks": "SELECT, INSERT, UPDATE, DELETE",
    "usage_ledger": "SELECT, INSERT",
}


async def provision_app_role() -> str:
    """Create or update the API's database role from FACTORY_DATABASE_URL."""
    app_url = make_url(settings.database_url)
    role, password = app_url.username, app_url.password
    if not role or not password or not re.fullmatch(ROLE_NAME_PATTERN, role):
        raise SystemExit("FACTORY_DATABASE_URL needs a lowercase user name and a password")
    if role == make_url(settings.admin_database_url).username:
        raise SystemExit("The API must not connect with the admin database user")

    engine = create_async_engine(settings.admin_database_url)
    async with engine.begin() as conn:
        exists = await conn.scalar(
            text("SELECT 1 FROM pg_roles WHERE rolname = :role"), {"role": role}
        )
        # CREATE/ALTER ROLE take no bind parameters; let the server quote the values.
        statement = await conn.scalar(
            text(
                "SELECT format('%s ROLE %I LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB "
                "NOCREATEROLE PASSWORD %L', CAST(:verb AS text), CAST(:role AS text), "
                "CAST(:password AS text))"
            ),
            {"verb": "ALTER" if exists else "CREATE", "role": role, "password": password},
        )
        await conn.exec_driver_sql(statement)
        await conn.exec_driver_sql(f"GRANT USAGE ON SCHEMA public TO {role}")
        for table, privileges in TABLE_GRANTS.items():
            await conn.exec_driver_sql(f"GRANT {privileges} ON {table} TO {role}")
    await engine.dispose()
    return role


def migrate() -> None:
    command.upgrade(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")), "head")
    print(f"schema up to date; API role: {asyncio.run(provision_app_role())}")


async def create_tenant(slug: str, name: str) -> uuid.UUID:
    engine = create_async_engine(settings.admin_database_url)
    tenant_id = uuid.uuid4()
    async with engine.begin() as conn:
        await conn.execute(insert(Tenant).values(id=tenant_id, slug=slug, name=name))
    await engine.dispose()
    return tenant_id


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="upgrade the schema and provision the API role")
    tenant = commands.add_parser("create-tenant", help="create a tenant, print its id")
    tenant.add_argument("slug")
    tenant.add_argument("name")
    token = commands.add_parser("create-token", help="print a signed API token")
    token.add_argument("tenant_id", type=uuid.UUID)
    token.add_argument("--user", type=uuid.UUID, default=None)
    token.add_argument("--role", default="developer", choices=["owner", "developer", "viewer"])
    token.add_argument("--ttl", type=int, default=3600, help="seconds")
    args = parser.parse_args(argv)

    if args.command == "migrate":
        migrate()
    elif args.command == "create-tenant":
        print(asyncio.run(create_tenant(args.slug, args.name)))
    else:
        user = args.user or uuid.uuid4()
        print(mint_bearer_token(args.tenant_id, user, args.role, args.ttl))


if __name__ == "__main__":
    main()

"""Tests that only mean something on real PostgreSQL (CI provides one).

Set FACTORY_TEST_ADMIN_DATABASE_URL to an EMPTY, disposable database owned by a
superuser. The tests migrate it and leave their rows behind.
"""

import asyncio
import os
import subprocess
from collections.abc import AsyncGenerator
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

from app import cli
from app.api.routes import get_git_service
from app.core import database
from app.core.config import settings
from app.core.security import mint_bearer_token
from app.main import app
from app.services.git_service import LocalGitService

ADMIN_URL = os.environ.get("FACTORY_TEST_ADMIN_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not ADMIN_URL, reason="needs PostgreSQL")

BIND = text("SELECT set_config('app.current_tenant_id', :tid, true)")


@pytest.fixture
async def app_engine(monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[AsyncEngine]:
    app_url = (
        make_url(ADMIN_URL)
        .set(username="factory_app", password="ci_app_password")
        .render_as_string(hide_password=False)
    )
    monkeypatch.setattr(settings, "admin_database_url", ADMIN_URL)
    monkeypatch.setattr(settings, "database_url", app_url)
    await asyncio.to_thread(cli.migrate)  # Alembic starts its own event loop
    database.get_engine.cache_clear()
    database.get_session_factory.cache_clear()
    yield database.get_engine()
    await database.get_engine().dispose()
    database.get_engine.cache_clear()
    database.get_session_factory.cache_clear()


async def new_tenant() -> UUID:
    return await cli.create_tenant(f"t-{uuid4().hex[:12]}", "Test")


async def add_repo(engine: AsyncEngine, bound_to: UUID, row_tenant: UUID) -> None:
    async with engine.begin() as conn:
        await conn.execute(BIND, {"tid": str(bound_to)})
        await conn.execute(
            text(
                "INSERT INTO git_repos (id, tenant_id, slug, created_at) "
                "VALUES (:id, :tenant, :slug, now())"
            ),
            {"id": uuid4(), "tenant": row_tenant, "slug": uuid4().hex},
        )


async def test_rls_isolates_tenants(app_engine: AsyncEngine) -> None:
    await database.ensure_rls_applies()
    mine, theirs = await new_tenant(), await new_tenant()
    await add_repo(app_engine, mine, mine)
    await add_repo(app_engine, theirs, theirs)

    with pytest.raises(DBAPIError, match="row-level security"):
        await add_repo(app_engine, mine, theirs)
    async with app_engine.begin() as conn:
        await conn.execute(BIND, {"tid": str(mine)})
        visible = (await conn.execute(text("SELECT tenant_id FROM git_repos"))).scalars().all()
    assert set(visible) == {mine}
    # Same pooled connection, no tenant bound: nothing is visible and nothing errors.
    async with app_engine.begin() as conn:
        assert await conn.scalar(text("SELECT count(*) FROM git_repos")) == 0


@pytest.mark.parametrize(
    "statement",
    ["SELECT * FROM tenants", "DELETE FROM work_order_events", "DROP TABLE git_repos"],
)
async def test_app_role_has_least_privilege(app_engine: AsyncEngine, statement: str) -> None:
    with pytest.raises(DBAPIError, match="permission denied|must be owner"):
        async with app_engine.begin() as conn:
            await conn.execute(text(statement))


async def test_superuser_connection_is_refused(
    app_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "database_url", ADMIN_URL)
    database.get_engine.cache_clear()

    with pytest.raises(RuntimeError, match="BYPASSRLS"):
        await database.ensure_rls_applies()

    await database.get_engine().dispose()
    database.get_engine.cache_clear()


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=True)


async def test_order_to_merge_on_postgres(app_engine: AsyncEngine, tmp_path: Path) -> None:
    """The real session dependency, migrations, row locks and RLS together."""
    tenant, user = await new_tenant(), uuid4()
    service = LocalGitService(tmp_path / "repos")
    app.dependency_overrides[get_git_service] = lambda: service
    headers = {"Authorization": f"Bearer {mint_bearer_token(tenant, user)}"}
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://t", headers=headers
        ) as client:
            repo = (await client.post("/api/v1/repos", json={"slug": "core"})).json()
            order = (
                await client.post("/api/v1/orders", json={"repo_id": repo["id"], "title": "Task"})
            ).json()
            url = f"/api/v1/orders/{order['id']}"
            claim = {"holder_kind": "ide", "holder_id": "ide"}
            assert (await client.post(f"{url}/claim", json=claim)).status_code == 200

            work, base = service.create_worktree(
                tenant, UUID(repo["id"]), "wo/1-x", tmp_path / "wt"
            )
            git(work, "config", "user.name", "t")
            git(work, "config", "user.email", "t@local")
            git(work, "commit", "--allow-empty", "-m", "work")
            git(work, "push", "origin", "wo/1-x")
            head = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=work, capture_output=True, text=True, check=True
            ).stdout.strip()
            cr = await client.post(
                f"{url}/change-requests",
                json={
                    "title": "abc",
                    "source_branch": "wo/1-x",
                    "base_sha": base,
                    "head_sha": head,
                },
            )
            assert cr.status_code == 200, cr.text
            for state in ("ready", "running"):
                assert (await client.patch(f"{url}/status", json={"state": state})).is_success

            def as_new(role: str) -> dict[str, str]:
                return {"Authorization": f"Bearer {mint_bearer_token(tenant, uuid4(), role)}"}

            cr_url = f"/api/v1/change-requests/{cr.json()['id']}"
            dimensions = ("correctness", "tenant_security", "performance", "reversibility")
            audited = await client.post(
                f"{cr_url}/audit",
                headers=as_new("auditor"),
                json={
                    "head_sha": head,
                    "confidence": "high",
                    "ship_recommendation": "approve",
                    "dimensions": dict.fromkeys((*dimensions, "scope_adherence"), "pass"),
                },
            )
            assert audited.status_code == 200, audited.text

            merged = await client.post(f"{cr_url}/merge", headers=as_new("developer"))

            assert merged.status_code == 200, merged.text
            assert (await client.delete(f"{url}/claim?holder_id=ide")).status_code == 204
    finally:
        app.dependency_overrides.clear()

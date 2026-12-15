from collections.abc import AsyncGenerator
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.routes import get_git_service
from app.core.database import get_tenant_session
from app.core.security import mint_bearer_token
from app.main import app
from app.models.factory import Base, Tenant
from app.services.git_service import LocalGitService


@pytest.fixture
async def api_client(tmp_path: Path) -> AsyncGenerator[AsyncClient, None]:
    db_path = tmp_path / "test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_session() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            async with session.begin():
                yield session

    git_svc = LocalGitService(tmp_path / "repos")
    app.dependency_overrides[get_tenant_session] = override_session
    app.dependency_overrides[get_git_service] = lambda: git_svc

    # Seed two tenants
    async with session_factory() as session:
        async with session.begin():
            session.add(Tenant(id=uuid4(), slug="t1", name="Tenant 1"))
            session.add(Tenant(id=uuid4(), slug="t2", name="Tenant 2"))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()
    await engine.dispose()


async def test_work_order_lifecycle_idempotency_and_tenant_isolation(
    api_client: AsyncClient,
) -> None:
    t1, u1 = uuid4(), uuid4()
    t2, u2 = uuid4(), uuid4()
    tok1 = mint_bearer_token(t1, u1, role="developer")
    tok2 = mint_bearer_token(t2, u2, role="developer")
    viewer_tok = mint_bearer_token(t1, uuid4(), role="viewer")

    # Viewer cannot create repo
    res = await api_client.post(
        "/api/v1/repos",
        json={"slug": "app-core"},
        headers={"Authorization": f"Bearer {viewer_tok}"},
    )
    assert res.status_code == 403

    # Tenant 1 creates repo & work order
    repo_res = await api_client.post(
        "/api/v1/repos",
        json={"slug": "app-core"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert repo_res.status_code == 201
    repo_id = repo_res.json()["id"]

    wo_res_1 = await api_client.post(
        "/api/v1/orders",
        json={"repo_id": repo_id, "title": "Fix RLS", "origin_key": "sentinel:rls:1"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    wo_res_2 = await api_client.post(
        "/api/v1/orders",
        json={"repo_id": repo_id, "title": "Fix RLS dup", "origin_key": "sentinel:rls:1"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert wo_res_1.status_code == 201
    assert wo_res_1.json()["id"] == wo_res_2.json()["id"]
    order_id = wo_res_1.json()["id"]

    # Tenant 2 cannot see or transition Tenant 1's work order
    t2_list = await api_client.get("/api/v1/orders", headers={"Authorization": f"Bearer {tok2}"})
    assert t2_list.status_code == 200
    assert t2_list.json() == []

    t2_patch = await api_client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"state": "ready"},
        headers={"Authorization": f"Bearer {tok2}"},
    )
    assert t2_patch.status_code == 404

    # Exclusive IDE lock prevents double claim
    claim_ide = await api_client.post(
        f"/api/v1/orders/{order_id}/claim",
        json={"holder_kind": "ide", "holder_id": "antigravity-1"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert claim_ide.status_code == 200

    claim_agent = await api_client.post(
        f"/api/v1/orders/{order_id}/claim",
        json={"holder_kind": "agent", "holder_id": "implementer-1"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert claim_agent.status_code == 409


async def test_error_messages_follow_accept_language(api_client) -> None:
    """Same 401 in English (default) and Hungarian, with a stable machine-readable code."""
    en = await api_client.get("/api/v1/orders")
    hu = await api_client.get("/api/v1/orders", headers={"Accept-Language": "hu-HU,hu;q=0.9"})

    assert en.status_code == hu.status_code == 401
    assert en.json() == {
        "detail": "Missing or invalid Authorization header",
        "code": "auth_header_missing",
    }
    assert hu.json() == {
        "detail": "Hiányzó vagy érvénytelen Authorization fejléc",
        "code": "auth_header_missing",
    }
    assert hu.headers["content-language"] == "hu"

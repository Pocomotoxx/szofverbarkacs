import subprocess
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.mcp_server as mcp_server
from app.api.routes import get_git_service
from app.core.database import get_tenant_session
from app.core.i18n import ApiError
from app.core.security import mint_bearer_token
from app.main import app
from app.models.factory import Base, BranchLock, utcnow
from app.services.git_service import LocalGitService


@dataclass
class Factory:
    client: AsyncClient
    sessions: async_sessionmaker[AsyncSession]
    git: LocalGitService
    tmp: Path
    tenant: UUID

    def headers(self, user: UUID, role: str = "developer") -> dict[str, str]:
        return {"Authorization": f"Bearer {mint_bearer_token(self.tenant, user, role)}"}


@pytest.fixture
async def factory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'f.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def session_override() -> AsyncGenerator[AsyncSession]:
        async with sessions() as session, session.begin():
            yield session

    git = LocalGitService(tmp_path / "repos")
    app.dependency_overrides[get_tenant_session] = session_override
    app.dependency_overrides[get_git_service] = lambda: git
    monkeypatch.setattr(mcp_server, "get_session_factory", lambda: sessions)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as client:
        yield Factory(client, sessions, git, tmp_path, uuid4())
    app.dependency_overrides.clear()
    await engine.dispose()


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)
    return proc.stdout.strip()


async def new_order(factory: Factory, user: UUID) -> tuple[str, str]:
    repo = await factory.client.post(
        "/api/v1/repos", json={"slug": f"r-{uuid4().hex[:8]}"}, headers=factory.headers(user)
    )
    order = await factory.client.post(
        "/api/v1/orders",
        json={"repo_id": repo.json()["id"], "title": "Task"},
        headers=factory.headers(user),
    )
    return repo.json()["id"], order.json()["id"]


async def set_state(factory: Factory, order: str, user: UUID, *states: str) -> None:
    for state in states:
        res = await factory.client.patch(
            f"/api/v1/orders/{order}/status", json={"state": state}, headers=factory.headers(user)
        )
        assert res.status_code == 200, res.text


async def open_cr(factory: Factory, user: UUID) -> tuple[str, str, str, Path]:
    """Return (order id, CR id, bare repo path, worktree) for a submitted Change Request."""
    repo, order = await new_order(factory, user)
    work, base = factory.git.create_worktree(
        factory.tenant, UUID(repo), "wo/1-x", factory.tmp / f"wt-{order}"
    )
    git(work, "config", "user.name", "t")
    git(work, "config", "user.email", "t@local")
    (work / "f.txt").write_text("reviewed")
    git(work, "add", ".")
    git(work, "commit", "-m", "reviewed")
    git(work, "push", "origin", "wo/1-x")
    res = await factory.client.post(
        f"/api/v1/orders/{order}/change-requests",
        json={
            "title": "abc",
            "source_branch": "wo/1-x",
            "base_sha": base,
            "head_sha": git(work, "rev-parse", "HEAD"),
        },
        headers=factory.headers(user),
    )
    return order, res.json()["id"], str(factory.git.repo_path(factory.tenant, UUID(repo))), work


async def merge(factory: Factory, cr: str, user: UUID, role: str = "developer"):
    return await factory.client.post(
        f"/api/v1/change-requests/{cr}/merge", headers=factory.headers(user, role)
    )


def report(head: str, **changes: object) -> dict:
    dimensions = ("correctness", "tenant_security", "performance", "reversibility")
    return {
        "head_sha": head,
        "confidence": "high",
        "ship_recommendation": "approve",
        "dimensions": dict.fromkeys((*dimensions, "scope_adherence"), "pass"),
        "findings": [],
        **changes,
    }


async def audit(factory: Factory, cr: str, work: Path, **changes: object):
    return await factory.client.post(
        f"/api/v1/change-requests/{cr}/audit",
        json=report(git(work, "rev-parse", "HEAD"), **changes),
        headers=factory.headers(uuid4(), "auditor"),
    )


def mcp_context(token: str):
    """Stand-in for the MCP request context: only the HTTP headers are read."""
    request = SimpleNamespace(headers={"authorization": f"Bearer {token}"})
    return SimpleNamespace(request_context=SimpleNamespace(request=request))


async def test_merge_from_wrong_state_leaves_main_untouched(factory: Factory) -> None:
    user = uuid4()
    _, cr, bare, _ = await open_cr(factory, user)
    before = git(Path(bare), "rev-parse", "main")

    res = await merge(factory, cr, uuid4())

    assert (res.status_code, res.json()["code"]) == (409, "merge_invalid_state")
    assert git(Path(bare), "rev-parse", "main") == before


async def test_unreviewed_commit_is_not_merged(factory: Factory) -> None:
    user = uuid4()
    order, cr, bare, work = await open_cr(factory, user)
    await set_state(factory, order, user, "ready", "running")
    assert (await audit(factory, cr, work)).status_code == 200
    before = git(Path(bare), "rev-parse", "main")
    (work / "f.txt").write_text("unreviewed")
    git(work, "commit", "-am", "later")
    git(work, "push", "origin", "wo/1-x")

    res = await merge(factory, cr, uuid4())

    assert (res.status_code, res.json()["code"]) == (409, "branch_moved")
    assert git(Path(bare), "rev-parse", "main") == before
    orders = await factory.client.get("/api/v1/orders", headers=factory.headers(user))
    assert orders.json()[0]["state"] == "running"  # rolled back


async def test_reviewed_commit_is_merged(factory: Factory) -> None:
    user = uuid4()
    order, cr, bare, work = await open_cr(factory, user)
    await set_state(factory, order, user, "ready", "running")
    assert (await audit(factory, cr, work)).status_code == 200
    reviewer = uuid4()

    res = await merge(factory, cr, reviewer)

    assert (res.status_code, res.json()["status"]) == (200, "merged")
    assert git(Path(bare), "show", "main:f.txt") == "reviewed"
    assert (await merge(factory, cr, reviewer)).status_code == 409


@pytest.mark.parametrize(("locked_by_author", "status"), [(True, 200), (False, 409)])
async def test_only_the_authors_lock_yields_to_a_merge(
    factory: Factory, locked_by_author: bool, status: int
) -> None:
    author = uuid4()
    order, cr, bare, work = await open_cr(factory, author)
    await set_state(factory, order, author, "ready", "running")
    assert (await audit(factory, cr, work)).status_code == 200
    holder = author if locked_by_author else uuid4()
    url = f"/api/v1/orders/{order}/claim"
    claim = {"holder_kind": "ide", "holder_id": "ide"}
    assert (await factory.client.post(url, json=claim, headers=factory.headers(holder))).is_success
    before = git(Path(bare), "rev-parse", "main")

    res = await merge(factory, cr, uuid4())

    assert res.status_code == status, res.text
    assert (git(Path(bare), "rev-parse", "main") == before) is (status == 409)
    async with factory.sessions() as session:
        locks = len(list(await session.scalars(select(BranchLock))))
    assert locks == (0 if locked_by_author else 1)


async def test_only_an_independent_human_can_merge(factory: Factory) -> None:
    author = uuid4()
    order, cr, bare, work = await open_cr(factory, author)
    await set_state(factory, order, author, "ready", "running")
    assert (await audit(factory, cr, work)).status_code == 200
    before = git(Path(bare), "rev-parse", "main")

    assert (await merge(factory, cr, author, "owner")).json()["code"] == "self_merge_forbidden"
    for role in ("ide", "agent", "runner", "auditor", "viewer"):
        assert (await merge(factory, cr, uuid4(), role)).status_code == 403, role
    assert (await merge(factory, cr, uuid4(), "superuser")).status_code == 401
    assert git(Path(bare), "rev-parse", "main") == before


@pytest.mark.parametrize(
    "changes",
    [
        {"confidence": "low"},
        {"ship_recommendation": "request_changes"},
        {"findings": [{"severity": "critical", "dimension": "correctness", "title": "data loss"}]},
    ],
)
async def test_missing_or_blocking_audit_stops_merge(factory: Factory, changes: dict) -> None:
    author = uuid4()
    order, cr, _, work = await open_cr(factory, author)
    await set_state(factory, order, author, "ready", "running")

    assert (await merge(factory, cr, uuid4())).json()["code"] == "audit_missing"
    assert (await audit(factory, cr, work, **changes)).status_code == 200
    assert (await merge(factory, cr, uuid4())).json()["code"] == "audit_blocking"


async def test_audit_must_be_independent_and_current(factory: Factory) -> None:
    author = uuid4()
    order, cr, _, work = await open_cr(factory, author)
    url = f"/api/v1/change-requests/{cr}/audit"
    head = git(work, "rev-parse", "HEAD")

    own = await factory.client.post(
        url, json=report(head), headers=factory.headers(author, "auditor")
    )
    human = await factory.client.post(
        url, json=report(head), headers=factory.headers(uuid4(), "owner")
    )
    stale = await factory.client.post(
        url, json=report("a" * 40), headers=factory.headers(uuid4(), "auditor")
    )
    assert [r.json()["code"] for r in (own, human, stale)] == [
        "self_audit_forbidden",
        "audit_requires_auditor",
        "audit_stale",
    ]

    # Resubmitting drops the earlier audit.
    assert (await audit(factory, cr, work)).json()["confidence"]["confidence"] == "high"
    again = await factory.client.post(
        f"/api/v1/orders/{order}/change-requests",
        json={"title": "abc", "source_branch": "wo/1-x", "base_sha": head, "head_sha": head},
        headers=factory.headers(author),
    )
    assert again.json()["confidence"] is None


async def test_commits_outside_the_audited_range_are_not_merged(factory: Factory) -> None:
    author = uuid4()
    order, cr, bare, work = await open_cr(factory, author)
    await set_state(factory, order, author, "ready", "running")
    head = git(work, "rev-parse", "HEAD")
    # base == head: the auditor would see an empty diff while the branch adds a commit.
    res = await factory.client.post(
        f"/api/v1/orders/{order}/change-requests",
        json={"title": "abc", "source_branch": "wo/1-x", "base_sha": head, "head_sha": head},
        headers=factory.headers(author),
    )
    assert res.status_code == 200
    assert (await audit(factory, cr, work)).status_code == 200
    before = git(Path(bare), "rev-parse", "main")

    res = await merge(factory, cr, uuid4())

    assert res.json()["code"] == "audit_range_incomplete"
    assert git(Path(bare), "rev-parse", "main") == before


@pytest.mark.parametrize(
    ("branch", "code"), [("main", None), ("wo/1-X y", None), ("wo/2-x", "branch_name_invalid")]
)
async def test_source_branch_must_belong_to_the_order(
    factory: Factory, branch: str, code: str | None
) -> None:
    user = uuid4()
    _, order = await new_order(factory, user)

    res = await factory.client.post(
        f"/api/v1/orders/{order}/change-requests",
        json={"title": "abc", "source_branch": branch, "base_sha": "a" * 40, "head_sha": "b" * 40},
        headers=factory.headers(user),
    )

    assert res.status_code == 422
    if code:
        assert res.json()["code"] == code


async def test_auditor_cannot_write(factory: Factory) -> None:
    res = await factory.client.post(
        "/api/v1/repos", json={"slug": "x-repo"}, headers=factory.headers(uuid4(), "auditor")
    )

    assert (res.status_code, res.json()["code"]) == (403, "role_cannot_write")


async def test_mcp_cannot_use_another_tenants_repository(factory: Factory) -> None:
    repo, _ = await new_order(factory, uuid4())

    with pytest.raises(ApiError) as error:
        await mcp_server.create_work_order(
            mcp_context(mint_bearer_token(uuid4(), uuid4())), repo, "cross"
        )

    assert error.value.code == "repo_not_found"


async def test_lock_blocks_other_users_and_only_holder_releases(factory: Factory) -> None:
    holder, other = uuid4(), uuid4()
    _, order = await new_order(factory, holder)
    claim = {"holder_kind": "ide", "holder_id": "ide"}
    url = f"/api/v1/orders/{order}/claim"
    assert (await factory.client.post(url, json=claim, headers=factory.headers(holder))).is_success

    # Same labels from another user are not the same holder.
    stolen = await factory.client.post(url, json=claim, headers=factory.headers(other))
    changed = await factory.client.patch(
        f"/api/v1/orders/{order}/status", json={"state": "ready"}, headers=factory.headers(other)
    )
    released = await factory.client.delete(f"{url}?holder_id=ide", headers=factory.headers(other))
    assert (stolen.status_code, changed.status_code, released.status_code) == (409, 409, 403)
    for role, who in (("viewer", holder), ("developer", other)):
        with pytest.raises(ApiError):
            token = mint_bearer_token(factory.tenant, who, role)
            await mcp_server.release_lock(mcp_context(token), order)

    await set_state(factory, order, holder, "ready")
    own = await factory.client.delete(f"{url}?holder_id=ide", headers=factory.headers(holder))
    assert own.status_code == 204
    await set_state(factory, order, other, "running")


async def test_expired_lock_can_be_taken_over(factory: Factory) -> None:
    holder, other = uuid4(), uuid4()
    _, order = await new_order(factory, holder)
    claim = {"holder_kind": "ide", "holder_id": "ide"}
    url = f"/api/v1/orders/{order}/claim"
    await factory.client.post(url, json=claim, headers=factory.headers(holder))
    async with factory.sessions() as session, session.begin():
        await session.execute(update(BranchLock).values(acquired_at=utcnow() - timedelta(days=1)))

    res = await factory.client.post(url, json=claim, headers=factory.headers(other))

    assert res.status_code == 200


async def test_claiming_unknown_work_order_is_404(factory: Factory) -> None:
    res = await factory.client.post(
        f"/api/v1/orders/{uuid4()}/claim",
        json={"holder_kind": "ide", "holder_id": "x"},
        headers=factory.headers(uuid4()),
    )

    assert res.status_code == 404

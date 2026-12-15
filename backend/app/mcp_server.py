from uuid import UUID

from mcp.server.fastmcp import FastMCP
from sqlalchemy import select

from app.core.config import settings
from app.core.database import get_session_factory, set_postgres_tenant_rls
from app.core.security import verify_bearer_token
from app.models.factory import ChangeRequest, WorkOrder
from app.services import work_order_service
from app.services.git_service import LocalGitService

mcp = FastMCP("software-factory")


@mcp.tool()
async def list_work_orders(token: str, state: str | None = None) -> list[dict]:
    """List Work Orders for the authenticated tenant."""
    ctx = verify_bearer_token(token)
    async with get_session_factory()() as session:
        await set_postgres_tenant_rls(session, str(ctx.tenant_id))
        stmt = select(WorkOrder).where(WorkOrder.tenant_id == ctx.tenant_id)
        if state:
            stmt = stmt.where(WorkOrder.state == state)
        rows = list(await session.scalars(stmt.order_by(WorkOrder.created_at.desc())))
        return [
            {
                "id": str(o.id),
                "number": o.number,
                "title": o.title,
                "state": o.state,
                "result": o.result,
            }
            for o in rows
        ]


def _verify_write_ctx(token: str):
    ctx = verify_bearer_token(token)
    if ctx.role == "viewer":
        raise PermissionError("Viewer role cannot perform write operations")
    return ctx


@mcp.tool()
async def create_work_order(
    token: str,
    repo_id: str,
    title: str,
    description: str = "",
    origin_key: str | None = None,
) -> dict:
    """Create a Draft Work Order idempotently by origin_key."""
    ctx = _verify_write_ctx(token)
    async with get_session_factory()() as session:
        async with session.begin():
            await set_postgres_tenant_rls(session, str(ctx.tenant_id))
            order, created = await work_order_service.create_work_order(
                session, ctx, UUID(repo_id), title, description, origin_key
            )
            return {
                "id": str(order.id),
                "number": order.number,
                "state": order.state,
                "created": created,
            }


@mcp.tool()
async def claim_work_order(token: str, work_order_id: str, ide_client: str = "ide") -> dict:
    """Acquire an exclusive branch lock so an IDE agent can work without runner collisions."""
    ctx = _verify_write_ctx(token)
    async with get_session_factory()() as session:
        async with session.begin():
            await set_postgres_tenant_rls(session, str(ctx.tenant_id))
            lock = await work_order_service.acquire_branch_lock(
                session, ctx, UUID(work_order_id), holder_kind="ide", holder_id=ide_client
            )
            return {"status": "claimed", "holder": f"{lock.holder_kind}:{lock.holder_id}"}


@mcp.tool()
async def release_lock(token: str, work_order_id: str, ide_client: str = "ide") -> dict:
    """Release an exclusive branch lock held by the IDE."""
    ctx = verify_bearer_token(token)
    async with get_session_factory()() as session:
        async with session.begin():
            await set_postgres_tenant_rls(session, str(ctx.tenant_id))
            await work_order_service.release_branch_lock(
                session, ctx, UUID(work_order_id), ide_client
            )
            return {"status": "released"}


@mcp.tool()
async def get_cr_diff(token: str, change_request_id: str) -> dict:
    """Fetch the unified diff and merge-confidence status of an internal Change Request."""
    ctx = verify_bearer_token(token)
    async with get_session_factory()() as session:
        await set_postgres_tenant_rls(session, str(ctx.tenant_id))
        cr = await session.scalar(
            select(ChangeRequest).where(
                ChangeRequest.tenant_id == ctx.tenant_id,
                ChangeRequest.id == UUID(change_request_id),
            )
        )
        if cr is None:
            return {"error": "Change Request not found"}
        git_svc = LocalGitService(settings.repos_root)
        diff = git_svc.compute_diff(ctx.tenant_id, cr.repo_id, cr.base_sha, cr.head_sha)
        return {
            "id": str(cr.id),
            "status": cr.status,
            "head_sha": cr.head_sha,
            "confidence": cr.confidence,
            "diff": diff,
        }

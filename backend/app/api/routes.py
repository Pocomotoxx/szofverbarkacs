from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_tenant_session
from app.core.security import TenantContext, get_tenant_context, require_write_role
from app.models.factory import ChangeRequest, GitRepo, WorkOrder, WorkOrderEvent
from app.schemas.factory import (
    AuditReport,
    BranchLockRequest,
    ChangeRequestOut,
    ChangeRequestSubmit,
    RepoCreate,
    RepoOut,
    WorkOrderCreate,
    WorkOrderOut,
    WorkOrderStatusUpdate,
)
from app.services import work_order_service
from app.services.git_service import LocalGitService

router = APIRouter(prefix="/api/v1", tags=["factory"])


def get_git_service() -> LocalGitService:
    return LocalGitService(settings.repos_root)


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/repos", response_model=RepoOut, status_code=status.HTTP_201_CREATED)
async def create_repo(
    body: RepoCreate,
    ctx: Annotated[TenantContext, Depends(require_write_role)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    git_svc: Annotated[LocalGitService, Depends(get_git_service)],
) -> GitRepo:
    repo = GitRepo(
        tenant_id=ctx.tenant_id,
        slug=body.slug,
        default_branch=body.default_branch,
    )
    session.add(repo)
    await session.flush()
    git_svc.init_bare_repo(ctx.tenant_id, repo.id, body.default_branch)
    return repo


@router.get("/repos", response_model=list[RepoOut])
async def list_repos(
    ctx: Annotated[TenantContext, Depends(get_tenant_context)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[GitRepo]:
    rows = await session.scalars(select(GitRepo).where(GitRepo.tenant_id == ctx.tenant_id))
    return list(rows)


@router.post("/orders", response_model=WorkOrderOut, status_code=status.HTTP_201_CREATED)
async def create_order(
    body: WorkOrderCreate,
    ctx: Annotated[TenantContext, Depends(require_write_role)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> WorkOrder:
    order, _ = await work_order_service.create_work_order(
        session, ctx, body.repo_id, body.title, body.description, body.origin_key
    )
    return order


@router.get("/orders", response_model=list[WorkOrderOut])
async def list_orders(
    ctx: Annotated[TenantContext, Depends(get_tenant_context)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    state: str | None = None,
) -> list[WorkOrder]:
    stmt = select(WorkOrder).where(WorkOrder.tenant_id == ctx.tenant_id)
    if state:
        stmt = stmt.where(WorkOrder.state == state)
    return list(await session.scalars(stmt.order_by(WorkOrder.created_at.desc())))


@router.patch("/orders/{order_id}/status", response_model=WorkOrderOut)
async def update_order_status(
    order_id: UUID,
    body: WorkOrderStatusUpdate,
    ctx: Annotated[TenantContext, Depends(require_write_role)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> WorkOrder:
    return await work_order_service.transition_work_order(
        session, ctx, order_id, body.state, body.result
    )


@router.get("/orders/{order_id}/events")
async def list_order_events(
    order_id: UUID,
    ctx: Annotated[TenantContext, Depends(get_tenant_context)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await session.scalars(
        select(WorkOrderEvent)
        .where(
            WorkOrderEvent.tenant_id == ctx.tenant_id,
            WorkOrderEvent.work_order_id == order_id,
        )
        .order_by(WorkOrderEvent.created_at.asc())
    )
    return [
        {
            "id": str(ev.id),
            "event_type": ev.event_type,
            "actor_kind": ev.actor_kind,
            "actor_id": ev.actor_id,
            "payload": ev.payload,
            "created_at": ev.created_at.isoformat(),
        }
        for ev in rows
    ]


@router.post("/orders/{order_id}/claim")
async def claim_order_lock(
    order_id: UUID,
    body: BranchLockRequest,
    ctx: Annotated[TenantContext, Depends(require_write_role)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict[str, str]:
    lock = await work_order_service.acquire_branch_lock(
        session, ctx, order_id, body.holder_kind, body.holder_id
    )
    return {"status": "claimed", "holder": f"{lock.holder_kind}:{lock.holder_id}"}


@router.delete("/orders/{order_id}/claim", status_code=status.HTTP_204_NO_CONTENT)
async def release_order_lock(
    order_id: UUID,
    holder_id: str,
    ctx: Annotated[TenantContext, Depends(require_write_role)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> None:
    await work_order_service.release_branch_lock(session, ctx, order_id, holder_id)


@router.post("/orders/{order_id}/change-requests", response_model=ChangeRequestOut)
async def submit_cr(
    order_id: UUID,
    body: ChangeRequestSubmit,
    ctx: Annotated[TenantContext, Depends(require_write_role)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ChangeRequest:
    return await work_order_service.submit_change_request(
        session,
        ctx,
        order_id,
        body.title,
        body.summary,
        body.source_branch,
        body.base_sha,
        body.head_sha,
    )


@router.post("/change-requests/{cr_id}/audit", response_model=ChangeRequestOut)
async def audit_cr(
    cr_id: UUID,
    body: AuditReport,
    ctx: Annotated[TenantContext, Depends(get_tenant_context)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ChangeRequest:
    return await work_order_service.record_audit(session, ctx, cr_id, body)


@router.post("/change-requests/{cr_id}/merge", response_model=ChangeRequestOut)
async def merge_cr(
    cr_id: UUID,
    ctx: Annotated[TenantContext, Depends(require_write_role)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    git_svc: Annotated[LocalGitService, Depends(get_git_service)],
) -> ChangeRequest:
    return await work_order_service.merge_change_request(session, ctx, cr_id, git_svc)

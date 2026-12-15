from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import TenantContext
from app.models.factory import (
    BranchLock,
    ChangeRequest,
    WorkOrder,
    WorkOrderEvent,
)

VALID_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"ready", "closed"},
    "ready": {"running", "draft", "closed"},
    "running": {"waiting_review", "closed"},
    "waiting_review": {"running", "closed"},
    "closed": {"ready"},
}

CLOSE_RESULTS_BY_FROM_STATE: dict[str, set[str]] = {
    "draft": {"cancelled"},
    "ready": {"cancelled", "failed"},
    "running": {"completed", "failed", "cancelled"},
    "waiting_review": {"completed", "failed", "cancelled"},
}


async def append_event(
    session: AsyncSession,
    ctx: TenantContext,
    work_order_id: UUID,
    event_type: str,
    payload: dict,
) -> WorkOrderEvent:
    """Append an immutable event to the Work Order timeline."""
    event = WorkOrderEvent(
        tenant_id=ctx.tenant_id,
        work_order_id=work_order_id,
        event_type=event_type,
        actor_kind=ctx.role if ctx.role in {"ide", "runner"} else "human",
        actor_id=str(ctx.user_id),
        payload=payload,
    )
    session.add(event)
    return event


async def create_work_order(
    session: AsyncSession,
    ctx: TenantContext,
    repo_id: UUID,
    title: str,
    description: str,
    origin_key: str | None = None,
) -> tuple[WorkOrder, bool]:
    """Create a draft Work Order idempotently by origin_key. Returns (order, created)."""
    if origin_key:
        existing = await session.scalar(
            select(WorkOrder).where(
                WorkOrder.tenant_id == ctx.tenant_id,
                WorkOrder.origin_key == origin_key,
            )
        )
        if existing is not None:
            return existing, False

    max_num = await session.scalar(
        select(func.coalesce(func.max(WorkOrder.number), 0)).where(
            WorkOrder.tenant_id == ctx.tenant_id
        )
    )
    order = WorkOrder(
        tenant_id=ctx.tenant_id,
        repo_id=repo_id,
        number=int(max_num or 0) + 1,
        title=title,
        description=description,
        origin_key=origin_key,
        state="draft",
        created_by=ctx.user_id,
    )
    session.add(order)
    await session.flush()
    await append_event(session, ctx, order.id, "order.created", {"title": title})
    return order, True


async def transition_work_order(
    session: AsyncSession,
    ctx: TenantContext,
    work_order_id: UUID,
    to_state: str,
    result: str | None = None,
) -> WorkOrder:
    """Transition a Work Order through the guarded state machine and record an event."""
    order = await session.scalar(
        select(WorkOrder).where(
            WorkOrder.tenant_id == ctx.tenant_id,
            WorkOrder.id == work_order_id,
        )
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work order not found")

    if to_state not in VALID_TRANSITIONS.get(order.state, set()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invalid transition {order.state} -> {to_state}",
        )

    if to_state == "closed":
        allowed_results = CLOSE_RESULTS_BY_FROM_STATE.get(order.state, set())
        if result not in allowed_results:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Result '{result}' is not valid when closing from '{order.state}'",
            )
        order.result = result
    else:
        order.result = None

    from_state = order.state
    order.state = to_state
    await append_event(
        session,
        ctx,
        order.id,
        "order.status.updated",
        {"from_state": from_state, "to_state": to_state, "result": order.result},
    )
    return order


async def acquire_branch_lock(
    session: AsyncSession,
    ctx: TenantContext,
    work_order_id: UUID,
    holder_kind: str,
    holder_id: str,
) -> BranchLock:
    """Acquire an exclusive branch lock for an IDE or agent; raise 409 if held by another."""
    existing = await session.scalar(
        select(BranchLock).where(
            BranchLock.tenant_id == ctx.tenant_id,
            BranchLock.work_order_id == work_order_id,
        )
    )
    if existing is not None:
        if existing.holder_kind == holder_kind and existing.holder_id == holder_id:
            return existing
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Branch lock already held by {existing.holder_kind}:{existing.holder_id}",
        )

    lock = BranchLock(
        tenant_id=ctx.tenant_id,
        work_order_id=work_order_id,
        holder_kind=holder_kind,
        holder_id=holder_id,
    )
    session.add(lock)
    await append_event(
        session,
        ctx,
        work_order_id,
        "lock.acquired",
        {"holder_kind": holder_kind, "holder_id": holder_id},
    )
    return lock


async def release_branch_lock(
    session: AsyncSession,
    ctx: TenantContext,
    work_order_id: UUID,
    holder_id: str,
) -> None:
    """Release an exclusive branch lock held by holder_id."""
    existing = await session.scalar(
        select(BranchLock).where(
            BranchLock.tenant_id == ctx.tenant_id,
            BranchLock.work_order_id == work_order_id,
        )
    )
    if existing is None:
        return
    if existing.holder_id != holder_id and ctx.role not in {"owner", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot release a branch lock owned by another holder",
        )
    await session.delete(existing)
    await append_event(
        session,
        ctx,
        work_order_id,
        "lock.released",
        {"holder_id": holder_id},
    )


async def submit_change_request(
    session: AsyncSession,
    ctx: TenantContext,
    work_order_id: UUID,
    title: str,
    summary: str,
    source_branch: str,
    base_sha: str,
    head_sha: str,
) -> ChangeRequest:
    """Create or update the internal Change Request for a Work Order."""
    order = await session.scalar(
        select(WorkOrder).where(
            WorkOrder.tenant_id == ctx.tenant_id,
            WorkOrder.id == work_order_id,
        )
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work order not found")

    cr = await session.scalar(
        select(ChangeRequest).where(
            ChangeRequest.tenant_id == ctx.tenant_id,
            ChangeRequest.work_order_id == work_order_id,
            ChangeRequest.status == "open",
        )
    )
    if cr is None:
        cr = ChangeRequest(
            tenant_id=ctx.tenant_id,
            work_order_id=work_order_id,
            repo_id=order.repo_id,
            title=title,
            summary=summary,
            source_branch=source_branch,
            base_sha=base_sha,
            head_sha=head_sha,
        )
        session.add(cr)
        event_type = "cr.opened"
    else:
        cr.title = title
        cr.summary = summary
        cr.head_sha = head_sha
        event_type = "cr.updated"

    await session.flush()
    await append_event(
        session,
        ctx,
        work_order_id,
        event_type,
        {"cr_id": str(cr.id), "head_sha": head_sha, "source_branch": source_branch},
    )
    return cr

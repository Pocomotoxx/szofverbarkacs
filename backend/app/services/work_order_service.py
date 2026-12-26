from datetime import UTC, timedelta
from uuid import UUID

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.i18n import ApiError
from app.core.security import MERGE_ROLES, TenantContext
from app.models.factory import (
    BranchLock,
    ChangeRequest,
    GitRepo,
    WorkOrder,
    WorkOrderEvent,
    utcnow,
)
from app.schemas.factory import AuditReport
from app.services.git_service import (
    BranchMovedError,
    GitServiceError,
    LocalGitService,
    UnreviewedRangeError,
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


def _actor_kind(role: str) -> str:
    if role == "ide":
        return "ide"
    return "agent" if role in {"runner", "agent", "auditor"} else "human"


async def has_submitted(
    session: AsyncSession, ctx: TenantContext, work_order_id: UUID, user_id: UUID
) -> bool:
    """Whether the user ever submitted or updated a Change Request of the Work Order."""
    event_id = await session.scalar(
        select(WorkOrderEvent.id)
        .where(
            WorkOrderEvent.tenant_id == ctx.tenant_id,
            WorkOrderEvent.work_order_id == work_order_id,
            WorkOrderEvent.event_type.in_(["cr.opened", "cr.updated"]),
            WorkOrderEvent.actor_id == str(user_id),
        )
        .limit(1)
    )
    return event_id is not None


def audit_blocks(report: dict) -> bool:
    return (
        report["confidence"] == "low"
        or report["ship_recommendation"] == "request_changes"
        or "fail" in report["dimensions"].values()
        or any(f["severity"] == "critical" for f in report["findings"])
    )


async def record_audit(
    session: AsyncSession, ctx: TenantContext, cr_id: UUID, report: AuditReport
) -> ChangeRequest:
    """Attach the independent audit of the current head to an open Change Request."""
    if ctx.role != "auditor":
        raise ApiError(status.HTTP_403_FORBIDDEN, "audit_requires_auditor")
    cr = await session.scalar(
        select(ChangeRequest)
        .where(ChangeRequest.tenant_id == ctx.tenant_id, ChangeRequest.id == cr_id)
        .with_for_update()
    )
    if cr is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "change_request_not_found")
    if cr.status != "open":
        raise ApiError(status.HTTP_409_CONFLICT, "change_request_not_open")
    if await has_submitted(session, ctx, cr.work_order_id, ctx.user_id):
        raise ApiError(status.HTTP_403_FORBIDDEN, "self_audit_forbidden")
    if report.head_sha.lower() != cr.head_sha.lower():
        raise ApiError(status.HTTP_409_CONFLICT, "audit_stale")
    cr.confidence = report.model_dump()
    await append_event(
        session,
        ctx,
        cr.work_order_id,
        "cr.audited",
        {"cr_id": str(cr.id), "head_sha": cr.head_sha, "confidence": report.confidence},
    )
    return cr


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
        actor_kind=_actor_kind(ctx.role),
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
    # Foreign keys bypass RLS, so ownership of the repository is checked here for every caller.
    repo = await session.scalar(
        select(GitRepo).where(GitRepo.tenant_id == ctx.tenant_id, GitRepo.id == repo_id)
    )
    if repo is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "repo_not_found")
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
        raise ApiError(status.HTTP_404_NOT_FOUND, "work_order_not_found")
    await ensure_not_locked_by_other(session, ctx, work_order_id)

    if to_state not in VALID_TRANSITIONS.get(order.state, set()):
        raise ApiError(
            status.HTTP_409_CONFLICT,
            "invalid_transition",
            from_state=order.state,
            to_state=to_state,
        )

    if to_state == "closed":
        allowed_results = CLOSE_RESULTS_BY_FROM_STATE.get(order.state, set())
        if result not in allowed_results:
            raise ApiError(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "invalid_close_result",
                result=result,
                from_state=order.state,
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


async def active_lock(
    session: AsyncSession, ctx: TenantContext, work_order_id: UUID
) -> BranchLock | None:
    """Return the unexpired lock of a Work Order; an expired one is removed."""
    lock = await session.scalar(
        select(BranchLock).where(
            BranchLock.tenant_id == ctx.tenant_id,
            BranchLock.work_order_id == work_order_id,
        )
    )
    if lock is None:
        return None
    acquired = lock.acquired_at
    if acquired.tzinfo is None:  # SQLite drops the zone; values are stored in UTC
        acquired = acquired.replace(tzinfo=UTC)
    if utcnow() - acquired < timedelta(seconds=settings.branch_lock_ttl_seconds):
        return lock
    await session.delete(lock)
    await session.flush()
    return None


def _lock_held(lock: BranchLock) -> ApiError:
    return ApiError(
        status.HTTP_409_CONFLICT,
        "lock_held",
        holder_kind=lock.holder_kind,
        holder_id=lock.holder_id,
    )


async def ensure_not_locked_by_other(
    session: AsyncSession, ctx: TenantContext, work_order_id: UUID
) -> None:
    """Reject writes to a Work Order that another user has locked."""
    lock = await active_lock(session, ctx, work_order_id)
    if lock is not None and lock.holder_user_id != ctx.user_id:
        raise _lock_held(lock)


async def acquire_branch_lock(
    session: AsyncSession,
    ctx: TenantContext,
    work_order_id: UUID,
    holder_kind: str,
    holder_id: str,
) -> BranchLock:
    """Acquire or refresh the exclusive branch lock; raise 409 if held by another."""
    order_exists = await session.scalar(
        select(WorkOrder.id).where(
            WorkOrder.tenant_id == ctx.tenant_id, WorkOrder.id == work_order_id
        )
    )
    if order_exists is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "work_order_not_found")

    existing = await active_lock(session, ctx, work_order_id)
    if existing is not None:
        same_holder = (existing.holder_user_id, existing.holder_kind, existing.holder_id) == (
            ctx.user_id,
            holder_kind,
            holder_id,
        )
        if not same_holder:
            raise _lock_held(existing)
        existing.acquired_at = utcnow()
        return existing

    lock = BranchLock(
        tenant_id=ctx.tenant_id,
        work_order_id=work_order_id,
        holder_kind=holder_kind,
        holder_id=holder_id,
        holder_user_id=ctx.user_id,
    )
    try:
        async with session.begin_nested():
            session.add(lock)
    except IntegrityError:  # a concurrent claim won the unique constraint
        winner = await active_lock(session, ctx, work_order_id)
        if winner is None:
            raise
        raise _lock_held(winner) from None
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
    """Release a lock: by the user and holder that took it, or by an owner/admin."""
    existing = await active_lock(session, ctx, work_order_id)
    if existing is None:
        return
    is_holder = existing.holder_user_id == ctx.user_id and existing.holder_id == holder_id
    if not is_holder and ctx.role not in {"owner", "admin"}:
        raise ApiError(status.HTTP_403_FORBIDDEN, "lock_release_forbidden")
    await session.delete(existing)
    await append_event(
        session,
        ctx,
        work_order_id,
        "lock.released",
        {"holder_id": existing.holder_id},
    )


async def release_author_lock(
    session: AsyncSession, ctx: TenantContext, work_order_id: UUID
) -> None:
    """Merging ends the author's work, so their lock must not block the reviewer.

    A lock held by anyone who did not submit the Change Request still blocks the merge.
    """
    lock = await active_lock(session, ctx, work_order_id)
    if lock is None or not await has_submitted(session, ctx, work_order_id, lock.holder_user_id):
        return
    await session.delete(lock)
    await session.flush()
    await append_event(session, ctx, work_order_id, "lock.released", {"holder_id": lock.holder_id})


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
        raise ApiError(status.HTTP_404_NOT_FOUND, "work_order_not_found")
    await ensure_not_locked_by_other(session, ctx, work_order_id)
    if not source_branch.startswith(f"wo/{order.number}-"):
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_ENTITY, "branch_name_invalid", number=order.number
        )
    target_branch = await session.scalar(
        select(GitRepo.default_branch).where(
            GitRepo.tenant_id == ctx.tenant_id, GitRepo.id == order.repo_id
        )
    )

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
            target_branch=target_branch or "main",
            base_sha=base_sha,
            head_sha=head_sha,
        )
        session.add(cr)
        event_type = "cr.opened"
    else:
        cr.title = title
        cr.summary = summary
        cr.source_branch = source_branch
        cr.base_sha = base_sha
        cr.head_sha = head_sha
        cr.confidence = None  # an audit is only valid for what was submitted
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


async def merge_change_request(
    session: AsyncSession, ctx: TenantContext, cr_id: UUID, git_svc: LocalGitService
) -> ChangeRequest:
    """Merge the audited commit. All checks and DB writes precede the git push."""
    if ctx.role not in MERGE_ROLES:
        raise ApiError(status.HTTP_403_FORBIDDEN, "merge_requires_human")
    cr = await session.scalar(
        select(ChangeRequest)
        .where(ChangeRequest.tenant_id == ctx.tenant_id, ChangeRequest.id == cr_id)
        .with_for_update()
    )
    if cr is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "change_request_not_found")
    if cr.status != "open":
        raise ApiError(status.HTTP_409_CONFLICT, "change_request_not_open")
    order = await session.scalar(
        select(WorkOrder)
        .where(WorkOrder.tenant_id == ctx.tenant_id, WorkOrder.id == cr.work_order_id)
        .with_for_update()
    )
    if order is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "work_order_not_found")
    if "completed" not in CLOSE_RESULTS_BY_FROM_STATE.get(order.state, set()):
        raise ApiError(status.HTTP_409_CONFLICT, "merge_invalid_state", state=order.state)
    if await has_submitted(session, ctx, order.id, ctx.user_id):
        raise ApiError(status.HTTP_403_FORBIDDEN, "self_merge_forbidden")
    if cr.confidence is None or cr.confidence["head_sha"].lower() != cr.head_sha.lower():
        raise ApiError(status.HTTP_409_CONFLICT, "audit_missing")
    if audit_blocks(cr.confidence):
        raise ApiError(status.HTTP_409_CONFLICT, "audit_blocking")

    await release_author_lock(session, ctx, order.id)
    cr.status = "merged"
    await transition_work_order(session, ctx, order.id, "closed", result="completed")
    await session.flush()

    # Git is last: any failure here rolls the database changes back.
    try:
        merged_sha = git_svc.merge_branch(
            ctx.tenant_id,
            cr.repo_id,
            cr.source_branch,
            cr.head_sha,
            cr.target_branch,
            message=f"Merge CR: {cr.title}",
            reviewed_base=cr.base_sha,
        )
    except BranchMovedError as exc:
        raise ApiError(status.HTTP_409_CONFLICT, "branch_moved") from exc
    except UnreviewedRangeError as exc:
        raise ApiError(status.HTTP_409_CONFLICT, "audit_range_incomplete") from exc
    except GitServiceError as exc:
        raise ApiError(status.HTTP_409_CONFLICT, "git_error", message=str(exc)) from exc
    await append_event(
        session, ctx, order.id, "cr.merged", {"cr_id": str(cr.id), "merged_sha": merged_sha}
    )
    return cr

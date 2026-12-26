from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.services.git_service import COMMIT_SHA_PATTERN


class RepoCreate(BaseModel):
    slug: str = Field(min_length=2, max_length=128, pattern=r"^[a-z0-9-]+$")
    default_branch: str = Field(default="main", min_length=1, max_length=64)


class RepoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    slug: str
    default_branch: str
    created_at: datetime


class WorkOrderCreate(BaseModel):
    repo_id: UUID
    title: str = Field(min_length=3, max_length=240)
    description: str = ""
    origin_key: str | None = Field(default=None, max_length=256)


class WorkOrderStatusUpdate(BaseModel):
    state: str = Field(pattern=r"^(draft|ready|running|waiting_review|closed)$")
    result: str | None = Field(default=None, pattern=r"^(completed|failed|cancelled)$")


class WorkOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    repo_id: UUID
    number: int
    title: str
    description: str
    origin_key: str | None
    state: str
    result: str | None
    created_at: datetime


BRANCH_PATTERN = r"^wo/[0-9]+-[a-z0-9]+(-[a-z0-9]+)*$"
Verdict = Literal["pass", "warn", "fail"]


class AuditDimensions(BaseModel):
    correctness: Verdict
    tenant_security: Verdict
    performance: Verdict
    reversibility: Verdict
    scope_adherence: Verdict


class AuditFinding(BaseModel):
    severity: Literal["critical", "warning", "info"]
    dimension: str
    file: str = ""
    line: int | None = None
    title: str
    detail: str = ""


class AuditReport(BaseModel):
    """The merge_confidence report of `.agents/skills/merge-confidence-audit`."""

    head_sha: str = Field(pattern=COMMIT_SHA_PATTERN)
    confidence: Literal["high", "medium", "low"]
    ship_recommendation: Literal["approve", "review_carefully", "request_changes"]
    dimensions: AuditDimensions
    findings: list[AuditFinding] = Field(default_factory=list, max_length=200)


class ChangeRequestSubmit(BaseModel):
    title: str = Field(min_length=3, max_length=240)
    summary: str = ""
    source_branch: str = Field(max_length=128, pattern=BRANCH_PATTERN)
    base_sha: str = Field(pattern=COMMIT_SHA_PATTERN)
    head_sha: str = Field(pattern=COMMIT_SHA_PATTERN)


class ChangeRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_order_id: UUID
    repo_id: UUID
    title: str
    summary: str
    source_branch: str
    target_branch: str
    base_sha: str
    head_sha: str
    status: str
    confidence: dict | None


class BranchLockRequest(BaseModel):
    holder_kind: str = Field(pattern=r"^(ide|agent)$")
    holder_id: str = Field(min_length=1, max_length=128)

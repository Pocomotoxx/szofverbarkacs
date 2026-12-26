from datetime import datetime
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


class ChangeRequestSubmit(BaseModel):
    title: str = Field(min_length=3, max_length=240)
    summary: str = ""
    source_branch: str = Field(min_length=2, max_length=128)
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

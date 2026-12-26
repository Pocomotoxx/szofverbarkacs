import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, status

from app.core.config import settings
from app.core.i18n import ApiError

MERGE_ROLES = frozenset({"owner", "admin", "developer"})  # humans
WRITE_ROLES = MERGE_ROLES | {"ide", "runner", "agent"}
ROLES = WRITE_ROLES | {"auditor", "viewer"}  # an auditor only records audit reports


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Authenticated tenant and actor identity for the current request."""

    tenant_id: UUID
    user_id: UUID
    role: str  # one of ROLES


def mint_bearer_token(
    tenant_id: UUID,
    user_id: UUID,
    role: str = "developer",
    ttl_seconds: int = 3600,
) -> str:
    """Create a signed compact HMAC-SHA256 token for API, WebSocket, and MCP auth."""
    payload = {
        "tid": str(tenant_id),
        "sub": str(user_id),
        "role": role,
        "exp": int(time.time()) + ttl_seconds,
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
    sig = hmac.new(settings.signing_key(), b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=").decode("ascii")
    return f"{b64}.{sig_b64}"


def verify_bearer_token(token: str) -> TenantContext:
    """Verify HMAC signature and expiry, returning a validated TenantContext."""
    parts = token.split(".")
    if len(parts) != 2:
        raise ApiError(status.HTTP_401_UNAUTHORIZED, "token_invalid_format")

    b64, sig_b64 = parts
    expected_sig = hmac.new(settings.signing_key(), b64.encode("ascii"), hashlib.sha256).digest()
    expected_b64 = base64.urlsafe_b64encode(expected_sig).rstrip(b"=").decode("ascii")
    if not hmac.compare_digest(sig_b64, expected_b64):
        raise ApiError(status.HTTP_401_UNAUTHORIZED, "token_invalid_signature")

    padded = b64 + "=" * (-len(b64) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(padded))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ApiError(status.HTTP_401_UNAUTHORIZED, "token_expired")
        if payload["role"] not in ROLES:
            raise ApiError(status.HTTP_401_UNAUTHORIZED, "token_malformed")
        return TenantContext(
            tenant_id=UUID(payload["tid"]),
            user_id=UUID(payload["sub"]),
            role=str(payload["role"]),
        )
    except ApiError:
        raise
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        raise ApiError(status.HTTP_401_UNAUTHORIZED, "token_malformed") from exc


async def get_tenant_context(
    authorization: Annotated[str | None, Header()] = None,
) -> TenantContext:
    """FastAPI dependency extracting TenantContext strictly from a verified Bearer token."""
    return context_from_header(authorization)


def context_from_header(authorization: str | None) -> TenantContext:
    """Verify an `Authorization: Bearer ...` header value (REST and MCP)."""
    if not authorization or not authorization.startswith("Bearer "):
        raise ApiError(status.HTTP_401_UNAUTHORIZED, "auth_header_missing")
    return verify_bearer_token(authorization.removeprefix("Bearer ").strip())


def require_write_role(ctx: Annotated[TenantContext, Depends(get_tenant_context)]) -> TenantContext:
    """Allow mutations only to the roles in WRITE_ROLES."""
    if ctx.role not in WRITE_ROLES:
        raise ApiError(status.HTTP_403_FORBIDDEN, "role_cannot_write")
    return ctx

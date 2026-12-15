---
name: multi-tenant-security-guard
description: Mandatory security and isolation rules when building or auditing multi-tenant Python (FastAPI + PostgreSQL RLS), Docker sandbox, Tenant LLM Proxy and MCP endpoints.
---

# Multi-Tenant Security Guard (`multi-tenant-security-guard`)

> Hungarian: [`SKILL.hu.md`](SKILL.hu.md)

The Software Factory is a **multi-tenant SaaS** product for external customers, so any cross-tenant data leak or sandbox escape is a critical defect. Use this skill for every change to a data model, API, MCP tool, WebSocket or runner.

## 5 core rules

1. **Database & RLS (`rls-checklist.md`)**:
   - Every business table has an indexed `tenant_id` (`UUID`, `NOT NULL`) column.
   - Every new table must have `ENABLE ROW LEVEL SECURITY` and a `CREATE POLICY` in its Alembic migration.
   - At the start of each request's DB session run `SET LOCAL app.current_tenant_id = :tid`, and keep an explicit `WHERE tenant_id = ...` filter too (defense in depth).
2. **API, WebSocket & MCP endpoints**:
   - `tenant_id` must **always** come from the authenticated JWT/OAuth/API token. **Never** accept a client-sent `tenant_id` override without an authorisation check.
   - WebSocket channels (`ws://.../tenants/{tenant_id}/...`) and Redis Pub/Sub keys always include `tenant_id`.
   - Every new endpoint and MCP tool needs a test that rejects cross-tenant access (`Tenant A` must not reach `Tenant B`'s Work Order, CR or Artifact, even knowing the UUID).
3. **Sandbox & local Git isolation**:
   - Runner containers see only the single `worktree` of their `tenant_id` + `repo_id`; no other repo volumes are mounted.
   - For `git` operations verify path-traversal protection (symlinks must not escape the worktree).
   - Resource limits are mandatory: CPU, RAM, PID limit, run timeout.
4. **Secrets and Tenant LLM Proxy**:
   - Never pass a raw LLM master API key or admin token into sandbox environment variables.
   - The sandbox gets only a one-time, run-bound `Run Token` and talks through the internal LLM Proxy.
5. **Safe URLs and artifacts**:
   - If an artifact or CR stores a link, allow only `http://` or `https://` (no `javascript:`, `data:`, `file:`, to prevent XSS in the React UI).

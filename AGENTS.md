# Software Factory — Agent Guidelines (`AGENTS.md`)

> Language: English is canonical. Hungarian translation: [`AGENTS.hu.md`](AGENTS.hu.md).

This document is mandatory for every AI agent working on this project (the internal sandbox runner, **Antigravity**, **Codex**, **Claude Cowork / Claude Code**).

## 1. System overview

This platform is a **multi-tenant SaaS Software Factory**. It works **only with local/managed Git repositories** and a built-in **Change Request (CR)** flow (no external GitHub/GitLab PRs).

- **Backend**: Python 3.12+, FastAPI (async), SQLAlchemy 2.0 (async), Alembic, Pydantic v2, FastMCP (`/mcp`).
- **Database & queue**: PostgreSQL 16+ (**Row-Level Security on every tenant table!**) + Redis (ARQ/Taskiq worker queue + WebSocket Pub/Sub).
- **Frontend**: TypeScript, React, Vite, API client generated from OpenAPI (`frontend/src/api-client/`).
- **Execution plane**: disposable Docker sandboxes with `git worktree` isolation and a Tenant LLM Proxy.

## 2. Inviolable invariants (never break these)

1. **Multi-tenant isolation**: every new table, query, API endpoint, WebSocket room and MCP tool MUST be bound to `tenant_id`. Never bypass PostgreSQL RLS (`BYPASSRLS`) in business endpoints.
2. **No raw secrets in the sandbox**: runner containers only get a short-lived `Run Token` for the Tenant LLM Proxy and the Work Order API. Admin or master LLM API keys must never enter a container.
3. **Local Git & CR discipline**: never `git push --force` to `main` and never write to `main` directly. Every change goes through a `wo/<order-number>-<slug>` branch and an internal `ChangeRequest`, respecting the `exclusive_branch` lock.
4. **Never fake a green test**: do not delete test assertions, disable lint rules or hide errors. If a check fails, fix the root cause.
5. **Database protection**: never run `DROP DATABASE`, `db reset` or any irreversible deletion without approval. Schema changes only through Alembic migrations.
6. **Independent validation**: the implementing agent must not approve itself. The `merge-confidence` audit runs as a separate agent role, with a different model.

## 3. Development and verification commands

Always run the quick check that matches the area you changed (see `.agents/skills/pre-cr-verification/`):

- **Backend format & lint**: `ruff format --check backend/` and `ruff check backend/`
- **Backend type check**: `mypy backend/app` (run inside `backend/`)
- **Backend targeted tests**: `pytest backend/tests/path/to/test_file.py -q`
- **Frontend lint & types**: `npm --prefix frontend run lint && npm --prefix frontend run typecheck`
- **Frontend tests**: `npm --prefix frontend run test -- <file>`
- **Docs i18n check**: `python scripts/check_i18n.py` (every canonical English doc needs a fresh Hungarian counterpart)
- **OpenAPI client sync**: after an API schema change, regenerate the TS client; never hand-edit generated files.

## 4. Languages (i18n)

- English is the canonical language of code, docs, agent prompts and skills.
- Hungarian is a maintained translation: `X.md` ↔ `X.hu.md`. In YAML, human-facing text has an `i18n.hu` block.
- API errors: raise `ApiError(status, code, **params)` from `app/core/i18n.py`, never a bare `HTTPException(detail="...")`. Every code needs an English and a Hungarian message in `MESSAGES`; the response carries `{"detail", "code"}` localised from `Accept-Language` (English by default).
- When you change a canonical English document, update its Hungarian counterpart in the same change request, or the i18n check fails.

## 5. Available skills (`.agents/skills/`)

Read the relevant `SKILL.md` before starting, depending on the task type:
- Clarifying and planning a draft task: `.agents/skills/work-order-refinement/SKILL.md`
- Writing and refactoring code: `.agents/skills/minimal-clean-change/SKILL.md`
- Database, auth, API or sandbox work: `.agents/skills/multi-tenant-security-guard/SKILL.md`
- Branch, worktree and Change Request handling: `.agents/skills/local-git-cr-workflow/SKILL.md`
- Pre-submission verification: `.agents/skills/pre-cr-verification/SKILL.md`
- Independent audit of a Change Request: `.agents/skills/merge-confidence-audit/SKILL.md`
- IDE (Codex / Cowork / Antigravity) ↔ Factory MCP collaboration: `.agents/skills/mcp-ide-bridge/SKILL.md`
- Reviewing test quality: `.agents/skills/test-quality-audit/SKILL.md`

# Szoftvergyár / Software Factory

> English (canonical) · [Magyar](README.hu.md)

A bilingual (EN/HU), multi-tenant **software factory**: agents plan, implement, verify and audit changes in an isolated, human-gated pipeline.

**Stack:** Python (FastAPI + PostgreSQL RLS) · React · local Git + internal Change Requests · MCP for IDEs (Antigravity, Codex, Claude Cowork).

## Layout

- [`AGENTS.md`](AGENTS.md) — universal entry point for every coding agent and IDE (invariants, commands, prohibitions).
- [`CLAUDE.md`](CLAUDE.md) — Claude Code / Cowork pointer to `AGENTS.md` and MCP usage.
- [`.mcp.json`](.mcp.json) — standard MCP configuration (remote Streamable HTTP; there is no local bridge package yet).
- `.factory/` — declarative control of the factory:
  - `pipeline.yaml` — the 4-stage production line (`intake` → `implement` → `verify` → `done`), lock rules and model assignment.
  - `agents/` — YAML definitions of the specialised agent roles (triage, implementer, fixer, independent auditor, CR reviewer, sentinel).
  - `schemas/` — JSON Schemas that validate the pipeline and agents.
- `.agents/skills/` — open-standard (`SKILL.md`) skills loaded by sandbox runners and IDEs:
  `work-order-refinement`, `minimal-clean-change`, `multi-tenant-security-guard`, `local-git-cr-workflow`, `pre-cr-verification`, `merge-confidence-audit`, `mcp-ide-bridge`, `test-quality-audit`.
- `frontend/` — React + Vite + TypeScript UI; English/Hungarian via i18next (`src/i18n/locales/`), typed API client generated from the backend OpenAPI schema (`npm run api:generate`).
- `backend/` — control plane (FastAPI, SQLAlchemy, Alembic with RLS, FastMCP).
- `scripts/` — tooling (`check_i18n.py`).

## Models

One provider (Anthropic), three roles. The auditor model must differ from the implementer model (enforced by the pipeline loader).

| Role | Model |
| --- | --- |
| planner | `claude-sonnet-5-5` |
| implementer | `claude-opus-5-5` |
| auditor | `claude-fable-5-2` |

## License

Apache License 2.0, see [`LICENSE`](LICENSE).

## Languages

English is canonical. Every `X.md` has a Hungarian `X.hu.md`; YAML human-facing text has an `i18n.hu` block. `python scripts/check_i18n.py` verifies this.

## Quick start

Run the stack with Docker (the API starts only with a `FACTORY_SECRET_KEY` of 32+ characters):

```powershell
cp .env.example .env            # then set FACTORY_SECRET_KEY
docker compose up -d --build    # postgres, redis, migrations, API on 127.0.0.1:8000
docker compose run --rm migrate python -m app.cli create-tenant acme "Acme"
docker compose exec api python -m app.cli create-token <tenant-id>
```

The API connects as `factory_app`, a role that Row-Level Security applies to, and refuses to start with a superuser. Schema changes run as the owner (`python -m app.cli migrate`).

### Roles and the merge gate

Tokens carry one role: `owner`, `admin`, `developer` (people), `ide`, `agent`, `runner` (automation), `auditor` (records audit reports only) or `viewer`.

A Change Request is merged only when all of these hold:

- the source branch is `wo/<order-number>-<slug>` and has not moved since submission;
- an `auditor` token recorded a non-blocking report for that head (`POST /api/v1/change-requests/{id}/audit`, format in the `merge-confidence-audit` rubric);
- the branch adds nothing outside the audited `base_sha..head_sha` range;
- an `owner`, `admin` or `developer` who never submitted it calls the merge. A single-person setup needs a second user token. The author's branch lock is released by the merge; a lock held by anyone else blocks it.

There is no automatic auditor yet: something outside the factory has to post the report.

### MCP

The endpoint is `http://127.0.0.1:8000/mcp` (Streamable HTTP). Set `FACTORY_API_TOKEN` for [`.mcp.json`](.mcp.json); the token travels in the `Authorization` header only. Under another host name, set `FACTORY_MCP_ALLOWED_HOSTS`.

Frontend and tests:

```powershell
cd frontend
npm install
npm run dev                     # UI on :5173, proxies /api to :8000
npm run lint; npm run typecheck; npm test -- --run

cd ../backend
python -m pip install -e ".[dev]"
python -m pytest -q             # PostgreSQL tests run when FACTORY_TEST_ADMIN_DATABASE_URL is set
```

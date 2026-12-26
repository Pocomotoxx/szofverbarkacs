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

```powershell
cp .env.example .env            # then set FACTORY_SECRET_KEY (32+ chars)
docker compose up -d postgres redis
cd backend
python -m pip install -e ".[dev]"
python -m pytest -q
$env:FACTORY_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
uvicorn app.main:app --reload   # API on :8000

cd ../frontend
npm install
npm run dev                     # UI on :5173, proxies /api to :8000
npm run lint; npm run typecheck; npm test -- --run
```

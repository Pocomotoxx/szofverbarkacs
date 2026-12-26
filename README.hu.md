# Szoftvergyár / Software Factory

> [English (kanonikus)](README.md) · Magyar

Kétnyelvű (EN/HU), multi-tenant **szoftvergyár**: az agentek egy izolált, emberi kapukkal védett gyártósoron tervezik, valósítják meg, ellenőrzik és auditálják a változtatásokat.

**Stack:** Python (FastAPI + PostgreSQL RLS) · React · lokális Git + belső Change Request · MCP az IDE-khez (Antigravity, Codex, Claude Cowork).

## Struktúra

- [`AGENTS.hu.md`](AGENTS.hu.md) — univerzális belépési pont minden coding agent és IDE számára (invariánsok, parancsok, tiltások).
- [`CLAUDE.hu.md`](CLAUDE.hu.md) — Claude Code / Cowork mutató az `AGENTS.md`-re és az MCP használatra.
- [`.mcp.json`](.mcp.json) — szabványos MCP konfiguráció (Remote Streamable HTTP; helyi híd-csomag még nincs).
- `.factory/` — a szoftvergyár deklaratív vezérlése:
  - `pipeline.yaml` — a 4 fázisú gyártósor (`intake` → `implement` → `verify` → `done`), lock-szabályok és modell-hozzárendelés.
  - `agents/` — a specializált agent szerepkörök YAML definíciói (triage, implementer, fixer, független auditor, CR reviewer, sentinel).
  - `schemas/` — a pipeline-t és az agenteket validáló JSON sémák.
- `.agents/skills/` — nyílt szabványú (`SKILL.md`) készségek, amelyeket a sandbox runnerek és az IDE-k töltenek be:
  `work-order-refinement`, `minimal-clean-change`, `multi-tenant-security-guard`, `local-git-cr-workflow`, `pre-cr-verification`, `merge-confidence-audit`, `mcp-ide-bridge`, `test-quality-audit`.
- `frontend/` — React + Vite + TypeScript felület; angol/magyar nyelv i18next-tel (`src/i18n/locales/`), a backend OpenAPI sémájából generált típusos API-kliens (`npm run api:generate`).
- `backend/` — control plane (FastAPI, SQLAlchemy, Alembic RLS-sel, FastMCP).
- `scripts/` — eszközök (`check_i18n.py`).

## Modellek

Egy szolgáltató (Anthropic), három szerepkör. Az auditor modellje kötelezően eltér az implementerétől (ezt a pipeline loader kikényszeríti).

| Szerepkör | Modell |
| --- | --- |
| planner | `claude-sonnet-5-5` |
| implementer | `claude-opus-5-5` |
| auditor | `claude-fable-5-2` |

## Licenc

Apache License 2.0, lásd a [`LICENSE`](LICENSE) fájlt.

## Nyelvek

A kanonikus nyelv az angol. Minden `X.md`-hez tartozik magyar `X.hu.md`; a YAML emberi szövegeihez `i18n.hu` blokk. A `python scripts/check_i18n.py` ezt ellenőrzi.

## Gyors indítás

```powershell
cp .env.example .env            # majd állítsd be a FACTORY_SECRET_KEY-t (32+ karakter)
docker compose up -d postgres redis
cd backend
python -m pip install -e ".[dev]"
python -m pytest -q
$env:FACTORY_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
uvicorn app.main:app --reload   # API a :8000-n

cd ../frontend
npm install
npm run dev                     # UI a :5173-on, az /api-t a :8000-re proxyzza
npm run lint; npm run typecheck; npm test -- --run
```

<!-- i18n-source-sha256: f7838fa4fb9899b4 -->

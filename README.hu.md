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

A teljes rendszer Dockerrel indítható (az API csak 32+ karakteres `FACTORY_SECRET_KEY`-jel indul el):

```powershell
cp .env.example .env            # majd állítsd be a FACTORY_SECRET_KEY-t
docker compose up -d --build    # postgres, redis, migrációk, API a 127.0.0.1:8000-en
docker compose run --rm migrate python -m app.cli create-tenant acme "Acme"
docker compose exec api python -m app.cli create-token <tenant-id>
```

Az API `factory_app` néven csatlakozik, amelyre érvényes a Row-Level Security, és szuperfelhasználóval el sem indul. A sémamódosítás a tulajdonos szerepkörrel fut (`python -m app.cli migrate`).

### Szerepkörök és a merge-kapu

Egy token egy szerepkört hordoz: `owner`, `admin`, `developer` (emberek), `ide`, `agent`, `runner` (automatizmusok), `auditor` (csak auditjelentést rögzít) vagy `viewer`.

A Change Request csak akkor egyesíthető, ha mindez teljesül:

- a forráság `wo/<munkarend-szám>-<slug>` alakú, és a beadás óta nem mozdult el;
- egy `auditor` token nem blokkoló jelentést rögzített ahhoz a headhez (`POST /api/v1/change-requests/{id}/audit`, a formátum a `merge-confidence-audit` rubrikában);
- az ág nem hoz semmit az auditált `base_sha..head_sha` tartományon kívülről;
- olyan `owner`, `admin` vagy `developer` hívja a merge-öt, aki sosem adta be. Egyszemélyes használatnál kell egy második felhasználói token. A beadó ágzárát a merge feloldja; másvalaki zárja megakadályozza.

Automatikus auditor még nincs: a jelentést a gyáron kívülről kell beküldeni.

### MCP

A végpont: `http://127.0.0.1:8000/mcp` (Streamable HTTP). A [`.mcp.json`](.mcp.json) a `FACTORY_API_TOKEN` változót használja; a token csak az `Authorization` fejlécben utazik. Más gépnév esetén állítsd be a `FACTORY_MCP_ALLOWED_HOSTS` változót.

Frontend és tesztek:

```powershell
cd frontend
npm install
npm run dev                     # UI a :5173-on, az /api-t a :8000-re proxyzza
npm run lint; npm run typecheck; npm test -- --run

cd ../backend
python -m pip install -e ".[dev]"
python -m pytest -q             # a PostgreSQL-tesztek FACTORY_TEST_ADMIN_DATABASE_URL megadásakor futnak
```

<!-- i18n-source-sha256: 957b98fe577e479f -->

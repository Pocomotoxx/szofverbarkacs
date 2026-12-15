# Szoftvergyár — Agent Irányelvek (`AGENTS.hu.md`)

> Nyelv: a kanonikus változat az angol ([`AGENTS.md`](AGENTS.md)); ez a magyar fordítás.

Ez a dokumentum minden, a projekten dolgozó AI agent (belső sandbox runner, **Antigravity**, **Codex**, **Claude Cowork / Claude Code**) számára kötelező alapelv.

## 1. Rendszer-áttekintés

Ez a platform egy **Multi-tenant SaaS Szoftvergyár**, amely **kizárólag lokális/menedzselt Git repókkal** és beépített **Change Request (CR)** folyamattal működik (külső GitHub/GitLab PR-ok nélkül).

- **Backend**: Python 3.12+, FastAPI (async), SQLAlchemy 2.0 (async), Alembic, Pydantic v2, FastMCP (`/mcp`).
- **Adatbázis & Queue**: PostgreSQL 16+ (**Row-Level Security minden bérlői táblán!**) + Redis (ARQ/Taskiq worker queue + WebSocket Pub/Sub).
- **Frontend**: TypeScript, React, Vite, OpenAPI-ból generált API kliens (`frontend/src/api-client/`).
- **Execution Plane**: Eldobható Docker sandboxok `git worktree` izolációval és Tenant LLM Proxy-val.

## 2. Sérthetetlen Invariánsok (Soha ne szegd meg!)

1. **Multi-tenant izoláció**: Minden új tábla, lekérdezés, API végpont, WebSocket szoba és MCP tool kötelezően `tenant_id`-hoz kötött. Soha ne kerüld meg a PostgreSQL RLS-t (`BYPASSRLS`) üzleti végpontokban.
2. **Nincs nyers secret a sandboxban**: A futtató konténerek csak rövid életű `Run Token`-t kapnak a Tenant LLM Proxy és a Work Order API felé — admin vagy master LLM API-kulcsok nem kerülhetnek a konténerbe.
3. **Lokális Git & CR fegyelem**: Soha ne végezz `git push --force`-ot a `main` ágra, és ne írj közvetlenül a `main`-re. Minden változás `wo/<order-number>-<slug>` branch-en és belső `ChangeRequest`-en keresztül történik, tiszteletben tartva az `exclusive_branch` lockot.
4. **Ne hamisíts zöld tesztet**: Tilos teszt-asszerciók törlése, linter szabályok kikapcsolása vagy a hibák elhallgatása. Ha egy ellenőrzés hibát jelez, a kiváltó okot javítsd.
5. **Adatbázis védelem**: Soha ne futtass `DROP DATABASE`, `db reset` vagy visszafordíthatatlan törlést jóváhagyás nélkül. Új sémamódosítás csak Alembic migráción keresztül történhet.
6. **Független validáció**: Az implementáló agent ne saját magát hagyja jóvá; a `merge-confidence` auditot külön agent szerepkör (lehetőleg eltérő modell) futtatja.

## 3. Fejlesztői és Ellenőrző Parancsok

Futtass mindig a módosított területhez illeszkedő gyors ellenőrzést (lásd `.agents/skills/pre-cr-verification/`):

- **Backend formázás & lint**: `ruff format --check backend/` és `ruff check backend/`
- **Backend típusellenőrzés**: `mypy backend/app` (a `backend/` mappában futtasd)
- **Backend célzott tesztek**: `pytest backend/tests/path/to/test_file.py -q`
- **Frontend lint & típus & build**: `npm --prefix frontend run lint && npm --prefix frontend run typecheck`
- **Frontend tesztek**: `npm --prefix frontend run test -- <file>`
- **Dokumentáció i18n ellenőrzés**: `python scripts/check_i18n.py` (minden kanonikus angol dokumentumnak friss magyar párja kell)
- **OpenAPI kliens szinkron**: API séma változása után regeneráld a TS klienst, ne kézzel szerkeszd a generált fájlokat.

## 4. Nyelvek (i18n)

- A kód, a dokumentáció, az agent promptok és a skillek kanonikus nyelve az angol.
- A magyar karbantartott fordítás: `X.md` ↔ `X.hu.md`. YAML-ban az emberi szövegekhez `i18n.hu` blokk tartozik.
- API-hibák: az `app/core/i18n.py`-ban lévő `ApiError(status, code, **params)`-t dobd, soha ne csupasz `HTTPException(detail="...")`-t. Minden kódhoz kell angol és magyar üzenet a `MESSAGES`-ben; a válasz `{"detail", "code"}` alakú, az `Accept-Language` alapján lokalizálva (alapértelmezés: angol).
- Ha módosítasz egy kanonikus angol dokumentumot, ugyanabban a Change Requestben frissítsd a magyar párját is, különben az i18n ellenőrzés elbukik.

## 5. Elérhető Skillek (`.agents/skills/`)

Feladat típusától függően olvasd be a releváns `SKILL.md`-t munkakezdés előtt:
- Draft feladat tisztázása és tervezése: `.agents/skills/work-order-refinement/SKILL.md`
- Kódírás és refaktorálás: `.agents/skills/minimal-clean-change/SKILL.md`
- Adatbázis, auth, API vagy sandbox munka: `.agents/skills/multi-tenant-security-guard/SKILL.md`
- Branch, worktree és Change Request kezelés: `.agents/skills/local-git-cr-workflow/SKILL.md`
- Beküldés előtti ellenőrzés: `.agents/skills/pre-cr-verification/SKILL.md`
- Change Request független auditálása: `.agents/skills/merge-confidence-audit/SKILL.md`
- IDE (Codex / Cowork / Antigravity) ↔ Gyár MCP együttműködés: `.agents/skills/mcp-ide-bridge/SKILL.md`
- Tesztek minőségi felülvizsgálata: `.agents/skills/test-quality-audit/SKILL.md`

<!-- i18n-source-sha256: 6f252a06cf2a2bb2 -->

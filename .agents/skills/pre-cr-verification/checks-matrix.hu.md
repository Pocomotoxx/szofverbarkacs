# Útvonal → Gyors Ellenőrzés Mátrix

Futtass minden olyan sort, amelyhez a `git diff --name-only main...HEAD` fájlja illeszkedik. Vond össze az ismétlődő parancsokat, és hagyd ki azokat a sorokat, amelyek területe nem változott.

## Érintett útvonalak (sorrendben)

| Módosított útvonal | Parancsok (sorrendben) |
| :--- | :--- |
| `backend/app/**/*.py` (nem generált) | `ruff format backend/` → `ruff check backend/` → `mypy backend/app` → `ruff format --check backend/` → érintett `pytest` |
| `backend/alembic/versions/*.py` | `ruff check backend/alembic` → RLS policy ellenőrzés (`multi-tenant-security-guard/rls-checklist.md`) → célzott migrációs `pytest` |
| `backend/app/schemas/*.py` vagy `backend/app/api/**/*.py` | Backend köteg + OpenAPI séma export & TS kliens újragenerálás + `npm --prefix frontend run typecheck` |
| `frontend/src/**/*.{ts,tsx}` (nem `api-client/`) | `npm --prefix frontend run format` → `npm --prefix frontend run lint` → `npm --prefix frontend run typecheck` → érintett `vitest` |
| `.factory/**/*.yaml` | `pytest backend/tests/test_pipeline_loader.py -q` (séma-validáció a `.factory/schemas/` alapján) |
| `**/*.md`, `.agents/**` | `python scripts/check_i18n.py` + link- és kereszthivatkozás-ellenőrzés |

## Kihagyandó Lista (A `verify` fázis `sandbox-test-runner` feladata)

Ne futtasd manuálisan az implementáló körben, hacsak nem kérik külön:
- Teljes `pytest backend/tests` (ha 60 mp felett van)
- Teljes `npm --prefix frontend run test` vagy Playwright E2E suite
- Teljes produkciós Docker image build (`runner-image/Dockerfile`)

## Ajánlott parancscsomagok

**Csak Python Backend módosítás:**
```bash
ruff format backend/
ruff check backend/
mypy backend/app
ruff format --check backend/
pytest backend/tests/<erintett_modul> -q
```

**Csak React Frontend módosítás:**
```bash
npm --prefix frontend run format
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run test -- --run <erintett_teszt>
```

**Megjegyzések:**
- Tilos a `frontend/src/api-client/` mappát kézzel szerkeszteni.
- Tilos az ESLint/Ruff szabályok vagy baseline-ok fellazítása; a kiváltó okot javítsd.

<!-- i18n-source-sha256: 50f457d0d1fc8bf6 -->

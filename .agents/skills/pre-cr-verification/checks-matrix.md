# Path → Quick Check Matrix

> Hungarian: [`checks-matrix.hu.md`](checks-matrix.hu.md)

Run every row that a file from `git diff --name-only main...HEAD` matches. Merge duplicate commands and skip rows whose area did not change.

## Touched paths (in order)

| Changed path | Commands (in order) |
| :--- | :--- |
| `backend/app/**/*.py` (non-generated) | `ruff format backend/` → `ruff check backend/` → `mypy backend/app` → `ruff format --check backend/` → affected `pytest` |
| `backend/alembic/versions/*.py` | `ruff check backend/alembic` → RLS policy check (`multi-tenant-security-guard/rls-checklist.md`) → targeted migration `pytest` |
| `backend/app/schemas/*.py` or `backend/app/api/**/*.py` | Backend bundle + OpenAPI schema export & TS client regeneration + `npm --prefix frontend run typecheck` |
| `frontend/src/**/*.{ts,tsx}` (not `api-client/`) | `npm --prefix frontend run format` → `npm --prefix frontend run lint` → `npm --prefix frontend run typecheck` → affected `vitest` |
| `.factory/**/*.yaml` | `pytest backend/tests/test_pipeline_loader.py -q` (schema validation against `.factory/schemas/`) |
| `**/*.md`, `.agents/**` | `python scripts/check_i18n.py` + link/cross-reference check |

## Skip list (the `verify` stage's `sandbox-test-runner` does these)

Do not run manually in the implementing round unless asked:
- The full `pytest backend/tests` (if it exceeds 60 s)
- The full `npm --prefix frontend run test` or Playwright E2E suite
- A full production Docker image build

## Recommended command bundles

**Python backend only:**
```bash
ruff format backend/
ruff check backend/
mypy backend/app
ruff format --check backend/
pytest backend/tests/<affected_module> -q
```

**React frontend only:**
```bash
npm --prefix frontend run format
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run test -- --run <affected_test>
```

**Notes:**
- Never hand-edit `frontend/src/api-client/`.
- Never loosen ESLint/Ruff rules or baselines; fix the root cause.

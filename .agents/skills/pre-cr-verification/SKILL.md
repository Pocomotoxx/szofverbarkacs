---
name: pre-cr-verification
description: Fast pre-Change-Request quality and correctness review - diff analysis, reuse check, path-based quick checks (lint, typecheck, targeted tests) and a structured report.
---

# Pre-CR Review and Verification (`pre-cr-verification`)

> Hungarian: [`SKILL.hu.md`](SKILL.hu.md)

Review the current diff for correctness, reuse and multi-tenant compliance, then run **only** the quick checks for the touched paths ([`checks-matrix.md`](checks-matrix.md)). The goal is to catch every formatting, lint, type and obvious regression error before submitting the `ChangeRequest`, without waiting for slow full suites.

## Workflow

```text
Pre-CR Review:
- [ ] 1. Scope the diff (`git status`, `git diff --name-only main...HEAD`)
- [ ] 2. Review code against the Review Bar (correctness, reuse, RLS)
- [ ] 3. Map touched paths to quick commands (checks-matrix.md)
- [ ] 4. Run formatting, then quick checks
- [ ] 5. Fix and re-run (until green or a real blocker)
- [ ] 6. Write the structured report
```

## Review Bar (what must be caught)

- **Critical (blocks submission)**:
  - Wrong or missing business behaviour, unhandled edge cases, inconsistent callers.
  - Missing `tenant_id` filter, RLS policy or cross-tenant negative test on a new table/endpoint/MCP tool.
  - Hand-edited generated files (`frontend/src/api-client/`): always regenerate from the FastAPI/Pydantic OpenAPI schema.
  - Hand-written SQL file instead of an Alembic migration.
  - Lint/type/test bypasses (`# noqa`, `eslint-disable`, unexplained `# type: ignore`, deleted assertion).
- **Suggestion (fix if cheap; not blocking)**:
  - Duplicate helper: first search `backend/app/services/`, `backend/app/core/`, `frontend/src/components/` and `frontend/src/hooks/` for an existing solution.
  - Overlong functions, weak names (`minimal-clean-change`).

## Time limit and fixing rule
- Follow the order in [`checks-matrix.md`](checks-matrix.md): format first, then lint/typecheck, then targeted tests.
- If a test run takes **longer than 60 seconds**, stop it, narrow the scope to the touched module, and leave the full suite to the `verify` stage's `sandbox-test-runner`.

## Structured report format

```markdown
## Review
### Critical
- ... (or "None")
### Suggestions
- ... (or "None")

## Checks
| Command | Result |
| --- | --- |
| `ruff check backend/` | pass / fail / skipped (reason) |

## Blockers
- ... (or "None")
```

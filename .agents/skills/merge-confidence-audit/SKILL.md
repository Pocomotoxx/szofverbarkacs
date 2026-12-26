---
name: merge-confidence-audit
description: Independent Change Request diff audit by a different model along 5 dimensions (Correctness, Tenant Security, Performance, Reversibility, Scope) with strict evidence-based judgement.
---

# Merge Confidence Audit (`merge-confidence-audit`)

> Hungarian: [`SKILL.hu.md`](SKILL.hu.md)

As an independent auditor you assess the Change Request (`base_sha..head_sha`) before the human merge decision. Never modify code in this role, and **never claim a defect without direct evidence in the diff, the codebase or the sandbox log**.

## Workflow

1. **Pin the revision and load context**:
   - Record the audited `head_sha`; tie every result to this SHA only.
   - Read the Work Order description, `PLAN.md`, the full `git diff base_sha..head_sha`, and the affected callers in the repo (do not look at changed lines in isolation).
   - Fetch the full `sandbox-test-runner` log and the newly written tests.
2. **Five-dimension assessment (`audit-rubric.md`)**:
   - **Correctness**: logic errors, unhandled edge cases, race conditions, inconsistent callers.
   - **Tenant Security**: `tenant_id` filtering on every table/query/endpoint/MCP tool, PostgreSQL RLS policy (`ENABLE` + `FORCE`), secret leakage, URL/path-traversal protection.
   - **Performance**: N+1 SQL queries, blocking sync I/O in the async FastAPI loop, missing `tenant_id`-prefixed indexes.
   - **Reversibility**: can the change and the Alembic migration be rolled back without data loss; broken backward compatibility or missing schema consistency.
   - **Scope Adherence**: does it only do what the Work Order asks; no quietly weakened assertions, disabled linters or hand-edited generated `api-client`.
3. **Check the test evidence (`test-quality-audit`)**:
   - Verify that negative controls (e.g. rejecting cross-tenant access) fail because of the **real security gate**, not an incidental validation error.
4. **Publish the output**:
   - If any required input (diff or test report) is missing, **do not** give a `high` rating from partial evidence. Report the gap (`low` / blocker).
   - Publish the `merge_confidence` JSON report per `audit-rubric.md` (including `head_sha`) and a concise summary.
   - Record the report with `POST /api/v1/change-requests/{id}/audit` using an `auditor` token. Without it the Change Request cannot be merged.

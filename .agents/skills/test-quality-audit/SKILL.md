---
name: test-quality-audit
description: Three-mode test-quality gate and audit - authoring gate for new tests, junk-pattern detection, retention bar and evidence-based deletion.
---

# Test Quality Audit (`test-quality-audit`)

> Hungarian: [`SKILL.hu.md`](SKILL.hu.md)

Use this skill when writing new tests (**Authoring Gate**), auditing a Change Request (**Audit Mode**) and during the scheduled `intake-sentinel` run (**Sweep Mode**). The goal is high confidence value, not a larger test count or blind deletion.

## 1. Authoring Gate (mandatory before adding a test)

Answer all 4 questions first. If any has no answer, do not add the test:
1. Which observable behaviour, security invariant (e.g. RLS) or independent contract does the test protect?
2. What real regression would make it fail?
3. Why would existing coverage at the strongest layer boundary not catch the same thing? (Prefer extending an existing `@pytest.mark.parametrize` or `it.each` table.)
4. Does it need a production helper export, flag or injection hook that no real caller uses? If so, move the test to the real boundary.

A bug-fix regression test **must provably fail** on the pre-fix code for the expected reason and pass after the fix.

## 2. Junk patterns (forbidden in new tests, look for them in audits)

- **No-assertion** "just run it" coverage probes.
- **Self-comparisons** and identity mirrors (the function under test produces its own expected value).
- **Source, import or string-grep tests** instead of behaviour tests.
- **Over-mocked database / RLS**: tests that mock the SQLAlchemy session or bypass the RLS policy instead of using a real PostgreSQL session context (`app.current_tenant_id`).
- **Over-mocked `GitService`**: `subprocess.run` mocks instead of a real temporary `git init` repo and worktree.
- **Negative control that passes for the wrong reason**: e.g. an authorisation test returns `403`/`422` because an earlier validation error fired, not the RLS/RBAC gate.
- **Over-coupled to implementation**: fails on a behaviour-preserving refactor because it pins internal call order or a private function.
- **Test-only production gates / dead code**: exports or bypass flags whose only caller is a test.
- **Flaky timing**: `time.sleep(...)` or non-deterministic waits instead of `asyncio.Event` / deadline polling.
- **Misleading name or fixture**: the name promises more (e.g. "rejects other tenant") than the input actually checks.

## 3. Retention bar (never delete blindly)

Keep a test if it independently guards a public API/OpenAPI contract, a JSON schema (`.factory/schemas/`), an Alembic migration, a PostgreSQL RLS policy, lock ordering, token/cost accounting or a reproducible regression.
- If an existing test fails on `main`: treat it as a possible product bug, reproduce it and fix the owning code. Never delete the test to get a green build.

## 4. Evidence requirement (before audit and deletion)

For every test marked for deletion or rewrite, document:
- the exact test name and `file:line`,
- which real defect it can (or cannot) catch,
- whether any non-test caller uses the affected production code,
- which stronger boundary test replaces it,
- a focused verification command (`pytest ...` / `vitest ...`).

# PLAN.md Template (Two-Level Format)

> Hungarian: [`plan-template.hu.md`](plan-template.hu.md)

`PLAN.md` serves two separate audiences:
1. **Spec Summary** — for the product/operations human (it must **not** mention file names, types, tests or CLI commands).
2. **Build Spec** — for the implementing agent / IDE (do not repeat the Spec Summary).

```markdown
# <Desired outcome in at most 8 words>

<One untitled paragraph about the goal. Short sentences, no "I think".>

## Problem
<The current gap or defect from the user's/system's point of view.>

## Proposed outcome
<What visibly and measurably changes after implementation.>

## Constraints
<What must NOT be changed or extended.>

<!-- Optional: ## Diagram (only if a single Mermaid diagram clarifies the UI or data flow) -->

## Scope
- **In scope**: <exactly what is included>
- **Out of scope**: <exactly what is excluded>

## Approach
1. <In order, naming file paths / existing modules: e.g. Alembic migration + RLS policy>
2. <Backend service / FastAPI router / MCP tool change>
3. <Regenerate the OpenAPI client and update the frontend component>
4. <Add targeted tests and a cross-tenant negative control>

## Acceptance
- [ ] <Verifiable functional and multi-tenant expectation>
- [ ] Commands:
  - `pytest backend/tests/... -q`
  - `ruff format --check backend/ && ruff check backend/ && mypy backend/app`
  - `npm --prefix frontend run lint && npm --prefix frontend run typecheck`

<!-- The ## Risks section may be omitted only if all three scores are 3. -->
## Risks
- <If Clarity == 2: what is still uncertain and why.>
- <If Complexity/Verifiability < 3: where human decision/review is needed, or the suggested narrower scope.>
```

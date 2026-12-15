# Work Order Scoring Rubric (1–3 scale)

> Hungarian: [`scoring-rubric.hu.md`](scoring-rubric.hu.md)

Each sub-score is an integer from `1` to `3` (`3` = good, `2` = partial, `1` = blocking).

## 1. Clarity
How unambiguous the goal, scope and definition of done are (not the same as whether the agent can do it; that is Complexity).
- **3**: Goal, scope and done-criteria are decided. The plan refers to real files and behaviour; no open choice.
- **2**: The goal is clear but 1–2 choices are open (scope boundary, error behaviour or permission rule). Write a first-draft `PLAN.md` and ask for clarification.
- **1**: It is unclear what must change. **Do not write `PLAN.md`**; publish only the scores and clarifying questions.

## 2. Complexity (single-run feasibility)
Judge from the codebase whether it fits one 25-minute sandbox run without steering:
- **3**: Well-bounded change, an existing pattern exists in the repo, few layers touched.
- **2**: Fits one run but touches several layers (e.g. Alembic RLS migration + FastAPI + React UI), or a taste/product decision is borderline.
- **1**: Too big for one run, needs unwritten context, or is high-risk/irreversible (auth, RLS rework, billing) without a human approval step.

### Calibration
- Start at `3` for a bounded task with an existing pattern; lower it only for a concrete reason found in the code.
- Count touched seams, not description length.
- If `Complexity == 1`, be direct: name the narrower scope for this Work Order and ask for approval (do not split into new Work Orders on your own authority).

## 3. Verifiability
Can the sandbox automatically prove the change meets the acceptance criteria:
- **3**: Tests runnable in the sandbox (`pytest`, `vitest`, `ruff`, `mypy`) cover all acceptance criteria.
- **2**: Existing/writable tests cover it only partly; name exactly what needs human verification.
- **1**: No available check for the essential behaviour.

*(Note: a missing existing test alone does not lower the score if the implementing agent can write and run it in the sandbox.)*

## Score-raising moves
- Cut the risky, unrequested side feature from scope.
- Turn an open decision into an explicit spec decision.
- For a bug fix, require a reproducing failing test as the first step.
- Put the risky step behind a human gate and keep the rest for the agent.

## Score summary rules
- For each dimension write **one sentence, at most 14 words**, naming the single deciding fact.
- Do not chain lists, repeat the number, or mix dimensions (Clarity = missing decision; Complexity = size/risk; Verifiability = proof).

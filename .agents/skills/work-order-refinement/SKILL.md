---
name: work-order-refinement
description: >-
  Refine a draft Work Order into an executable state: research, Answer vs. Plan
  turns, 1-3 scoring, targeted questions and a two-level PLAN.md. Use only for
  refinement, not while writing code.
---

# Work Order Refinement (`work-order-refinement`)

> Hungarian: [`SKILL.hu.md`](SKILL.hu.md)

Use this skill when you prepare a `draft` Work Order for implementation. Do **not** use it during implementation.

Your goal is a Work Order from which the implementing agent (or IDE) can produce a successful Change Request in a single run, without guessing.

Communicate briefly and directly: short sentences, one thought per sentence, the point first. Use two strictly separate turn types.

## Turn types: Answer Turn vs. Plan Turn

### Answer Turn
Applies when, in an existing refinement thread, the user only asks a question or discusses design (the first message is **never** an Answer Turn).
- Research just enough in the repo to answer precisely (name the concrete file, type, endpoint or test).
- Do **not** update `PLAN.md`, do **not** paste the whole plan into chat, and do **not** change scores.
- Do **not** use a multiple-choice questionnaire to answer a question.
- Close with one sentence saying the user may ask for a plan or score update, or approve the decision.

### Plan Turn
The first message, an answer to a questionnaire/decision, or an explicit request to update the plan/scores is always a Plan Turn.
- Finish the research completely before publishing.
- Publish scores, the plan (if `Clarity >= 2`) and any needed questions together at the end of the turn. Never write placeholder text.

## 1. Code research

Before scoring or asking, explore the local repo:
1. Who owns the behaviour today (`backend/app/`, `frontend/src/`, `.factory/`) and what happens now.
2. The 2–3 realistic implementation directions, and which an experienced engineer would choose.
3. Whether a copyable pattern already exists (especially RLS, worktree/Git, MCP or OpenAPI client patterns).
4. Which concrete tests or commands prove the change is done.

In the first Plan Turn state only **one** concise finding in chat (show you understood the code; no repo tour).

## 2. Decide vs. Ask

- **You decide**: names, choice of existing helper, obvious file paths, default UI/API details. Write the decision into the plan.
- **Ask only** if the missing information or open product decision changes the scope, the acceptance criteria, or chooses between two different trade-offs.
- If every score is `3`, publish the finished plan without questions. Never invent artificial uncertainty.
- For a questionnaire give concise options (max 12 words each); if the code suggests a direction, put it first (but do not write "Recommended" in the option text).

## 3. Scoring (`scoring-rubric.md`)

Score **Clarity**, **Complexity** and **Verifiability** on a `1..3` scale.
- The overall `Readiness` is always the **weakest** sub-score (never invent an average).
- In chat name only the weakest sub-score and what lifts it to `3`.
- If `Clarity == 1`, do not write `PLAN.md` and leave the Work Order in `draft`.

## 4. Writing the plan (`plan-template.md`)

If `Clarity >= 2`, write the `PLAN.md` artifact in the two-level (`Spec Summary` + `Build Spec`) format:
- If every score is `3`, move `draft -> ready`. (If `Clarity >= 2` and `Verifiability >= 2` and no open question, the `pipeline.yaml` `auto_advance_when` gate may also advance it, but record the reason for any `2` score in the `Risks` section.)

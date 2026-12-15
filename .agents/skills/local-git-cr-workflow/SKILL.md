---
name: local-git-cr-workflow
description: Local Git worktree, branch naming, 7-rule Chris Beams / Tim Pope commit discipline, identity checks, conflict resolution and internal Change Request (CR) handling without external PRs.
---

# Local Git & Change Request Workflow

> Hungarian: [`SKILL.hu.md`](SKILL.hu.md)

This factory does **not** use external GitHub/GitLab pull requests. Every code change goes through local/managed Git repositories, an isolated `git worktree` and the platform's internal **Change Request (CR)** system.

## 1. Branch, worktree and lock discipline
- Branch name: `wo/<work-order-number>-<short-slug>` (e.g. `wo/42-tenant-rls-fix`).
- Never work or commit directly on `main`.
- Before writing, check the `exclusive_branch` lock and the target `head_sha`. If an IDE holds the lock (`claim_work_order`), stop without changing anything.

## 2. Commit messages — the 7 rules
Write history that future engineers can follow. The diff shows *what*; the message explains *why*.

1. Separate subject from body with a blank line.
2. Subject max **50 characters** (72 hard limit): Conventional Commits prefix (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`) plus a Work Order reference or short summary.
3. Capitalise after the prefix (`feat: Enforce tenant RLS on work orders`).
4. No period at the end of the subject.
5. Imperative mood (*"If applied, this commit will…"*): `Add`, `Fix`, `Remove`, not `Added`, `Fixed`.
6. Wrap the body at 72 characters.
7. In the body give motivation, previous behaviour, trade-offs and non-obvious side effects. Do not list file-by-file what the diff already shows.

### Check identity and content before submitting
```bash
git show -s --format='Author: %an <%ae>%nCommitter: %cn <%ce>%n%B' HEAD
```
Confirm `Author` and `Committer` match the run/IDE identity, and that no unwanted file or secret is included (`git status`, `git diff --cached`).

## 3. Change Request title and description
- **CR title**: follow the commit subject rules (`feat: ...`, `fix: ...`, no period).
- **CR `## Summary`**: 2–4 concise sentences or bullets on the problem solved and how user/system behaviour changes. No redundant "Test plan" checklist; state the checks you ran and any known limits briefly.
- Reference `WO-<number>` and always pass the new `head_sha` in the `submit_change_request` call.
- Never `git push --force` to `main` or shared branches.

## 4. Resolving conflicts with `main`
1. Fetch the current tip of `main` (do not blindly reuse the CR's old `base_sha`), then run `git merge --no-ff --no-commit main`.
2. If shallow history blocks the merge, deepen only as much as needed and retry.
3. If `main`'s tip is already in the branch, report that no merge is needed.
4. Edit only the conflicting lines, preserving the intended logic of both sides and the multi-tenant rules.
5. Confirm `git ls-files -u` is empty, run the `pre-cr-verification` checks, commit, and update the CR's `head_sha`.

---
name: minimal-clean-change
description: Clean-code and minimal-diff principles (Clean Code + Ponytail/YAGNI) - readable names, small functions, layer separation, test-first TDD and zero needless abstraction.
---

# Minimal and Clean Code (`minimal-clean-change`)

> Hungarian: [`SKILL.hu.md`](SKILL.hu.md)

The best code is the code you did not have to write, while every necessary part (callers, tests, RLS protection, error handling) is fully done. If speed and cleanliness conflict, choose clean. If a shortcut is unavoidable, isolate it and mark it: `shortcut: <limit>, <when to replace it>`.

## 1. Before you write (scope the work)
- Read the Work Order, `PLAN.md` and the affected code.
- List every caller, test, fixture, schema and export the change touches. That is the real scope.
- Take the first working, simplest option:
  1. Look for an existing helper, service or UI component in the repo.
  2. Use the Python/TS standard library or the existing framework; do not add a package for a few lines.
  3. Avoid single-use wrapper classes, needless type conversions and "might be useful later" options.

## 2. Core engineering rules
1. **Leave the code cleaner**: fix weak names, split overlong methods and delete dead code left in the touched area.
2. **Optimise for the reader**: clear control flow instead of clever one-liners.
3. **Meaningful names**: avoid `data`, `info`, `helper`, `util`, `handle`, `temp`; booleans are predicates (`is_locked`, `has_tenant_access`), collections are plural.
4. **Small, single-purpose functions**: one level of abstraction per method; above 3 parameters consider a domain/value object; do not switch behaviour with a boolean flag when two functions are clearer.
5. **Separate abstraction levels**: do not mix business rules with SQL/Git/HTTP mechanics (`router` → `service` → `model/git`).
6. **Explicit side effects**: a query function must not change state; mutation must be obvious from name and place.
7. **Shallow branching**: use guard clauses instead of deep `if/else` nesting; name complex conditions as predicates.
8. **Error handling is design**: fail fast on invalid state; never swallow exceptions silently; keep validation (`422`), domain (`403`/`409`) and infrastructure errors apart.
9. **Test-first (TDD) by default**: for bug fixes and new behaviour write a reproducing/failing test at the real boundary first (see `test-quality-audit`), then fix. If something blocks strict TDD, say so explicitly.
10. **Never trade away security**: do not bypass `tenant_id` / PostgreSQL RLS checks, `Pydantic` boundary validation, lock handling or transactional error protection.
11. **Comments**: write only the non-obvious *why* in one line; the *what* should be visible from the code.

## 3. Definition of done (and an honest close)
The task is done only if:
- the change is correct, clean and follows repo conventions,
- there is no duplicated logic or dead code in the touched area,
- every new non-trivial branch, state transition or security rule is covered by a green test,
- at the end of your answer you name in 1–2 lines what you skipped / did not verify and what risk remains.

---
name: mcp-ide-bridge
description: How IDE agents (Antigravity, Codex, Claude Cowork) use the Software Factory over MCP - Pull Mode (local work) vs. Dispatch Mode (background factory).
---

# MCP IDE Bridge (`mcp-ide-bridge`)

> Hungarian: [`SKILL.hu.md`](SKILL.hu.md)

Use this skill when you connect from a developer IDE (**Antigravity**, **Codex**, **Claude Cowork**) to the Software Factory MCP server (`.mcp.json`).

The tools take no token argument: the server reads the `Authorization` header that `.mcp.json` sends. Never put a token into a tool call or a prompt.

## Two collaboration modes

### 1. Pull Mode (the IDE works on the local Git repo)
Choose it when the developer wants to solve the task in their own checkout with IDE help, while using the factory's bookkeeping and validation:
1. Call `list_work_orders` or `get_work_order` to fetch context and `PLAN.md`.
2. Claim the task with `claim_work_order` (this takes an `exclusive_branch` lock so no background agent overwrites your work).
3. Create the local `wo/<number>-<slug>` branch, implement (`minimal-clean-change`), then run the `pre-cr-verification` checks.
4. Call `submit_change_request` (planned tool, not implemented yet; never install a package to emulate it). It uploads the diff/branch into the SaaS Change Request and starts the independent `merge-confidence-audit`.
5. Wait for the audit result (`get_change_request_status`), fix if needed, and release the lock (`release_lock`) when done.

### 2. Dispatch Mode (the IDE delegates to the factory)
Choose it when the developer wants the task to run in the background in the factory's Docker sandboxes:
1. Call `create_work_order` with a clear description and an `origin_key` (to avoid duplicates).
2. Start the pipeline with `dispatch_work_order`.
3. Follow progress with `get_work_order` and `get_run_logs`. Do not poll in a tight loop; pause or wait for user feedback.
4. When the `ChangeRequest` is ready, fetch the diff and Confidence report (`get_cr_diff`) and show them in the IDE, or help with a local pull (`git pull` / applying the patch).

## Rules for IDE agents
- Always respect the `claim_work_order` lock. If a background runner currently holds a Work Order, tell the user first and never write to the same branch in parallel.
- Treat the Work Order `origin_key` as an idempotency key so retries do not create duplicate tasks.

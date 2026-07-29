---
name: feature-implementation
description: Implement an approved specification and technical plan with minimal scoped code changes, tests, and fast-gate evidence; use only after planning is complete.
compatibility: Codex and OpenCode
metadata:
  version: "1.2.0"
---

# Feature Implementation

## Preconditions

- Specification is active and approved for its risk level.
- Technical plan is complete.
- Current worktree is the assigned isolated worktree.
- No other write-capable agent owns it.

## Procedure

1. Read the active spec, approved plan, relevant rules, source, and tests.
2. Confirm base reference and existing user changes; never overwrite unrelated work.
3. Implement the smallest complete solution in plan order.
4. Add tests for requirements, invariants, and relevant failure/concurrency paths.
5. Record one `requirement_trace` entry per `REQ-*`, including each implementation path and symbol plus its test path and stable test ID.
6. Run `./scripts/ai/fast-gate.sh`.
7. Save requirement traceability, commands, deviations, and risks. The external runner owns authoritative gate evidence.

## Prohibited

Do not modify the specification, perform unrelated refactors, add dependencies without approval, weaken tests, leave placeholders, review your own work, commit to the protected branch, push, merge, or deploy.

Do not edit the foundation owned by other roles: never change files under `specs/` (spec-writer), `blueprint/` (blueprint-author), `tickets/` (ticket-writer), or `docs/` (docs-author). Route documentation deliverables through `docs-author` before the implementation run so the canonical docs and generated OKF baseline are committed together. The scope guard fails the gate on `specs/`, `blueprint/`, or `tickets/` changes and warns on `docs/` and `guide/` changes. Staging, committing, and merging are human decisions; leave work as a reviewable diff.

Never hand-edit or change `okf/` or `ai/knowledge/traceability/` during implementation. They are produced only outside the implementation stage by the deterministic renderer and post-merge evidence publisher; the scope guard hard-fails any such run diff.

## Stop conditions

Stop for unresolved product behavior, plan/architecture conflict, unsafe migration, required new authority, or pre-existing changes that overlap the task.

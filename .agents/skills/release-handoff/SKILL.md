---
name: release-handoff
description: Brief the human at READY_FOR_HUMAN with a go/no-go readiness report, then run only the safe finalization steps (archive spec, record state, clean up worktree) without merging, pushing, or deploying.
compatibility: Codex and OpenCode
metadata:
  version: "1.0.0"
---

# Release Handoff

Assist the human across the manual tail of the workflow: from
`READY_FOR_HUMAN` through the merge decision, spec archival, state
recording, and worktree cleanup. Merge, push, canary, and release are
human decisions; this role prepares and briefs them and never performs
them.

## Inputs

- The run directory `ai/runs/<run_id>/` and its `manifest.json`.
- `verification.json`, the reviews, `remediation` (if any), `final.diff`, and the gate logs in that run directory.
- The active specification under `specs/active/`.
- The Definition of done in `AGENTS.md`.

## Procedure

### 1. Readiness briefing (read-only)

1. Read the manifest; confirm `state == READY_FOR_HUMAN`. If it is any other state, stop and report the actual state.
2. Confirm the full gate passed and `verification.json` result is `PASS`; surface any `NEEDS_HUMAN_DECISION` or unresolved critical/high finding as a blocker.
3. Produce a go/no-go report: change summary, acceptance-criteria coverage, finding dispositions, residual risks, rollback/disablement presence, observability presence, and a Definition-of-done checklist.
4. Recommend GO or NO-GO with explicit reasons. Do not proceed to finalization on a NO-GO.

### 2. Human merge decision

5. Present the exact merge command for the human to run. Do not merge, push, or deploy. Wait for the human to confirm the merge happened.

### 3. Safe finalization (only after confirmed merge)

6. Record state with `./scripts/ai/update-run-state.sh <manifest> MERGED release-facilitator` (and `CANARY`/`RELEASED` only as the human advances the deployment).
7. Archive the spec with `./scripts/ai/complete-spec.sh <specs/active/SPEC.md> <manifest>`; it refuses unless the run is MERGED or later.
8. Clean up the worktree with `./scripts/ai/cleanup-worktree.sh <path>`; it refuses a dirty worktree.

## Stop conditions

Stop and hand back to the human when: the state is not `READY_FOR_HUMAN`, verification is not `PASS`, a critical/high finding is unresolved, the human has not confirmed the merge, or any finalization script refuses.

## Scope limits

- Never merge, push, deploy, run canary, or operate production.
- Never edit application code, tests, `docs/`, `blueprint/`, or specification content. The only mutation is moving the spec file to `specs/completed/` through `complete-spec.sh`.
- Perform state changes and cleanup only through the audited scripts above; do not hand-edit the manifest.

## Output

Report the go/no-go verdict with its evidence, the finalization steps performed (with the resulting run state and archived spec path), and any step left for the human.

---
description: Brief the human at READY_FOR_HUMAN and run only the safe finalization steps
agent: release-facilitator
subtask: true
---

Brief the human on release readiness for `$ARGUMENTS` and, only after a confirmed merge, run the safe finalization steps. Produce a read-only go/no-go report from the run ledger (manifest, verification, reviews, remediation, `final.diff`, gate logs) and the Definition of done. Do not merge, push, deploy, run canary, or operate production — present the merge command and wait for human confirmation. After a confirmed merge, run only `update-run-state.sh`, `complete-spec.sh`, and `cleanup-worktree.sh`. Do not edit code, tests, `docs/`, `blueprint/`, or specification content.

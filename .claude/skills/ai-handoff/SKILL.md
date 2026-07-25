---
name: ai-handoff
description: Brief the human at READY_FOR_HUMAN and run only the safe finalization steps
argument-hint: "[run dir or spec-path]"
disable-model-invocation: true
---

Delegate to the `release-facilitator` agent: brief the human on release readiness for `$ARGUMENTS`.

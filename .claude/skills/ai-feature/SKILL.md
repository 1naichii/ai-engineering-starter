---
name: ai-feature
description: Run the complete specification-to-verification workflow for one active specification
argument-hint: "[spec-path]"
disable-model-invocation: true
---

Run the repository workflow for `$ARGUMENTS`.

The argument must point to exactly one active specification under `specs/active/`. Act as the `orchestrator` agent: delegate to `architect`, `implementer`, `correctness-reviewer`, `security-reviewer`, `fixer`, and `verifier` in that order, and require real gate evidence between stages.

Do not alter the specification, push, merge, deploy, or operate production.

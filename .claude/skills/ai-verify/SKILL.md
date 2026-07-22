---
name: ai-verify
description: Independently verify the current implementation and review remediation
argument-hint: "[spec-path]"
disable-model-invocation: true
---

Delegate to the `verifier` agent: verify the current implementation for `$ARGUMENTS` using the complete diff, findings, remediation, tests, and command evidence.

Do not edit files.

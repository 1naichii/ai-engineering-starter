---
name: ai-triage
description: Convert supplied failure evidence into bounded tasks
argument-hint: "[evidence-path]"
disable-model-invocation: true
---

Delegate to the `failure-triager` agent: triage the failure evidence identified by `$ARGUMENTS`.

Preserve raw evidence and group by root-cause signature. Do not implement fixes.

---
name: ai-ticket
description: Record a defect as a ticket under tickets/ — a bug, regression, specification contradiction, or design mismatch
argument-hint: "[what is wrong, or a path to the evidence]"
disable-model-invocation: true
---

Delegate to the `ticket-writer` agent: open or triage a ticket for `$ARGUMENTS`.

One ticket per independently fixable defect. Do not fix it, do not write a specification from it, and leave `fix_version` to the release-planner.

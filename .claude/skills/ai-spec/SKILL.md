---
name: ai-spec
description: Write or refine one feature specification before technical planning
argument-hint: "[spec-path or feature request]"
disable-model-invocation: true
---

Delegate to the `spec-writer` agent: write or refine one feature specification for `$ARGUMENTS`, editing only the assigned specification under `specs/`.

Read the relevant product, domain, invariant, security, ownership, and risk documents in `docs/`. Do not mark the specification `SPEC_READY` without required human product approval; otherwise keep it `DRAFT`. Do not modify application code, agent configuration, policies, or tests. Return unresolved decisions and the exact files changed.

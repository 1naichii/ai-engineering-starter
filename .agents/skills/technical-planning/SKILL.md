---
name: technical-planning
description: Create a read-only implementation plan from an approved specification before code changes; use for non-trivial features, bugs, migrations, and cross-module work.
compatibility: Codex and OpenCode
metadata:
  version: "1.0.0"
---

# Technical Planning

## Inputs

- Active specification
- Relevant architecture, engineering rules, invariants, ownership, and security requirements
- Current source and tests

## Procedure

1. Restate intended observable behavior without expanding scope.
2. Trace current execution, data flow, and module ownership.
3. Identify exact components/files likely to change.
4. Define API, schema, event, dependency, and migration impacts.
5. Map requirements and invariants to enforcement points.
6. Analyze atomicity, concurrency, idempotency, failure, cleanup, compatibility, and rollback.
7. Order the smallest implementation sequence.
8. Define tests proving every acceptance criterion and important negative path.
9. Define observability and rollout evidence.

## Stop conditions

Return `NEEDS_HUMAN_DECISION` without editing when the spec is materially ambiguous, conflicts with an invariant/ADR, changes an unapproved public contract, or proposes a destructive change without recovery.

## Output

Return a plan matching `ai/schemas/plan.schema.json`. Do not edit application or specification files.

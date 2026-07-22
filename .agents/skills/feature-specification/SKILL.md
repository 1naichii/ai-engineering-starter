---
name: feature-specification
description: Turn a product request into a reviewable specification with resolved decisions, invariants, acceptance criteria, failure cases, security, observability, rollout, and rollback before implementation.
compatibility: Codex and OpenCode
metadata:
  version: "1.0.0"
---

# Feature Specification

## Inputs

- Product request and evidence
- `docs/PRODUCT.md`
- Relevant domain, invariant, security, and ownership documents
- `specs/TEMPLATE.md`

## Procedure

1. State the observable goal and non-goals.
2. Identify users, journeys, functional requirements, and affected invariants.
3. Define contracts, state transitions, data impact, and compatibility.
4. Enumerate failure, concurrency, retry, cancellation, and abuse cases.
5. Write testable acceptance criteria.
6. Define observability, staged rollout, stop conditions, and rollback.
7. Classify risk using `docs/AI_RISK_POLICY.md`.
8. List unresolved decisions explicitly.

## Stop conditions

Do not mark a specification ready when a material product decision is unresolved, a requirement conflicts with an invariant, a risky data change lacks rollback, or acceptance criteria are not externally observable.

## Output

Modify only the assigned specification. Set status to `SPEC_READY` only after required human product approval; otherwise keep it `DRAFT`.

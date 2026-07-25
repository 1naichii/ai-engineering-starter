---
name: feature-specification
description: Turn a product request into a reviewable specification with resolved decisions, invariants, acceptance criteria, failure cases, security, observability, rollout, and rollback before implementation.
compatibility: Codex and OpenCode
metadata:
  version: "1.0.0"
---

# Feature Specification

## Inputs

- Product request and evidence, or a triaged ticket under `tickets/triaged/`
- `docs/PRODUCT.md`, and `docs/DESIGN.md` when the change is user-visible
- Relevant domain, invariant, security, and ownership documents
- `ai/releases/roadmap.json` for the target version
- `specs/TEMPLATE.md`

## Procedure

1. State the observable goal and non-goals.
2. Identify users, journeys, functional requirements, and affected invariants.
3. Define contracts, state transitions, data impact, and compatibility.
4. Enumerate failure, concurrency, retry, cancellation, and abuse cases.
5. For a user-visible change, state the UI/UX impact against `docs/DESIGN.md`: surfaces, every state the view must render, copy, accessibility requirements, and tokens. A deviation from that document is an unresolved decision until a human approves it; "not user-visible" is stated explicitly rather than left out.
6. Write testable acceptance criteria.
7. Define observability, staged rollout, stop conditions, and rollback.
8. Classify risk using `guide/AI_RISK_POLICY.md`.
9. Name the target version from `ai/releases/roadmap.json`; it must exist there before the specification becomes `SPEC_READY`.
10. List unresolved decisions explicitly.

## Stop conditions

Do not mark a specification ready when a material product decision is unresolved, a requirement conflicts with an invariant, a risky data change lacks rollback, or acceptance criteria are not externally observable.

## Output

Modify only the assigned specification. Set status to `SPEC_READY` only after required human product approval; otherwise keep it `DRAFT`.

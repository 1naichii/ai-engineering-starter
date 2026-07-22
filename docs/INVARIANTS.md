# System Invariants

Use stable identifiers. Every specification lists the invariants it can affect, and review findings cite them.

## Identity

`INV-IDENTITY-001`: [A verified identifier belongs to at most one active account.]

## Authorization

`INV-AUTHZ-001`: [A principal cannot access another tenant's data without an explicit cross-tenant grant.]

## Data integrity

`INV-DATA-001`: [A deleted record is absent from active-record queries.]

## Idempotency

`INV-IDEMPOTENCY-001`: [Retrying an idempotent operation cannot create duplicate durable effects.]

## Operations

`INV-OPS-001`: [A failed external side effect remains observable and recoverable.]

## Adding an invariant

Record its ID, scope, owner, enforcement points, tests, and consequences of violation.

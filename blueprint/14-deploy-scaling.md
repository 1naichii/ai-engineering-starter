# §14 — Deploy & Scaling

[← §13 Positioning](13-positioning.md) · [§15 Audit Matrix →](15-audit-matrix.md)

How the project is deployed and the path from single-instance to scaled.

## Deployment

- [Artifact/image, runtime processes, config, secrets handling.]
- [Environments: local, staging/canary, production.]

## Scaling path

- **v1.0:** [single-instance shape and its known limits.]
- **Later:** [what changes to go multi-instance — shared state, coordination,
  sticky sessions, extraction of a service.]

## Binding operational rules

```text
[Any operational invariant — e.g. RPO target, graceful shutdown / freeze-before-
flush, single writer per resource. Marked binding.]
```

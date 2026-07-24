# §8 — Access Control

[← §7 Technical Deep Dives](07-technical-deep-dives.md) · [§9 Folder Structure →](09-folder-structure.md)

Roles, permissions, and where they are enforced. Enforcement rules stated here
are **binding** and become invariants in `docs/` and security-relevant specs.

## Model

- [Role/permission model: enum roles, bitfield, RBAC, ABAC, ownership, etc.]
- [How effective permissions are computed.]
- [Resource-level overrides, if any.]

## Enforcement

- [The trusted boundary where authorization is checked.]
- [Anti-escalation rules — who can grant what; no self-escalation.]
- [Rate limits and abuse resistance for sensitive actions.]

## Open questions

- [Any access-control decision not yet settled.]

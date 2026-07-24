# §6 — Data Model

[← §5 Architecture](05-architecture.md) · [§7 Technical Deep Dives →](07-technical-deep-dives.md)

All entities/tables and the design notes behind them. Constraints stated here
are **binding** and feed [§8 Access Control](08-access-control.md) and the specs.

## Entities

### [entity_name]

| Column | Type | Notes / constraints |
|---|---|---|
| [id] | [type] | [PK, generation, etc.] |
| [field] | [type] | [constraint] |

[Design note: why this shape, indexes, uniqueness, retention, deletion.]

### [entity_name]

[…]

## Relationships and invariants

- [Relationship / foreign key and the invariant it enforces.]
- [Data ownership, retention, or deletion rule.]

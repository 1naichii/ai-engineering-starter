# Data Ownership

| Data/entity | Authoritative module | Write authority | Read consumers | Retention |
|---|---|---|---|---|
| [Entity] | [Module] | [Service/API] | [Consumers] | [Policy] |

## Rules

- A non-owning module does not directly update another module's tables.
- Cross-module changes use an owned application service, command, or domain event.
- Cached and replicated copies are not authoritative.
- Deletion, retention, and export follow the authoritative owner's policy.
- Every sensitive field has a classification and least-privilege access path.

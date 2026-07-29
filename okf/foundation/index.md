# Foundation

- [ADR-XXXX — Decision title](adr_template.md) - - Status: Proposed | Accepted | Superseded | Rejected - Date: YYYY-MM-DD - Owners: [Names] - Related specification: [Path]
- [Architecture](architecture.md) - [Describe clients, APIs, services, workers, storage, and external systems.]
- [Data Ownership](data_ownership.md) - - A non-owning module does not directly update another module's tables. - Cross-module changes use an owned application service, command, or domain event. - Cached and replicated copies are not authoritative. - Deletion, retention, and expo
- [Design](design.md) - The UI/UX source of truth. Replace every bracketed field before the first user-facing feature enters `SPEC_READY`.
- [Domain Model](domain_model.md) - Forbidden transitions:
- [Engineering Rules](engineering.md) - This is the greenfield equivalent of a porting guide: it makes implementation choices consistent across agents and humans.
- [System Invariants](invariants.md) - Use stable identifiers. Every specification lists the invariants it can affect, and review findings cite them.
- [Module Ownership](module_ownership.md) - - Shard work by module or domain ownership, not random files. - One write-capable agent owns a worktree at a time. - Parallelize read-heavy review, exploration, test analysis, and triage first. - Cross-module changes need an integration own
- [Observability](observability.md) - - Structured logs with correlation IDs - Success/failure counters - Latency distributions - Retry and timeout counters - Queue depth or saturation where applicable - Business outcome metrics defined by the specification
- [Product](product.md) - Replace every bracketed field before the first product feature enters `SPEC_READY`.
- [Security Requirements](security.md) - - Clients, webhook payloads, uploaded files, external responses, and queue messages are untrusted until validated. - Internal network location alone does not grant authorization.
- [Test Strategy](test_strategy.md) - - The implementer may add tests but may not weaken acceptance tests. - Acceptance-criteria changes require specification approval. - A fixer adds a regression test for every accepted defect finding. - A verifier checks evidence, not summari

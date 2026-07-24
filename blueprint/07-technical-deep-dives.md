# §7 — Technical Deep Dives

[← §6 Data Model](06-data-model.md) · [§8 Access Control →](08-access-control.md)

Deep mechanics for the hard subsystems — the parts that are not obvious and
carry the real risk. When one subsystem needs its own room, split it into
sibling files (`07a-*.md`, `07b-*.md`, …) and list them here.

## Sub-sections

Create these as sibling files (`07a-<slug>.md`, `07b-<slug>.md`, …) and link
them here once they exist.

| File | Subsystem | Focus |
|---|---|---|
| `07a-<slug>.md` | [Subsystem] | [What is hard about it] |
| `07b-<slug>.md` | [Subsystem] | [What is hard about it] |

## [Subsystem name]

**Problem.** [The specific difficulty — concurrency, ordering, consistency,
failure, performance.]

**Approach.** [The mechanism. Mark binding contracts as binding.]

```text
[Binding algorithm or protocol, if any.]
```

**Failure and edge cases.** [Timeout, retry, partial failure, concurrency,
cancellation, cleanup, idempotency.]

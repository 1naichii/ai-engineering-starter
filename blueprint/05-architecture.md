# §5 — Architecture

[← §4 Tech Stack](04-tech-stack.md) · [§6 Data Model →](06-data-model.md)

High-level shape and how the components talk. Detailed subsystem mechanics live
in [§7](07-technical-deep-dives.md).

## High-level diagram

```text
[Client] ── [transport] ──> [App runtime] ──> [Datastore]
                                  │
                                  └──> [Async worker / queue / cache]
```

## Components

- **[Component]** — [responsibility and boundary.]
- **[Component]** — [responsibility and boundary.]

## Key flows

1. [Flow: request/event -> processing -> durable result -> broadcast/response.]
2. [Flow]

## Binding constraints

```text
[Any invariant the architecture must uphold — e.g. commit-before-broadcast,
single writer per resource, atomic visibility. Marked binding.]
```

# Tickets

Defects found in shipped or in-progress work. A ticket records *what is wrong*;
a specification records *what to build*. The two are separate on purpose — a
defect that turns out to need a product decision becomes a specification, and
one that does not never should.

- `open/` — reported, not yet assessed. `fix_version` may be null.
- `triaged/` — assessed: severity confirmed, `fix_version` assigned, owner named.
- `closed/` — resolved, with `closed_as` recording how.

One file per independently fixable defect, named `TICKET-###-slug.md`. The
frontmatter is validated against `ai/schemas/ticket.schema.json` by
`./scripts/ai/validate-tickets.sh`, which runs in the full gate.

## Lifecycle

```text
create-ticket.sh          open/      OPEN
triage (ticket-writer)    triaged/   TRIAGED    fix_version assigned
promote-ticket.sh         triaged/   SCHEDULED  linked to a specification
fix merges, human closes  closed/    CLOSED     closed_as recorded
```

`status` must agree with the directory: `OPEN` in `open/`, `TRIAGED` or
`SCHEDULED` in `triaged/`, `CLOSED` in `closed/`.

## Binding rules

- `fix_version` must name a version that exists in `ai/releases/roadmap.json`. A
  ticket cannot be scheduled into a version nobody has planned.
- A ticket leaving `open/` needs a `fix_version` and an `owner`.
- A `critical` or `high` ticket with no `fix_version` is a release stop condition;
  `release-planner` reports it as one.
- A `CLOSED` ticket needs `closed_as` and a filled disposition history.

## Who writes here

`ticket-writer` (`/ai-ticket`, `/ticket`, `ticket_writer`) owns this directory
and writes nothing outside it. `scope-guard.sh` fails the gate on any change to
`tickets/` during implementation: a run does not get to close its own defects.

## Types

| Type | Means | Usually routes to |
|---|---|---|
| `bug` | Code does not do what the specification requires | A fix under the current version |
| `regression` | Behavior that used to work | A patch version |
| `defect-in-spec` | The specification itself is wrong, ambiguous, or self-contradictory | `spec-writer`; reject the current ledger and start a new run from the corrected spec |
| `doc-defect` | `docs/` states something untrue of the system | `docs-author` |
| `design-defect` | Implemented UI contradicts `docs/DESIGN.md`, or the design document is wrong | `docs-author` or a fix, depending on which is wrong |

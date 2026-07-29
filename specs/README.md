# Specifications

- `draft/`: incomplete or unresolved product work.
- `ready/`: approved specs waiting for scheduling.
- `active/`: exactly the specs currently authorized for implementation.
- `completed/`: implemented specs retained as behavioral history.

Use one file per independently releasable slice. Material product decisions must be resolved before a spec becomes active.

Every specification starts with YAML frontmatter validated by
`ai/schemas/specification.schema.json`. The directory and `status` must agree;
ids use `SPEC-NNN`, requirements use `REQ-NNN`, acceptance criteria use
`AC-NNN`, and affected invariants use their canonical `INV-DOMAIN-NNN` ids.
Run `bash scripts/ai/validate-specifications.sh` after every change.

Every specification names a target version that already exists in `ai/releases/roadmap.json`. A specification may originate from a triaged ticket — `./scripts/ai/promote-ticket.sh <ticket> <spec>` links the two — but most defects are fixed without one; promote a ticket only when the correct behavior is genuinely undecided.

A spec moves to `completed/` only after the change is merged. Run `bash scripts/ai/complete-spec.sh specs/active/SPEC-xxx.md <manifest>`; it leaves the move unstaged for human review, changes status to `COMPLETED`, moves the roadmap reference, renders OKF, rolls back on failure, and refuses unless the run manifest is `MERGED` or later.

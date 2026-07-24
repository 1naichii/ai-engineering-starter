# Specifications

- `draft/`: incomplete or unresolved product work.
- `ready/`: approved specs waiting for scheduling.
- `active/`: exactly the specs currently authorized for implementation.
- `completed/`: implemented specs retained as behavioral history.

Use one file per independently releasable slice. Material product decisions must be resolved before a spec becomes active.

A spec moves to `completed/` only after the change is merged. Run `./scripts/ai/complete-spec.sh specs/active/SPEC-xxx.md <manifest>` (the `release-facilitator` role does this during release handoff); it uses `git mv` and refuses unless the run manifest is `MERGED` or later.

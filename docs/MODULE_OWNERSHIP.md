# Module Ownership

| Module | Human owner | Allowed dependencies | Required reviewers | Risk floor |
|---|---|---|---|---|
| [identity] | [Team/person] | [core, notifications] | security | R3 |
| [billing] | [Team/person] | [identity, ledger] | correctness, security | R3 |

## Parallelization rules

- Shard work by module or domain ownership, not random files.
- One write-capable agent owns a worktree at a time.
- Parallelize read-heavy review, exploration, test analysis, and triage first.
- Cross-module changes need an integration owner and a single merge order.
- Shared contracts are changed before or compatibly with their consumers.

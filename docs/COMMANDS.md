# Project Commands

Agent-facing command names remain stable while project-specific commands live in `.ai-workflow.env`.

## Workflow commands

| Command | Purpose |
|---|---|
| `./scripts/ai/bootstrap-check.sh` | Validate starter structure and configuration syntax |
| `python3 scripts/ai/run-unit-tests.py` | Run fail-closed workflow-tool tests |
| `./scripts/ai/create-run.sh <spec> <risk> <mode>` | Create an auditable run ledger |
| `./scripts/ai/create-plan-approval.sh <run-dir> <approver> [notes]` | Bind explicit human approval to the exact R3/R4 plan hash |
| `./scripts/ai/create-worktree.sh <task-id> [base-ref]` | Create an isolated feature worktree |
| `./scripts/ai/cleanup-worktree.sh <path>` | Remove a clean worktree after the human merge |
| `./scripts/ai/fast-gate.sh` | Run fast required checks, scope guard, and diff policy |
| `./scripts/ai/full-gate.sh` | Run full checks, scope guard, test integrity, and artifact validation |
| `./scripts/ai/scope-guard.sh` | Fail on implementation changes to `specs/` or `blueprint/`, warn on `docs/` |
| `./scripts/ai/collect-diff.sh [output]` | Save the review diff |
| `./scripts/ai/validate-run-artifacts.sh [run-dir]` | Validate JSON artifacts against schemas |
| `./scripts/ai/update-run-state.sh <manifest> <state> [actor]` | Record a manifest state transition (e.g. `MERGED`, `NEEDS_HUMAN_DECISION`, `FAILED`) |
| `./scripts/ai/complete-spec.sh <spec> [manifest]` | Archive a merged spec from `specs/active/` to `specs/completed/` |
| `./scripts/ai/run-codex-workflow.sh <spec> [risk]` | Run deterministic stage-by-stage Codex workflow |
| `./scripts/ai/run-opencode-workflow.sh <spec> [risk]` | Run deterministic stage-by-stage OpenCode workflow |
| `./scripts/ai/run-claude-workflow.sh <spec> [risk]` | Run deterministic stage-by-stage Claude Code workflow |
| `./scripts/ai/run-cross-provider-workflow.sh <spec> [risk]` | Run deterministic mixed-provider workflow |
| `./scripts/ai/install-and-route-skill.sh <source> [--skill <name>]...` | Stage, scan, and route skills.sh content without promoting it; other CLI flags are rejected |
| `./scripts/ai/approve-skill-routing.sh <id> <approver> [notes]` | Approve, promote, and regenerate routing |
| `./scripts/ai/validate-skill-routing.sh` | Detect skill lock, assignment, and adapter drift |
| `./scripts/ai/package-starter.sh [zip-path]` | Build a ZIP while preserving executable metadata |

## Environment

Copy `.ai-workflow.env.example` to `.ai-workflow.env`. Never commit credentials to this file.

`AI_BASE_REF` identifies the comparison base. Prefer an immutable commit SHA in CI and `origin/main` locally.

### Provider lock

`AI_PROVIDER` (default `claude`) is the single vendor every workflow stage and every skill installation runs on. Any invocation that would hand a stage to a different vendor fails closed:

```text
$ AI_PROVIDER=claude ./scripts/ai/run-codex-workflow.sh specs/active/SPEC-001.md
ERROR: workflow mode requests provider 'codex' while AI_PROVIDER=claude;
       set AI_ALLOW_CROSS_PROVIDER=1 to allow a mixed-vendor run
```

Set `AI_ALLOW_CROSS_PROVIDER=1` only for a deliberate mixed-vendor run. The lock is checked before argument validation and before any network install, so a refusal costs nothing.

Switching vendors is a one-line change: every adapter tree stays in the repository, so `AI_PROVIDER=codex` works without touching code.

| Variable | Default | Purpose |
|---|---|---|
| `AI_PROVIDER` | `claude` | The only vendor a run may use: `claude`, `codex`, or `opencode` |
| `AI_ALLOW_CROSS_PROVIDER` | `0` | Set to `1` to permit a run that crosses vendors |
| `AI_SKILL_GOVERNOR_PROVIDER` | `$AI_PROVIDER` | Vendor that audits a staged skill; a different value also needs `AI_ALLOW_CROSS_PROVIDER=1` |

Runner-only variables, set in the environment rather than `.ai-workflow.env`:

| Variable | Default | Purpose |
|---|---|---|
| `AI_CROSS_PROVIDER_AUTHOR` | `$AI_PROVIDER` | Provider for plan, implementation, and remediation in cross-provider mode |
| `AI_CROSS_PROVIDER_REVIEWER` | first vendor that is not the author | Provider for the adversarial review and verification stages |
| `AI_CLAUDE_ALLOWED_TOOLS` | read-only git plus the gate scripts | Command-line allow rules for Claude stages; deny rules still take precedence |

## Exit behavior

- Exit `0`: pass or optional gate skipped.
- Exit `1`: validation or quality failure.
- Exit `2`: invalid usage or missing required input.
- Exit `3`: workflow intentionally stopped for a human decision.
- Exit `78`: required project command is not configured.

## Platform note

The baseline scripts target Bash 4+. On Windows use Git Bash or WSL. Do not translate destructive path operations between PowerShell and Bash in the same workflow.

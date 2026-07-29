# Project Commands

Agent-facing command names remain stable while project-specific commands live in `.ai-workflow.env`.

## Workflow commands

| Command | Purpose |
|---|---|
| `./scripts/ai/bootstrap-check.sh` | Validate structure, schemas, specifications, routing, roadmap, tickets, and OKF drift |
| `python3 scripts/ai/run-unit-tests.py` | Run fail-closed workflow-tool tests |
| `./scripts/ai/create-run.sh <spec> <risk> <mode> [version]` | Create a run bound to the spec-declared version plus frozen spec/knowledge hashes |
| `./scripts/ai/create-plan-approval.sh <run-dir> <approver> [notes]` | Bind explicit human approval to the exact R3/R4 plan hash |
| `./scripts/ai/create-worktree.sh <task-id> [base-ref]` | Create an isolated feature worktree |
| `./scripts/ai/cleanup-worktree.sh <path>` | Remove a clean worktree after the human merge |
| `./scripts/ai/fast-gate.sh` | Run fast required checks, scope guard, and diff policy |
| `./scripts/ai/full-gate.sh` | Run fail-fast repository/OKF policy checks followed by full project checks and test integrity |
| `./scripts/ai/scope-guard.sh` | Fail on implementation changes to role-owned foundation or generated knowledge; warn on `docs/` and `guide/` |
| `./scripts/ai/collect-diff.sh [output]` | Save the review diff |
| `./scripts/ai/validate-run-artifacts.sh [run-dir]` | Validate JSON artifacts against schemas |
| `./scripts/ai/update-run-state.sh <manifest> <state> [actor]` | Record a manifest state transition (e.g. `MERGED`, `NEEDS_HUMAN_DECISION`, `FAILED`); `CANARY` and `RELEASED` are gated on the run's target version |
| `bash scripts/ai/complete-spec.sh <spec> <manifest>` | Validate the owning merged run, then transactionally archive and relink its active spec without staging |
| `bash scripts/ai/validate-specifications.sh` | Validate spec frontmatter, ids, folder status, invariants, tickets, and roadmap binding |
| `bash scripts/ai/render-okf.sh` | Deterministically render the OKF v0.2 Markdown bundle |
| `bash scripts/ai/validate-okf.sh` | Reject OKF conformance, required-link, source, security, or generated-view drift |
| `bash scripts/ai/publish-okf-evidence.sh <run-dir> <merge-sha> <approver>` | Publish sanitized release trace and regenerate OKF after human merge |
| `./scripts/ai/run-codex-workflow.sh <spec> [risk]` | Run deterministic stage-by-stage Codex workflow |
| `./scripts/ai/run-opencode-workflow.sh <spec> [risk]` | Run deterministic stage-by-stage OpenCode workflow |
| `./scripts/ai/run-claude-workflow.sh <spec> [risk]` | Run deterministic stage-by-stage Claude Code workflow |
| `./scripts/ai/run-cross-provider-workflow.sh <spec> [risk]` | Run deterministic mixed-provider workflow |
| `./scripts/ai/install-and-route-skill.sh <source> [--skill <name>]...` | Stage, scan, and route skills.sh content without promoting it; other CLI flags are rejected |
| `./scripts/ai/approve-skill-routing.sh <id> <approver> [notes]` | Approve, promote, and regenerate routing |
| `./scripts/ai/validate-skill-routing.sh` | Detect skill lock, assignment, and adapter drift |
| `./scripts/ai/package-starter.sh [zip-path]` | Build a ZIP while preserving executable metadata |

## Version and ticket commands

| Command | Purpose |
|---|---|
| `./scripts/ai/validate-roadmap.sh` | Validate `ai/releases/roadmap.json` and the generated `docs/ROADMAP.md` |
| `python3 scripts/ai/version_tools.py current .` | Print the lowest version still open — the default target for a new run |
| `python3 scripts/ai/version_tools.py add-version . <1.x.y> <theme> <entry-gate>` | Add a planned version |
| `python3 scripts/ai/version_tools.py set-status . <1.x.y> <status> <actor>` | Move a version along `planned → in_progress → canary → released` |
| `python3 scripts/ai/version_tools.py link . <1.x.y> <specs/… or tickets/…>` | Attach a specification or ticket to a version |
| `python3 scripts/ai/version_tools.py render .` | Regenerate `docs/ROADMAP.md` from the registry |
| `./scripts/ai/create-ticket.sh <severity> <title> [type] [found_in] [source] [artifact] [owner]` | Open a defect ticket with the next free id |
| `./scripts/ai/validate-tickets.sh` | Validate every ticket header, status/folder agreement, and `fix_version` |
| `./scripts/ai/promote-ticket.sh <ticket> <spec>` | Bind a triaged ticket to the specification written from it |

`docs/ROADMAP.md` is generated. Edit the registry through the commands above and
re-run `render`; a hand edit fails `validate-roadmap.sh`. The writers validate
before they persist, so a refused change leaves the registry loadable.

## Environment

Copy `.ai-workflow.env.example` to `.ai-workflow.env`. Never commit credentials to this file.

`AI_BASE_REF` identifies the comparison base. Prefer an immutable commit SHA in CI and `origin/main` locally.
`AI_INTEGRATION_REF` identifies the fetched protected branch that must contain a merge before durable evidence can be published; it defaults to `origin/main`.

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

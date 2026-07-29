# Usage

Before the core loop, establish the foundation once: draft the project `blueprint/` (blueprint command, or the `blueprint-author` role), then transcribe it into the `docs/` foundation (docs command, or `docs-author`). The steps below assume that foundation exists. See the *Pre- and post-workflow entry points* table in `README.md` for the command per runtime.

## 1. Prepare a specification

Author the spec from `specs/TEMPLATE.md` - write `specs/draft/SPEC-001-feature-name.md` directly, or run the spec command for your runtime. Complete its schema-backed frontmatter and stable `REQ-*`, `AC-*`, and `INV-*` ids. Resolve every material decision and obtain human approval before moving it through `ready/` to `active/` with matching status.

## 1b. Plan the version it ships in

Every run is bound to a product version. Add the version before the run, or the
run has nowhere to land:

```bash
python3 scripts/ai/version_tools.py add-version . 1.1.0 "Inventory holds" "SPEC-001 is SPEC_READY"
python3 scripts/ai/version_tools.py link . 1.1.0 specs/active/SPEC-001-feature-name.md
./scripts/ai/validate-roadmap.sh
bash scripts/ai/validate-specifications.sh
bash scripts/ai/render-okf.sh
bash scripts/ai/validate-okf.sh
```

Or run the roadmap command for your runtime (`/ai-roadmap`, `/roadmap`, or the
Codex `release_planner` agent) and let it propose the grouping. `docs/ROADMAP.md`
is regenerated on every change; never edit it by hand.

## 2. Create a run

```bash
./scripts/ai/create-run.sh specs/active/SPEC-001-feature-name.md R2 codex 1.1.0
```

The version argument is optional and defaults to the specification's declared `target_version`.
A version that is already released or superseded is refused.

The command prints the run directory. Set it for later commands:

```bash
export AI_RUN_DIR=ai/runs/SPEC-001-YYYYMMDD-HHMMSS
```

## 3. Create an isolated worktree

```bash
./scripts/ai/create-worktree.sh SPEC-001 origin/main
```

Run the selected agent from the printed worktree path. Keep one writer in that worktree.

## 4. Codex native mode

From the feature worktree, ask the root thread:

```text
Run the repository workflow for specs/active/SPEC-001-feature-name.md.
Use architect first. After its plan, use implementer. After the fast gate,
spawn correctness_reviewer and security_reviewer in independent contexts and
wait for both. Give their original findings to fixer, then use verifier and
run the full gate. Do not push, merge, deploy, or alter the specification.
```

Inspect spawned threads before accepting the final report.

## 5. OpenCode native mode

```bash
opencode
```

Then run:

```text
/feature specs/active/SPEC-001-feature-name.md
```

The `orchestrator` is a primary agent and may invoke only allow-listed subagents.

## 5b. Claude Code native mode

```bash
claude
```

Then run:

```text
/ai-feature specs/active/SPEC-001-feature-name.md
```

The main thread runs as the `orchestrator` agent and delegates to the subagents in `.claude/agents/`. Workflow commands are prefixed `ai-` so they never shadow Claude Code's bundled `/review` and `/security-review` skills: `/ai-feature`, `/ai-plan`, `/ai-review`, `/ai-fix`, `/ai-verify`, `/ai-triage`, `/ai-skill-audit`, and the entry points outside the core loop `/ai-blueprint`, `/ai-docs`, `/ai-spec`, `/ai-roadmap`, `/ai-ticket`, `/ai-handoff`.

Accept the workspace trust dialog on first interactive use. Until then Claude Code ignores the `permissions.allow` entries in `.claude/settings.json` and the agents cannot run the gate scripts themselves. Deny rules apply with or without trust.

## 6. Non-interactive examples

```bash
./scripts/ai/run-claude-workflow.sh specs/active/SPEC-001-feature-name.md
```

Each runner is gated by `AI_PROVIDER` (default `claude`). Only the runner matching the locked vendor will start; the others fail closed with a message naming the conflict. To work on Codex or OpenCode instead, set `AI_PROVIDER` in `.ai-workflow.env` and use the matching runner:

```bash
AI_PROVIDER=codex    ./scripts/ai/run-codex-workflow.sh specs/active/SPEC-001-feature-name.md
AI_PROVIDER=opencode ./scripts/ai/run-opencode-workflow.sh specs/active/SPEC-001-feature-name.md
```

The Claude stage runner pins `--setting-sources project,local` so user-scope settings, hooks, and MCP servers cannot alter a run. This matters: a user-scope `PreToolUse` hook that returns an allow decision would otherwise bypass the repository deny rules. It also passes the gate commands through `--allowedTools`, so a headless run needs no trust dialog. Override that list with `AI_CLAUDE_ALLOWED_TOOLS`; deny rules still win over every entry in it.

These delegate to the deterministic stage runner. Each stage returns a structured artifact, which the runner validates before advancing the manifest. Review all outputs; non-interactive approval requests fail closed.

## 7. Cross-provider review

```bash
./scripts/ai/run-cross-provider-workflow.sh specs/active/SPEC-001-feature-name.md
```

Cross-provider is a mixed-vendor run by definition, so the provider lock refuses it unless you opt in:

```bash
AI_ALLOW_CROSS_PROVIDER=1 \
  ./scripts/ai/run-cross-provider-workflow.sh specs/active/SPEC-001-feature-name.md
```

By default the author side is `AI_PROVIDER` and the reviewer side is the first vendor that is not the author, so the adversarial review is never written by the model that produced the code. Provider CLIs cannot call each other natively; the external script sequences the stages and saves the transcript artifacts.

Select the two sides explicitly with `AI_CROSS_PROVIDER_AUTHOR` and `AI_CROSS_PROVIDER_REVIEWER` (`codex`, `opencode`, or `claude`):

```bash
AI_ALLOW_CROSS_PROVIDER=1 AI_CROSS_PROVIDER_REVIEWER=codex \
  ./scripts/ai/run-cross-provider-workflow.sh specs/active/SPEC-001-feature-name.md R2
```

The runner fails closed when both sides name the same provider, because that would remove the independence the review stage exists to provide.

## 8. High-risk plan approval

R3 runs stop after planning unless `AI_HUMAN_PLAN_APPROVAL` points to JSON matching `ai/schemas/human-plan-approval.schema.json`. Its `plan_sha256` must match the exact plan. R4 always stops after a validated plan because execution remains human-controlled.

After an R3 run stops, create an approval bound to its plan and resume the same run:

```bash
./scripts/ai/create-plan-approval.sh ai/runs/<run-id> <approver>
export AI_RUN_DIR=ai/runs/<run-id>
export AI_HUMAN_PLAN_APPROVAL=ai/runs/<run-id>/human-plan-approval.json
./scripts/ai/run-codex-workflow.sh specs/active/SPEC-001-feature-name.md R3
```

## 9. Install and route a skill

```bash
./scripts/ai/install-and-route-skill.sh owner/repository --skill skill-name
```

Inspect the reported scan and proposal. Then explicitly approve:

```bash
./scripts/ai/approve-skill-routing.sh <install-id> <approver>
```

See `guide/SKILL_GOVERNANCE.md`. Do not use direct skills.sh installation in the live repository.

## 10. Manual quality gates

```bash
./scripts/ai/fast-gate.sh
./scripts/ai/full-gate.sh
```

Required project commands fail with exit 78 when not configured. Fix `.ai-workflow.env`; do not bypass the gate.

## 11. Complete and clean up

The runner stops at `READY_FOR_HUMAN`. Use the release handoff command for your runtime (`/ai-handoff`, `/handoff`, or the Codex `release_facilitator` agent) to get a go/no-go readiness briefing from the run ledger, then make the merge decision yourself.

After you merge, publish sanitized evidence bound to the merge commit, record the state, archive the spec, and clean up. The handoff agent runs these for you (each prompts), or run them directly:

```bash
git fetch origin main
bash scripts/ai/publish-okf-evidence.sh ai/runs/<run-id> <merge-sha> you
./scripts/ai/update-run-state.sh ai/runs/<run-id>/manifest.json MERGED you
bash scripts/ai/complete-spec.sh specs/active/SPEC-001-feature-name.md ai/runs/<run-id>/manifest.json
# review and create a separate human finalization commit for the generated evidence,
# completed spec, roadmap, and OKF projection before cleanup
./scripts/ai/cleanup-worktree.sh .worktrees/spec-001
```

`publish-okf-evidence.sh` requires the full immutable merge object ID, proves it
is reachable from `AI_INTEGRATION_REF` (default `origin/main`), and rejects
extra or changed paths relative to the reviewed diff. It never replaces an
existing durable trace for the same specification. It copies no raw run logs;
it stores only schema-validated trace, hashes, commit identity, and sanitized
outcomes. `complete-spec.sh` transactionally moves the spec to `completed/`
without staging it, updates status and the roadmap reference, rerenders OKF, and
restores the prior files if any step fails. These are tracked lifecycle changes
and require a separate human-reviewed finalization commit.
`cleanup-worktree.sh` then refuses paths outside `AI_WORKTREE_ROOT` or any
still-dirty worktree. Merge, commit, push, canary, and release remain human
actions.

## 11b. Advance the version

`MERGED` is not `RELEASED`. Advancing the run and advancing the version are two
records, and both are checked:

```bash
./scripts/ai/update-run-state.sh ai/runs/<run-id>/manifest.json CANARY you
python3 scripts/ai/version_tools.py set-status . 1.1.0 canary you
# after the canary thresholds hold and no stop condition triggered
./scripts/ai/update-run-state.sh ai/runs/<run-id>/manifest.json RELEASED you
python3 scripts/ai/version_tools.py set-status . 1.1.0 released you
```

The run transition is refused if the version is not eligible — not in progress,
or with no canary cohort and stop conditions defined. Fix the roadmap; do not
work around the refusal.

## 11c. File what is still wrong

Findings deferred at handoff, defects found in canary, and contradictions found
in a specification are recorded as tickets, not left in a run directory that
cleanup will remove:

```bash
./scripts/ai/create-ticket.sh high "Hold expires while the order is confirming" bug 1.1.0 run/<run-id> src/holds you
```

Or use the ticket command for your runtime (`/ai-ticket`, `/ticket`, or the Codex
`ticket_writer` agent). Triage assigns `fix_version` and an owner; a critical or
high ticket without one is a release stop condition. When a defect turns out to
need a product decision, promote it:

```bash
./scripts/ai/promote-ticket.sh tickets/triaged/TICKET-004-hold-expiry.md specs/draft/SPEC-009-hold-expiry.md
```

## 12. If you do not approve (NO-GO)

A NO-GO at `READY_FOR_HUMAN` does not merge or archive anything. Decide abandon
versus rework and record the state. The rejected ledger remains immutable; use
the recommended corrective command, then start a new run in the same worktree.

Abandon the change (terminal):

```bash
./scripts/ai/update-run-state.sh ai/runs/<run-id>/manifest.json FAILED you
```

Rework: record the decision, use the matching corrective command, then run the
standard workflow again with a new `AI_RUN_DIR`:

```bash
./scripts/ai/update-run-state.sh ai/runs/<run-id>/manifest.json NEEDS_HUMAN_DECISION you
```

| Reason for NO-GO | Corrective command |
|---|---|
| Product or specification decision is wrong | `/ai-spec` |
| Plan or architecture is wrong | `/ai-plan` |
| Implementation defect | `/ai-feature` |
| Findings unresolved or wrongly dispositioned | `/ai-fix` |
| Verification concern | `/ai-verify` |

Do not archive the spec or remove the worktree on a rework. Reuse the worktree,
not the rejected run ledger. Only abandon (`FAILED`) is terminal.

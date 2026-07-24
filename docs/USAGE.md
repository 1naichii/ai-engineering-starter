# Usage

Before the core loop, establish the foundation once: draft the project `blueprint/` (blueprint command, or the `blueprint-author` role), then transcribe it into the `docs/` foundation (docs command, or `docs-author`). The steps below assume that foundation exists. See the *Pre- and post-workflow entry points* table in `README.md` for the command per runtime.

## 1. Prepare a specification

Author the spec from `specs/TEMPLATE.md` — write `specs/draft/SPEC-001-feature-name.md` directly, or run the spec command for your runtime (the `spec-writer` role). Resolve every material decision, assign risk, and obtain human approval. Move it to `specs/active/` only when it satisfies the `SPEC_READY` gate.

## 2. Create a run

```bash
./scripts/ai/create-run.sh specs/active/SPEC-001-feature-name.md R2 codex
```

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

The main thread runs as the `orchestrator` agent and delegates to the subagents in `.claude/agents/`. Workflow commands are prefixed `ai-` so they never shadow Claude Code's bundled `/review` and `/security-review` skills: `/ai-feature`, `/ai-plan`, `/ai-review`, `/ai-fix`, `/ai-verify`, `/ai-triage`, `/ai-skill-audit`.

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

See `docs/SKILL_GOVERNANCE.md`. Do not use direct skills.sh installation in the live repository.

## 10. Manual quality gates

```bash
./scripts/ai/fast-gate.sh
./scripts/ai/full-gate.sh
```

Required project commands fail with exit 78 when not configured. Fix `.ai-workflow.env`; do not bypass the gate.

## 11. Complete and clean up

The runner stops at `READY_FOR_HUMAN`. Use the release handoff command for your runtime (`/ai-handoff`, `/handoff`, or the Codex `release_facilitator` agent) to get a go/no-go readiness briefing from the run ledger, then make the merge decision yourself.

After you merge, record the state, archive the spec, and clean up. The handoff agent runs these for you (each prompts), or run them directly:

```bash
./scripts/ai/update-run-state.sh ai/runs/<run-id>/manifest.json MERGED you
./scripts/ai/complete-spec.sh specs/active/SPEC-001-feature-name.md ai/runs/<run-id>/manifest.json
./scripts/ai/cleanup-worktree.sh .worktrees/spec-001
```

`complete-spec.sh` moves the spec from `specs/active/` to `specs/completed/` with `git mv`, and refuses unless the run manifest is `MERGED` or later. `cleanup-worktree.sh` refuses paths outside `AI_WORKTREE_ROOT` and refuses dirty worktrees. Merge, push, canary, and release remain human actions; no agent performs them.

## 12. If you do not approve (NO-GO)

A NO-GO at `READY_FOR_HUMAN` does not merge or archive anything. Decide abandon versus rework, record the state, and re-enter at the earliest stage whose artifact must change. The handoff agent recommends the return stage; you decide.

Abandon the change (terminal):

```bash
./scripts/ai/update-run-state.sh ai/runs/<run-id>/manifest.json FAILED you
```

Rework — record the decision, then re-enter with the matching command:

```bash
./scripts/ai/update-run-state.sh ai/runs/<run-id>/manifest.json NEEDS_HUMAN_DECISION you
```

| Reason for NO-GO | Return stage | Re-entry command |
|---|---|---|
| Product or specification decision is wrong | `SPEC_READY` | `/ai-spec` |
| Plan or architecture is wrong | `PLAN_READY` | `/ai-plan` |
| Implementation defect | `IMPLEMENTING` | `/ai-feature` |
| Findings unresolved or wrongly dispositioned | `REMEDIATING` | `/ai-fix` |
| Verification concern | `VERIFYING` | `/ai-verify` |

Do not archive the spec or remove the worktree on a rework; the same worktree is reused. Only abandon (`FAILED`) is terminal.

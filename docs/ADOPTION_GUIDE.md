# Adoption Guide

## Phase 0 — Customize the oracle

Draft the project `blueprint/` first (blueprint command or the `blueprint-author` role), then transcribe it into the foundation with the docs command or `docs-author`: complete the product, architecture, engineering, invariant, security, ownership, testing, command, and observability documents. Configure real project commands. Do not start multi-agent coding while material product rules remain placeholders.

## Phase 1 — Static validation

Run:

```bash
./scripts/ai/bootstrap-check.sh
```

Confirm Codex trusts the repository so project config/rules load. Confirm OpenCode shows the primary orchestrator, subagents, commands, and shared skills. For Claude Code, start one interactive session in the repository and accept the workspace trust dialog, then confirm the workflow commands appear — `/ai-feature` plus the pre- and post-workflow entry points `/ai-blueprint`, `/ai-docs`, `/ai-spec`, and `/ai-handoff` — and that the agents in `.claude/agents/` are listed.

## Phase 2 — Three-task trial

Use exactly one implementation worktree for:

1. A small self-contained feature.
2. A bug fix with a regression test.
3. A change crossing two module boundaries.

Seed safe defects in a disposable branch to measure reviewer effectiveness: missing authorization, duplicate-request race, swallowed error, skipped test, and non-atomic state change.

## Phase 3 — Calibrate

For each miss or false positive, identify whether the durable fix belongs in the spec template, an invariant, a skill, a deterministic check, a permission, or the test suite. Record the decision in the run retrospective.

## Phase 4 — Production use

Start with one write-capable workflow and two independent read-only reviewers. Human review remains mandatory. Treat every deployment as staged and observable.

## Phase 5 — Scale

After 20–30 tasks show low escaped defects, low scope drift, reliable gates, and useful review precision, increase to 2–4 worktrees partitioned by module ownership. Add specialized migration, performance, API-compatibility, and incident-reproduction roles only when recurring work justifies them.

## Metrics

| Metric | Why it matters |
|---|---|
| First-pass gate rate | Initial implementation quality |
| Reviewer precision and catch rate | Review usefulness |
| Escaped defect rate | Real quality outcome |
| Human rewrite ratio | Agent alignment |
| Scope-drift rate | Constraint compliance |
| Test-integrity incidents | Shortcut detection |
| Change-failure/rollback rate | Release safety |
| Cycle time and cost per merged task | Delivery efficiency |

Do not optimize for lines of code or number of agent commits.

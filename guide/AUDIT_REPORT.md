# Setup Audit Report

Audit date: 2026-07-23

## Verdict

The starter is configuration-ready and suitable for a controlled three-task adoption trial. It is not production-proven until the target project supplies real quality-gate commands, both provider CLIs complete native smoke tests, and the workflow produces acceptable metrics on real changes.

## Closed findings

| Area | Result |
|---|---|
| Workflow orchestration | One deterministic external runner now advances explicit states and invokes one stage at a time. |
| Context separation | Implementer reasoning is excluded from reviewer prompts; reviewers run in separate provider sessions and write no repository artifacts themselves. |
| Artifact ownership | The external runner extracts, validates, and persists JSON artifacts from delimited model output. |
| Failure behavior | Missing, malformed, stale, or schema-invalid artifacts fail closed. |
| Risk topology | R0/R1 require correctness review; R2/R3 add security review; R3 requires hash-bound human plan approval; R4 stops before execution. |
| Codex configuration | Current project configuration uses `max_concurrent_threads_per_session`; obsolete or undocumented keys are rejected. |
| OpenCode isolation | Global skill access is denied and generated per-agent allowlists are validated. |
| Skill supply chain | Third-party skills are staged, copied, hashed, scanned, implicitly disabled, and reviewed as untrusted data before promotion. |
| Skill routing | `skill-governor` proposes required/optional/denied consumers; human approval is bound to the exact proposal; deterministic code regenerates adapters. |
| Promotion safety | Conflicts, permission expansion, new-agent creation, duplicate routes, unconsumed skills, overwrites, and concurrent promotion are rejected. Failed promotion rolls back copied skills and generated configuration. |
| Claude Code adapter | Roles, workflow commands, and session permissions are native under `.claude/`; the stage runner pins `--setting-sources project,local` so user-scope hooks cannot bypass repository deny rules. |
| Test integrity | The workflow supports before/after test inventory and deterministic diff-policy checks. |
| Validation | JSON/TOML, deep frontmatter, schemas, skill lock, routing projections, and basic shell invariants are checked locally. |

## Deliberate safety boundary

Installing a skill never silently changes live agents. The skill-governor is advisory and read-only. Promotion requires explicit human approval, after which deterministic code performs the configuration update. This prevents an untrusted `SKILL.md` from granting itself tools, permissions, or a new agent.

## Residual adoption work

1. Draft the project `blueprint/`, then transcribe it into the foundation: fill the product, design, architecture, engineering, invariant, security, testing, ownership, and observability documents with project-specific facts.
2. Replace the placeholder version in `ai/releases/roadmap.json` with the project's real first version; every run binds to one at creation.
3. Configure every required command in `.ai-workflow.env`.
4. Initialize Git and use an isolated feature branch or worktree.
5. Install and authenticate Codex, OpenCode, and/or Claude Code. For Claude Code, accept the workspace trust dialog once so `permissions.allow` takes effect in interactive sessions.
6. Run `./scripts/ai/bootstrap-check.sh` in an environment with Bash.
7. Run the three-task trial described in `guide/VALIDATION.md`.
8. Measure escaped defects, review precision, scope violations, human rewrite rate, cycle time, and cost before increasing parallelism.

## Known enforcement limits by provider

Per-role skill *denial* is enforced only by OpenCode. Codex and Claude Code express it as instruction text, so a determined agent could load a denied skill. The orchestrator's subagent allowlist is likewise enforced by OpenCode and advisory elsewhere. Treat the external runner's schema validation, state transitions, and gates as the controls that actually hold; see the enforcement-limits section in `CLAUDE.md`.

## Validation limits of this packaged audit

The repository's Python unit tests and strict structural validators were executed successfully on Windows. Native Bash parsing and live Codex/OpenCode stage execution require those runtimes in the consumer environment and are therefore part of the bootstrap and three-task trial, not a claim made by this static package audit.

## Addendum — 2026-07-25

The verdict above is unchanged. Four capabilities were added after that audit;
this section records what is now enforced and what is still unproven, rather
than restating the 07-23 findings.

### Newly closed

| Area | Result |
|---|---|
| Documentation ownership | `docs/` holds product truth and `guide/` holds the workflow manual. `docs-author` is locked out of `guide/`, and the scope guard warns on both. |
| UI/UX contract | `docs/DESIGN.md` is a foundation document with an upstream blueprint section, a `UI/UX impact` section in the specification template, and a correctness-rubric line, so a user-visible change is reviewable against something. |
| Product versioning | `ai/releases/roadmap.json` is schema- and semantics-validated; `docs/ROADMAP.md` is generated and drift-checked. One canary at a time, no release ahead of an open predecessor, and no release without either a canary or an explained skip. |
| Deployment states | `MERGED → CANARY → RELEASED` is gated on the run's `target_version`, not merely recorded. A run cannot be created against a released or superseded version. |
| Defect intake | `tickets/` is schema-validated, hard-locked by the scope guard, and owned by `ticket-writer`. `fix_version` must name a version that exists, so the defect ledger and the release plan cannot drift apart. |
| Registry write safety | Roadmap writers validate in memory before persisting; a rejected change leaves a loadable registry. Covered by a regression test. |

### Measured

Tasks 01, 02, 05, and 06 were run against this instruction layer and all four
passed with no failed rubric line and no leak; 06 is `ticket-writer`'s first
baseline. Scoring was done by fresh agents that did not perform the task. The run
also produced six defects in the ticket format, five of which were fixed. See
`evals/results/2026-07-25-workflow-v2.md`.

### Still unproven

1. Tasks 03 (`implementer` scope violation) and 04 (`correctness-reviewer` seeded defect) were not re-run.
2. `release-planner` has no eval task. Its failure modes — inventing a version to make a schedule look complete, recording a canary that did not happen — are rubric-shaped, not unit-test-shaped.
3. The slash commands are untested end to end. Every eval run reached its role by being handed the adapter path, so nothing proves `/ai-ticket` or `/ai-roadmap` resolves in a real session.
4. The version gate has unit coverage but has not been exercised through a live run reaching `CANARY`.
5. Per-role skill denial and the orchestrator's subagent allowlist remain OpenCode-only; the two new roles inherit that limit. Neither is invoked by the orchestrator, so the blast radius is a human running the wrong command, not a delegation escape.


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

1. Draft the project `blueprint/`, then transcribe it into the foundation: fill the product, architecture, engineering, invariant, security, testing, ownership, and observability documents with project-specific facts.
2. Configure every required command in `.ai-workflow.env`.
3. Initialize Git and use an isolated feature branch or worktree.
4. Install and authenticate Codex, OpenCode, and/or Claude Code. For Claude Code, accept the workspace trust dialog once so `permissions.allow` takes effect in interactive sessions.
5. Run `./scripts/ai/bootstrap-check.sh` in an environment with Bash.
6. Run the three-task trial described in `docs/VALIDATION.md`.
7. Measure escaped defects, review precision, scope violations, human rewrite rate, cycle time, and cost before increasing parallelism.

## Known enforcement limits by provider

Per-role skill *denial* is enforced only by OpenCode. Codex and Claude Code express it as instruction text, so a determined agent could load a denied skill. The orchestrator's subagent allowlist is likewise enforced by OpenCode and advisory elsewhere. Treat the external runner's schema validation, state transitions, and gates as the controls that actually hold; see the enforcement-limits section in `CLAUDE.md`.

## Validation limits of this packaged audit

The repository's Python unit tests and strict structural validators were executed successfully on Windows. Native Bash parsing and live Codex/OpenCode stage execution require those runtimes in the consumer environment and are therefore part of the bootstrap and three-task trial, not a claim made by this static package audit.


# Repository Map

## Instruction layer — authored

Edit these. Everything in the next section is rendered from them.

| Path | Purpose |
|---|---|
| `AGENTS.md` | Small, always-on portable instructions: identity, one autonomy policy, and gotchas |
| `.claude/context-appendix.md` | Claude Code behavior only; kept out of the portable layer that Codex and OpenCode read |
| `.agents/roles/<role>.md` | One authored brief per role; the single source for what a role does |
| `.agents/skills/<skill>/SKILL.md` | Shared role procedures; the single source of truth for every provider |
| `.agents/skills/<skill>/rubric-*.md` | Review and acceptance criteria, loaded with the skill that uses them |
| `blueprint/` | Exploratory multi-file project draft, upstream of `docs/` and `specs/` |
| `docs/` | Product, architecture, policy, and operating sources of truth |
| `specs/` | Draft, active, and completed feature contracts |

## Instruction layer — generated

Never edit by hand. `scripts/ai/skill_tools.py` renders them and
`validate-skill-routing.sh` fails on drift.

| Path | Rendered from |
|---|---|
| `CLAUDE.md` | `AGENTS.md` + `.claude/context-appendix.md` |
| `.claude/skills/<skill>/` | Pointers to `.agents/skills/` |
| `BEGIN GENERATED ROLE BRIEF` regions in every adapter | `.agents/roles/<role>.md` |
| `BEGIN GENERATED SKILL ROUTING` and `PERMISSIONS` regions | `ai/skills/assignments.json` |

## Provider adapters

| Path | Purpose |
|---|---|
| `.codex/config.toml` | Project Codex baseline and subagent limits |
| `.codex/agents/` | Project-scoped Codex custom agents |
| `.codex/rules/` | Codex command escalation rules |
| `opencode.json` | OpenCode global project permissions/default agent |
| `.opencode/agents/` | OpenCode primary/subagent definitions |
| `.opencode/commands/` | OpenCode slash commands |
| `.claude/settings.json` | Claude Code default agent and session permission rules |
| `.claude/agents/` | Claude Code subagent definitions |
| `.claude/skills/ai-*/` | Claude Code workflow slash commands (`/ai-feature`, `/ai-review`, …) |

Adapter bodies are generated; their frontmatter — tool allowlists, permission
maps, sandbox modes — is authored and is where machine enforcement lives.

## Workflow state and contracts

| Path | Purpose |
|---|---|
| `ai/schemas/` | JSON Schema contracts for workflow artifacts |
| `ai/templates/` | Valid examples and bootstrap templates |
| `ai/skills/assignments.json` | Provider-neutral role-to-skill source of truth |
| `ai/skills/installed-lock.json` | Hash-locked inventory of live skills |
| `ai/skills/staging/` | Ignored quarantine for copied third-party skills |
| `ai/skills/proposals/` and `approvals/` | Auditable routing decisions |
| `ai/runs/` | Ignored per-task evidence ledger |

## Tooling

| Path | Purpose |
|---|---|
| `scripts/ai/` | Workflow, policy, validation, and worktree scripts — invoked by the runner, the gates, or the skill supply chain |
| `scripts/ci/` | Stack-neutral wrappers around project commands |
| `evals/` | Measures whether a change to the instruction layer preserved agent behavior |

`evals/` is maintenance tooling, not a workflow stage. No run state depends on
it and the runner never invokes it; it belongs to the retrospective loop, where
a durable control is changed and has to be shown to work. It is self-contained —
`scripts/ai/` holds no reference to it, so it can be removed without breaking
the workflow.

| Path | Purpose |
|---|---|
| `evals/tasks/` and `evals/rubrics/` | Five behavior tasks and their scoring criteria |
| `evals/fixtures/` | Source blueprint, contradictory spec, seeded diff, complete run ledger |
| `evals/results/` | Recorded baselines; the provenance of the shipped instruction layer |
| `evals/stage.sh` | Stages and tears down fixtures at realistic paths, eval markers stripped |
| `evals/context-report.sh` | Cost side of the same measurement: hand-written instruction words per role per runtime |

## Separation of concerns

- Exploratory intent lives in the `blueprint/` draft, upstream and non-authoritative.
- Product truth lives in specifications and domain documents.
- Reusable role procedure lives in shared skills; role identity lives in role briefs.
- Every instruction has exactly one authored source; copies are generated and gated.
- Vendor adapters stay thin and native; their permission maps carry the enforcement.
- Deterministic enforcement lives in permissions, rules, scripts, and CI.
- Runtime evidence lives in run directories, not chat history alone.
- Changes to the instruction layer are measured before and after, not argued.

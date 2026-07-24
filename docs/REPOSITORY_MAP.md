# Repository Map

| Path | Purpose |
|---|---|
| `AGENTS.md` | Small, always-on portable instructions |
| `blueprint/` | Exploratory multi-file project draft, upstream of `docs/` and `specs/` |
| `docs/` | Product, architecture, policy, and operating sources of truth |
| `specs/` | Draft, active, and completed feature contracts |
| `.agents/skills/` | Shared role procedures; the single source of truth for every provider |
| `.codex/config.toml` | Project Codex baseline and subagent limits |
| `.codex/agents/` | Project-scoped Codex custom agents |
| `.codex/rules/` | Codex command escalation rules |
| `opencode.json` | OpenCode global project permissions/default agent |
| `.opencode/agents/` | OpenCode primary/subagent definitions |
| `.opencode/commands/` | OpenCode slash commands |
| `.claude/settings.json` | Claude Code default agent and session permission rules |
| `.claude/agents/` | Claude Code subagent definitions (generated routing blocks) |
| `.claude/skills/<skill>/` | Generated pointers to `.agents/skills/`; never edit by hand |
| `.claude/skills/ai-*/` | Claude Code workflow slash commands (`/ai-feature`, `/ai-review`, …) |
| `ai/schemas/` | JSON Schema contracts for workflow artifacts |
| `ai/templates/` | Valid examples and bootstrap templates |
| `ai/skills/assignments.json` | Provider-neutral role-to-skill source of truth |
| `ai/skills/installed-lock.json` | Hash-locked inventory of live skills |
| `ai/skills/staging/` | Ignored quarantine for copied third-party skills |
| `ai/skills/proposals/` and `approvals/` | Auditable routing decisions |
| `ai/runs/` | Ignored per-task evidence ledger |
| `scripts/ai/` | Workflow, policy, validation, and worktree scripts |
| `scripts/ci/` | Stack-neutral wrappers around project commands |

## Separation of concerns

- Exploratory intent lives in the `blueprint/` draft, upstream and non-authoritative.
- Product truth lives in specifications and domain documents.
- Reusable role procedure lives in shared skills.
- Vendor adapters stay thin and native.
- Deterministic enforcement lives in permissions, rules, scripts, and CI.
- Runtime evidence lives in run directories, not chat history alone.

# Sources and Audit Notes

Validated again on 2026-07-23 against the following primary documentation:

- [Bun: Rewriting Bun in Rust](https://bun.com/blog/bun-in-rust)
- [Codex: Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
- [Codex: Configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)
- [Codex: AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- [Codex: Rules](https://learn.chatgpt.com/docs/agent-configuration/rules)
- [Codex: Build skills](https://learn.chatgpt.com/docs/build-skills)
- [OpenCode: Agents](https://opencode.ai/docs/agents/)
- [OpenCode: Permissions](https://opencode.ai/docs/permissions/)
- [OpenCode: Skills](https://opencode.ai/docs/skills/)
- [OpenCode: Commands](https://opencode.ai/docs/commands/)
- [OpenCode: CLI](https://opencode.ai/docs/cli/)
- [skills.sh CLI](https://www.skills.sh/docs/cli)
- [vercel-labs/skills](https://github.com/vercel-labs/skills)

## Important compatibility notes

- Codex project config, rules, and custom agents load only for trusted projects.
- Codex custom agents are standalone TOML files under `.codex/agents/`; the format may evolve.
- Codex rules are experimental and control escalation outside the sandbox, not arbitrary shell policy inside every environment.
- OpenCode permission matching is ordered; the last matching rule wins.
- OpenCode users can manually invoke visible subagents even when a primary agent's task whitelist excludes them.
- Cross-provider orchestration needs an external runner or human; native provider agents do not call the other provider runtime.
- Model names are intentionally not pinned in this starter.
- The current Codex concurrency key is `agents.max_concurrent_threads_per_session`; the legacy `max_threads` alias and an undocumented `max_depth` key are not used.
- skills.sh does not provide a repository post-install governance hook in its documented CLI, so this starter uses a staging wrapper.

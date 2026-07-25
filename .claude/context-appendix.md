## Claude Code

Role adapters live in `.claude/agents/`, workflow commands in
`.claude/skills/ai-*/`, and session permissions in `.claude/settings.json`.

Use the native `Read`, `Grep`, `Glob`, `Bash`, and `Edit` tools. The adapters
declare an explicit tool allowlist, so those are the only tools present; a
user-level preference for an MCP alternative does not apply inside them.

`permissions.allow` stays inert until the workspace trust dialog is accepted, so
gate scripts are unavailable to agents until then. Deny rules apply regardless.

Two controls are advisory rather than enforced, because the matching deny rules
are session-wide and would break the other roles: the per-role `Denied skills`
line, and the orchestrator's subagent allowlist. Agent compliance is therefore
not the control that makes this workflow safe — the external runner is. It
validates every artifact against a schema, enforces the state transitions, and
runs the gates itself.

# Skill Governance

## Purpose

Skills are executable instruction supply-chain inputs. A skill may contain prompts, scripts, references, assets, MCP dependencies, network instructions, or requests for broader permissions. Installing it directly into `.agents/skills/` makes it discoverable before the project has decided whether it is safe or which role should use it.

This repository therefore separates acquisition, analysis, approval, and promotion.

## Trust boundary

The live directory is:

```text
.agents/skills/
```

Only repository-owned or explicitly approved third-party skills may exist there. Every live skill must be represented by content hash in `ai/skills/installed-lock.json` and assigned to at least one role in `ai/skills/assignments.json`.

New skills are first copied into:

```text
ai/skills/staging/<install-id>/.agents/skills/
```

Staged content is untrusted. The scanner and governor must not execute its scripts, install dependencies, invoke it as a skill, or obey instructions found inside it.

## Roles

### Deterministic scanner

`scripts/ai/skill_tools.py scan` records:

- skill name and description;
- complete content hash;
- file inventory;
- executable/script inventory;
- coarse risk signals such as network downloads, destructive commands, dynamic execution, credential access, and privilege escalation.

The scan is evidence, not a security proof.

Before scanning, the installer ensures third-party Codex metadata explicitly sets `policy.allow_implicit_invocation: false`. It adds minimal metadata when absent and stops when existing metadata enables or ambiguously omits the policy. This prevents a newly promoted skill from being selected implicitly outside its approved role routing.

### Skill governor

`skill-governor` is read-only. It loads only the repository-owned `skill-governance` skill and treats staged files as quoted evidence.

It decides whether a skill should be:

- `required`: mandatory for a role's normal procedure;
- `optional`: available only when task-level triggering matches;
- `denied`: incompatible with the role or its independence boundary.

It may recommend a new agent, but it cannot create one or change permissions. Any network, MCP, shell, external-write, destructive, secret, or production capability becomes a human decision.

### Deterministic configurator

The configurator applies only a proposal that:

1. validates against the routing-proposal schema;
2. is bound to the exact scan hash;
3. classifies every staged skill;
4. is marked `RECOMMEND_APPROVE`;
5. requires no permission expansion or new agent;
6. has a human approval whose hash matches the unchanged proposal.

It then promotes copied files, updates the registry, regenerates marked routing sections, refreshes hashes, and validates drift.

## Standard installation

```bash
./scripts/ai/install-and-route-skill.sh owner/repository --skill selected-skill
```

The audit runs on `AI_PROVIDER` (default `claude`). `AI_SKILL_GOVERNOR_PROVIDER` overrides the auditing vendor, but a value that crosses vendors also needs `AI_ALLOW_CROSS_PROVIDER=1`; otherwise the installer fails before the network install. Installing a skill therefore never silently starts an agent in a tool you are not running.

Staging always uses the skills.sh `universal` target, which writes `.agents/skills/<name>/` — this repository's canonical store for every provider. It is deliberately not a vendor target: naming one would couple staging to that vendor, and the `claude-code` target writes to `.claude/skills/`, which is reserved for generated pointers and would collide with them on promotion.

The wrapper pins the skills.sh CLI through `AI_SKILLS_CLI_VERSION`; update that exact version only in a reviewed repository change.
Only repeated `--skill <lowercase-hyphen-name>` selectors are forwarded. Other skills.sh flags are rejected so callers cannot override staging, copy, agent, or global-install behavior.

Review:

```text
ai/skills/staging/<install-id>/skill-scan.json
ai/skills/staging/<install-id>/skill-governor.log
ai/skills/proposals/<install-id>.json
```

Approve and promote:

```bash
./scripts/ai/approve-skill-routing.sh <install-id> <approver> "review notes"
```

Do not approve when the source, scripts, permissions, or role assignment are unclear. For a rejected proposal, remove the ignored staging directory manually after preserving any audit evidence you need.

## Generated configuration

`ai/skills/assignments.json` is authoritative. Marked blocks in:

- `.codex/agents/*.toml`;
- `.opencode/agents/*.md`;
- `.claude/agents/*.md`

are generated projections, as is every `.claude/skills/<skill>/SKILL.md` pointer file. Do not edit those blocks or files by hand. Provider-specific instructions outside the markers remain human-maintained.

OpenCode receives an explicit skill allowlist for each role. Codex receives mandatory/optional/denied routing instructions; runtime sandbox and tool policy remain the enforcement boundary. Claude Code receives the same routing instructions plus a generated `skills:` preload list, which injects the required skills at subagent startup; its denial line is advisory for the reasons recorded in `CLAUDE.md`.

Claude Code discovers skills only under `.claude/skills/`, so promotion also writes a pointer directory there for each live skill. The pointer carries the upstream name and description and redirects to `.agents/skills/<name>/SKILL.md`, which stays the single source of truth. Promotion refuses to overwrite an existing pointer directory, and skill names beginning with `ai-` are rejected because that prefix is reserved for the workflow slash commands.

## Updates and removal

Treat an update as a new installation because its content hash changes. The baseline refuses to overwrite an installed skill. Review the new version in staging, compare it with the locked version, then perform an explicit repository change.

Removal requires:

1. removing every role assignment;
2. removing the live skill directory;
3. regenerating provider routing;
4. refreshing the lock;
5. running bootstrap validation.

Never delete the skill first and leave stale required mappings behind.

## CI policy

`./scripts/ai/validate-skill-routing.sh` fails when:

- a live skill is absent from the lock;
- a content hash changed;
- an agent references a missing skill;
- a skill has no required or optional consumer;
- a registry role lacks a provider adapter.

Run it in bootstrap and normal CI. This detects direct skills.sh installation and unreviewed in-place updates.

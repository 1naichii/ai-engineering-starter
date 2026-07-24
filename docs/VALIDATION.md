# Validation

## Static validation

`./scripts/ai/bootstrap-check.sh` verifies required paths, parses every JSON and TOML file, deeply parses the mapping subset used by OpenCode YAML frontmatter, validates every example artifact, checks skill lock/assignment drift, and checks every Bash script with `bash -n`.

When `jsonschema` is unavailable, the starter uses its built-in strict validator for the schema keywords used by this repository rather than degrading to top-level required keys. Install `jsonschema` for full Draft 2020-12 validation.

If Codex is installed, it also parses the rule file through `codex execpolicy check`. Set `AI_VALIDATE_PROVIDER_CONFIGS=1` to ask an installed OpenCode CLI to resolve its full configuration.

## Runtime validation

Static syntax does not prove an agent runtime loaded project configuration. In a disposable trial repository:

1. Trust the repository in Codex and ask it to list loaded instructions/custom agents.
2. Confirm `.codex/rules/safety.rules` blocks `git reset --hard` without executing it.
3. Confirm OpenCode selects `orchestrator` and displays the configured subagents/skills.
4. Confirm the implementer can edit source and reviewers cannot.
5. Confirm both runtimes refuse push and destructive commands, and that `git add`, `git commit`, and `git merge` prompt rather than run unattended.
6. Confirm `./scripts/ai/scope-guard.sh` fails on a staged change under `specs/` or `blueprint/` (it runs inside the fast and full gates).
7. Confirm the pre- and post-workflow commands resolve: the blueprint, docs, spec, and handoff entry points drive `blueprint-author`, `docs-author`, `spec-writer`, and `release-facilitator` respectively.
8. Run the seeded-defect trial from `docs/ADOPTION_GUIDE.md`.

## Schema validation

Install the optional validator in your project tooling:

```bash
python3 -m pip install jsonschema
./scripts/ai/bootstrap-check.sh
```

Pin it in your normal development environment rather than installing it automatically from an agent workflow.

## Skill routing validation

`./scripts/ai/validate-skill-routing.sh` checks live skill hashes, assignment completeness, missing skills, duplicate assignment modes, and provider-adapter coverage. It intentionally fails after a direct or in-place skill installation until the governed workflow updates the lock and registry.

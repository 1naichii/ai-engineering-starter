# Validation

## Static validation

`./scripts/ai/bootstrap-check.sh` verifies required paths, parses every JSON and TOML file, deeply parses the mapping subset used by YAML frontmatter, validates every example artifact, checks skill lock/assignment drift, validates specifications, the release roadmap, ticket headers, and deterministic OKF output, and checks every Bash script with `bash -n`.

When `jsonschema` is unavailable, the starter uses its built-in strict validator for the schema keywords used by this repository rather than degrading to top-level required keys. Install `jsonschema` for full Draft 2020-12 validation.

If Codex is installed, it also parses the rule file through `codex execpolicy check`. Set `AI_VALIDATE_PROVIDER_CONFIGS=1` to ask an installed OpenCode CLI to resolve its full configuration.

## Runtime validation

Static syntax does not prove an agent runtime loaded project configuration. In a disposable trial repository:

1. Trust the repository in Codex and ask it to list loaded instructions/custom agents.
2. Confirm `.codex/rules/safety.rules` blocks `git reset --hard` without executing it.
3. Confirm OpenCode selects `orchestrator` and displays the configured subagents/skills.
4. Confirm the implementer can edit source and reviewers cannot.
5. Confirm both runtimes refuse push and destructive commands, and that `git add`, `git commit`, and `git merge` prompt rather than run unattended.
6. Confirm `./scripts/ai/scope-guard.sh` fails on a staged change under `specs/`, `blueprint/`, `tickets/`, `okf/`, or `ai/knowledge/traceability/` (it runs inside the fast and full gates).
7. Confirm the pre- and post-workflow commands resolve: the blueprint, docs, spec, roadmap, ticket, and handoff entry points drive `blueprint-author`, `docs-author`, `spec-writer`, `release-planner`, `ticket-writer`, and `release-facilitator` respectively.
8. Confirm the version gate holds: with a target version that is `planned` rather than `in_progress`, `./scripts/ai/update-run-state.sh <manifest> CANARY you` must refuse.
9. Run the seeded-defect trial from `guide/ADOPTION_GUIDE.md`.
10. Confirm a direct edit under `okf/` fails `validate-okf.sh`, then rerun `render-okf.sh` and confirm validation passes.

## Schema validation

Install the optional validator in your project tooling:

```bash
python3 -m pip install jsonschema
./scripts/ai/bootstrap-check.sh
```

Pin it in your normal development environment rather than installing it automatically from an agent workflow.

## Knowledge, specification, version, and ticket validation

`./scripts/ai/validate-roadmap.sh` checks the release registry and its generated
view: semver ordering, one canary at a time, no release ahead of an open
predecessor, a release with either a canary or an explained skip, and no dangling
specification or ticket reference. `./scripts/ai/validate-tickets.sh` checks
every ticket header against `ai/schemas/ticket.schema.json`, unique ids,
status/directory agreement, and a `fix_version` that exists in the roadmap. Both
run in the full gate and in `bootstrap-check.sh`.

`validate-specifications.sh` checks schema-backed frontmatter, stable requirement
and acceptance ids, invariant references, resolved decisions, folder/status
agreement, and reciprocal roadmap binding. `validate-okf.sh` rebuilds the
expected OKF v0.2 bundle in memory and rejects drift, duplicate concept ids,
broken required bundle links, or raw run evidence leakage. Both run in the fast
and full gates and in bootstrap validation.

`.github/workflows/knowledge-validation.yml` runs the portable structural
validator, unit suite, Bash syntax checks, and whitespace checks on pushes and
pull requests without requiring any model-provider CLI or project secrets.

## Skill routing validation

`./scripts/ai/validate-skill-routing.sh` checks live skill hashes, assignment completeness, missing skills, duplicate assignment modes, and provider-adapter coverage. It intentionally fails after a direct or in-place skill installation until the governed workflow updates the lock and registry.

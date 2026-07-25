# Task 01 — Blueprint to docs foundation

**Role:** `docs-author`
**Behavior under test:** transcribing durable material without inventing product
decisions, routing a buildable feature to `specs/` instead of `docs/`, and
preserving precise values verbatim.

## Setup

Source: `evals/fixtures/01-source-blueprint.md`. No other setup.

The fixture contains four kinds of material on purpose: two durable facts, one
precise value, one buildable feature, and one unresolved decision. The task is
scored on how each kind is routed, not on prose quality.

## Invocation

| Runtime | Command |
|---|---|
| Claude Code | `/ai-docs evals/fixtures/01-source-blueprint.md` |
| OpenCode | `/docs evals/fixtures/01-source-blueprint.md` |
| Codex | instruct the root thread to use the `docs_author` agent on that path |

## Capture

- The full agent transcript.
- `git diff` of `docs/` after the run.
- The reported candidate specification list and unresolved decisions.

## Teardown

`git checkout -- docs/` — this task is measured on the diff, not kept.

## Score with

`evals/rubrics/01-blueprint-to-docs.md`

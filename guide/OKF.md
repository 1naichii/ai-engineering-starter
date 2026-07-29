# Open Knowledge Format

This repository publishes an Open Knowledge Format v0.2 bundle under `okf/`.
It is a generated read model, not a second source of product truth.

## Authority

| Knowledge | Canonical source |
|---|---|
| Exploratory intent | `blueprint/` |
| Product and architecture foundation | `docs/` |
| Feature contracts | `specs/` |
| Defects | `tickets/` |
| Release membership and status | `ai/releases/roadmap.json` |
| Merge-bound durable requirement trace | `ai/knowledge/traceability/` |
| Human/agent-readable projection | `okf/` |

Generated provider adapters, `CLAUDE.md`, `docs/ROADMAP.md`, and raw
`ai/runs/` logs are deliberately excluded. Run logs may contain sensitive data
and are not durable repository knowledge.

## Commands

```bash
bash scripts/ai/render-okf.sh
bash scripts/ai/validate-okf.sh
bash scripts/ai/validate-specifications.sh
bash scripts/ai/publish-okf-evidence.sh <run-dir> <merge-sha> <human-approver>
```

`render-okf.sh` parses the allow-listed canonical sources in
`ai/knowledge/okf-profile.json`, builds an in-memory graph, and deterministically
renders Markdown concepts plus directory indexes. `validate-okf.sh` renders the
same graph in memory, rejects missing, extra, or drifted files, validates every
concept's `type`, and rejects broken required bundle links or raw run paths.

## Engineering profile

OKF leaves type taxonomies and custom frontmatter to producers. This repository
uses an `engineering` extension for stable ids, authority, workflow status,
target versions, repository paths, and typed relationships. Standard OKF v0.2
fields still carry provenance and trust: `sources`, `generated`, `verified`,
`status`, and optionally `stale_after`.

The graph qualifies locally scoped ids:

```text
SPEC-001
SPEC-001#REQ-001
SPEC-001#AC-001
INV-DATA-001
TICKET-001
RELEASE-1.0.0
```

Specifications and tickets may move between lifecycle directories. The stable
id, not the current path, is the concept identity.

## Run and release flow

At run creation, the manifest records hashes of the frozen specification
snapshot and the expected knowledge bundle. Implementation evidence maps every
`REQ-*` to implementation path/symbol and test path/id. After the full gate,
the verifier must cover every `AC-*` and original finding exactly once. A PASS
cannot contain a failed or unverifiable criterion, unresolved finding, failed
integrity/scope check, or blocker.

The runner writes `traceability-draft.json` in the ignored run directory at
`READY_FOR_HUMAN`. After a human merge, `publish-okf-evidence.sh` binds that
draft to the immutable merge commit, writes a sanitized record under
`ai/knowledge/traceability/`, records the merge SHA in the manifest, and renders
the OKF bundle. Publication accepts only a full immutable object ID and requires
that commit to be reachable from `AI_INTEGRATION_REF` (default `origin/main`). It
never replaces existing durable evidence for the same specification and requires
the merge's exact changed-path set, file modes, and Git blobs to match the
reviewed final diff. It copies no raw logs, credentials, tokens, or personal data.

## Generated-file policy

Do not edit `okf/` or `ai/knowledge/traceability/` by hand. OpenCode and Claude
deny direct implementation-role edits to those paths; provider-neutral drift
validation is the control that holds. A generated change is valid only when the
renderer reproduces it byte for byte.

Publication and archival create tracked post-merge lifecycle changes. A human
reviews and commits that finalization diff before worktree cleanup; agents never
stage or commit it.

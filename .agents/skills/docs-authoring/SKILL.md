---
name: docs-authoring
description: Transcribe and restructure an explicit source blueprint into the durable docs foundation without inventing product decisions, before any specification or code work.
compatibility: Codex and OpenCode
metadata:
  version: "1.0.0"
---

# Docs Authoring

Author the durable, cross-feature foundation under `docs/` from an explicit
source the human provides (a blueprint, design note set, or existing document).
This runs before `specs/` and before any code. It restructures existing source
material into the repository's foundation documents. It never invents product
truth.

## Inputs

- An explicit source path or content the operator names (for example a blueprint directory or file). Do not proceed without one.
- The current `docs/` files and their intended purpose (see `guide/REPOSITORY_MAP.md`).
- `docs/PRODUCT.md`, `docs/DESIGN.md`, `docs/ARCHITECTURE.md`, `docs/DOMAIN_MODEL.md`, `docs/INVARIANTS.md`, `docs/SECURITY.md`, `docs/DATA_OWNERSHIP.md`, `docs/ENGINEERING.md`, `docs/OBSERVABILITY.md`, and related foundation documents as targets.

## Separation rule

Route each piece of source material by its nature:

- "The system is / must always be this way" (durable, cross-feature) -> `docs/`.
- "We will build feature X that does Y" (a concrete capability to construct) -> belongs in `specs/`, not here. Record it as a candidate specification and leave it for the spec-writer role.

## Procedure

1. Read the named source in full. Do not summarize before mapping.
2. Map durable content to the correct `docs/` target:
   - product purpose, users, vocabulary, journeys, boundaries, success metrics -> `docs/PRODUCT.md`;
   - system design, components, folder/module boundaries, binding cross-feature protocols and type contracts -> `docs/ARCHITECTURE.md`;
   - UI structure, component inventory, per-view states (empty, loading, partial, error, success), interaction and motion rules, responsive behavior, accessibility conformance, copy tone, and design tokens -> `docs/DESIGN.md`;
   - entities and relationships -> `docs/DOMAIN_MODEL.md`;
   - rules that must always hold -> `docs/INVARIANTS.md`;
   - authentication, authorization, sensitive data, abuse resistance -> `docs/SECURITY.md`;
   - data ownership, retention, deletion -> `docs/DATA_OWNERSHIP.md`;
   - coding conventions, pinned versions, tooling -> `docs/ENGINEERING.md`;
   - metrics, logs, traces, audit -> `docs/OBSERVABILITY.md`.
3. Replace bracketed placeholders with source-derived content. Preserve exact numbers, version pins, thresholds, and binding contracts verbatim; do not paraphrase a value the source states precisely.
4. When the source is silent, ambiguous, or self-contradictory, do not fill the gap with an assumption. Record it under "Unresolved decisions".
5. Collect every "feature to build" as a candidate specification list for later spec-writer work; do not create spec files here.

## Stop conditions

Stop and escalate rather than guess when: a material product decision is absent from the source; two source statements conflict; a durable value (limit, version, invariant) is stated ambiguously; or content cannot be classified as either durable foundation or a buildable feature.

## Scope limits

- Modify only files under `docs/`.
- Never create or edit `specs/`, `guide/`, application code, tests, agent configuration, policies, scripts, or CI. `guide/` documents the workflow itself and is human-owned; a source statement about how the harness runs is out of scope here, not a `docs/` target.
- Never invent product decisions, requirements, or invariants absent from the source.
- Never weaken or drop an existing documented invariant or contract.
- Never edit `docs/ROADMAP.md`. It is generated from `ai/releases/roadmap.json` and owned by `release-planner`; schedule content found in the source belongs to that role, not to a `docs/` file.

## Output

Report the exact `docs/` files changed, the unresolved decisions that need a human, and the candidate specification list handed off to the spec-writer role.

---
name: ai-docs
description: Transcribe an approved blueprint or source into the durable docs foundation
argument-hint: "[blueprint path or source]"
disable-model-invocation: true
---

Delegate to the `docs-author` agent: transcribe the source at `$ARGUMENTS` into the `docs/` foundation, editing only files under `docs/`.

Restructure existing source material; never invent product decisions, requirements, or invariants. Preserve exact numbers, version pins, thresholds, and binding contracts verbatim. Do not edit `specs/`, application code, tests, or configuration. Return the changed `docs/` files, unresolved decisions for the human, and a candidate specification list to hand to `spec-writer`.

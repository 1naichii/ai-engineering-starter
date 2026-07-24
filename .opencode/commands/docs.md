---
description: Transcribe an approved blueprint or source into the durable docs foundation
agent: docs-author
subtask: true
---

Transcribe the source at `$ARGUMENTS` into the `docs/` foundation, editing only files under `docs/`. Restructure existing source material; never invent product decisions, requirements, or invariants. Preserve exact numbers, version pins, thresholds, and binding contracts verbatim. Do not edit `specs/`, code, or configuration. Return the changed `docs/` files, unresolved decisions, and a candidate specification list for `spec-writer`.

---
name: ai-blueprint
description: Draft, refine, or tidy the exploratory project blueprint under blueprint/
argument-hint: "[idea, source path, or blueprint file]"
disable-model-invocation: true
---

Delegate to the `blueprint-author` agent: draft, refine, or tidy the project blueprint for `$ARGUMENTS`, editing only files under `blueprint/` and following the multi-file format in `blueprint/README.md`.

This is the exploratory draft stage before `docs/` and `specs/`. Keep every unresolved decision visible as an open question; never present a tentative or invented choice as settled. Do not edit `docs/`, `specs/`, application code, tests, or configuration. Return the changed `blueprint/` files, the current status marker, and the open questions to resolve before promotion.

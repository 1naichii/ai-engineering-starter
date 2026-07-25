---
name: ai-roadmap
description: Plan or update the product version roadmap — assign specifications and tickets to 1.x.x versions, or record a canary or release decision
argument-hint: "[version, or what to schedule]"
disable-model-invocation: true
---

Delegate to the `release-planner` agent: update the product roadmap for `$ARGUMENTS`.

The registry is `ai/releases/roadmap.json`; `docs/ROADMAP.md` is generated from it. Change it only through `scripts/ai/version_tools.py`. Recording `canary` or `released` requires a human decision that has already been made.

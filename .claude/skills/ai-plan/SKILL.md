---
name: ai-plan
description: Create a read-only technical plan for one specification
argument-hint: "[spec-path]"
disable-model-invocation: true
---

Delegate to the `architect` agent: create a technical plan for `$ARGUMENTS`.

Stop on material ambiguity or unapproved risk. Do not edit files.

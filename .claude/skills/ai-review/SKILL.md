---
name: ai-review
description: Run an independent adversarial correctness review against a specification
argument-hint: "[spec-path]"
disable-model-invocation: true
---

Delegate to the `correctness-reviewer` agent: review the current implementation against `$ARGUMENTS`. Determine the base reference from the current run manifest or `AI_BASE_REF`.

For risk R2 and above, also delegate to `security-reviewer` in a separate context and preserve both sets of findings verbatim.

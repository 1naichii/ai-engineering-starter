---
name: ai-fix
description: Remediate original review findings and add regression evidence
argument-hint: "[spec-path]"
disable-model-invocation: true
---

Delegate to the `fixer` agent: remediate the original findings for `$ARGUMENTS`.

Preserve every finding and disposition. Do not change the specification or weaken tests.

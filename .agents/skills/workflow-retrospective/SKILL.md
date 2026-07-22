---
name: workflow-retrospective
description: Improve the durable workflow when the same agent, review, test, scope, or validation failure pattern recurs; use after incidents or repeated verifier returns.
compatibility: Codex and OpenCode
metadata:
  version: "1.0.0"
---

# Workflow Retrospective

## Trigger

Use when the same error class occurs twice, an agent weakens a test, reviewers miss a CI/production defect, scope drift recurs, a dangerous command is attempted, or verifier repeatedly returns the task.

## Procedure

1. Preserve examples and identify the generating stage.
2. Distinguish requirement ambiguity, context failure, prompt failure, missing deterministic oracle, permission gap, and flaky infrastructure.
3. Choose the narrowest durable control.
4. Add a regression scenario for the workflow itself.
5. Trial the change on a safe task before scaling.

## Allowed durable outcomes

- Specification/template update
- `AGENTS.md` rule
- Shared skill procedure
- Test, linter, static check, or schema
- Permission or Codex rule
- Quality-gate or runner change

Do not finish with only “tell the agent to be more careful.” Record owner, change, evidence, expected metric, and review date.

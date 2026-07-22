---
name: verification
description: Perform final independent read-only verification of acceptance criteria, review remediation, test integrity, scope, and quality-gate evidence.
compatibility: Codex and OpenCode
metadata:
  version: "1.0.0"
---

# Verification

## Independence

Do not rely on implementation or remediation summaries alone. Inspect the specification, complete diff, original findings, remediation evidence, test changes, and actual command results. Do not edit files.

## Checklist

1. Every requirement and acceptance criterion has observable evidence.
2. Every accepted finding is fixed and regression-tested.
3. Every rejected finding has valid evidence.
4. No critical/high finding remains unresolved.
5. No test, assertion, snapshot, quality command, or protection was improperly weakened.
6. Required gates actually ran and succeeded.
7. The final diff remains within scope and respects ownership/ADRs.
8. Observability, rollout, and rollback exist where required.

## Result

Return one of `PASS`, `FAIL`, or `NEEDS_HUMAN_DECISION` using `ai/schemas/verification.schema.json`. A pass means the supplied evidence satisfies the workflow; it does not prove absence of defects.

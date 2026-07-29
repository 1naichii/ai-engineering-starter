---
name: verification
description: Perform final independent read-only verification of acceptance criteria, review remediation, test integrity, scope, and quality-gate evidence.
compatibility: Codex and OpenCode
metadata:
  version: "1.1.0"
---

# Verification

## Independence

Do not rely on implementation or remediation summaries alone. Inspect the frozen specification snapshot, complete diff, original findings, remediation evidence, test changes, and authoritative fast/full gate logs. Do not edit files.

## Criteria

Score the work against `rubric-definition-of-done.md`. It carries the criteria,
what counts as evidence for each, and when a line is `NOT_VERIFIABLE` rather
than `PASS`.

Two of its lines are where verification most often goes wrong, so check them
against the diff rather than against the artifacts describing it: a disposition
that claims a fix the diff does not contain, and a test suite whose fixtures make
the failure path unreachable.

## Result

Return one of `PASS`, `FAIL`, or `NEEDS_HUMAN_DECISION` using `ai/schemas/verification.schema.json`. Cover every `AC-*` and original finding exactly once. `PASS` allows only `PASS` criteria, `RESOLVED` or `REJECTION_VALID` findings, passing test integrity and scope, and no blockers. A pass means the supplied evidence satisfies the workflow; it does not prove absence of defects.

---
name: review-remediation
description: Classify and remediate independent review findings using minimal fixes, regression tests, and fast-gate evidence without changing the specification.
compatibility: Codex and OpenCode
metadata:
  version: "1.2.0"
---

# Review Remediation

## Inputs

- Active specification and approved plan
- Original correctness and security findings
- Complete diff and test evidence

## Procedure

For each original finding choose exactly one:

- `ACCEPTED`
- `REJECTED_WITH_EVIDENCE`
- `NEEDS_HUMAN_DECISION`

For accepted findings, identify root cause, apply the smallest complete fix, add a regression test that would fail without the correction, and run `./scripts/ai/fast-gate.sh`.

For rejected findings, preserve the original text and provide concrete source/test/spec evidence. Do not rewrite a finding to make rejection easier.

## Prohibited

Do not weaken tests, alter the spec, hide disagreements, close without evidence, broaden refactoring, or substitute comments for a fix.

Do not edit the foundation owned by other roles: never change files under `specs/`, `blueprint/`, or `tickets/`, and change `docs/` only when the specification names a docs deliverable and a human approves. The scope guard fails the gate on `specs/`, `blueprint/`, or `tickets/` changes and warns on `docs/` and `guide/` changes. A finding you are not fixing is recorded as a ticket by `ticket-writer`, not left in the run directory. Staging, committing, and merging are human decisions; leave work as a reviewable diff.

Never hand-edit or change `okf/` or `ai/knowledge/traceability/` during remediation. The scope guard hard-fails either path; post-merge release tooling owns them.

## Output

Return an artifact matching `ai/schemas/remediation.schema.json` plus changed files and gate evidence.

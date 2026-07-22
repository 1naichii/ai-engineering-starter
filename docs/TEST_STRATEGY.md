# Test Strategy

## Layers

| Layer | Purpose | Required when |
|---|---|---|
| Unit | Deterministic domain behavior | Business rules change |
| Integration | Database, queue, cache, filesystem, provider adapter | Boundary behavior changes |
| Contract | API, event, and provider contracts | Public/consumer contract changes |
| End-to-end | Critical user journey | High-value journey changes |
| Property/fuzz | Parsers, validators, serializers, state machines | Input space is large or hostile |

## Ownership

- The implementer may add tests but may not weaken acceptance tests.
- Acceptance-criteria changes require specification approval.
- A fixer adds a regression test for every accepted defect finding.
- A verifier checks evidence, not summaries alone.

## Integrity checks

Compare the base reference and head for deleted test files, new skips, removed assertions, changed snapshots, disabled quality commands, suppressions, and material coverage loss.

## Flaky tests

Flaky tests are defects. Record a reproducer, owner, and bounded quarantine only with human approval; do not hide them behind unlimited retries.

## Test evidence

Each run records command, exit code, timestamp, scope, and artifact path. A green status without command evidence is insufficient.

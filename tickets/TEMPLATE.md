---
id: TICKET-000
title: One sentence naming the wrong behavior, not the suspected cause
status: OPEN
severity: medium
type: bug
found_in: unreleased
fix_version: null
source: manual
affected_artifact: path/that/misbehaves
promoted_spec: null
owner: unassigned
created: YYYY-MM-DD
updated: null
closed_as: null
---

# TICKET-000 — [Title]

## Summary

[What is wrong, in one paragraph, stated as observable behavior. A ticket
describes a defect; it does not prescribe an implementation.]

## Reproduction

```text
[Exact command, request, or click path. An unreproducible report is evidence of
a problem, not a ticket — say so and record what varies.]
```

## Expected vs actual

- Expected: [What the specification, invariant, or design document requires, cited by ID]
- Actual: [What happens]

For a `defect-in-spec`, expected behavior is exactly what cannot be established.
Delete the two lines above and use this shape instead — naming both sides and
picking neither:

- Undecided: `REQ-xxx` requires [A]; `AC-yyy` requires [B]. Both cannot hold for [case].
- Wrong regardless of the answer: [why this is a defect under either resolution]
- Actual: [what happens today, and which side the implementation currently follows]

Do not resolve the contradiction here. Which side is correct is a product
decision, and recording a guess as the expectation is how a defect report
becomes an unreviewed specification change.

## Severity rationale

[Why this severity and not the one above or below it, in terms of consequence:
what a user or the business loses. Required — the level alone is not reviewable.]

## Evidence

- [Path into `ai/runs/<run_id>/`, a log excerpt, a failing test, a screenshot reference]

## Impact

- Who is affected: [Users, cohort, or internal role]
- Blast radius: [Data, availability, correctness, or cosmetic]
- Workaround: [None, or what it costs]

## Suspected invariants

- `INV-...` [or none identified]

## Acceptance for closure

- [ ] [Observable condition that proves the defect is gone]
- [ ] [Regression test that fails today and passes after the fix]

## Disposition history

| Date | Actor | Change |
|---|---|---|
| YYYY-MM-DD | [who] | Opened |

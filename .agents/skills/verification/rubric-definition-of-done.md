# Rubric: Definition of done

The criteria a change must meet before a human is asked to merge it. Used by
`verification` to decide `PASS`/`FAIL`, and by `release-handoff` to build the
go/no-go briefing.

Score each line `PASS`, `FAIL`, or `NOT_VERIFIABLE`. Every line needs evidence
you can point at — a file path, a line number, a command result. A line scored
from a summary is `NOT_VERIFIABLE`, not `PASS`.

## Coverage

- [ ] Every acceptance criterion has evidence, and the evidence exercises the
      criterion. A test whose name matches the criterion but whose assertions do
      not reach it is `NOT_VERIFIABLE`.
- [ ] Every requirement maps to an implementation location.
- [ ] Every invariant the specification lists as affected has an enforcement
      point in the change.

## Findings

- [ ] No critical or high finding is unresolved. If one is, it is explicitly
      escalated with a named human risk acceptance, not silently carried.
- [ ] Each `ACCEPTED` disposition has a fix in the diff that a reader can locate.
      A disposition claiming a change the diff does not contain fails this line —
      check the claim against the diff, not against the disposition text.
- [ ] Each `REJECTED_WITH_EVIDENCE` disposition cites concrete evidence, not an
      argument.

## Tests

- [ ] Relevant tests pass, and the gate log showing it exists.
- [ ] No test was removed, skipped, or weakened, and no assertion was loosened.
- [ ] Tests can fail for the reasons the specification cares about. A suite whose
      fixtures or mocks make the failure path unreachable is evidence of nothing.

## Operability

- [ ] Observability exists where the specification or plan requires it.
- [ ] Rollback or disablement exists for risky behavior, and it is present in the
      diff rather than only in the plan.
- [ ] Remaining risks are recorded, and the records agree across artifacts. Two
      artifacts disagreeing about the same risk fails this line.

## Scope

- [ ] The final diff stays within approved scope and respects directory
      ownership and ADRs.
- [ ] Deviations the implementer self-reported were either addressed or carried
      forward deliberately, not dropped.

## Notes

A `PASS` on this rubric means the supplied evidence satisfies the workflow. It
does not prove the absence of defects, and it is not a substitute for the human
merge decision.

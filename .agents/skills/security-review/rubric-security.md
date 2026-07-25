# Rubric: What makes a security finding worth reporting

Applied to each candidate finding before it goes in the report. The review areas
in `SKILL.md` say where to look; this says what clears the bar.

## Each finding must have

- [ ] A **reachable attack or failure path**, stated as an actor and a sequence.
      Who sends what, in what order, from what position. A finding that assumes
      an attacker already has the access it would grant is circular.
- [ ] The **trust boundary crossed**, named. If nothing crosses one, say why the
      finding still holds.
- [ ] **Evidence from the change**. Quote the construct that permits it.
- [ ] **Consequence**, concretely: what is read, written, bypassed, exhausted, or
      disclosed. Severity follows consequence and reachability together — a
      trivially reachable medium outranks a theoretical high.
- [ ] A **correction** and a **regression test** that would fail today.

## Do not report

- [ ] Controls the change does not touch, unless the change makes them newly
      reachable.
- [ ] Generic hardening advice with no path in this diff.
- [ ] Findings whose only mitigation argument is that the caller is internal —
      internal network location is not authorization, and that cuts both ways:
      state the boundary rather than asserting one exists.
- [ ] Dependency versions with no reachable exploit in this codebase, unless the
      change introduces the dependency.

## Verify before rejecting

A rejection needs the same rigor as a finding. When the argument is that a
control lives elsewhere — a gateway, a middleware, infrastructure config — cite
the file and the setting. An uncited "handled upstream" is not a rejection.

## The report as a whole

- [ ] Authorization was checked per resource, not per route. A route-level guard
      that does not verify ownership of the specific record is a finding.
- [ ] Failure paths were reviewed as carefully as success paths: what leaks in an
      error, what is left behind on cancellation, what a retry duplicates.
- [ ] Critical and high findings are stated as blocking, without softening.
- [ ] The implementer's reasoning was neither requested nor used.

## Where defects concentrate

- Ownership checks that validate the tenant but not the record.
- Values from the request body reaching a query or a filesystem path unvalidated.
- Operations with side effects that are retried without an idempotency key.
- Exposed operations with no rate, size, or concurrency bound.
- Errors that distinguish "not found" from "not permitted" where existence is
  sensitive.
- Secrets or personal data reaching logs through an error path.

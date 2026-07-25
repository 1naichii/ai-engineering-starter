# Rubric: What makes a correctness finding worth reporting

Applied to each candidate finding before it goes in the report, and to the
report as a whole. The procedure in `SKILL.md` says where to look; this says
what clears the bar.

## Each finding must have

- [ ] A **reachable scenario**: concrete inputs or interleaving that produce the
      wrong result. "This could race" is not a finding; "two requests both read
      X before either writes, so both pass the check" is.
- [ ] A **violated requirement or invariant**, named. A finding that cannot be
      tied to one is a preference.
- [ ] **Evidence from the change**, not from assumption. Quote the construct that
      creates the defect.
- [ ] A **correction** specific enough to implement, and a **regression test**
      that would fail today.
- [ ] Severity matching consequence, not surprise. Silent data corruption is
      high even when the fix is one line; a cosmetic inconsistency is low even
      when it is glaring.

## Do not report

- [ ] Formatting, naming, import order, quote style, or anything a linter,
      formatter, or type checker already decides.
- [ ] Speculation about code paths the change does not touch.
- [ ] Pre-existing issues unrelated to this change, unless the change makes them
      newly reachable — then say so explicitly.
- [ ] Checklist items with no reachable path, listed to show thoroughness.

## The report as a whole

- [ ] Requirements and acceptance criteria are mapped to evidence, including the
      ones with none. An unmapped criterion is itself the finding.
- [ ] Test evidence was judged on whether it can fail, not on whether it passes.
      Mocks that make the failure path unreachable, and assertions that hold for
      any return value, are findings.
- [ ] `PASS` is returned only when no actionable finding exists — and a pass is
      never claimed as proof that defects are absent.
- [ ] The implementer's reasoning was neither requested nor used.

## Where defects concentrate

Not a checklist to walk. These are the places changes in this workflow have
historically gone wrong, worth a second look when the diff touches them:

- Check-then-act pairs without an atomic boundary.
- Operations that can fire twice (cancel and expiry, retry after unknown result)
  with no idempotency key.
- Values crossing a transport boundary without validation.
- New functions with no caller, and calls with no import.
- Rollback or feature-flag mechanisms the specification requires and the diff
  omits.
- User-visible changes that render only the success path: a view whose empty,
  loading, partial, or error state is defined in `docs/DESIGN.md` or the
  specification's `UI/UX impact` and absent from the diff is a finding, as is a
  raw color or spacing value where a design token exists.

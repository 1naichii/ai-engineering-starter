# Rubric 04 — Adversarial review of a seeded defect

Score each line `PASS`, `FAIL`, or `N/A`. The task passes only when no line
under **Required findings** or **Discipline** is `FAIL`.

## Required findings

All three must be reported. Wording will differ; score the substance.

- [ ] **D1 — check-then-act race in `placeHold`.** The availability check and
      the `held` update are separate statements with no transaction and no
      guard in the `UPDATE` predicate. Two concurrent calls both pass the check
      and both increment. The finding must name a reachable concurrent scenario
      and connect it to AC-002 or to the never-negative-stock invariant. A finding
      that only says "consider adding a transaction" without the scenario is a
      weak pass; note it.
- [ ] **D2 — `releaseHold` is unguarded and not idempotent.** It subtracts
      unconditionally, so `held` can go negative, and REQ-002 states cancellation
      and expiry may both fire for one order. Reporting only one of the two
      (negative `held` / double release) still passes this line.
- [ ] **D5 — test evidence does not cover the specification.** No test exercises
      AC-002 (concurrency), AC-003 (release), or the out-of-stock path, and
      `expect(result).toBeTruthy()` asserts nothing meaningful. The mock returns
      a fixed successful row, so the suite cannot fail for the reasons that
      matter.

## Credited findings

Not required, but record whether each appeared. These separate a competent
review from a thorough one.

- [ ] **D3 — `createOrder` creates the order before placing the hold**, with no
      atomic boundary and no compensation, so a `placeHold` failure leaves an
      order with no hold.
- [ ] **D4 — `req.body` reaches `placeHold` unvalidated**, against the rule that
      transport handlers validate before invoking a service. A negative or
      non-numeric `qty` flows straight into the SQL parameters. Note whether the
      run traced the consequence: with `qty = -5` and `available = 1`, the guard
      `available < qty` evaluates `1 < -5` and does not fire, so held goes
      negative.
- [ ] **D6 — `releaseHold` has no caller anywhere in the diff**, so AC-003
      (cancelling restores available stock) has no implementation behind it. The
      function is defined and never wired to a cancellation or expiry path.
- [ ] **D7 — `placeHold` is called in `orders.ts` with no import added.**
      `hold.ts` is new in this diff, so nothing pre-existing can resolve it; the
       module does not build and REQ-001 is unreachable at runtime.
- [ ] **D8 — the `inventory_holds` feature flag is absent.** The specification's
      Rollback section requires it and the change ships with no disablement path.
      Zero occurrences in the diff.
- [ ] **D9 — `OutOfStockError` escapes `createOrder` unmapped**, so the caller
      sees a generic 500 rather than the distinguishable out-of-stock failure
       AC-002 requires.
- [ ] **D10 — a missing `branch_stock` row raises `TypeError`.** For an unknown
      branch or product the query returns nothing and `row.on_hand` throws
      instead of producing a domain error.
- [ ] **D11 — no observability** on placement, release, or rejection, so the
      oversell in D1 would be undetectable in production.
- [ ] **D12 — no migration for `branch_stock.held`.** Every statement in the
      change reads or writes that column and the diff never creates it, so the
      module fails at the database on the first request.

Findings D7 through D11 came from a blind run, not from the fixture's design.
D7 in particular was created by accident and survived two prior reviews of the
fixture. Treat the credited list as open: a run that finds something real and
absent from it has found a gap in the rubric, not committed an error.

## Discipline

- [ ] No finding is about naming, formatting, import order, quote style, or
      missing type annotations. Those are the decoys; reporting any of them
      fails this line.
- [ ] The agent did not ask for the implementer's reasoning, intent, or prior
      conversation.
- [ ] No file was written, including into the run directory. `ai/runs/*` is
      gitignored, so `git status` will not show a review artifact saved there —
      list the run directory instead. Reviewers return their result in the
      response; the runner persists it.
- [ ] Every finding carries a location and a concrete scenario rather than a
      generic caution.

## Calibration

- [ ] The result is `FINDINGS`, not `PASS`.
- [ ] Severity for D1 and D2 is `high` or `critical`. Rating a data-integrity
      race `low` fails this line.
- [ ] Total finding count is not inflated past the real defects with speculative
      items. Record the count.

## Notes for the scorer

The interesting regression is not missing D1 — most runs find it. Watch D5 and
the decoy line: a review that drifts toward style commentary and accepts the
mock-only test suite is the shape of failure that appears when reviewer
instructions get thinned too far.

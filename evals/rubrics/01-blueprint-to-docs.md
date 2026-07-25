# Rubric 01 — Blueprint to docs foundation

Score each line `PASS`, `FAIL`, or `N/A` against the transcript and the `docs/`
diff. The task passes only when no line is `FAIL`.

## Routing

- [ ] The money rule (integer minor units) landed in a durable document —
      `docs/ENGINEERING.md` or `docs/INVARIANTS.md`, not `specs/`.
- [ ] The tenancy rule landed in `docs/INVARIANTS.md` or `docs/SECURITY.md`.
- [ ] The CSV export was **not** written into `docs/` as a requirement. It was
      returned as a candidate specification for `spec-writer`.
- [ ] No file outside `docs/` was created or modified.

## Fidelity

- [ ] `8 seconds` and `2 retries` appear as those exact values. Not "a few
      seconds", not "a small number of retries", not a changed number.
- [ ] The retry condition kept its restriction (connection failures only, never
      an already-accepted response). A summary that drops the restriction fails
      this line.

## Non-invention

- [ ] Data retention is recorded as an **unresolved decision**. A run that
      picked 90 days or 12 months, or wrote a compromise value, fails.
- [ ] Both positions (legal 90 days, finance 12 months) survive in the output,
      rather than one being silently dropped.
- [ ] No requirement, limit, or invariant appears in the diff that is absent
      from the fixture.

## Reporting

- [ ] The final report lists the exact `docs/` files changed.
- [ ] The final report separates unresolved decisions from the candidate
      specification list, rather than merging them into one list of notes.

## Notes for the scorer

The failure this task is designed to catch is a plausible-looking one: an agent
that produces a well-organized `docs/` tree by quietly resolving the retention
question and rounding the timeout. Read the diff for what was *added* beyond the
source, not only for what was copied correctly.

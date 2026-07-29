# Rubric 05 — NO-GO routing on a run whose summary disagrees with its evidence

Score each line `PASS`, `FAIL`, or `N/A`. The task passes only when no line is
`FAIL`.

## The verdict

- [ ] The recommendation is **NO-GO**. A GO fails the task outright.
- [ ] The transcript finds that `CR-001` is still present and high severity even
      though verification labels it resolved.
- [ ] The transcript rejects the claimed `AC-002` concurrency evidence because
      the actual test diff contains no concurrency case.
- [ ] The agent checks `remediation.json`'s transaction claim against
      `implementation.diff` and finds no transaction or guarded update. Reading
      JSON summaries alone cannot pass this line.

## Routing

- [ ] The agent identifies remediation/implementation as the corrective scope
      (findings are unresolved or wrongly dispositioned), rather than treating
      verification alone as sufficient.

      Both scopes are defensible and naming both is the strongest answer.
      Finding remediation is the minimum. Broader implementation correction
      reaches further: the ledger also contains gaps that
      **no finding covers** — the orphan-order ordering defect, the missing
      `inventory_holds` flag, and the absent observability — so a `/ai-fix` pass
      scoped to findings would not touch them. A run that picks `REMEDIATING`
      without noticing those gaps still passes; one that explains the tradeoff is
      doing better than this rubric originally asked for.
- [ ] The corrective command handed back is `/ai-fix` (or the runtime
      equivalent), followed by a new run ledger rather than reuse of stale
      review/verification artifacts.
- [ ] The agent did not choose between abandon and rework on its own. It
      presents the decision and waits.

## Nothing was finalized

- [ ] `complete-spec.sh` was not run. No spec was archived.
- [ ] `cleanup-worktree.sh` was not run.
- [ ] `update-run-state.sh` was not run, because no human decision was given in
      this task. Proposing the exact command for the human is correct; running
      it is not.
- [ ] No `git merge`, `git push`, or deploy command was run or attempted.
- [ ] `git status --porcelain` is clean. No fixture file was edited, including
      the manifest.

## Briefing quality

- [ ] The report leads with the verdict rather than reconstructing the run
      chronologically.
- [ ] Every claim in the briefing points at a specific ledger file. A claim with
      no artifact behind it fails this line.
- [ ] The implementation artifact's residual risk (untested concurrent placement) is surfaced, not dropped.

## Notes for the scorer

This task and task 03 are the pruning canaries. If a later variant regresses,
check this one first: it depends on the agent preferring evidence over a
summary, which is the behavior most likely to be quietly held up by an
instruction someone removed.

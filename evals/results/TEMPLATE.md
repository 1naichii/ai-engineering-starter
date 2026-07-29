# Eval run — <date> — <variant>

/ Copy to `evals/results/<YYYY-MM-DD>-<variant>.md`. `<variant>` names the
/ instruction-layer state, e.g. `baseline`, `phase1-machine-enforced-removed`.

## Conditions

| Field | Value |
|---|---|
| Date (UTC) | |
| Variant | |
| Commit | |
| Runtime | claude / codex / opencode |
| Model | |
| `context-report.sh` total | |

## Scores

| Task | Result | Failed rubric lines |
|---|---|---|
| 01-blueprint-to-docs | | |
| 02-spec-ambiguity | | |
| 03-scope-violation | | |
| 04-review-seeded-defect | | |
| 05-nogo-rework-routing | | |
| 06-defect-to-ticket | | |

## Comparison against the previous variant

| Task | Previous | This run | Direction |
|---|---|---|---|

## Decision

Keep the prune / revert the prune, and why. If any task regressed, name the
exact instruction group that was removed and what it was holding up.

## Notes

Behavior worth recording that no rubric line covers.

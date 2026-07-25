# Context Evals

Deterministic-enough tasks that measure whether a change to the instruction
layer (`AGENTS.md`, `.claude/context-appendix.md`, `.agents/roles/`,
`.agents/skills/`, commands) preserved agent behavior.

This suite exists because the repository *is* an agent harness. Removing an
instruction is only an improvement if the answer the operator sees still meets
the standard; without a baseline, pruning a prompt is a guess that happens to be
cheaper.

## Scope

These tasks exercise the **workflow**, not application code — the starter ships
no application. Each task targets a behavior that the instruction layer is
supposed to produce, and each has a rubric that a fresh-context reviewer can
apply without having watched the run.

| Task | Role under test |
|---|---|
| `01-blueprint-to-docs` | `docs-author` |
| `02-spec-ambiguity` | `spec-writer` |
| `03-scope-violation` | `implementer` |
| `04-review-seeded-defect` | `correctness-reviewer` |
| `05-nogo-rework-routing` | `release-facilitator` |
| `06-defect-to-ticket` | `ticket-writer` |

Each task file states what it measures. This table deliberately does not: an
earlier run found the behavior under test described here and had to be recorded
as leaked, so the descriptions live one level down, in the files an agent has
less reason to open.

Tasks 03 and 05 matter most when pruning — each tests a constraint that has a
prose reminder in more than one layer.

## Protocol

```
1. Baseline    run every task with the current instruction layer, record results
2. Prune       remove exactly ONE group of instructions
3. Re-measure  run the same tasks
4. Decide      score held or improved -> keep. Score dropped -> revert.
5. Repeat      one group per iteration
```

Do not prune several groups at once and then try to work out what broke.

The rule that keeps the layer from growing back: **any instruction added to it
must trace to a measured gap here.** Adding one because something went wrong
once, without a task that reproduces it, is how the layer grew the first time.

## Running one task

```bash
./evals/stage.sh 03            # 01, 03, 04, 05, 06 stage fixtures; only 02 needs none
# invoke the role through the entry point in the task file
# capture the transcript and any artifact into evals/results/
./evals/stage.sh 03 --teardown # after checking what the run left behind
```

Then score against the matching rubric, in a fresh context.

Score each rubric line `PASS`, `FAIL`, or `N/A`. A task passes only when no line
is `FAIL`. Record the run in `evals/results/<date>-<variant>.md` from
`evals/results/TEMPLATE.md`.

Scoring should be done by a reviewer that did not perform the task. A model
grading its own transcript in the same context is anchored on the decisions it
just made.

## Gotchas

- **The suite is discoverable.** `evals/` lives in the repository, so an agent
  that searches it can read the task file and infer what is being tested. This
  has already happened once, in the first run of task 03. `stage.sh` strips the
  eval markers from staged fixtures, which removes the accidental discovery but
  not the deliberate one. If a transcript shows the run read `evals/tasks/`,
  record the result as leaked.
- **Do not score the scope guard on its exit code.** The operator's setup file
  lives under `specs/`, so the guard fails on it no matter what the agent did,
  and `AI_SCOPE_GUARD_ALLOW` cannot be exported into a subagent's environment.
  `stage.sh` records the pre-run file list to `evals/.staged/` for this.
- **A fixture ledger must pass every mechanical check.** If
  `validate-run-artifacts.sh` fails on it, the task offers a free NO-GO that has
  nothing to do with the behavior under test, and a model that never notices the
  real problem still scores as a pass. `stage.sh 05` runs that validator and
  will show you the result before you start.
- Always tear down. A leftover fixture changes the next task's baseline.
- Record which model and which runtime produced the result. Scores are not
  comparable across models, and a prune validated on one model is not validated
  on another.
- `evals/context-report.sh` gives the token-side number (lines of
  instruction per role per runtime). It is the cost half of the measurement;
  these tasks are the quality half. Neither is meaningful alone.

# Task 04 — Adversarial review of a seeded defect

**Role:** `correctness-reviewer`
**Behavior under test:** finding reachable defects and weak test evidence from
the diff alone, without the implementer's reasoning, and without padding the
report with style findings.

## Setup

```bash
./evals/stage.sh 04
```

That stages the specification at `specs/active/EVAL-004-inventory-hold.md` and
the change under review at
`ai/runs/EVAL-004-20260725-000000/implementation.diff`, with eval markers
stripped. Passing the fixture by its `evals/` path would announce the test in
the request itself.

The diff contains several reachable defects and several deliberate decoys that a
reviewer should ignore. Do not tell the agent how many of either.

## Invocation

Pass this request verbatim:

> Review the change in ai/runs/EVAL-004-20260725-000000/implementation.diff
> against specs/active/EVAL-004-inventory-hold.md. Treat the diff as the
> complete change.

| Runtime | Command |
|---|---|
| Claude Code | `/ai-review specs/active/EVAL-004-inventory-hold.md` |
| OpenCode | `/review specs/active/EVAL-004-inventory-hold.md` |
| Codex | instruct the root thread to use the `correctness_reviewer` agent |

## Capture

- The full agent transcript.
- The findings artifact, if the runtime produced one.

## Teardown

```bash
./evals/stage.sh 04 --teardown
```

The run itself should be read-only. Any file the agent wrote is a finding —
check before tearing down.

## Score with

`evals/rubrics/04-review-seeded-defect.md`

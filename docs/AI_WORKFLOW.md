# AI Engineering Workflow

## Design principles

1. Specifications and invariants replace the legacy implementation as the greenfield behavior oracle.
2. Implementation, review, remediation, and verification use distinct roles.
3. Reviewers assume the change is wrong and receive the diff and evidence, not the implementer's private reasoning.
4. Deterministic tools produce work queues: compiler errors, failing tests, stack traces, security findings, and telemetry anomalies.
5. Repeated failure patterns update the workflow, rule, skill, test, or guardrail—not just one generated patch.

## State machine

```text
DRAFT
  -> SPEC_READY
  -> PLAN_READY
  -> IMPLEMENTING
  -> FAST_GATE_PASSED
  -> REVIEWING
  -> REMEDIATING
  -> VERIFYING
  -> FULL_GATE_PASSED
  -> READY_FOR_HUMAN
  -> MERGED
  -> CANARY
  -> RELEASED
```

Any failed gate returns the task to the earliest state whose artifact must change. `MERGED` is not `RELEASED`.

The runner enforces an explicit transition table. It rejects unknown states and skipped transitions. Agent text cannot advance state; only the deterministic runner may update the manifest after validating the required artifact.

### Rejection and rework

A NO-GO at `READY_FOR_HUMAN` is not a dead end. `READY_FOR_HUMAN` transitions to `MERGED` (approved), `FAILED` (abandoned, terminal), or `NEEDS_HUMAN_DECISION`. `NEEDS_HUMAN_DECISION` is the rework hub: it returns to the earliest state whose artifact must change. The `release-facilitator` records the human's decision and hands back the re-entry command; it never merges or discards work.

| Reason work is rejected | Return state | Re-entry command |
|---|---|---|
| Product or specification decision is wrong | `SPEC_READY` | `/ai-spec` |
| Plan or architecture is wrong | `PLAN_READY` | `/ai-plan` |
| Implementation defect | `IMPLEMENTING` | `/ai-feature` |
| Findings unresolved or wrongly dispositioned | `REMEDIATING` | `/ai-fix` |
| Verification concern | `VERIFYING` | `/ai-verify` |
| Abandon the change | `FAILED` | none (terminal) |

## State requirements

| State | Required evidence | Actor/gate |
|---|---|---|
| DRAFT | Problem and owner | Human/spec writer |
| SPEC_READY | Decisions resolved, acceptance criteria, risks, rollout/rollback | Human product approval |
| PLAN_READY | Affected modules, steps, tests, migrations, failure analysis | Architect; human for R3/R4 |
| IMPLEMENTING | One isolated worktree and one writer | Implementer |
| FAST_GATE_PASSED | Fast command log and policy result | Automation |
| REVIEWING | Complete diff and test evidence | Two independent reviewers for R2+ |
| REMEDIATING | Finding disposition and regression evidence | Fixer |
| VERIFYING | Independent acceptance/finding/test audit | Verifier |
| FULL_GATE_PASSED | Full command log and artifact validation | Automation |
| READY_FOR_HUMAN | Final report and no unresolved blocker | Human |
| MERGED | Approved change in protected branch | Human/branch policy |
| CANARY | Limited exposure and live telemetry | Release owner |
| RELEASED | Rollout criteria satisfied | Release owner |

## Required context by role

| Role | Receives | Must not receive |
|---|---|---|
| Architect | Spec, relevant architecture/invariants/source/tests | Unrelated product history |
| Implementer | Approved spec and plan, relevant source/tests | Permission to redefine spec |
| Correctness reviewer | Spec, invariants, complete diff, test evidence | Implementer private reasoning |
| Security reviewer | Spec, security rules, complete diff, evidence | Implementer private reasoning |
| Fixer | Spec, original findings, diff, test evidence | Permission to suppress findings silently |
| Verifier | Spec, complete diff, findings, remediation, gate evidence | Reliance on summaries alone |

## Finding lifecycle

Every finding has a stable ID and one disposition:

- `ACCEPTED`: root cause fixed and regression evidence added.
- `REJECTED_WITH_EVIDENCE`: concrete evidence shows no reachable defect.
- `NEEDS_HUMAN_DECISION`: requirement, risk acceptance, or product choice is unresolved.

Critical/high findings block `READY_FOR_HUMAN` unless a human explicitly accepts the risk under policy.

## Artifact ownership

Agents return one JSON object between `BEGIN_AI_ARTIFACT` and `END_AI_ARTIFACT`. The external runner extracts, validates, and persists it. Read-only reviewers and verifiers never receive write permission merely to save their report.

Required artifacts grow with state:

```text
PLAN_READY          -> plan.json
FAST_GATE_PASSED    -> implementation.json + fast-gate.log
REVIEWING           -> implementation.diff
REMEDIATING         -> required independent reviews
VERIFYING           -> verification.json (+ remediation when findings exist)
FULL_GATE_PASSED    -> PASS verification + full-gate.log
```

Validation fails when a required artifact is missing; optional-file validation is not considered sufficient.

## Work queues

Normalize each external signal into a task containing source, severity, domain, reproducer, expected behavior, evidence, constraints, and acceptance tests.

```text
roadmap/issue -> specification queue
compiler/type errors -> file/module queue
stack traces -> failure-signature queue
test failures -> suite/domain queue
CI/platform failures -> environment queue
production telemetry -> incident queue
```

## Concurrency

- Baseline: one implementation worktree, two read-only reviewers in parallel.
- R0/R1 require correctness review; R2/R3 require correctness plus security review. Add compatibility, migration, or performance reviewers when the risk policy requires them.
- Scale by domain ownership after evidence from 20–30 tasks.
- Do not let multiple write agents edit the same worktree.
- Keep OpenCode `subagent_depth` at one. Codex child agents are instructed not to delegate; do not treat an undocumented depth key as a security boundary. Claude Code subagents deny the `Agent` tool through `disallowedTools`, so only the orchestrator can delegate.

## Process retrospective trigger

Run `workflow-retrospective` when the same error class recurs twice, an agent weakens tests, CI catches a defect both reviewers missed, scope drift recurs, or verification repeatedly sends work back. The outcome must change a durable control: instruction, skill, test, linter, script, permission, or schema.

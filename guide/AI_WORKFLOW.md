# AI Engineering Workflow

## Design principles

1. Specifications and invariants replace the legacy implementation as the greenfield behavior oracle.
2. Implementation, review, remediation, and verification use distinct roles.
3. Reviewers assume the change is wrong and receive the diff and evidence, not the implementer's private reasoning.
4. Deterministic tools produce work queues: compiler errors, failing tests, stack traces, security findings, and telemetry anomalies.
5. Repeated failure patterns update the workflow, rule, skill, test, or guardrail—not just one generated patch.

## Lifecycle phases

The state machine below is the core loop. Two phases bracket it:

- **Foundation (before `DRAFT`).** `blueprint-author` drafts the exploratory `blueprint/`; `docs-author` transcribes the approved blueprint into the durable `docs/` foundation, including `docs/DESIGN.md` for user-visible behavior; `spec-writer` turns a buildable feature into a `specs/` contract. These are authored once and maintained, never invented during implementation.
- **Handoff (after `READY_FOR_HUMAN`).** The runner stops; `release-facilitator` briefs the human go/no-go and, only on the human's decision, records the outcome and either finalizes (merge, archive, cleanup) or routes the rework. It never merges, pushes, or deploys.

Two registries run alongside the loop rather than inside it. `release-planner`
maintains `ai/releases/roadmap.json` — which `1.x.x` versions exist and where
each one is between planned and released. `ticket-writer` maintains `tickets/` —
what is known to be wrong. Every run is bound to a target version at creation,
and every ticket is bound to a fix version, so the question "what is in this
release" has one answer that a script can check.

## State machine

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> SPEC_READY
    SPEC_READY --> PLAN_READY
    PLAN_READY --> IMPLEMENTING
    IMPLEMENTING --> FAST_GATE_PASSED
    FAST_GATE_PASSED --> REVIEWING
    REVIEWING --> REMEDIATING: findings
    REVIEWING --> VERIFYING: no findings
    REMEDIATING --> VERIFYING
    VERIFYING --> FULL_GATE_PASSED
    FULL_GATE_PASSED --> READY_FOR_HUMAN
    READY_FOR_HUMAN --> MERGED: GO
    MERGED --> CANARY
    MERGED --> RELEASED: skip canary
    CANARY --> RELEASED
    RELEASED --> [*]

    READY_FOR_HUMAN --> NEEDS_HUMAN_DECISION: NO-GO rework
    READY_FOR_HUMAN --> FAILED: abandon
    NEEDS_HUMAN_DECISION --> SPEC_READY
    NEEDS_HUMAN_DECISION --> PLAN_READY
    NEEDS_HUMAN_DECISION --> IMPLEMENTING
    NEEDS_HUMAN_DECISION --> REMEDIATING
    NEEDS_HUMAN_DECISION --> VERIFYING
    NEEDS_HUMAN_DECISION --> FAILED
    FAILED --> [*]

    note right of NEEDS_HUMAN_DECISION
        Any state can also fail closed to FAILED or
        NEEDS_HUMAN_DECISION. NEEDS_HUMAN_DECISION returns
        to the earliest state whose artifact must change.
    end note
```

Any failed gate returns the task to the earliest state whose artifact must change. `MERGED` is not `RELEASED`.

### The deployment tail is gated on the version registry

`MERGED → CANARY → RELEASED` is where a state machine usually becomes
decoration: the states exist, and whether they were ever true is anyone's guess.
Here each run manifest carries a `target_version`, and `update-run-state.sh`
asks `ai/releases/roadmap.json` before recording either state.

| Transition | Refused unless |
|---|---|
| `→ CANARY` | The target version is `in_progress` (or already `canary`) **and** defines a cohort, success thresholds, and stop conditions |
| `→ RELEASED` | The target version is `canary`, or is `in_progress` with `skip_canary` and a written `skip_reason` |

A run cannot even be created against a version that is already released or
superseded. Recording the version's own status is a separate, human-decided step
performed by `release-planner` through `version_tools.py set-status`.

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

The table spans the whole lifecycle: the foundation authored before the core loop, the core loop itself, and the human handoff after it. Each role edits only its own scope.

| Role | Receives | Must not receive |
|---|---|---|
| Blueprint author | Operator idea or an existing blueprint to refine | Write access to `docs/`, `specs/`, or code |
| Release planner | Roadmap registry, open specs and tickets, risk policy | Authority to decide a deployment, or to write specs, tickets, docs, or code |
| Ticket writer | One defect report and its evidence, the roadmap, the artifact it violates | Permission to fix the defect, write a specification, or assign a fix version |
| Docs author | Approved blueprint or durable source, `docs/` targets | A license to invent product decisions |
| Spec writer | Product request, `docs/` foundation, `specs/TEMPLATE.md` | Permission to change the foundation or code |
| Architect | Spec, relevant architecture/invariants/source/tests | Unrelated product history |
| Implementer | Approved spec and plan, relevant source/tests | Permission to redefine spec, or edit `specs/`/`blueprint/`/`docs/` |
| Correctness reviewer | Spec, invariants, complete diff, test evidence | Implementer private reasoning |
| Security reviewer | Spec, security rules, complete diff, evidence | Implementer private reasoning |
| Fixer | Spec, original findings, diff, test evidence | Permission to suppress findings silently, or edit `specs/`/`blueprint/`/`docs/` |
| Verifier | Spec, complete diff, findings, remediation, gate evidence | Reliance on summaries alone |
| Release facilitator | Run ledger, verification, findings, diff, Definition of done | Authority to merge, push, deploy, or edit code/spec content |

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

## Ticket lifecycle

A defect enters through `tickets/`, not through a specification. Most defects
need a fix, not a product decision; promoting every one into a specification
would make the specification set a bug list, and quietly rewriting a spec to
match broken behavior is the failure this separation exists to prevent.

```text
found (run artifact, review finding, telemetry, human report)
  -> /ai-ticket            tickets/open/      OPEN        fix_version null
  -> triage                tickets/triaged/   TRIAGED     fix_version + owner assigned
  -> promote-ticket.sh     tickets/triaged/   SCHEDULED   linked to a specification
  -> fix merges, human closes  tickets/closed/  CLOSED    closed_as recorded
```

A `defect-in-spec` ticket is the one that re-enters the core loop: it routes the
run to `NEEDS_HUMAN_DECISION` and back to `SPEC_READY`, because the contract —
not the code — is what is wrong.

Critical and high tickets with no `fix_version` are release stop conditions.
`validate-tickets.sh` reports them; `release-planner` decides what happens.

## Work queues

Normalize each external signal into a task containing source, severity, domain, reproducer, expected behavior, evidence, constraints, and acceptance tests.

```text
ticket -> fix_version -> specification or fix queue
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

# SPEC-XXX — Feature name

## Metadata

- Status: DRAFT
- Risk: R0 | R1 | R2 | R3 | R4
- Product owner: [Name]
- Engineering owner: [Name]
- Created: YYYY-MM-DD
- Target version: [1.x.y — must already exist in `ai/releases/roadmap.json`]
- Related tickets: [`tickets/triaged/TICKET-xxx.md`, or none]
- Related issues: [Links/IDs]

## Goal

[Observable outcome.]

## Problem

[User or business problem and current evidence.]

## User scenarios

### Scenario 1

As a [user], I want [capability], so that [outcome].

## In scope

- [Behavior]

## Out of scope

- [Non-goal]

## Product decisions

- [Resolved decision]

## Unresolved decisions

- None

A specification cannot become `SPEC_READY` while a material decision remains unresolved.

## Functional requirements

`REQ-001`: [Requirement]

`REQ-002`: [Requirement]

## Affected invariants

- `INV-...`

## UI/UX impact

Delete this section only when the change is not user-visible. "No UI change" is
itself an answer and must be stated, not left implied.

- Surfaces touched: [Screens/views/components from `docs/DESIGN.md`]
- States covered: [Empty, loading, partial, error, success — name each one this change must render]
- Copy: [New or changed user-visible text, and the tone rule it follows]
- Accessibility: [Keyboard path, focus movement, labels, contrast — stated so a test can check it]
- Design tokens: [Tokens used; a raw value where a token exists is a defect]
- Deviations from `docs/DESIGN.md`: [None, or the deviation and the human who approved it]

An unapproved deviation is an unresolved decision, not an implementation detail.

## API/event contract

### Request or input

```json
{}
```

### Success output

```json
{}
```

### Errors

| Case | Status/code | Stable client behavior |
|---|---|---|
| [Case] | [Code] | [Behavior] |

## State transitions

```text
[INITIAL] -> [ACTIVE] -> [COMPLETED]
```

Forbidden transitions:

- [COMPLETED] -> [ACTIVE]

## Data impact

- Tables/entities: [Impact]
- Indexes/constraints: [Impact]
- Retention/deletion: [Impact]
- Migration compatibility: [Plan]

## Failure and concurrency scenarios

- Database failure
- Duplicate or retried request
- Timeout or cancellation
- Partial external failure
- Concurrent conflicting request
- Retry after unknown result

## Security considerations

- Authentication: [Requirement]
- Authorization/tenant isolation: [Requirement]
- Sensitive data: [Requirement]
- Abuse, enumeration, replay: [Requirement]

## Observability

- Metrics: [Names and thresholds]
- Logs: [Events without sensitive data]
- Traces: [Boundaries]
- Audit events: [Events]

## Acceptance criteria

`AC-001`: Given [state], when [action], then [observable result].

`AC-002`: Given [failure], when [action], then [safe result].

## Required tests

- Unit: [Cases]
- Integration: [Cases]
- Contract: [Cases]
- End-to-end: [Cases]
- Concurrency/security: [Cases]

## Rollout

- Feature flag/disablement: [Mechanism]
- Migration order: [Steps]
- Canary cohort: [Scope]
- Success and stop thresholds: [Metrics]

## Rollback

- Application rollback: [Steps]
- Data rollback or forward repair: [Steps]
- Owner: [Name]

## Definition of done

- [ ] Requirements implemented
- [ ] Acceptance tests pass
- [ ] Review findings resolved
- [ ] Observability implemented
- [ ] Rollback verified

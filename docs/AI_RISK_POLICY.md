# AI Risk Policy

## Classification

| Risk | Examples | Minimum workflow | Human gate |
|---|---|---|---|
| R0 | Documentation, copy, comments | Implementer + one review | Before merge |
| R1 | Local UI, isolated refactor | Plan-lite + implementer + correctness review | Before merge |
| R2 | Business logic, API, events | Plan + implementer + two reviews + fixer + verifier | Before merge |
| R3 | Auth, payments, privacy, migration | R2 plus plan approval, specialized reviewer, canary | Before implementation and merge |
| R4 | Destructive data/infra, production access | Agent plans and reviews only | Human-controlled execution |

## Automatic escalation

Raise a task by at least one level when it changes a public contract, crosses module ownership, handles sensitive data, introduces a dependency, changes persistence, alters authorization, or lacks reliable rollback.

## Prohibited agent actions

Agents do not:

- merge or push without explicit task authority;
- deploy production;
- run destructive migrations;
- rotate or reveal secrets;
- disable security controls;
- accept R3/R4 risk;
- modify release protections.

## R3 checklist

- Human-approved plan
- Threat and abuse analysis
- Backward-compatible migration
- Concurrency/idempotency tests
- Independent security review
- Feature flag or equivalent disablement
- Canary metrics and stop conditions
- Named rollback owner

## R4 execution

The run ends at a reviewed execution plan. A human resolves exact targets, takes backups where applicable, rehearses rollback, performs the action, and records evidence outside the agent's write authority.

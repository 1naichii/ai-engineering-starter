# Domain Model

## Entities and value objects

| Name | Type | Identity | Valid states | Owner |
|---|---|---|---|---|
| [Entity] | Entity | [ID] | [States] | [Module] |

## Commands

| Command | Preconditions | Result | Idempotency key |
|---|---|---|---|
| [Command] | [Rules] | [Effect] | [Key or N/A] |

## Events

| Event | Producer | Consumers | Delivery semantics |
|---|---|---|---|
| [Event] | [Module] | [Modules] | [At-least-once/etc.] |

## State machines

```text
[INITIAL] -> [ACTIVE] -> [COMPLETED]
```

Forbidden transitions:

- [COMPLETED] -> [ACTIVE]

## Consistency model

- Strong consistency required for: [operations]
- Eventual consistency permitted for: [views]
- Conflict resolution: [policy]

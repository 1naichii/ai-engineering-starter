# Architecture

## System overview

[Describe clients, APIs, services, workers, storage, and external systems.]

```text
client -> transport -> application service -> domain -> repository -> infrastructure
```

## Components

| Component | Responsibility | Owns | Must not own |
|---|---|---|---|
| [Component] | [Responsibility] | [State/contracts] | [Boundary] |

## Dependency direction

- Dependencies point inward toward domain and application policies.
- Transport and infrastructure adapt external systems to internal interfaces.
- A module must not write another module's authoritative data directly.

## Module boundaries

### [Module]

- Owns: [data and behavior]
- May depend on: [modules]
- Must not depend on: [modules]
- Public contracts: [interfaces/events/APIs]

## Data and execution flow

[Describe synchronous requests, asynchronous jobs, events, retries, and consistency boundaries.]

## Failure boundaries

| Failure | Containment | Retry policy | User-visible result |
|---|---|---|---|
| [Failure] | [Boundary] | [Policy] | [Behavior] |

## Deployment architecture

- Environments: [local/test/staging/production]
- Migration order: [expand/migrate/contract]
- Rollback unit: [service/flag/version]
- Secrets: [ownership and rotation policy]

## Constraints

- [Latency, availability, compliance, or cost constraint]

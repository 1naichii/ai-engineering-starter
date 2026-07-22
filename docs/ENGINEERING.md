# Engineering Rules

This is the greenfield equivalent of a porting guide: it makes implementation choices consistent across agents and humans.

## Application structure

- Transport handlers parse, validate, authorize, and invoke an application service.
- Business rules belong in domain or application services.
- Persistent data is accessed through owned repository boundaries.
- External providers are wrapped behind project-owned interfaces.

## Error handling

- Use categorized application errors.
- Do not expose stack traces or internal provider details to clients.
- Distinguish retryable, conflict, validation, authorization, and terminal failures.
- Preserve causal context in internal logs without logging secrets.

## State and data changes

- Multi-record invariant changes require an atomic boundary.
- State transitions must be explicit and validated.
- Retried writes require idempotency when duplicate effects are unsafe.
- Migrations must be compatible with the previous and next application version during rollout.
- Destructive migrations require a separate R4 plan and human execution.

## APIs and events

- Validate request, response, and event contracts.
- Treat backward compatibility as a product requirement unless the spec explicitly breaks it.
- Version public contracts deliberately.
- Consumers must tolerate additive fields.

## Dependencies

- Prefer existing project utilities.
- New production dependencies require explicit approval and a security/license check.
- Major technology decisions require an ADR.

## Testing

- Test observable behavior and documented invariants.
- Add regression tests before or with a bug fix.
- Include negative, failure, concurrency, and retry paths when relevant.
- Do not couple tests solely to private implementation details.

## Observability

- Use correlation identifiers across request and async boundaries.
- Emit metrics for success, failure, latency, retry, and saturation where meaningful.
- Logs must support diagnosis without exposing sensitive data.

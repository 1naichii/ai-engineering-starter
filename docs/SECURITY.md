# Security Requirements

## Trust boundaries

- Clients, webhook payloads, uploaded files, external responses, and queue messages are untrusted until validated.
- Internal network location alone does not grant authorization.

## Authentication

- Use approved password hashing and token libraries.
- Tokens have explicit issuer, audience, expiry, and revocation behavior.
- Session revocation is testable.

## Authorization

- Enforce authorization server-side at a trusted boundary.
- Verify tenant ownership for every protected resource.
- Never trust client-provided ownership, role, or price fields.

## Sensitive data

- Do not log secrets, credentials, raw tokens, or unnecessary personal data.
- Encrypt sensitive data according to the product's classification policy.
- Return non-enumerating errors where account existence is sensitive.

## Abuse and reliability

- Apply request-size, concurrency, and rate limits to exposed operations.
- Prevent replay for one-time actions.
- Bound retries with backoff, jitter, and deadlines.
- Release resources on cancellation and failure.

## Required security tests

- Missing and invalid authentication
- Cross-tenant access
- Privilege escalation
- Replay and duplicate delivery
- Malformed and oversized input
- Secret and sensitive-log inspection
- Timeout and resource-exhaustion behavior

## Escalation

Critical or high findings block completion. Security exceptions require a human owner, expiry, compensating control, and tracked follow-up.

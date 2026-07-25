---
name: security-review
description: Adversarially review authentication, authorization, tenant isolation, sensitive data, abuse resistance, and production reliability for a completed implementation.
compatibility: Codex and OpenCode
metadata:
  version: "1.0.0"
---

# Security and Reliability Review

## Stance

Assume the change can be exploited or fail under production conditions. Use the spec, `docs/SECURITY.md`, complete diff, relevant source, and test evidence—not the implementer's private reasoning.

## Review areas

- Authentication, session lifecycle, and token validation
- Authorization and tenant/data ownership boundaries
- Input validation, injection, parsing, deserialization, and file handling
- Sensitive data, secrets, logs, errors, and privacy
- Replay, enumeration, rate limiting, abuse, and unsafe defaults
- Retries, timeouts, cancellation, resource exhaustion, and cleanup
- External provider trust, webhook verification, and audit events
- Dependency and migration risk introduced by the change

## Findings

Use the same finding contract as correctness review. Judge each candidate finding, and the report as a whole, against `rubric-security.md`, which also sets the bar a rejection must clear.

Critical and high findings block completion. Do not edit files.

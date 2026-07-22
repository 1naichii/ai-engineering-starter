# Observability

## Service-level indicators

| Journey/component | Availability | Latency | Quality/business signal |
|---|---|---|---|
| [Journey] | [Metric] | [Percentile] | [Metric] |

## Required telemetry

- Structured logs with correlation IDs
- Success/failure counters
- Latency distributions
- Retry and timeout counters
- Queue depth or saturation where applicable
- Business outcome metrics defined by the specification

## Privacy

- Minimize user data in logs and traces.
- Redact credentials and secrets at the source.
- Document retention and access controls.

## Rollout signals

Each R2+ specification defines canary baselines, alert thresholds, observation duration, stop conditions, and rollback ownership.

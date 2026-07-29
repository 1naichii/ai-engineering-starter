# Workflow Guide

How this workflow operates. `docs/` is the other half: what the product is.

| This directory (`guide/`) | The product foundation (`docs/`) |
|---|---|
| The harness: states, roles, gates, commands, policy | Product, architecture, design, domain, invariants, security |
| Changes when the workflow changes | Changes when the product changes |
| Written and maintained by humans | Owned by `docs-author`, transcribed from `blueprint/` |
| Ships with the starter | Replaced by your project |

Nothing here is a source of product truth. An agent that needs to know how a
stage works reads this directory; an agent that needs to know what the system
must do reads `docs/` and the active specification.

## Files

| File | Contents |
|---|---|
| [AI_WORKFLOW.md](AI_WORKFLOW.md) | State machine, rework routing, role context boundaries, artifact ownership |
| [USAGE.md](USAGE.md) | End-to-end examples for every execution mode |
| [COMMANDS.md](COMMANDS.md) | Every script, environment variable, and exit code |
| [ADOPTION_GUIDE.md](ADOPTION_GUIDE.md) | Phased rollout, from customizing the oracle to scaling concurrency |
| [AI_RISK_POLICY.md](AI_RISK_POLICY.md) | R0–R4 classification, escalation triggers, prohibited agent actions |
| [SKILL_GOVERNANCE.md](SKILL_GOVERNANCE.md) | The staged skill supply chain and its approval path |
| [VALIDATION.md](VALIDATION.md) | What is checked statically, and the trial protocol |
| [OKF.md](OKF.md) | Generated OKF v0.2 wiki, traceability, and release evidence |
| [REPOSITORY_MAP.md](REPOSITORY_MAP.md) | Every file and its purpose |
| [AUDIT_REPORT.md](AUDIT_REPORT.md) | Current maturity verdict and residual adoption work |
| [SOURCES.md](SOURCES.md) | Primary vendor documentation this starter is validated against |

## Who writes here

No agent role owns `guide/`. `blueprint-author`, `docs-author`, and `spec-writer`
are each locked to their own directory, and none of them is this one; a change to
the workflow manual is a human change, reviewed as one. `scope-guard.sh` warns
when an implementation run touches it.

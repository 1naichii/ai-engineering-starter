# §15 — Audit Matrix

[← §14 Deploy & Scaling](14-deploy-scaling.md) · [README →](README.md)

The single index of every feature and the version it lands in, plus per-domain
audit tables. This is the reconciliation surface: if a feature is named anywhere
in the blueprint, it appears here with a version and a status.

## Feature × version matrix

| Feature | v1.0 | v1.1 | v1.2 | Status |
|---|:---:|:---:|:---:|---|
| [Feature] | ✅ | | | [Designed / Open] |
| [Feature] | | 🗓️ | | [Open] |

Legend: ✅ in-version · 🗓️ planned · blank = not in that version.

## Per-domain audit

| Domain | Risk / gap | Decision | Resolved in |
|---|---|---|---|
| [Domain] | [Gap] | [Decision] | [Version] |

## Open questions rollup

- [ ] [Open question that must be resolved before promotion to docs/specs.]
- [ ] [Open question.]

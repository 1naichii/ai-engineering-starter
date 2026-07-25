# [Project name] — Project Blueprint (v[0.1]) · Multi-File Edition

> **Working title:** [Name] (free to rename)
> **Tagline:** [One line: what it is and the single thing that makes it different.]
> **Type:** [Portfolio flagship / internal tool / commercial product / …]
> **Core stack:** [Language + runtime + framework + datastore, with exact version pins once known.]
> **Initial architecture:** [e.g. modular monolith, one deployable artifact; note what is deferred.]
> **Estimate:** [Core v1.0 effort and cadence; note how larger scope is split across versions.]

This is the **blueprint**: the earliest, exploratory draft of the project. It
captures product intent, technical direction, scope, and — most importantly —
the **open questions** that are not yet decided. It is a draft, not a contract.

The blueprint is upstream of the engineering workflow:

```text
blueprint/  (this folder — exploratory draft, refined by blueprint-author)
    -> docs/   (durable foundation, transcribed by docs-author once approved)
    -> specs/  (buildable features, written by spec-writer)
    -> the specification-driven implementation workflow
```

Nothing here is authoritative until it is promoted. Do not implement from the
blueprint directly.

## How to read

Suggested reading order:

1. **What & why** -> [01-pitch.md](01-pitch.md) -> [02-mental-model.md](02-mental-model.md) -> [03-feature-scope.md](03-feature-scope.md)
2. **When** -> [10-roadmap.md](10-roadmap.md)
3. **Technical detail** -> [04-tech-stack.md](04-tech-stack.md) through [09-folder-structure.md](09-folder-structure.md)
4. **Look & feel** -> [16-ux-design.md](16-ux-design.md)

Markers: **§n** = cross-reference to another section; a code block marked
**binding** is a contract or algorithm, not an illustration.

## How to write a blueprint

- Fill the bracketed placeholders in each section file. Delete sections that do not apply; add `07a`, `07b`, … deep-dive files when one subsystem needs more room.
- Keep this index in sync with the files that actually exist.
- Every unresolved decision stays visible as an **open question**. A tentative choice is labelled tentative. Do not silently resolve a decision that has not been made.
- Version history is **accumulative** ([00-version-history.md](00-version-history.md)): append a new version, never rewrite past decisions; a newer version may supersede conflicting detail, but the older record stays.
- The `blueprint-author` agent can scaffold, refine, and tidy this folder for you; it edits only `blueprint/` and never promotes content into `docs/` or `specs/`.

## File list

| File | Section | Contents |
|---|---|---|
| [00-version-history.md](00-version-history.md) | §0 | How the blueprint evolved across versions |
| [01-pitch.md](01-pitch.md) | §1 | Product pitch and the core differentiator |
| [02-mental-model.md](02-mental-model.md) | §2 | The mental models the architecture rests on |
| [03-feature-scope.md](03-feature-scope.md) | §3 | MVP · Stretch · Later · Out of scope |
| [04-tech-stack.md](04-tech-stack.md) | §4 | Technology choices and their justification |
| [05-architecture.md](05-architecture.md) | §5 | High-level diagram and component flow |
| [06-data-model.md](06-data-model.md) | §6 | Entities, tables, and design notes |
| [07-technical-deep-dives.md](07-technical-deep-dives.md) | §7 | Hard subsystems (split into 07a, 07b, … as needed) |
| [08-access-control.md](08-access-control.md) | §8 | Roles, permissions, and enforcement |
| [09-folder-structure.md](09-folder-structure.md) | §9 | Repository/module layout and boundaries |
| [10-roadmap.md](10-roadmap.md) | §10 | Version milestones, timeline, and gates |
| [11-technical-challenges.md](11-technical-challenges.md) | §11 | Notable hard problems and talking points |
| [12-stretch-goals.md](12-stretch-goals.md) | §12 | Post-MVP stretch goals |
| [13-positioning.md](13-positioning.md) | §13 | Positioning and why the project matters |
| [14-deploy-scaling.md](14-deploy-scaling.md) | §14 | Deployment and the scaling path |
| [15-audit-matrix.md](15-audit-matrix.md) | §15 | Feature × version matrix and audit tables |
| [16-ux-design.md](16-ux-design.md) | §16 | UX and design intent, upstream of `docs/DESIGN.md` |

## One-paragraph summary

[One paragraph a stranger can read to understand the whole project: what it is,
who it is for, the core differentiator, and the shape of v1.0.]

> ⚠️ **Status: [DRAFTING] — nothing here is implemented or authoritative.** Every
> "MVP" marker means *intended for the core release specification*, not *built*.
> The blueprint must be promoted into `docs/` and `specs/` before implementation.

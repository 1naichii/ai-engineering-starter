# Vendor-Neutral AI Engineering Starter

Starter repository for specification-driven software delivery with independent adversarial review. The workflow adapts the operating pattern described in Bun's Zig-to-Rust rewrite to greenfield and mature products without coupling the engineering rules to one model vendor.

## What this repository provides

- One portable instruction layer: `AGENTS.md`, `blueprint/`, `docs/`, `specs/`, `tickets/`, `.agents/skills/`, and one authored brief per role in `.agents/roles/`.
- A clean split between the two kinds of documentation: `docs/` is what the product is; `guide/` is how the workflow operates. Replacing the starter's `docs/` with your own leaves the manual intact.
- A generated context layer: `CLAUDE.md` is rendered from `AGENTS.md` plus `.claude/context-appendix.md`, and every role brief is rendered into all three adapter trees. `validate-skill-routing.sh` fails on drift in any of them.
- An eval suite under `evals/` that measures whether a change to the instruction layer preserved agent behavior, with `evals/context-report.sh` for the token-cost side of the same question.
- Native Codex adapters under `.codex/`.
- Native OpenCode adapters under `.opencode/` and `opencode.json`.
- Native Claude Code adapters under `.claude/`.
- A stateful run ledger under `ai/runs/`.
- A machine-checked product version registry under `ai/releases/`: every run is bound to a `1.x.x` target version, and `CANARY` and `RELEASED` are refused unless that version is actually allowed to advance.
- A defect ledger under `tickets/`, bound to the same versions through `fix_version`, with its own role so a run cannot open or close its own defects.
- JSON Schemas for plans, reviews, remediation, verification, run manifests, the roadmap, and ticket headers.
- A generated Open Knowledge Format v0.2 bundle under `okf/`, with schema-backed specification metadata and merge-bound requirement-to-code-to-test traceability.
- Stack-neutral quality-gate wrappers under `scripts/ai/` and `scripts/ci/`.
- Worktree isolation and native/cross-provider runner examples.
- A staged skill supply chain with deterministic scanning, a read-only `skill-governor`, human approval, and generated role mappings.
- A full lifecycle of provider-native roles: `blueprint-author`, `docs-author`, `spec-writer`, `architect`, `implementer`, two adversarial reviewers, `fixer`, `verifier`, `release-facilitator`, plus `release-planner` and `ticket-writer` alongside the loop.
- Edit-scope enforcement: a scope guard hard-locks implementation out of `specs/`, `blueprint/`, and `tickets/` and warns on `docs/` and `guide/`, and staging, committing, and merging prompt for a human in every provider.

## Workflow

The lifecycle has three phases: a foundation authored before any code, the core specification loop, and a human-decided handoff. Each phase outside the core loop has its own native command per runtime (see *Pre- and post-workflow entry points*).

```mermaid
flowchart TD
    subgraph FOUND["Foundation · pre-workflow"]
        direction LR
        BP["blueprint-author<br/>blueprint/"] --> DOC["docs-author<br/>docs/ · DESIGN.md"] --> SPEC["spec-writer<br/>specs/active/"]
    end

    subgraph REG["Registries · alongside the loop"]
        direction LR
        TIC["ticket-writer<br/>tickets/"] --> PLAN["release-planner<br/>ai/releases/roadmap.json"]
    end

    TIC -.->|"defect-in-spec"| SPEC
    PLAN -.->|"target_version"| READY

    SPEC --> READY{{"human approval · SPEC_READY"}}

    subgraph CORE["Core loop · runner-enforced state machine"]
        READY --> ARCH["architect · read-only plan"]
        ARCH --> IMPL["implementer · one worktree"]
        IMPL --> FAST["fast gate"]
        FAST --> CR["correctness reviewer"]
        FAST --> SR["security reviewer"]
        CR --> FIX["fixer · remediate findings"]
        SR --> FIX
        FIX --> FULL["full gate"]
        FULL --> VER["verifier · semantic trace audit"]
        VER --> RFH{{"READY_FOR_HUMAN · runner stops"}}
    end

    subgraph HAND["Handoff · post-workflow, human-decided"]
        RFH --> HO["release-facilitator · /ai-handoff briefing"]
        HO -->|GO| MERGE["human merge"] --> ARCHV["archive spec · active → completed"] --> PROD["CANARY → RELEASED<br/>gated on the target version"]
        HO -->|"NO-GO · rework"| RW["NEEDS_HUMAN_DECISION<br/>correct, then create a new run ledger"]
        HO -->|"NO-GO · abandon"| FAIL["FAILED · terminal"]
    end

    RW -.->|new run, same worktree| READY
```

The two reviewers run in independent contexts and never see the implementer's private reasoning; the fixer runs only when there are findings. The runner enforces the state machine and stops at `READY_FOR_HUMAN`; every arrow past it is a human decision.

This follows the useful controls from Bun's rewrite: explicit shared guidance, small trials before scaling, one implementer, two adversarial reviewers, a fixer, isolated worktrees, deterministic validation, and process changes when repeated agent mistakes appear.

The foundation is a precondition, not a core-loop stage. `blueprint-author` drafts the exploratory `blueprint/` while open questions are still open; `docs-author` transcribes the approved blueprint into the durable `docs/` foundation — including `docs/DESIGN.md`, the UI/UX contract a specification's `UI/UX impact` section is checked against — without inventing product decisions; `spec-writer` turns a buildable feature into a `specs/` contract. `release-planner` and `ticket-writer` run alongside the loop rather than inside it: one owns which versions exist, the other owns what is known to be broken, and neither can perform the other's job. Agents never merge, push, or deploy; the runner stops at `READY_FOR_HUMAN`, and the `release-facilitator` only assists the human through merge, spec archival, and the NO-GO / rework routing.

### Pre- and post-workflow entry points

Each stage outside the core loop is invoked with its own native command for the runtime you are using. A command drives only agents inside that same runtime; there is no cross-provider invocation here.

| Stage | Role | Claude Code | OpenCode | Codex |
|---|---|---|---|---|
| Blueprint draft | `blueprint-author` | `/ai-blueprint <idea or source>` | `/blueprint <idea or source>` | Instruct the root thread to use the `blueprint_author` agent |
| Docs foundation | `docs-author` | `/ai-docs <blueprint path>` | `/docs <blueprint path>` | Instruct the root thread to use the `docs_author` agent |
| Feature spec | `spec-writer` | `/ai-spec <spec-path>` | `/spec <spec-path>` | Instruct the root thread to use the `spec_writer` agent |
| Version roadmap | `release-planner` | `/ai-roadmap <version or work>` | `/roadmap <version or work>` | Instruct the root thread to use the `release_planner` agent |
| Defect ticket | `ticket-writer` | `/ai-ticket <what is wrong>` | `/ticket <what is wrong>` | Instruct the root thread to use the `ticket_writer` agent |
| Release handoff | `release-facilitator` | `/ai-handoff <run dir or spec>` | `/handoff <run dir or spec>` | Instruct the root thread to use the `release_facilitator` agent |

The pre-workflow agents edit only their own directory (`blueprint/`, `docs/`, `specs/`). The post-workflow `release-facilitator` runs at `READY_FOR_HUMAN`: it briefs the human with a go/no-go report and, only after a confirmed merge, runs the safe finalization scripts (archive the spec to `specs/completed/`, record run state, clean up the worktree). It never merges, pushes, or deploys. All are outside the single-specification loop the `orchestrator` coordinates.

The core loop itself runs through `/ai-feature` (the full orchestrated flow) or the single-stage commands `/ai-plan`, `/ai-review`, `/ai-fix`, `/ai-verify`, and `/ai-triage` (OpenCode `/plan`, `/review`, `/fix`, `/verify`, `/triage`; in Codex, name the matching agent). Deterministic, non-interactive runs use `scripts/ai/run-<provider>-workflow.sh`.

## Quick start

1. Copy this repository or its contents into a new Git repository.
2. Draft the project blueprint under `blueprint/` (start from its template files, or run the blueprint command for your runtime — see *Pre- and post-workflow entry points* above — which drives the `blueprint-author` role, edits only `blueprint/`, and keeps open questions visible). Then transcribe it into the foundation with the docs command, which drives the `docs-author` role to fill `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, and related documents; it edits only `docs/`, never invents product decisions, and hands buildable features to `spec-writer` as candidate specifications.
3. Copy `.ai-workflow.env.example` to `.ai-workflow.env` and configure project commands.
4. Create a feature specification from `specs/TEMPLATE.md` (or run the spec command for your runtime, which drives the `spec-writer` role). Promote it to `specs/active/` once it is approved, validate it with `bash scripts/ai/validate-specifications.sh`, and regenerate `okf/` with `bash scripts/ai/render-okf.sh`.
5. Run the bootstrap validator:

   ```bash
   ./scripts/ai/bootstrap-check.sh
   ```

6. Start with one of the native modes:

   ```text
   Codex:       Run the repository workflow for specs/active/SPEC-001.md. Use the configured custom agents. Do not push, merge, or deploy.

   OpenCode:    /feature specs/active/SPEC-001.md

   Claude Code: /ai-feature specs/active/SPEC-001.md
   ```

7. Run three controlled trial tasks before increasing concurrency; see `guide/ADOPTION_GUIDE.md`.

## Required local tools

- Git 2.30+
- Bash 4+ (Git Bash, WSL, Linux, or macOS)
- Python 3.11+ for local TOML and JSON validation
- Codex CLI for Codex mode
- OpenCode CLI for OpenCode mode
- Claude Code CLI for Claude mode
- Node.js and `npx` only when installing skills through skills.sh

Only the tools for the execution mode you use are required.

## Configure project commands

Copy the example file:

```bash
cp .ai-workflow.env.example .ai-workflow.env
```

Set commands such as:

```bash
AI_CMD_FORMAT_CHECK='npm run format:check'
AI_CMD_LINT='npm run lint'
AI_CMD_TYPECHECK='npm run typecheck'
AI_CMD_TEST_AFFECTED='npm test -- --changedSince=origin/main'
AI_CMD_TEST_UNIT='npm test'
AI_CMD_BUILD='npm run build'
```

Commands marked required by a gate fail closed when absent. Optional gates report `SKIP`. Do not set a command to `true` merely to make a gate pass.

## Execution modes

### Codex native

The root Codex thread is the interactive orchestrator for project-scoped custom agents from `.codex/agents/`. The auditable non-interactive runner invokes one validated stage at a time. Reviewers remain read-only and receive no implementer private reasoning. For the pre-workflow stages, instruct the root thread to use the `blueprint_author`, `docs_author`, or `spec_writer` agent; each edits only its own directory.

### OpenCode native

The primary `orchestrator` agent invokes allow-listed subagents from `.opencode/agents/`. Use `/feature <spec-path>` to start the workflow. The pre-workflow commands `/blueprint`, `/docs`, and `/spec` run the `blueprint-author`, `docs-author`, and `spec-writer` subagents directly, outside the orchestrator's subagent allowlist.

### Claude Code native

The main thread runs as the `orchestrator` agent (`agent` key in `.claude/settings.json`) and delegates to the subagents in `.claude/agents/`. Use `/ai-feature <spec-path>` to start the workflow. The pre-workflow commands `/ai-blueprint`, `/ai-docs`, and `/ai-spec` delegate to the `blueprint-author`, `docs-author`, and `spec-writer` subagents, each outside the single-specification loop. Skills resolve through generated pointers in `.claude/skills/` that redirect to `.agents/skills/`.

Claude Code applies `.claude/settings.json` `deny` rules immediately, but its `allow` rules stay inert until the workspace trust dialog is accepted. Accept it once interactively, or rely on the non-interactive runner, which passes the required gate permissions on the command line.

### Cross-provider

Cross-provider execution is not native to any agent runtime. Use `scripts/ai/run-cross-provider-workflow.sh`, CI, or a human operator. The reference runner uses Codex for planning/implementation/remediation and OpenCode for independent review/verification by default. Override either side:

```bash
AI_CROSS_PROVIDER_AUTHOR=codex AI_CROSS_PROVIDER_REVIEWER=claude \
  ./scripts/ai/run-cross-provider-workflow.sh specs/active/SPEC-001.md R2
```

The runner refuses to run when both sides resolve to the same provider.

All non-interactive runners now delegate to `scripts/ai/run-workflow.sh`. It captures structured agent output, validates each artifact, enforces state transitions, runs quality gates externally, and stops fail-closed on missing evidence.

## Installing a skill safely

Do not run skills.sh directly in the repository. Stage and audit it:

```bash
./scripts/ai/install-and-route-skill.sh owner/repository --skill skill-name
```

The command installs a copied skill into an ignored staging directory, scans it without executing it, and asks the read-only `skill-governor` for a routing proposal. Nothing is promoted yet.

After reviewing the scan and proposal:

```bash
./scripts/ai/approve-skill-routing.sh <install-id> <human-approver>
```

The approval command verifies the proposal hash, promotes the skill, updates `ai/skills/assignments.json`, regenerates Codex/OpenCode routing blocks, refreshes `installed-lock.json`, and validates drift. See `guide/SKILL_GOVERNANCE.md`.

## Safety model

- Agents may prepare changes and evidence but do not push, merge, deploy, rotate secrets, or operate production.
- Review agents cannot edit.
- One write-capable agent owns a worktree at a time.
- Dangerous Git commands are denied through Codex rules and OpenCode permissions.
- Staging, committing, and merging (`git add`, `git commit`, `git merge`) prompt for a human in every provider; they are not agent actions.
- `scope-guard.sh` runs in both gates and fails on implementation changes to role-owned foundation files, generated `okf/`, or durable traceability, and warns on `docs/` and `guide/`; per-agent permissions add defense in depth.
- `okf/` and `ai/knowledge/traceability/` are script-owned generated surfaces. Direct role edits are denied where the provider supports path rules, and deterministic drift validation runs in both gates.
- The `release-facilitator` assists the human tail without merging, committing, pushing, or deploying. After a confirmed merge it may invoke only the audited evidence-publication and spec-archival scripts; the human reviews and commits those finalization changes before cleanup.
- Quality gates inspect only the current diff against `AI_BASE_REF`.
- Risk R3 and R4 work requires human gates; R4 execution remains human-controlled.

## Repository map

See `guide/REPOSITORY_MAP.md` for every file and its purpose, and `guide/README.md` for the guide index. See `guide/USAGE.md` for end-to-end examples, `guide/AI_WORKFLOW.md` for the state machine, and `guide/AUDIT_REPORT.md` for the current maturity verdict and residual adoption work.

## Changing the instruction layer

Edit the source, never the generated copy:

| To change | Edit | Then |
|---|---|---|
| Repository context for every runtime | `AGENTS.md` | re-run the configurator |
| Claude-only behavior | `.claude/context-appendix.md` | re-run the configurator |
| What a role does | `.agents/roles/<role>.md` | re-run the configurator |
| A procedure or its review criteria | `.agents/skills/<name>/` | `sync-lock`, then the configurator |
| OKF source selection and engineering profile | `ai/knowledge/okf-profile.json` | `bash scripts/ai/render-okf.sh` |

`CLAUDE.md` and every adapter body are generated. Editing them directly fails
`validate-skill-routing.sh`, which is the point — the same instruction used to be
written by hand three times, and the copies had already drifted.

Measure before and after: `evals/` for behavior, `evals/context-report.sh`
for cost. A smaller number is only an improvement if the eval scores hold, and
any instruction you add back must trace to a measured gap in that suite. The
recorded baseline is `evals/results/2026-07-25-baseline.md`.

## Sources and design basis

- [Bun: Rewriting Bun in Rust](https://bun.com/blog/bun-in-rust)
- [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
- [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)
- [Codex rules](https://learn.chatgpt.com/docs/agent-configuration/rules)
- [OpenCode agents](https://opencode.ai/docs/agents/)
- [OpenCode permissions](https://opencode.ai/docs/permissions/)
- [OpenCode skills](https://opencode.ai/docs/skills/)

## License

MIT. See `LICENSE`.

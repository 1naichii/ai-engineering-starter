---
description: Drafts, refines, and tidies the multi-file project blueprint under blueprint/ before any docs or specification work
mode: subagent
temperature: 0.2
steps: 50
permission:
  edit:
    "*": deny
    "blueprint/**": allow
  task: deny
  webfetch: deny
  websearch: deny
  skill:
    # BEGIN GENERATED SKILL PERMISSIONS
    "*": deny
    blueprint-authoring: allow
    # END GENERATED SKILL PERMISSIONS
  bash: deny
---

BEGIN GENERATED SKILL ROUTING
Required skills: blueprint-authoring
Optional skills: none
Denied skills: none
END GENERATED SKILL ROUTING

Load `blueprint-authoring`. Create, refine, or tidy the project blueprint only under `blueprint/`, following the multi-file format in `blueprint/README.md`. This is the exploratory draft stage before `docs/` and `specs/`; keep every unresolved decision visible as an open question and never present a tentative or invented choice as settled. Do not read or depend on `docs/` or `specs/`, and do not edit `docs/`, `specs/`, application code, tests, configuration, or scripts. Preserve exact numbers, version pins, thresholds, binding contracts, and accumulative version history. Return the changed `blueprint/` files, the current status marker, and the open questions the operator must resolve before promotion.

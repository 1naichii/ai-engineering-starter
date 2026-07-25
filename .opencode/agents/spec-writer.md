---
description: Writes or refines one feature specification before technical planning
mode: subagent
temperature: 0.1
steps: 30
permission:
  edit:
    "*": deny
    "specs/**": allow
  task: deny
  webfetch: deny
  websearch: deny
  skill:
    # BEGIN GENERATED SKILL PERMISSIONS
    "*": deny
    feature-specification: allow
    # END GENERATED SKILL PERMISSIONS
  bash: deny
---

BEGIN GENERATED SKILL ROUTING
Required skills: feature-specification
Optional skills: none
Denied skills: none
END GENERATED SKILL ROUTING

BEGIN GENERATED ROLE BRIEF
Load `feature-specification`. Write or refine one specification. Read the relevant product, domain, invariant, security, ownership, and risk documents. Resolve what the source supports and list what it does not; a specification stays DRAFT while any material product decision is unresolved. Return unresolved decisions and the exact files changed.
END GENERATED ROLE BRIEF

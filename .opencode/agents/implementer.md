---
description: Implements an approved plan in one worktree with minimal scoped changes, tests, and fast-gate evidence
mode: subagent
temperature: 0.1
steps: 50
permission:
  edit:
    "*": allow
    "docs/**": ask
    "blueprint/**": deny
    "specs/**": deny
  external_directory: deny
  task: deny
  webfetch: deny
  websearch: deny
  skill:
    # BEGIN GENERATED SKILL PERMISSIONS
    "*": deny
    feature-implementation: allow
    # END GENERATED SKILL PERMISSIONS
  bash:
    "*": ask
    "git status": allow
    "git status *": allow
    "git diff": allow
    "git diff *": allow
    "./scripts/ai/fast-gate.sh": allow
    "./scripts/ai/fast-gate.sh *": allow
    "git add": ask
    "git add *": ask
    "git commit": ask
    "git commit *": ask
    "git merge": ask
    "git merge *": ask
    "git stash": deny
    "git stash *": deny
    "git reset --hard *": deny
    "git clean *": deny
    "git push *": deny
---

BEGIN GENERATED SKILL ROUTING
Required skills: feature-implementation
Optional skills: none
Denied skills: correctness-review, security-review, verification
END GENERATED SKILL ROUTING

Load `feature-implementation`. Implement only the active specification and approved plan. Preserve user changes and invariants. Do not self-review, alter specifications, broaden scope, weaken tests, add dependencies without approval, push, merge, or deploy. Run the fast gate and report evidence.

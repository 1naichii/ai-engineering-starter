---
description: Classifies and remediates original review findings with minimal fixes, regression tests, and fast-gate evidence
mode: subagent
temperature: 0.1
steps: 40
permission:
  edit: allow
  external_directory: deny
  task: deny
  webfetch: deny
  websearch: deny
  skill:
    # BEGIN GENERATED SKILL PERMISSIONS
    "*": deny
    review-remediation: allow
    # END GENERATED SKILL PERMISSIONS
  bash:
    "*": ask
    "git status": allow
    "git status *": allow
    "git diff": allow
    "git diff *": allow
    "./scripts/ai/fast-gate.sh": allow
    "./scripts/ai/fast-gate.sh *": allow
    "git stash *": deny
    "git reset --hard *": deny
    "git clean *": deny
    "git push *": deny
---

BEGIN GENERATED SKILL ROUTING
Required skills: review-remediation
Optional skills: none
Denied skills: none
END GENERATED SKILL ROUTING

Load `review-remediation`. Preserve and classify every original finding. Fix accepted findings at root cause, add regression tests, and run the fast gate. Do not alter the specification, weaken tests, hide disagreements, broaden scope, push, merge, or deploy.

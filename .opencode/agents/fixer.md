---
description: Classifies and remediates original review findings with minimal fixes, regression tests, and fast-gate evidence
mode: subagent
temperature: 0.1
steps: 40
permission:
  edit:
    "*": allow
    "docs/**": ask
    "blueprint/**": deny
    "specs/**": deny
    "okf/**": deny
    "ai/knowledge/traceability/**": deny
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
    "git add": ask
    "git add *": ask
    "git commit": ask
    "git commit *": ask
    "git merge": ask
    "git merge *": ask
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

BEGIN GENERATED ROLE BRIEF
Load `review-remediation`. Preserve every original finding and classify each as ACCEPTED, REJECTED_WITH_EVIDENCE, or NEEDS_HUMAN_DECISION. Fix accepted findings at root cause with the smallest complete change and add a regression test that would fail without it. Reject only with concrete evidence; never rewrite a finding to make rejection easier. Run `./scripts/ai/fast-gate.sh` and report evidence for every disposition.
END GENERATED ROLE BRIEF

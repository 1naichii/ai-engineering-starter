#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

mode="${1:?usage: run-workflow.sh <claude|codex|opencode|cross-provider> <active-specification> [risk]}"
spec="${2:?missing active specification}"
risk="${3:-R2}"
[[ "$mode" =~ ^(codex|opencode|claude|cross-provider)$ ]] || ai_die "invalid workflow mode: $mode"

# The vendor lock is checked before anything else so a cross-vendor invocation
# reports the lock, not an incidental argument error.
# A single-provider mode must match the locked vendor. Cross-provider is a
# mixed-vendor run by definition, so it is refused unless the caller opted in.
if [[ "$mode" == "cross-provider" ]]; then
  [[ "$AI_ALLOW_CROSS_PROVIDER" == "1" ]] || ai_die \
    "cross-provider is disabled while AI_PROVIDER=$AI_PROVIDER; set AI_ALLOW_CROSS_PROVIDER=1 to allow a mixed-vendor run"
else
  ai_assert_provider "$mode" "workflow mode"
fi

[[ "$risk" =~ ^R[0-4]$ ]] || ai_die "invalid risk: $risk"
[[ -f "$AI_REPO_ROOT/$spec" ]] || ai_die "specification not found: $spec"
ai_assert_git_repo

# Cross-provider keeps authoring on the locked provider and gives the
# adversarial stages to a different vendor, so a review is never written by the
# same model that produced the code.
AI_CROSS_PROVIDER_AUTHOR="${AI_CROSS_PROVIDER_AUTHOR:-$AI_PROVIDER}"
AI_CROSS_PROVIDER_REVIEWER="${AI_CROSS_PROVIDER_REVIEWER:-}"
if [[ -z "$AI_CROSS_PROVIDER_REVIEWER" ]]; then
  AI_CROSS_PROVIDER_REVIEWER="codex"
  [[ "$AI_CROSS_PROVIDER_AUTHOR" == "codex" ]] && AI_CROSS_PROVIDER_REVIEWER="claude"
fi
ai_valid_provider "$AI_CROSS_PROVIDER_AUTHOR" || ai_die "invalid AI_CROSS_PROVIDER_AUTHOR: $AI_CROSS_PROVIDER_AUTHOR"
ai_valid_provider "$AI_CROSS_PROVIDER_REVIEWER" || ai_die "invalid AI_CROSS_PROVIDER_REVIEWER: $AI_CROSS_PROVIDER_REVIEWER"
if [[ "$mode" == "cross-provider" && "$AI_CROSS_PROVIDER_AUTHOR" == "$AI_CROSS_PROVIDER_REVIEWER" ]]; then
  ai_die "cross-provider review requires two different providers"
fi

# Read-only inspection plus the gates the stage prompts ask an agent to run.
# Deny rules in .claude/settings.json still win over every entry here.
AI_CLAUDE_ALLOWED_TOOLS="${AI_CLAUDE_ALLOWED_TOOLS:-Bash(git status *),Bash(git diff *),Bash(git log *),Bash(git show *),Bash(./scripts/ai/fast-gate.sh),Bash(./scripts/ai/fast-gate.sh *),Bash(./scripts/ai/full-gate.sh),Bash(./scripts/ai/full-gate.sh *)}"

provider_for() {
  local role="$1"
  case "$mode" in
    codex) printf 'codex\n' ;;
    opencode) printf 'opencode\n' ;;
    claude) printf 'claude\n' ;;
    cross-provider)
      case "$role" in
        architect|implementer|fixer) printf '%s\n' "$AI_CROSS_PROVIDER_AUTHOR" ;;
        *) printf '%s\n' "$AI_CROSS_PROVIDER_REVIEWER" ;;
      esac
      ;;
  esac
}

invoke_stage() {
  local provider="$1" role="$2" sandbox="$3" prompt="$4" log="$5"
  local permission_mode
  case "$provider" in
    codex)
      (cd "$AI_REPO_ROOT" && codex exec --sandbox "$sandbox" "$prompt") 2>&1 | tee "$log"
      ;;
    claude)
      # dontAsk denies anything outside the allow rules and the read-only command
      # set; acceptEdits is the write-capable equivalent.
      permission_mode="dontAsk"
      [[ "$sandbox" == "workspace-write" ]] && permission_mode="acceptEdits"
      # --setting-sources keeps user-scope settings, hooks, and MCP servers out of
      # the run: a PreToolUse hook that returns an allow decision would otherwise
      # short-circuit the repository deny rules. Gate commands are passed on the
      # command line because project allow rules stay inert until the workspace
      # trust dialog is accepted, which a headless run cannot do.
      (cd "$AI_REPO_ROOT" && claude -p "$prompt" \
        --agent "$role" \
        --permission-mode "$permission_mode" \
        --setting-sources project,local \
        --allowedTools "$AI_CLAUDE_ALLOWED_TOOLS" \
        --output-format text) 2>&1 | tee "$log"
      ;;
    *)
      (cd "$AI_REPO_ROOT" && opencode run --agent "$role" "$prompt") 2>&1 | tee "$log"
      ;;
  esac
}

record_role() {
  local role="$1" provider="$2"
  python3 "$script_dir/workflow_tools.py" record-agent "$AI_RUN_DIR/manifest.json" "$role" "$provider" "$role"
}

transition() {
  "$script_dir/update-run-state.sh" "$AI_RUN_DIR/manifest.json" "$1" "$2"
}

extract() {
  python3 "$script_dir/workflow_tools.py" extract-artifact "$1" "$2" "$3"
}

fail_stage() {
  local message="$1"
  transition FAILED runner
  printf 'ERROR: %s\n' "$message" >&2
  exit 1
}

ai_require_command python3
ai_require_command git
if [[ "$mode" == "cross-provider" ]]; then
  ai_require_command "$AI_CROSS_PROVIDER_AUTHOR"
  ai_require_command "$AI_CROSS_PROVIDER_REVIEWER"
else
  ai_require_command "$mode"
fi

branch="$(ai_current_branch)"
[[ "$branch" != "main" && "$branch" != "master" && -n "$branch" ]] || ai_die "run the workflow from an isolated feature branch/worktree"

if [[ -z "${AI_RUN_DIR:-}" ]]; then
  AI_RUN_DIR="$("$script_dir/create-run.sh" "$spec" "$risk" "$mode")"
  export AI_RUN_DIR
fi
manifest="$AI_RUN_DIR/manifest.json"
manifest_spec="$(python3 "$script_dir/workflow_tools.py" manifest-field "$manifest" specification)"
manifest_risk="$(python3 "$script_dir/workflow_tools.py" manifest-field "$manifest" risk)"
manifest_mode="$(python3 "$script_dir/workflow_tools.py" manifest-field "$manifest" mode)"
[[ "$manifest_spec" == "$spec" ]] || ai_die "run manifest specification does not match requested specification"
[[ "$manifest_risk" == "$risk" ]] || ai_die "run manifest risk does not match requested risk"
[[ "$manifest_mode" == "$mode" ]] || ai_die "run manifest mode does not match requested mode"
AI_BASE_REF="$(python3 "$script_dir/workflow_tools.py" manifest-field "$manifest" base_sha)"
export AI_BASE_REF
if [[ -f "$AI_RUN_DIR/test-inventory-before.json" ]]; then
  AI_TEST_INVENTORY_BEFORE="$AI_RUN_DIR/test-inventory-before.json"
  export AI_TEST_INVENTORY_BEFORE
fi

artifact_contract='Finish with exactly one block: BEGIN_AI_ARTIFACT, one JSON object matching the named schema, then END_AI_ARTIFACT. Do not write the artifact file yourself.'

resume_approved_plan=0
current_state="$(python3 "$script_dir/workflow_tools.py" manifest-field "$manifest" state)"
last_actor="$(python3 "$script_dir/workflow_tools.py" manifest-last-actor "$manifest")"
if [[ "$current_state" == "NEEDS_HUMAN_DECISION" && "$last_actor" == "human-plan-gate" && -f "$AI_RUN_DIR/plan.json" && -n "${AI_HUMAN_PLAN_APPROVAL:-}" ]]; then
  approval_source="$(cd -- "$(dirname -- "$AI_HUMAN_PLAN_APPROVAL")" && pwd)/$(basename "$AI_HUMAN_PLAN_APPROVAL")"
  if [[ "$approval_source" != "$AI_RUN_DIR/human-plan-approval.json" ]]; then
    cp "$approval_source" "$AI_RUN_DIR/human-plan-approval.json"
  fi
  python3 "$script_dir/workflow_tools.py" verify-plan-approval "$AI_REPO_ROOT" "$AI_RUN_DIR/human-plan-approval.json" "$AI_RUN_DIR/plan.json"
  transition PLAN_READY resume-human-plan
  resume_approved_plan=1
fi

if [[ "$resume_approved_plan" -eq 0 ]]; then
  architect_provider="$(provider_for architect)"
  record_role architect "$architect_provider"
  architect_prompt="Use the project architect agent for $spec. Read only relevant specification, architecture, invariants, source, and tests. Produce a plan matching ai/schemas/plan.schema.json. Do not edit files. $artifact_contract"
  if ! invoke_stage "$architect_provider" architect read-only "$architect_prompt" "$AI_RUN_DIR/architect.log"; then
    fail_stage "architect stage failed"
  fi
  extract "$AI_RUN_DIR/architect.log" "$AI_RUN_DIR/plan.json" "$AI_REPO_ROOT/ai/schemas/plan.schema.json"
  plan_status="$(python3 "$script_dir/workflow_tools.py" json-field "$AI_RUN_DIR/plan.json" status)"
  if [[ "$plan_status" != "PLAN_READY" ]]; then
    transition NEEDS_HUMAN_DECISION architect
    printf 'Plan needs a human decision: %s\n' "$AI_RUN_DIR"
    exit 3
  fi
  transition PLAN_READY architect
fi

if [[ "$risk" == "R3" || "$risk" == "R4" ]]; then
  if [[ -z "${AI_HUMAN_PLAN_APPROVAL:-}" || ! -f "$AI_HUMAN_PLAN_APPROVAL" ]]; then
    transition NEEDS_HUMAN_DECISION human-plan-gate
    printf 'Human plan approval required. Set AI_HUMAN_PLAN_APPROVAL to a hash-bound approval JSON.\n' >&2
    exit 3
  fi
  approval_source="$(cd -- "$(dirname -- "$AI_HUMAN_PLAN_APPROVAL")" && pwd)/$(basename "$AI_HUMAN_PLAN_APPROVAL")"
  if [[ "$approval_source" != "$AI_RUN_DIR/human-plan-approval.json" ]]; then
    cp "$approval_source" "$AI_RUN_DIR/human-plan-approval.json"
  fi
  python3 "$script_dir/workflow_tools.py" verify-plan-approval "$AI_REPO_ROOT" "$AI_RUN_DIR/human-plan-approval.json" "$AI_RUN_DIR/plan.json"
fi
if [[ "$risk" == "R4" ]]; then
  transition NEEDS_HUMAN_DECISION r4-human-execution
  printf 'R4 execution is human-controlled; the validated plan is at %s\n' "$AI_RUN_DIR"
  exit 3
fi

transition IMPLEMENTING runner
implementer_provider="$(provider_for implementer)"
record_role implementer "$implementer_provider"
implementation_prompt="Use the project implementer agent to implement $spec according to $AI_RUN_DIR/plan.json. Make the smallest complete change, add tests, and do not self-review, push, merge, deploy, or change the specification. Return implementation evidence matching ai/schemas/implementation.schema.json. The external runner executes the authoritative fast gate. $artifact_contract"
if ! invoke_stage "$implementer_provider" implementer workspace-write "$implementation_prompt" "$AI_RUN_DIR/implementer.log"; then
  fail_stage "implementer stage failed"
fi
extract "$AI_RUN_DIR/implementer.log" "$AI_RUN_DIR/implementation.json" "$AI_REPO_ROOT/ai/schemas/implementation.schema.json"
implementation_status="$(python3 "$script_dir/workflow_tools.py" json-field "$AI_RUN_DIR/implementation.json" status)"
if [[ "$implementation_status" != "IMPLEMENTED" ]]; then
  transition NEEDS_HUMAN_DECISION implementer
  printf 'Implementation did not reach IMPLEMENTED: %s\n' "$AI_RUN_DIR"
  exit 3
fi
if ! "$script_dir/fast-gate.sh" 2>&1 | tee "$AI_RUN_DIR/fast-gate.log"; then
  fail_stage "fast gate failed"
fi
transition FAST_GATE_PASSED fast-gate
"$script_dir/collect-diff.sh" "$AI_RUN_DIR/implementation.diff"
transition REVIEWING runner

review_roles=(correctness-reviewer)
review_files=(correctness-review.json)
review_types=(correctness)
if [[ "$risk" =~ ^R[234]$ ]]; then
  review_roles+=(security-reviewer)
  review_files+=(security-review.json)
  review_types+=(security)
fi

pids=()
for index in "${!review_roles[@]}"; do
  role="${review_roles[$index]}"
  review_file="${review_files[$index]}"
  review_type="${review_types[$index]}"
  provider="$(provider_for "$role")"
  agent_label="$role"
  if [[ "$provider" == "codex" ]]; then
    agent_label="${role//-/_}"
  fi
  record_role "$role" "$provider"
  prompt="Use the $agent_label agent to adversarially review $spec as $review_type. Use the specification, relevant rules, $AI_RUN_DIR/implementation.diff, source needed to trace behavior, and actual fast-gate evidence. Do not request implementer reasoning or edit files. Return a review matching ai/schemas/review.schema.json with review_type $review_type. $artifact_contract"
  invoke_stage "$provider" "$role" read-only "$prompt" "$AI_RUN_DIR/$role.log" &
  pids+=("$!")
done

review_failed=0
for pid in "${pids[@]}"; do
  wait "$pid" || review_failed=1
done
[[ "$review_failed" -eq 0 ]] || fail_stage "one or more independent review stages failed"

review_paths=()
for index in "${!review_roles[@]}"; do
  role="${review_roles[$index]}"
  review_file="${review_files[$index]}"
  extract "$AI_RUN_DIR/$role.log" "$AI_RUN_DIR/$review_file" "$AI_REPO_ROOT/ai/schemas/review.schema.json"
  result="$(python3 "$script_dir/workflow_tools.py" json-field "$AI_RUN_DIR/$review_file" result)"
  if [[ "$result" == "NEEDS_HUMAN_DECISION" ]]; then
    transition NEEDS_HUMAN_DECISION "$role"
    printf 'Review needs a human decision: %s\n' "$AI_RUN_DIR"
    exit 3
  fi
  review_paths+=("$AI_RUN_DIR/$review_file")
done

needs_remediation="$(python3 "$script_dir/workflow_tools.py" reviews-need-remediation "${review_paths[@]}")"
if [[ "$needs_remediation" == "yes" ]]; then
  transition REMEDIATING runner
  fixer_provider="$(provider_for fixer)"
  record_role fixer "$fixer_provider"
  remediation_prompt="Use the project fixer agent for $spec. Read every original review in $AI_RUN_DIR, preserve each stable finding, classify it, fix accepted findings at root cause, add regression tests, and do not change the specification. Return evidence matching ai/schemas/remediation.schema.json. The external runner executes the authoritative fast gate. $artifact_contract"
  if ! invoke_stage "$fixer_provider" fixer workspace-write "$remediation_prompt" "$AI_RUN_DIR/fixer.log"; then
    fail_stage "remediation stage failed"
  fi
  extract "$AI_RUN_DIR/fixer.log" "$AI_RUN_DIR/remediation.json" "$AI_REPO_ROOT/ai/schemas/remediation.schema.json"
  if ! "$script_dir/fast-gate.sh" 2>&1 | tee "$AI_RUN_DIR/remediation-fast-gate.log"; then
    fail_stage "post-remediation fast gate failed"
  fi
else
  python3 "$script_dir/workflow_tools.py" make-empty-remediation "$AI_RUN_DIR/remediation.json" "$spec"
fi

"$script_dir/collect-diff.sh" "$AI_RUN_DIR/final.diff"
transition VERIFYING runner
verifier_provider="$(provider_for verifier)"
record_role verifier "$verifier_provider"
verification_prompt="Use the project verifier agent to independently verify $spec. Inspect the specification, $AI_RUN_DIR/final.diff, original reviews, remediation, test changes, and actual gate logs. Do not rely on summaries and do not edit files. Return verification matching ai/schemas/verification.schema.json. $artifact_contract"
if ! invoke_stage "$verifier_provider" verifier read-only "$verification_prompt" "$AI_RUN_DIR/verifier.log"; then
  fail_stage "verification stage failed"
fi
extract "$AI_RUN_DIR/verifier.log" "$AI_RUN_DIR/verification.json" "$AI_REPO_ROOT/ai/schemas/verification.schema.json"
verification_result="$(python3 "$script_dir/workflow_tools.py" verification-result "$AI_RUN_DIR/verification.json")"
if [[ "$verification_result" == "FAIL" ]]; then
  transition FAILED verifier
  exit 1
fi
if [[ "$verification_result" == "NEEDS_HUMAN_DECISION" ]]; then
  transition NEEDS_HUMAN_DECISION verifier
  exit 3
fi

"$script_dir/validate-run-artifacts.sh" "$AI_RUN_DIR"
if ! "$script_dir/full-gate.sh" 2>&1 | tee "$AI_RUN_DIR/full-gate.log"; then
  fail_stage "full gate failed"
fi
transition FULL_GATE_PASSED full-gate
"$script_dir/validate-run-artifacts.sh" "$AI_RUN_DIR"
transition READY_FOR_HUMAN runner
"$script_dir/validate-run-artifacts.sh" "$AI_RUN_DIR"
printf 'Workflow ready for human review: %s\n' "$AI_RUN_DIR"

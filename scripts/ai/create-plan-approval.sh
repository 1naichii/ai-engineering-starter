#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

run_dir="${1:?usage: create-plan-approval.sh <run-directory> <approver> [notes]}"
approver="${2:?missing approver}"
notes="${3:-}"
if [[ "$run_dir" != /* ]]; then
  run_dir="$AI_REPO_ROOT/$run_dir"
fi
[[ -f "$run_dir/plan.json" ]] || ai_die "plan not found: $run_dir/plan.json"

python3 "$script_dir/workflow_tools.py" create-plan-approval \
  "$run_dir/plan.json" "$run_dir/human-plan-approval.json" "$approver" "$notes"
python3 "$script_dir/workflow_tools.py" verify-plan-approval \
  "$AI_REPO_ROOT" "$run_dir/human-plan-approval.json" "$run_dir/plan.json"
printf 'Human plan approval created: %s\n' "$run_dir/human-plan-approval.json"

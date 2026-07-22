#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

run_dir="${1:-${AI_RUN_DIR:-}}"
[[ -n "$run_dir" ]] || ai_die "usage: validate-run-artifacts.sh <run-directory>"
if [[ "$run_dir" != /* ]]; then
  run_dir="$AI_REPO_ROOT/$run_dir"
fi
python3 "$script_dir/workflow_tools.py" validate-run "$AI_REPO_ROOT" "$run_dir"

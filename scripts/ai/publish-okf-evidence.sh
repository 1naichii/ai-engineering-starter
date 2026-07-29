#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

run_dir="${1:?usage: publish-okf-evidence.sh <run-dir> <merge-sha> <human-approver>}"
merge_sha="${2:?missing merge SHA}"
approver="${3:?missing human approver}"
integration_ref="${AI_INTEGRATION_REF:-origin/main}"

python3 "$script_dir/okf_tools.py" publish-run "$AI_REPO_ROOT" "$run_dir" "$merge_sha" "$approver" "$integration_ref"
python3 "$script_dir/okf_tools.py" validate "$AI_REPO_ROOT"

#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

manifest="${1:?usage: update-run-state.sh <manifest.json> <state> [actor]}"
state="${2:?missing state}"
actor="${3:-workflow}"

# The repository root is passed explicitly so the CANARY and RELEASED gates read
# this repository's roadmap, not one inherited from a parent directory.
python3 "$script_dir/workflow_tools.py" update-state "$manifest" "$state" "$actor" "$AI_REPO_ROOT"

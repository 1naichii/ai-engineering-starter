#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
manifest="${1:?usage: update-run-state.sh <manifest.json> <state> [actor]}"
state="${2:?missing state}"
actor="${3:-workflow}"
python3 "$script_dir/workflow_tools.py" update-state "$manifest" "$state" "$actor"

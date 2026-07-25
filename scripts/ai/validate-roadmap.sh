#!/usr/bin/env bash
set -euo pipefail

# Validate the product version registry and its generated view.
# Runs in the full gate and in bootstrap-check, so a roadmap that contradicts
# itself — two canary versions, a release ahead of an open predecessor, a
# dangling spec reference — fails before it can gate a deployment.

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

ai_require_command python3
python3 "$script_dir/version_tools.py" validate "$AI_REPO_ROOT"

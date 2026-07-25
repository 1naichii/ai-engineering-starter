#!/usr/bin/env bash
set -euo pipefail

# Validate every ticket header: schema, unique ids, status/folder agreement, and
# a fix_version that actually exists in the release roadmap. Runs in the full
# gate and in bootstrap-check, so a defect cannot be scheduled into a version
# nobody planned.

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

ai_require_command python3
python3 "$script_dir/ticket_tools.py" validate "$AI_REPO_ROOT"

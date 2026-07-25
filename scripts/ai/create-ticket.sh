#!/usr/bin/env bash
set -euo pipefail

# Open a defect ticket from the template with the next free id.
#
# Usage:
#   ./scripts/ai/create-ticket.sh <severity> <title> [type] [found_in] [source] [artifact] [owner]
#
#   severity  critical | high | medium | low
#   type      bug | defect-in-spec | doc-defect | design-defect | regression
#   found_in  a 1.x.y version, or "unreleased"
#   source    where it came from: manual, run/<run_id>, review-finding/<id>, telemetry
#
# The ticket is created OPEN with no fix_version. Scheduling it is the
# release-planner's job, and needs a version that exists.

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

severity="${1:?usage: create-ticket.sh <severity> <title> [type] [found_in] [source] [artifact] [owner]}"
title="${2:?missing title}"
ticket_type="${3:-bug}"
found_in="${4:-unreleased}"
source_ref="${5:-manual}"
artifact="${6:-unknown}"
owner="${7:-unassigned}"

ai_require_command python3
path="$(python3 "$script_dir/ticket_tools.py" create "$AI_REPO_ROOT" \
  "$severity" "$title" "$ticket_type" "$found_in" "$source_ref" "$artifact" "$owner" "$(date -u '+%Y-%m-%d')")"

printf 'TICKET CREATED: %s\n' "$path"
printf 'Fill in reproduction, evidence, and acceptance for closure, then triage it.\n'

#!/usr/bin/env bash
set -euo pipefail

ci_script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$ci_script_dir/../ai/common.sh"

key="${1:?usage: run-command.sh <KEY> <required|optional>}"
requirement="${2:?usage: run-command.sh <KEY> <required|optional>}"
variable="AI_CMD_${key}"
command_value="${!variable:-}"

if [[ -z "$command_value" ]]; then
  if [[ "$requirement" == "required" || "${AI_REQUIRE_OPTIONAL_GATES:-0}" == "1" ]]; then
    printf 'NOT CONFIGURED: %s in .ai-workflow.env\n' "$variable" >&2
    exit 78
  fi
  printf 'SKIP optional gate: %s\n' "$key"
  exit 0
fi

printf 'RUN %s: %s\n' "$key" "$command_value"
(cd "$AI_REPO_ROOT" && bash -o pipefail -lc "$command_value")

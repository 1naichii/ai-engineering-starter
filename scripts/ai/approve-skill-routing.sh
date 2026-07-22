#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

install_id="${1:?usage: approve-skill-routing.sh <install-id> <approver> [notes]}"
approver="${2:?missing human approver}"
notes="${3:-}"
proposal="$AI_REPO_ROOT/ai/skills/proposals/$install_id.json"
approval="$AI_REPO_ROOT/ai/skills/approvals/$install_id.json"
staged_skills="$AI_REPO_ROOT/ai/skills/staging/$install_id/.agents/skills"
[[ -f "$proposal" ]] || ai_die "proposal not found: $proposal"
[[ -d "$staged_skills" ]] || ai_die "staged skills not found: $staged_skills"

python3 "$script_dir/skill_tools.py" create-approval "$AI_REPO_ROOT" "$proposal" "$approval" "$approver" "$notes"
python3 "$script_dir/skill_tools.py" apply "$AI_REPO_ROOT" "$staged_skills" "$proposal" "$approval"
python3 "$script_dir/workflow_tools.py" validate-starter "$AI_REPO_ROOT"
printf 'Approved skills promoted and agent routing regenerated: %s\n' "$install_id"

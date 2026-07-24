#!/usr/bin/env bash
set -euo pipefail

# Archive an implemented specification from specs/active/ to specs/completed/,
# preserving git history. This is the deterministic tool the release-facilitator
# (and a human) use after the change is merged. It refuses to archive work that
# is not merged when a run manifest is provided, and never touches spec content.

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

spec="${1:?usage: complete-spec.sh <specs/active/SPEC.md> [manifest.json]}"
manifest="${2:-}"

ai_assert_git_repo

[[ "$spec" =~ ^specs/active/.+\.md$ ]] || ai_die "spec must be under specs/active/ (got: $spec)"
[[ -f "$AI_REPO_ROOT/$spec" ]] || ai_die "spec not found: $spec"

# When a manifest is given, only a merged (or later) run may be archived, so the
# archive can never run ahead of the human merge decision.
if [[ -n "$manifest" ]]; then
  [[ -f "$manifest" ]] || ai_die "manifest not found: $manifest"
  state="$(python3 "$script_dir/workflow_tools.py" manifest-field "$manifest" state)"
  case "$state" in
    MERGED|CANARY|RELEASED) : ;;
    *) ai_die "refusing to archive: run state is '$state', expected MERGED, CANARY, or RELEASED" ;;
  esac
fi

target="specs/completed/$(basename "$spec")"
[[ -e "$AI_REPO_ROOT/$target" ]] && ai_die "target already exists: $target"

mkdir -p "$AI_REPO_ROOT/specs/completed"
git -C "$AI_REPO_ROOT" mv "$spec" "$target"

printf 'SPEC ARCHIVED: %s -> %s\n' "$spec" "$target"
printf 'Review and commit the move as part of the human merge decision.\n'

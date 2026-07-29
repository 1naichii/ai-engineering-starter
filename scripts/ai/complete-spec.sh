#!/usr/bin/env bash
set -euo pipefail

# Archive an implemented specification from specs/active/ to specs/completed/,
# preserving git history. This is the deterministic tool the release-facilitator
# (and a human) use after the change is merged. It refuses to archive work that
# is not merged when a run manifest is provided, and never touches spec content.

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

spec="${1:?usage: complete-spec.sh <specs/active/SPEC.md> <manifest.json>}"
manifest="${2:?missing run manifest}"

ai_assert_git_repo

[[ "$spec" =~ ^specs/active/[^/]+\.md$ ]] || ai_die "spec must be a direct child of specs/active/ (got: $spec)"
[[ -f "$AI_REPO_ROOT/$spec" ]] || ai_die "spec not found: $spec"

# When a manifest is given, only a merged (or later) run may be archived, so the
# archive can never run ahead of the human merge decision.
[[ -f "$manifest" ]] || ai_die "manifest not found: $manifest"
state="$(python3 "$script_dir/workflow_tools.py" manifest-field "$manifest" state)"
case "$state" in
  MERGED|CANARY|RELEASED) : ;;
  *) ai_die "refusing to archive: run state is '$state', expected MERGED, CANARY, or RELEASED" ;;
esac
manifest_spec="$(python3 "$script_dir/workflow_tools.py" manifest-field "$manifest" specification)"
[[ "$manifest_spec" == "$spec" ]] || ai_die "manifest belongs to $manifest_spec, not $spec"
python3 "$script_dir/workflow_tools.py" validate-run "$AI_REPO_ROOT" "$(dirname "$manifest")"

target="specs/completed/$(basename "$spec")"
[[ -e "$AI_REPO_ROOT/$target" ]] && ai_die "target already exists: $target"
target_version="$(python3 "$script_dir/spec_tools.py" field "$AI_REPO_ROOT" "$spec" target_version)"
manifest_version="$(python3 "$script_dir/workflow_tools.py" manifest-field "$manifest" target_version)"
[[ "$manifest_version" == "$target_version" ]] || ai_die "manifest target $manifest_version does not match spec target $target_version"

rollback_dir="$(mktemp -d)"
cp "$AI_REPO_ROOT/$spec" "$rollback_dir/spec.md"
cp "$AI_REPO_ROOT/ai/releases/roadmap.json" "$rollback_dir/roadmap.json"
cp "$AI_REPO_ROOT/docs/ROADMAP.md" "$rollback_dir/ROADMAP.md"
cp -R "$AI_REPO_ROOT/okf" "$rollback_dir/okf"
completed=0
rollback() {
  if [[ "$completed" -eq 0 ]]; then
    rm -f "$AI_REPO_ROOT/$target"
    cp "$rollback_dir/spec.md" "$AI_REPO_ROOT/$spec"
    cp "$rollback_dir/roadmap.json" "$AI_REPO_ROOT/ai/releases/roadmap.json"
    cp "$rollback_dir/ROADMAP.md" "$AI_REPO_ROOT/docs/ROADMAP.md"
    rm -rf "$AI_REPO_ROOT/okf"
    cp -R "$rollback_dir/okf" "$AI_REPO_ROOT/okf"
  fi
  rm -rf "$rollback_dir"
}
trap rollback EXIT

mkdir -p "$AI_REPO_ROOT/specs/completed"
mv "$AI_REPO_ROOT/$spec" "$AI_REPO_ROOT/$target"
python3 "$script_dir/spec_tools.py" set-status "$AI_REPO_ROOT" "$target" COMPLETED
python3 "$script_dir/version_tools.py" move-reference "$AI_REPO_ROOT" "$target_version" "$spec" "$target"
bash "$script_dir/render-okf.sh"
bash "$script_dir/validate-specifications.sh"
bash "$script_dir/validate-okf.sh"
completed=1

printf 'SPEC ARCHIVED: %s -> %s\n' "$spec" "$target"
printf 'Review and commit the move as part of the human merge decision.\n'

#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

spec="${1:?usage: create-run.sh <specification> <R0-R4> <claude|codex|opencode|cross-provider|manual> [target-version]}"
risk="${2:?missing risk}"
mode="${3:?missing mode}"
# Defaults to the version declared by the validated specification.
target_version="${4:-$(python3 "$script_dir/spec_tools.py" field "$AI_REPO_ROOT" "$spec" target_version)}"

[[ "$spec" =~ ^specs/active/[^/]+\.md$ ]] || ai_die "spec must be a direct child of specs/active"
[[ -f "$AI_REPO_ROOT/$spec" ]] || ai_die "specification not found: $spec"
[[ "$risk" =~ ^R[0-4]$ ]] || ai_die "invalid risk: $risk"
[[ "$mode" =~ ^(codex|opencode|claude|cross-provider|manual)$ ]] || ai_die "invalid mode: $mode"
[[ "$target_version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || ai_die "invalid target version: $target_version"
ai_assert_git_repo
bash "$script_dir/validate-specifications.sh"
bash "$script_dir/render-okf.sh"
bash "$script_dir/validate-okf.sh"
base_sha="$(git -C "$AI_REPO_ROOT" rev-parse --verify "$AI_BASE_REF^{commit}")" || ai_die "base ref not found: $AI_BASE_REF"

spec_id="$(basename "$spec" .md | sed -E 's/[^A-Za-z0-9._-]+/-/g')"
run_id="${spec_id}-$(ai_compact_timestamp)"
run_dir="$AI_REPO_ROOT/ai/runs/$run_id"
mkdir "$run_dir" || ai_die "run directory already exists; wait one second and create a fresh ledger: $run_dir"
cp "$AI_REPO_ROOT/$spec" "$run_dir/specification.snapshot.md"

branch="$(ai_current_branch)"
branch="${branch:-detached-$base_sha}"
python3 "$script_dir/workflow_tools.py" create-manifest \
  "$AI_REPO_ROOT" "$run_dir/manifest.json" "$run_id" "$spec" "$target_version" "$AI_BASE_REF" "$base_sha" "$branch" "$risk" "$mode" "$(ai_utc_timestamp)"

if [[ -n "${AI_CMD_TEST_INVENTORY:-}" ]]; then
  (cd "$AI_REPO_ROOT" && bash -o pipefail -lc "$AI_CMD_TEST_INVENTORY") > "$run_dir/test-inventory-before.json"
  python3 "$script_dir/workflow_tools.py" validate-json \
    "$run_dir/test-inventory-before.json" "$AI_REPO_ROOT/ai/schemas/test-inventory.schema.json"
fi

printf '%s\n' "$run_dir"

#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

ai_assert_git_repo
output="${1:-${AI_RUN_DIR:-$AI_REPO_ROOT/ai/runs}/implementation.diff}"
mkdir -p "$(dirname "$output")"

git -C "$AI_REPO_ROOT" rev-parse --verify "$AI_BASE_REF^{commit}" >/dev/null 2>&1 || ai_die "base ref not found: $AI_BASE_REF"
git -C "$AI_REPO_ROOT" diff --binary "$AI_BASE_REF" -- > "$output"
while IFS= read -r -d '' path; do
  # git diff --no-index returns 1 when it successfully reports a difference.
  git -C "$AI_REPO_ROOT" diff --binary --no-index -- /dev/null "$path" >> "$output" || [[ "$?" -eq 1 ]]
done < <(git -C "$AI_REPO_ROOT" ls-files --others --exclude-standard -z)

printf 'Saved diff: %s\n' "$output"

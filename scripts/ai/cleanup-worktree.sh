#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

ai_assert_git_repo
target_arg="${1:?usage: cleanup-worktree.sh <worktree-path>}"
worktree_root="$AI_REPO_ROOT/$AI_WORKTREE_ROOT"
target="$(python3 "$script_dir/workflow_tools.py" resolve-inside "$worktree_root" "$target_arg")"
[[ -d "$target" ]] || ai_die "worktree does not exist: $target"

if [[ -n "$(git -C "$target" status --porcelain)" ]]; then
  ai_die "worktree has uncommitted changes; cleanup refused"
fi

git -C "$AI_REPO_ROOT" worktree remove "$target"
printf 'Removed clean worktree: %s\n' "$target"

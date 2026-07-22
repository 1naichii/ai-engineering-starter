#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

ai_assert_git_repo
task_id="${1:?usage: create-worktree.sh <task-id> [base-ref]}"
base_ref="${2:-$AI_BASE_REF}"
safe_id="$(ai_slug "$task_id")"
[[ -n "$safe_id" ]] || ai_die "task id contains no safe characters"

git -C "$AI_REPO_ROOT" rev-parse --verify "$base_ref^{commit}" >/dev/null 2>&1 || ai_die "base ref not found: $base_ref"
branch="agent/$safe_id"
git -C "$AI_REPO_ROOT" show-ref --verify --quiet "refs/heads/$branch" && ai_die "branch already exists: $branch"

worktree_root="$AI_REPO_ROOT/$AI_WORKTREE_ROOT"
mkdir -p "$worktree_root"
target="$worktree_root/$safe_id"
[[ ! -e "$target" ]] || ai_die "target already exists: $target"

git -C "$AI_REPO_ROOT" worktree add -b "$branch" "$target" "$base_ref"
printf 'Worktree: %s\nBranch: %s\n' "$target" "$branch"

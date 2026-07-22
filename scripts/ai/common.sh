#!/usr/bin/env bash
set -euo pipefail

ai_script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
AI_REPO_ROOT="$(cd -- "$ai_script_dir/../.." && pwd)"

if [[ -f "$AI_REPO_ROOT/.ai-workflow.env" ]]; then
  # Project-owned trusted configuration. Do not place secrets in this file.
  # shellcheck disable=SC1091
  source "$AI_REPO_ROOT/.ai-workflow.env"
fi

AI_BASE_REF="${AI_BASE_REF:-origin/main}"
AI_WORKTREE_ROOT="${AI_WORKTREE_ROOT:-.worktrees}"

# Single-vendor lock. Every stage of a run, and every skill installation, uses
# this provider. A run that would hand any stage to a different vendor is
# refused unless the caller explicitly opts in, so starting a session in one
# tool can never silently spawn an agent in another.
AI_PROVIDER="${AI_PROVIDER:-claude}"
AI_ALLOW_CROSS_PROVIDER="${AI_ALLOW_CROSS_PROVIDER:-0}"

ai_die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 2
}

ai_require_command() {
  command -v "$1" >/dev/null 2>&1 || ai_die "required command not found: $1"
}

ai_valid_provider() {
  [[ "$1" =~ ^(claude|codex|opencode)$ ]]
}

# Refuse any provider other than the locked one. $2 names the caller so the
# error says which stage tried to cross vendors.
ai_assert_provider() {
  local requested="$1" context="${2:-stage}"
  ai_valid_provider "$requested" || ai_die "invalid provider: $requested (expected claude, codex, or opencode)"
  [[ "$AI_ALLOW_CROSS_PROVIDER" == "1" || "$requested" == "$AI_PROVIDER" ]] || ai_die \
    "$context requests provider '$requested' while AI_PROVIDER=$AI_PROVIDER; set AI_ALLOW_CROSS_PROVIDER=1 to allow a mixed-vendor run"
}

ai_valid_provider "$AI_PROVIDER" || ai_die "invalid AI_PROVIDER: $AI_PROVIDER (expected claude, codex, or opencode)"
[[ "$AI_ALLOW_CROSS_PROVIDER" =~ ^[01]$ ]] || ai_die "AI_ALLOW_CROSS_PROVIDER must be 0 or 1"

ai_slug() {
  printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g'
}

ai_utc_timestamp() {
  date -u '+%Y-%m-%dT%H:%M:%SZ'
}

ai_compact_timestamp() {
  date -u '+%Y%m%d-%H%M%S'
}

ai_assert_git_repo() {
  git -C "$AI_REPO_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1 || ai_die "initialize a Git repository first"
}

ai_current_branch() {
  git -C "$AI_REPO_ROOT" branch --show-current 2>/dev/null || true
}

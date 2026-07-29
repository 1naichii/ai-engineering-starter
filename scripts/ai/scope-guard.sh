#!/usr/bin/env bash
set -euo pipefail

# Scope guard: the implementation and remediation stages must not edit the
# foundation authored by other roles. specs/ (spec-writer), blueprint/
# (blueprint-author), tickets/ (ticket-writer), okf/, and durable traceability
# (post-merge tooling) are hard-locked and fail the gate.
# docs/ (docs-author) and
# guide/ (human-owned workflow manual) are warned, because a specification can
# legitimately require a documentation deliverable; route deliberate changes
# through the owning role or acknowledge the warning.
#
# This is the portable, provider-independent enforcement of the edit-scope
# rules. Per-agent permissions (OpenCode edit map, Codex/Claude prose) are
# defense in depth; this gate is the control that actually holds.

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

ai_assert_git_repo
git -C "$AI_REPO_ROOT" rev-parse --verify "$AI_BASE_REF^{commit}" >/dev/null 2>&1 || ai_die "base ref not found: $AI_BASE_REF"

# Space-separated path prefixes a human operator may exempt for a single run,
# e.g. AI_SCOPE_GUARD_ALLOW="docs/OBSERVABILITY.md". Empty by default.
allow_prefixes="${AI_SCOPE_GUARD_ALLOW:-}"

is_exempt() {
  local path="$1" prefix
  for prefix in $allow_prefixes; do
    [[ "$path" == "$prefix"* ]] && return 0
  done
  return 1
}

changed_files() {
  git -C "$AI_REPO_ROOT" diff --name-only "$AI_BASE_REF" --
  git -C "$AI_REPO_ROOT" ls-files --others --exclude-standard
}

failed=0
while IFS= read -r path; do
  [[ -z "$path" ]] && continue
  is_exempt "$path" && continue
  case "$path" in
    specs/*|blueprint/*|tickets/*|okf/*|ai/knowledge/traceability/*)
      printf 'SCOPE FAIL: %s is owned by another role and must not change during implementation.\n' "$path" >&2
      failed=1
      ;;
    docs/*)
      printf 'SCOPE WARNING: %s changed during implementation; docs/ is owned by docs-author.\n' "$path" >&2
      ;;
    guide/*)
      printf 'SCOPE WARNING: %s changed during implementation; guide/ is the human-owned workflow manual.\n' "$path" >&2
      ;;
  esac
done < <(changed_files | sort -u)

if [[ "$failed" -ne 0 ]]; then
  printf 'SCOPE GUARD: FAIL\n' >&2
  exit 1
fi

printf 'SCOPE GUARD: PASS\n'

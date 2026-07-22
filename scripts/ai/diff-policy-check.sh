#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

ai_assert_git_repo
git -C "$AI_REPO_ROOT" rev-parse --verify "$AI_BASE_REF^{commit}" >/dev/null 2>&1 || ai_die "base ref not found: $AI_BASE_REF"

diff_file="$(mktemp)"
trap 'rm -f "$diff_file"' EXIT

git -C "$AI_REPO_ROOT" diff --no-ext-diff --unified=0 "$AI_BASE_REF" -- > "$diff_file"

while IFS= read -r untracked; do
  [[ -f "$AI_REPO_ROOT/$untracked" ]] || continue
  printf '+++ b/%s\n' "$untracked" >> "$diff_file"
  sed 's/^/+/' "$AI_REPO_ROOT/$untracked" >> "$diff_file"
done < <(git -C "$AI_REPO_ROOT" ls-files --others --exclude-standard)

if git -C "$AI_REPO_ROOT" diff --name-only "$AI_BASE_REF" -- | grep -Fxq 'ai/policy-allowlist.txt'; then
  printf 'POLICY FAIL: ai/policy-allowlist.txt changed; human review required.\n' >&2
  exit 1
fi

allowlist="$AI_REPO_ROOT/ai/policy-allowlist.txt"
is_allowed() {
  local line="$1" id
  id="$(printf '%s' "$line" | sed -nE 's/.*AI-POLICY-EXCEPTION:([A-Za-z0-9._-]+).*/\1/p')"
  [[ -n "$id" ]] && grep -Ev '^[[:space:]]*(#|$)' "$allowlist" | grep -Fxq "$id"
}

patterns=(
  '^\+.*(test|it|describe)\.(skip|only)\b'
  '^\+.*(pytest\.mark\.skip|@unittest\.skip)\b'
  '^\+.*(todo!\(|TODO:[[:space:]]*implement|NotImplementedError)'
  '^\+.*(@ts-ignore|@ts-nocheck|eslint-disable|type:[[:space:]]*ignore|nolint)'
  '^\+.*(return[[:space:]]+(true|false|null|None);?.*(temporary|placeholder|stub))'
  '^\+.*(catch|except).*(pass|continue)[[:space:]]*$'
)

failed=0
for pattern in "${patterns[@]}"; do
  while IFS= read -r hit; do
    [[ -z "$hit" ]] && continue
    if ! is_allowed "$hit"; then
      printf 'POLICY FAIL: %s\n' "$hit" >&2
      failed=1
    fi
  done < <(grep -En "$pattern" "$diff_file" || true)
done

if [[ "$failed" -ne 0 ]]; then
  exit 1
fi

printf 'DIFF POLICY: PASS\n'

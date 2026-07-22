#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

ai_assert_git_repo
git -C "$AI_REPO_ROOT" rev-parse --verify "$AI_BASE_REF^{commit}" >/dev/null 2>&1 || ai_die "base ref not found: $AI_BASE_REF"

failed=0
test_path_regex='(^|/)(test|tests|spec|specs)/|(_test|\.test|\.spec)\.'

while IFS=$'\t' read -r status path; do
  if [[ "$status" == D* && "$path" =~ $test_path_regex ]]; then
    printf 'TEST INTEGRITY FAIL: deleted test file %s\n' "$path" >&2
    failed=1
  fi
done < <(git -C "$AI_REPO_ROOT" diff --name-status "$AI_BASE_REF" --)

removed_assertions="$(git -C "$AI_REPO_ROOT" diff --unified=0 "$AI_BASE_REF" -- | grep -E '^-[^-].*(expect\(|assert|should\.|to(Equal|Be|Match)|require\.)' || true)"
if [[ -n "$removed_assertions" ]]; then
  printf 'TEST INTEGRITY FAIL: removed assertion lines require explicit human review:\n%s\n' "$removed_assertions" >&2
  failed=1
fi

new_skips="$(git -C "$AI_REPO_ROOT" diff --unified=0 "$AI_BASE_REF" -- | grep -E '^\+[^+].*((test|it|describe)\.(skip|only)|pytest\.mark\.skip|@unittest\.skip)' || true)"
if [[ -n "$new_skips" ]]; then
  printf 'TEST INTEGRITY FAIL: new skipped/focused tests:\n%s\n' "$new_skips" >&2
  failed=1
fi

if [[ -n "${AI_CMD_TEST_INVENTORY:-}" ]]; then
  current_inventory="$(mktemp)"
  trap 'rm -f "$current_inventory"' EXIT
  (cd "$AI_REPO_ROOT" && bash -o pipefail -lc "$AI_CMD_TEST_INVENTORY") > "$current_inventory"
  python3 "$script_dir/workflow_tools.py" validate-json "$current_inventory" "$AI_REPO_ROOT/ai/schemas/test-inventory.schema.json"
  if [[ -n "${AI_TEST_INVENTORY_BEFORE:-}" ]]; then
    python3 "$script_dir/workflow_tools.py" compare-inventory "$AI_TEST_INVENTORY_BEFORE" "$current_inventory"
  fi
elif [[ "${AI_REQUIRE_TEST_INVENTORY:-0}" == "1" ]]; then
  printf 'TEST INTEGRITY FAIL: AI_CMD_TEST_INVENTORY is required but not configured.\n' >&2
  failed=1
fi

[[ "$failed" -eq 0 ]] || exit 1
printf 'TEST INTEGRITY: PASS\n'

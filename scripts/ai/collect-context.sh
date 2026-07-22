#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

spec="${1:?usage: collect-context.sh <specification> <role> [output-directory]}"
role="${2:?missing role}"
output_dir="${3:-${AI_RUN_DIR:-$AI_REPO_ROOT/ai/runs/context}/context-$role}"
[[ -f "$AI_REPO_ROOT/$spec" ]] || ai_die "specification not found: $spec"
mkdir -p "$output_dir"
cp "$AI_REPO_ROOT/$spec" "$output_dir/specification.snapshot.md"

case "$role" in
  architect)
    files=(ENGINEERING.md ARCHITECTURE.md INVARIANTS.md TEST_STRATEGY.md AI_RISK_POLICY.md MODULE_OWNERSHIP.md SECURITY.md)
    ;;
  implementer)
    files=(ENGINEERING.md ARCHITECTURE.md INVARIANTS.md COMMANDS.md TEST_STRATEGY.md SECURITY.md)
    ;;
  correctness-reviewer)
    files=(ARCHITECTURE.md INVARIANTS.md TEST_STRATEGY.md)
    ;;
  security-reviewer)
    files=(SECURITY.md INVARIANTS.md AI_RISK_POLICY.md)
    ;;
  fixer)
    files=(ENGINEERING.md INVARIANTS.md TEST_STRATEGY.md)
    ;;
  verifier)
    files=(INVARIANTS.md TEST_STRATEGY.md AI_RISK_POLICY.md)
    ;;
  *)
    ai_die "unsupported context role: $role"
    ;;
esac

for file in "${files[@]}"; do
  cp "$AI_REPO_ROOT/docs/$file" "$output_dir/$file"
done
printf 'Saved role-scoped context bundle: %s\n' "$output_dir"

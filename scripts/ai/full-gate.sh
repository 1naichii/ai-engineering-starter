#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

"$script_dir/validate-skill-routing.sh"
"$script_dir/validate-roadmap.sh"
"$script_dir/validate-tickets.sh"
bash "$script_dir/validate-specifications.sh"
bash "$script_dir/validate-okf.sh"
"$script_dir/scope-guard.sh"
"$script_dir/diff-policy-check.sh"
"$script_dir/../ci/format-check.sh"
"$script_dir/../ci/lint.sh"
"$script_dir/../ci/typecheck.sh"
"$script_dir/../ci/test-unit.sh"
"$script_dir/../ci/test-integration.sh"
"$script_dir/../ci/test-contract.sh"
"$script_dir/../ci/test-e2e.sh"
"$script_dir/../ci/security-scan.sh"
"$script_dir/../ci/build.sh"
"$script_dir/verify-test-integrity.sh"

printf 'FULL GATE: PASS\n'

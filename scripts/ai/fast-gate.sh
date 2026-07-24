#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

"$script_dir/../ci/format-check.sh"
"$script_dir/../ci/lint.sh"
"$script_dir/../ci/typecheck.sh"
"$script_dir/../ci/test-affected.sh"
"$script_dir/scope-guard.sh"
"$script_dir/diff-policy-check.sh"

printf 'FAST GATE: PASS\n'

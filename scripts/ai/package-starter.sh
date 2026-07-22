#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd -- "$script_dir/../.." && pwd)"
output="${1:-$root/../ai-engineering-starter.zip}"
python3 "$script_dir/package-starter.py" "$root" "$output"

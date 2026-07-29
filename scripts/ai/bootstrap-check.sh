#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

ai_require_command python3
ai_require_command bash

python3 "$script_dir/workflow_tools.py" validate-starter "$AI_REPO_ROOT"
"$script_dir/validate-roadmap.sh"
"$script_dir/validate-tickets.sh"
bash "$script_dir/validate-specifications.sh"
bash "$script_dir/validate-okf.sh"
PYTHONDONTWRITEBYTECODE=1 python3 "$script_dir/run-unit-tests.py"
printf 'Workflow unit tests: PASS\n'

while IFS= read -r script; do
  bash -n "$script"
done < <(find "$AI_REPO_ROOT" -path "$AI_REPO_ROOT/.git" -prune -o -type f -name '*.sh' -print)
printf 'Shell syntax: PASS\n'

printf 'Locked provider: %s\n' "$AI_PROVIDER"

# Only the locked provider is a hard requirement. The other adapter trees stay
# in the repository so switching AI_PROVIDER later needs no code change, but a
# vendor you do not run must never fail your bootstrap.
case "$AI_PROVIDER" in
  claude)
    ai_require_command claude
    printf 'Claude Code runtime present: PASS\n'
    ;;
  codex)
    ai_require_command codex
    codex execpolicy check --pretty --rules "$AI_REPO_ROOT/.codex/rules/safety.rules" -- git reset --hard HEAD >/dev/null
    printf 'Codex rule parse/sample: PASS\n'
    ;;
  opencode)
    ai_require_command opencode
    (cd "$AI_REPO_ROOT" && opencode debug config >/dev/null)
    printf 'OpenCode resolved config: PASS\n'
    ;;
esac

if [[ "${AI_VALIDATE_PROVIDER_CONFIGS:-0}" == "1" ]]; then
  if [[ "$AI_PROVIDER" != "codex" ]] && command -v codex >/dev/null 2>&1; then
    codex execpolicy check --pretty --rules "$AI_REPO_ROOT/.codex/rules/safety.rules" -- git reset --hard HEAD >/dev/null
    printf 'Codex rule parse/sample: PASS\n'
  fi
  if [[ "$AI_PROVIDER" != "opencode" ]] && command -v opencode >/dev/null 2>&1; then
    (cd "$AI_REPO_ROOT" && opencode debug config >/dev/null)
    printf 'OpenCode resolved config: PASS\n'
  fi
else
  printf 'SKIP inactive provider validation (set AI_VALIDATE_PROVIDER_CONFIGS=1)\n'
fi

if [[ ! -f "$AI_REPO_ROOT/.ai-workflow.env" ]]; then
  printf 'WARNING: copy .ai-workflow.env.example to .ai-workflow.env before running quality gates.\n'
fi

printf 'BOOTSTRAP CHECK: PASS\n'

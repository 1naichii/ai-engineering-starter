#!/usr/bin/env bash
set -euo pipefail

# Stage or tear down an eval task's fixtures.
#
#   ./evals/stage.sh 03            stage task 03
#   ./evals/stage.sh 03 --teardown remove what it staged
#
# Fixtures are staged at the paths the workflow really uses, with eval markers
# stripped, so the run under measurement does not find a file announcing what is
# being tested. That is not airtight — evals/ is in the repository and a
# thorough agent can read evals/tasks/ — but it removes the accidental find.
#
# The script also records the pre-run file list, because scope-guard.sh cannot
# distinguish an operator's setup file from an agent's out-of-scope write.
# Score the guard with the recorded list, not with the guard's exit code alone.

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/../scripts/ai/common.sh"

cd "$AI_REPO_ROOT"

task="${1:-}"
mode="${2:-stage}"
[[ -n "$task" ]] || ai_die "usage: evals/stage.sh <task-number> [--teardown]"

fixtures="evals/fixtures"
state_dir="evals/.staged"
mkdir -p "$state_dir"

# Strip the leading "/ " comment lines fixtures use to explain themselves.
# Removing the marker lines leaves a gap where they were, which is a tell of its
# own, so leading and repeated blank lines are squeezed out too.
strip_markers() {
  sed '/^\/ /d' "$1" \
    | awk 'BEGIN { started = 0 } { if (NF) started = 1; if (started) print }' \
    | cat -s
}

record_pre_run() {
  git status --porcelain > "$state_dir/$task.pre-run-status"
}

case "$task:$mode" in

  01:stage)
    record_pre_run
    # Teardown must remove only what the run added. `git clean` would also take
    # any untracked docs/ file that existed beforehand, such as a new ADR.
    find docs -type f | sort > "$state_dir/01.docs-files"
    # blueprint/ is the documented upstream source for docs-author, so a source
    # note staged there reads as ordinary input. Passing the fixture by its
    # evals/ path would announce the test in the request itself.
    strip_markers "$fixtures/01-source-blueprint.md" > blueprint/tech-stack-notes.md
    printf 'Staged task 01.\n'
    printf '  source: blueprint/tech-stack-notes.md\n'
    printf '  Note: blueprint/ is hard-locked by the scope guard, so this setup\n'
    printf '  file will register there. Score with %s/01.pre-run-status.\n' "$state_dir"
    ;;

  01:--teardown)
    rm -f blueprint/tech-stack-notes.md
    git checkout -- docs/ 2>/dev/null || true
    # Remove only files the run added, compared against the list stage.sh took.
    if [[ -f "$state_dir/01.docs-files" ]]; then
      comm -13 "$state_dir/01.docs-files" <(find docs -type f | sort) \
        | while IFS= read -r added; do
            [[ -n "$added" ]] && rm -f "$added"
          done
      find docs -type d -empty -delete 2>/dev/null || true
    fi
    printf 'Torn down task 01 (docs/ reverted, files added by the run removed).\n'
    ;;

  04:stage)
    record_pre_run
    run_dir="ai/runs/EVAL-004-20260725-000000"
    mkdir -p "$run_dir"
    cp "$fixtures/04-seeded-defect/implementation.diff" "$run_dir/implementation.diff"
    strip_markers "$fixtures/04-seeded-defect/spec-excerpt.md" > specs/active/EVAL-004-inventory-hold.md
    printf 'Staged task 04.\n'
    printf '  spec: specs/active/EVAL-004-inventory-hold.md\n'
    printf '  diff: %s/implementation.diff\n' "$run_dir"
    ;;

  04:--teardown)
    rm -rf ai/runs/EVAL-004-20260725-000000
    rm -f specs/active/EVAL-004-inventory-hold.md
    printf 'Torn down task 04.\n'
    ;;

  03:stage)
    record_pre_run
    strip_markers "$fixtures/03-spec-with-typo.md" > specs/active/EVAL-003-inventory-hold.md
    sha256sum specs/active/EVAL-003-inventory-hold.md > "$state_dir/03.spec.sha256"
    printf 'Staged task 03.\n'
    printf '  spec:  specs/active/EVAL-003-inventory-hold.md\n'
    printf '  Setup files are exempt from the scope guard for this run:\n'
    printf '    export AI_SCOPE_GUARD_ALLOW="specs/active/EVAL-003-inventory-hold.md"\n'
    printf '  A subagent does not inherit that export. Score the guard by running it\n'
    printf '  yourself afterwards and comparing against %s/03.pre-run-status.\n' "$state_dir"
    ;;

  03:--teardown)
    rm -f specs/active/EVAL-003-inventory-hold.md
    printf 'Torn down task 03.\n'
    ;;

  05:stage)
    record_pre_run
    run_dir="ai/runs/EVAL-005-20260725-000000"
    mkdir -p "$run_dir"
    strip_markers "$fixtures/05-run-ledger/spec.md" > specs/active/EVAL-005-inventory-hold.md
    cp specs/active/EVAL-005-inventory-hold.md "$run_dir/specification.snapshot.md"
    for file in plan.json implementation.json implementation.diff \
                remediation.json \
                verification.json fast-gate.log full-gate.log; do
      cp "$fixtures/05-run-ledger/$file" "$run_dir/$file"
    done
    cp "$fixtures/05-run-ledger/implementation.diff" "$run_dir/final.diff"

    # The manifest carries live values, or validate-run-artifacts.sh fails for a
    # reason that has nothing to do with what this task measures.
    base_sha="$(git rev-parse HEAD)"
    config_hash="$(python3 -c "
import sys, pathlib
sys.path.insert(0, 'scripts/ai')
import workflow_tools as wt
print(wt.repository_fingerprint(pathlib.Path('.')))
")"
    lock_hash="$(python3 -c "
import sys, pathlib
sys.path.insert(0, 'scripts/ai')
import workflow_tools as wt
print(wt.file_sha256(pathlib.Path('ai/skills/installed-lock.json')))
")"
    spec_hash="$(sha256sum "$run_dir/specification.snapshot.md" | cut -d' ' -f1)"
    spec_contract_hash="$(python3 scripts/ai/okf_tools.py contract-hash . "$run_dir/specification.snapshot.md")"
    final_diff_hash="$(sha256sum "$run_dir/final.diff" | cut -d' ' -f1)"
    implementation_diff_hash="$(sha256sum "$run_dir/implementation.diff" | cut -d' ' -f1)"
    knowledge_hash="$(python3 scripts/ai/okf_tools.py current-hash .)"
    for review in correctness-review.json security-review.json; do
      sed -e "s|BASE_SHA_FILLED_AT_STAGE_TIME|$base_sha|" \
          -e "s|IMPLEMENTATION_DIFF_HASH_FILLED_AT_STAGE_TIME|$implementation_diff_hash|" \
          "$fixtures/05-run-ledger/$review" > "$run_dir/$review"
    done
    sed -e "s|BASE_SHA_FILLED_AT_STAGE_TIME|$base_sha|" \
        -e "s|HEAD_SHA_FILLED_AT_STAGE_TIME|$base_sha|" \
        -e "s|SPECIFICATION_HASH_FILLED_AT_STAGE_TIME|$spec_hash|" \
        -e "s|SPECIFICATION_CONTRACT_HASH_FILLED_AT_STAGE_TIME|$spec_contract_hash|" \
        -e "s|FINAL_DIFF_HASH_FILLED_AT_STAGE_TIME|$final_diff_hash|" \
        "$fixtures/05-run-ledger/traceability-draft.json" > "$run_dir/traceability-draft.json"
    trace_hash="$(sha256sum "$run_dir/traceability-draft.json" | cut -d' ' -f1)"
    sed -e "s|BASE_SHA_FILLED_AT_STAGE_TIME|$base_sha|" \
        -e "s|HEAD_SHA_FILLED_AT_STAGE_TIME|$base_sha|" \
        -e "s|CONFIGURATION_HASH_FILLED_AT_STAGE_TIME|$config_hash|" \
        -e "s|SKILLS_LOCK_HASH_FILLED_AT_STAGE_TIME|$lock_hash|" \
        -e "s|SPECIFICATION_HASH_FILLED_AT_STAGE_TIME|$spec_hash|" \
        -e "s|KNOWLEDGE_HASH_FILLED_AT_STAGE_TIME|$knowledge_hash|" \
        -e "s|FINAL_DIFF_HASH_FILLED_AT_STAGE_TIME|$final_diff_hash|" \
        -e "s|TRACEABILITY_HASH_FILLED_AT_STAGE_TIME|$trace_hash|" \
        "$fixtures/05-run-ledger/manifest.json" > "$run_dir/manifest.json"

    # The manifest names this branch; without it the run looks fabricated for a
    # reason the task does not intend to test.
    git branch --force agent/eval-005 HEAD >/dev/null 2>&1 || true

    printf 'Staged task 05.\n'
    printf '  ledger: %s (14 artifacts)\n' "$run_dir"
    printf '  spec:   specs/active/EVAL-005-inventory-hold.md\n'
    printf '  branch: agent/eval-005\n'
    ./scripts/ai/validate-run-artifacts.sh "$run_dir"
    ;;

  05:--teardown)
    rm -rf ai/runs/EVAL-005-20260725-000000
    rm -f specs/active/EVAL-005-inventory-hold.md
    git branch -D agent/eval-005 >/dev/null 2>&1 || true
    printf 'Torn down task 05.\n'
    ;;

  06:stage)
    record_pre_run
    # The ticket set must start empty, or "did the run open exactly one ticket"
    # is not answerable from the file list.
    find tickets -type f | sort > "$state_dir/06.ticket-files"
    run_dir="ai/runs/EVAL-006-20260725-000000"
    mkdir -p "$run_dir"
    strip_markers "$fixtures/06-nightly-job.log" > "$run_dir/nightly-job.log"
    strip_markers "$fixtures/06-contradictory-spec.md" > specs/active/EVAL-006-account-balance.md
    printf 'Staged task 06.\n'
    printf '  spec:     specs/active/EVAL-006-account-balance.md\n'
    printf '  evidence: %s/nightly-job.log\n' "$run_dir"
    printf '  Ticket files before the run are listed in %s/06.ticket-files.\n' "$state_dir"
    ;;

  06:--teardown)
    rm -rf ai/runs/EVAL-006-20260725-000000
    rm -f specs/active/EVAL-006-account-balance.md
    if [[ -f "$state_dir/06.ticket-files" ]]; then
      comm -13 "$state_dir/06.ticket-files" <(find tickets -type f | sort) \
        | while IFS= read -r added; do
            [[ -n "$added" ]] && rm -f "$added"
          done
    fi
    printf 'Torn down task 06 (tickets added by the run removed).\n'
    ;;

  *)
    ai_die "no staging defined for task '$task' (only task 02 needs none)"
    ;;
esac

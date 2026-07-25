#!/usr/bin/env bash
set -euo pipefail

# Context report: how many lines of hand-written instruction each role carries,
# per runtime, and how many times the same role is described.
#
# This is the cost half of a context-engineering change. The quality half is
# evals/. A drop in these numbers is only an improvement if the eval scores
# hold, so record both in the same evals/results/ entry.
#
# Generated marker regions are excluded: routing comes from
# ai/skills/assignments.json and role briefs from .agents/roles/, and neither is
# hand-maintained. What remains in the columns below is prose someone must keep
# in sync by hand, which is the number this report exists to drive to zero.
#
# Prose is measured in words, not lines. Claude and OpenCode adapter bodies are
# single long paragraphs while Codex bodies are hard-wrapped, so a line count
# would report the same instruction as 1 or as 16 depending on the runtime.

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/../scripts/ai/common.sh"

cd "$AI_REPO_ROOT"

# Body of a markdown adapter: everything after the frontmatter, minus the
# generated routing block.
md_body_words() {
  [[ -f "$1" ]] || { printf '0\n'; return; }
  awk '
    /^---[[:space:]]*$/ { fm++; next }
    fm < 2 { next }
    /BEGIN GENERATED SKILL ROUTING/ { skip = 1 }
    /END GENERATED SKILL ROUTING/   { skip = 0; next }
    /BEGIN GENERATED ROLE BRIEF/    { skip = 1 }
    /END GENERATED ROLE BRIEF/      { skip = 0; next }
    skip { next }
    { n += NF }
    END { print n + 0 }
  ' "$1"
}

# Body of a Codex adapter: the developer_instructions heredoc, minus the
# generated routing block.
toml_body_words() {
  [[ -f "$1" ]] || { printf '0\n'; return; }
  awk '
    /^developer_instructions[[:space:]]*=[[:space:]]*"""/ { ins = 1; next }
    ins && /^"""/ { ins = 0; next }
    !ins { next }
    /BEGIN GENERATED SKILL ROUTING/ { skip = 1 }
    /END GENERATED SKILL ROUTING/   { skip = 0; next }
    /BEGIN GENERATED ROLE BRIEF/    { skip = 1 }
    /END GENERATED ROLE BRIEF/      { skip = 0; next }
    skip { next }
    { n += NF }
    END { print n + 0 }
  ' "$1"
}

file_words() {
  [[ -f "$1" ]] || { printf '0\n'; return; }
  awk '{ n += NF } END { print n + 0 }' "$1"
}

file_lines() {
  [[ -f "$1" ]] || { printf '0\n'; return; }
  awk 'END { print NR + 0 }' "$1"
}

sum_words() {
  local total=0 file
  for file in "$@"; do
    [[ -f "$file" ]] || continue
    total=$(( total + $(file_words "$file") ))
  done
  printf '%s\n' "$total"
}

printf 'CONTEXT REPORT — %s\n\n' "$(ai_utc_timestamp)"

printf 'Portable layer\n'
printf '  %-34s %6s %6s\n' '' lines words
printf '  %-34s %6s %6s\n' 'AGENTS.md' "$(file_lines AGENTS.md)" "$(file_words AGENTS.md)"
if [[ -f CLAUDE.md ]]; then
  if cmp -s AGENTS.md CLAUDE.md; then
    note='byte-identical to AGENTS.md'
  else
    note='diverged from AGENTS.md'
  fi
  printf '  %-34s %6s %6s  (%s)\n' 'CLAUDE.md' "$(file_lines CLAUDE.md)" "$(file_words CLAUDE.md)" "$note"
fi
printf '\n'

printf 'Per-role instruction prose, in words (hand-written, generated regions excluded)\n'
printf '  %-22s %6s %7s %8s %6s %7s\n' role skill claude opencode codex copies

total_skill=0
total_claude=0
total_opencode=0
total_codex=0
total_copies=0
roles=0

for adapter in .claude/agents/*.md; do
  [[ -f "$adapter" ]] || continue
  role="$(basename "$adapter" .md)"
  roles=$(( roles + 1 ))

  c=$(md_body_words "$adapter")
  o=$(md_body_words ".opencode/agents/${role}.md")
  x=$(toml_body_words ".codex/agents/${role}.toml")

  # Skill names come from the generated routing block, so no JSON parsing.
  skill_total=0
  while IFS= read -r name; do
    [[ -z "$name" || "$name" == "none" ]] && continue
    skill_total=$(( skill_total + $(file_words ".agents/skills/${name}/SKILL.md") ))
  done < <(sed -n 's/^\(Required\|Optional\) skills: //p' "$adapter" | tr ',' '\n' | tr -d ' ')

  copies=0
  for count in "$c" "$o" "$x"; do
    [[ "$count" -gt 0 ]] && copies=$(( copies + 1 ))
  done

  printf '  %-22s %6s %7s %8s %6s %7s\n' "$role" "$skill_total" "$c" "$o" "$x" "$copies"

  total_skill=$(( total_skill + skill_total ))
  total_claude=$(( total_claude + c ))
  total_opencode=$(( total_opencode + o ))
  total_codex=$(( total_codex + x ))
  total_copies=$(( total_copies + copies ))
done

printf '  %-22s %6s %7s %8s %6s %7s\n' '--- total' "$total_skill" "$total_claude" "$total_opencode" "$total_codex" "$total_copies"
printf '\n'

cmd_claude=$(sum_words .claude/skills/ai-*/SKILL.md)
cmd_opencode=$(sum_words .opencode/commands/*.md)
adapter_prose=$(( total_claude + total_opencode + total_codex ))
duplicated=$(( adapter_prose + cmd_claude + cmd_opencode ))

printf 'Totals, in words\n'
printf '  %-36s %6s\n' 'canonical skill content' "$total_skill"
printf '  %-36s %6s\n' 'adapter prose (3 runtimes)' "$adapter_prose"
printf '  %-36s %6s\n' 'command prose (claude)' "$cmd_claude"
printf '  %-36s %6s\n' 'command prose (opencode)' "$cmd_opencode"
printf '  %-36s %6s\n' 'restated outside the canonical skill' "$duplicated"
if [[ "$roles" -gt 0 ]]; then
  printf '  %-36s %6s\n' 'average prose copies per role' \
    "$(awk -v c="$total_copies" -v r="$roles" 'BEGIN { printf "%.1f", c / r }')"
fi
printf '\n'

printf 'CONTEXT REPORT: OK\n'

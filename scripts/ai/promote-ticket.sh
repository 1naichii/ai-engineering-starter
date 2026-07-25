#!/usr/bin/env bash
set -euo pipefail

# Bind a triaged ticket to the specification written from it and mark it
# SCHEDULED. Refuses a ticket with no fix_version or no owner: a defect that
# nobody has scheduled is not ready to become work.

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "$script_dir/common.sh"

ticket="${1:?usage: promote-ticket.sh <tickets/triaged/TICKET-xxx.md> <specs/.../SPEC-xxx.md>}"
spec="${2:?missing specification path}"

ai_assert_git_repo
[[ "$ticket" =~ ^tickets/(open|triaged)/.+\.md$ ]] || ai_die "ticket must be under tickets/open or tickets/triaged (got: $ticket)"
[[ "$spec" =~ ^specs/(draft|ready|active)/.+\.md$ ]] || ai_die "spec must be under specs/draft, specs/ready, or specs/active (got: $spec)"
[[ -f "$AI_REPO_ROOT/$ticket" ]] || ai_die "ticket not found: $ticket"

# A promoted ticket is scheduled work, so it belongs in triaged/.
if [[ "$ticket" == tickets/open/* ]]; then
  target="tickets/triaged/$(basename "$ticket")"
  [[ -e "$AI_REPO_ROOT/$target" ]] && ai_die "target already exists: $target"
  git -C "$AI_REPO_ROOT" mv "$ticket" "$target"
  printf 'TICKET MOVED: %s -> %s\n' "$ticket" "$target"
  ticket="$target"
fi

python3 "$script_dir/ticket_tools.py" promote "$AI_REPO_ROOT" "$AI_REPO_ROOT/$ticket" "$spec"
python3 "$script_dir/ticket_tools.py" validate "$AI_REPO_ROOT"

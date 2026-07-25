#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SKILL_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
BEGIN_ROUTING = "BEGIN GENERATED SKILL ROUTING"
END_ROUTING = "END GENERATED SKILL ROUTING"
BEGIN_PERMISSIONS = "BEGIN GENERATED SKILL PERMISSIONS"
END_PERMISSIONS = "END GENERATED SKILL PERMISSIONS"
# CLAUDE.md is AGENTS.md plus a Claude-only appendix. The portable layer must not
# carry provider-specific behavior, because Codex and OpenCode read AGENTS.md.
CLAUDE_APPENDIX = ".claude/context-appendix.md"
CLAUDE_APPENDIX_MARK = "<!-- BEGIN CLAUDE APPENDIX -->"
# One authored brief per role, rendered into all three adapters. Before this,
# each role's instructions were written by hand three times and nothing checked
# that the copies agreed; they had already diverged.
BEGIN_BRIEF = "BEGIN GENERATED ROLE BRIEF"
END_BRIEF = "END GENERATED ROLE BRIEF"
ROLES_DIR = ".agents/roles"
# Claude Code discovers skills only under .claude/skills/. Pointer files keep
# .agents/skills/ the single source of truth. The ai- prefix is reserved for
# human-invoked workflow commands so a promoted skill can never shadow one.
CLAUDE_COMMAND_PREFIX = "ai-"

RISK_PATTERNS = {
    "destructive-delete": re.compile(r"\brm\s+-rf\b|Remove-Item\s+.*-Recurse", re.IGNORECASE),
    "git-history-rewrite": re.compile(r"git\s+(reset\s+--hard|clean\s+-|push\s+(-f|--force))", re.IGNORECASE),
    "privilege-escalation": re.compile(r"\bsudo\b|runas\b", re.IGNORECASE),
    "network-download": re.compile(r"\b(curl|wget|Invoke-WebRequest)\b|https?://", re.IGNORECASE),
    "dynamic-execution": re.compile(r"\beval\s*\(|child_process|subprocess\.", re.IGNORECASE),
    "secret-access": re.compile(r"\.env\b|credential|api[_-]?key|secret", re.IGNORECASE),
}


def fail(message: str, code: int = 1) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(code)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"invalid JSON {path}: {exc}")


def atomic_json_write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def skill_frontmatter(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, flags=re.DOTALL)
    if not match:
        fail(f"skill is missing YAML frontmatter: {path}")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        item = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.+)$", line)
        if item:
            fields[item.group(1)] = item.group(2).strip().strip('"\'')
    name, description = fields.get("name", ""), fields.get("description", "")
    if name != path.parent.name or not SKILL_NAME.fullmatch(name):
        fail(f"invalid or mismatched skill name: {path}")
    if not description:
        fail(f"skill description is required: {path}")
    return name, description


def directory_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    for file in sorted(item for item in path.rglob("*") if item.is_file() and "__pycache__" not in item.parts):
        relative = file.relative_to(path).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(file.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def discover_skills(skills_root: Path) -> list[Path]:
    if not skills_root.is_dir():
        fail(f"skill directory not found: {skills_root}")
    paths = sorted(path.parent for path in skills_root.glob("*/SKILL.md"))
    if not paths:
        fail(f"no skills found under {skills_root}")
    names = [path.name for path in paths]
    if len(names) != len(set(names)):
        fail("duplicate skill names found")
    return paths


def scan_skills(skills_root: Path, source: str, output: Path) -> None:
    entries = []
    for skill_dir in discover_skills(skills_root):
        symlinks = [path for path in skill_dir.rglob("*") if path.is_symlink()]
        if symlinks:
            fail(f"staged skills must be copied, not symlinked: {symlinks[0]}")
        name, description = skill_frontmatter(skill_dir / "SKILL.md")
        files = sorted(path.relative_to(skill_dir).as_posix() for path in skill_dir.rglob("*") if path.is_file())
        executable_files = [item for item in files if item.startswith("scripts/") or Path(item).suffix in {".sh", ".py", ".js", ".ts", ".ps1"}]
        combined = "\n".join(
            path.read_text(encoding="utf-8", errors="replace")
            for path in skill_dir.rglob("*")
            if path.is_file() and path.stat().st_size <= 1_000_000
        )
        signals = sorted(label for label, pattern in RISK_PATTERNS.items() if pattern.search(combined))
        entries.append({
            "name": name,
            "path": skill_dir.as_posix(),
            "sha256": directory_sha256(skill_dir),
            "description": description,
            "files": files,
            "executable_files": executable_files,
            "risk_signals": signals,
        })
    atomic_json_write(output, {
        "schema_version": "1.0.0",
        "source": source,
        "skills": entries,
        "generated_at": utc_now(),
    })


def harden_staged_skills(skills_root: Path) -> None:
    for skill_dir in discover_skills(skills_root):
        metadata = skill_dir / "agents/openai.yaml"
        if not metadata.exists():
            metadata.parent.mkdir(parents=True, exist_ok=True)
            metadata.write_text("policy:\n  allow_implicit_invocation: false\n", encoding="utf-8", newline="\n")
            continue
        text = metadata.read_text(encoding="utf-8")
        if re.search(r"allow_implicit_invocation:\s*true\b", text, flags=re.IGNORECASE):
            fail(f"staged third-party skill enables implicit invocation: {metadata}")
        if not re.search(r"allow_implicit_invocation:\s*false\b", text, flags=re.IGNORECASE):
            fail(f"staged metadata must explicitly disable implicit invocation: {metadata}")


def sync_lock(root: Path, source: str = "repository", source_ref: str | None = None) -> None:
    lock_path = root / "ai/skills/installed-lock.json"
    previous = load_json(lock_path) if lock_path.is_file() else {"skills": []}
    prior_by_name = {item["name"]: item for item in previous.get("skills", [])}
    entries = []
    for skill_dir in discover_skills(root / ".agents/skills"):
        name, _ = skill_frontmatter(skill_dir / "SKILL.md")
        prior = prior_by_name.get(name, {})
        entries.append({
            "name": name,
            "path": f".agents/skills/{name}",
            "source": prior.get("source", source),
            "source_ref": prior.get("source_ref", source_ref),
            "sha256": directory_sha256(skill_dir),
            "trust": prior.get("trust", "repository" if source == "repository" else "approved-third-party"),
        })
    atomic_json_write(lock_path, {"schema_version": "1.0.0", "skills": entries})


def routing_block(required: list[str], optional: list[str], denied: list[str], prefix: str = "") -> str:
    def joined(items: list[str]) -> str:
        return ", ".join(items) if items else "none"
    return "\n".join([
        f"{prefix}{BEGIN_ROUTING}",
        f"{prefix}Required skills: {joined(required)}",
        f"{prefix}Optional skills: {joined(optional)}",
        f"{prefix}Denied skills: {joined(denied)}",
        f"{prefix}{END_ROUTING}",
    ])


def claude_permission_block(required: list[str], optional: list[str]) -> str:
    allowed = sorted(set(required + optional))
    lines = [f"# {BEGIN_PERMISSIONS}"]
    if allowed:
        lines.append("skills:")
        lines.extend(f"  - {name}" for name in allowed)
    lines.append(f"# {END_PERMISSIONS}")
    return "\n".join(lines)


def claude_pointer_text(name: str, description: str) -> str:
    if description.startswith(("{", "[", '"', "'")) or "\n" in description:
        fail(f"skill description is not representable as a plain frontmatter scalar: {name}")
    return (
        "---\n"
        f"name: {name}\n"
        f"description: {description}\n"
        "user-invocable: false\n"
        "---\n"
        "\n"
        f"Canonical instructions: read `.agents/skills/{name}/SKILL.md` in full and follow it "
        "exactly. Do not act on a summary of that file.\n"
    )


def role_brief(root: Path, role: str) -> str | None:
    path = root / ROLES_DIR / f"{role}.md"
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8").strip("\n")
    if not text.strip():
        fail(f"role brief is empty: {path}")
    return text


def wrap_paragraph(text: str, width: int = 78) -> str:
    """Hard-wrap prose for TOML bodies, leaving list and blank lines intact."""
    out: list[str] = []
    for line in text.split("\n"):
        if not line.strip() or re.match(r"^\s*(\d+\.|[-*])\s", line):
            out.append(line)
            continue
        words, current = line.split(), ""
        for word in words:
            if current and len(current) + 1 + len(word) > width:
                out.append(current)
                current = word
            else:
                current = f"{current} {word}" if current else word
        out.append(current)
    return "\n".join(out)


def brief_block(brief: str, wrap: bool = False) -> str:
    body = wrap_paragraph(brief) if wrap else brief
    return "\n".join([BEGIN_BRIEF, body, END_BRIEF])


def render_claude_md_text(root: Path) -> str:
    core = (root / "AGENTS.md").read_text(encoding="utf-8").rstrip("\n")
    appendix = (root / CLAUDE_APPENDIX).read_text(encoding="utf-8").strip("\n")
    return f"{core}\n\n{CLAUDE_APPENDIX_MARK}\n\n{appendix}\n"


def render_claude_md(root: Path) -> None:
    if not (root / CLAUDE_APPENDIX).is_file():
        return
    (root / "CLAUDE.md").write_text(render_claude_md_text(root), encoding="utf-8", newline="\n")


def replace_between(text: str, begin: str, end: str, replacement: str) -> str:
    pattern = re.compile(
        rf"^[^\n]*{re.escape(begin)}[^\n]*\n.*?^[^\n]*{re.escape(end)}[^\n]*$",
        flags=re.MULTILINE | re.DOTALL,
    )
    if not pattern.search(text):
        fail(f"generated marker block missing: {begin}")
    return pattern.sub(replacement, text, count=1)


def render_agent_routing(root: Path, assignments: dict[str, Any]) -> None:
    for role, mapping in assignments["roles"].items():
        required = sorted(mapping["required"])
        optional = sorted(mapping["optional"])
        denied = sorted(mapping["denied"])
        brief = role_brief(root, role)
        codex_path = root / ".codex/agents" / f"{role}.toml"
        if codex_path.is_file():
            text = codex_path.read_text(encoding="utf-8")
            text = replace_between(text, BEGIN_ROUTING, END_ROUTING, routing_block(required, optional, denied))
            if brief is not None:
                text = replace_between(text, BEGIN_BRIEF, END_BRIEF, brief_block(brief, wrap=True))
            codex_path.write_text(text, encoding="utf-8", newline="\n")
        open_path = root / ".opencode/agents" / f"{role}.md"
        if open_path.is_file():
            text = open_path.read_text(encoding="utf-8")
            permission_lines = [f"    # {BEGIN_PERMISSIONS}", '    "*": deny']
            permission_lines.extend(f"    {name}: allow" for name in sorted(set(required + optional)))
            permission_lines.append(f"    # {END_PERMISSIONS}")
            text = replace_between(text, BEGIN_PERMISSIONS, END_PERMISSIONS, "\n".join(permission_lines))
            text = replace_between(text, BEGIN_ROUTING, END_ROUTING, routing_block(required, optional, denied))
            if brief is not None:
                text = replace_between(text, BEGIN_BRIEF, END_BRIEF, brief_block(brief))
            open_path.write_text(text, encoding="utf-8", newline="\n")
        claude_path = root / ".claude/agents" / f"{role}.md"
        if claude_path.is_file():
            text = claude_path.read_text(encoding="utf-8")
            text = replace_between(text, BEGIN_PERMISSIONS, END_PERMISSIONS, claude_permission_block(required, optional))
            text = replace_between(text, BEGIN_ROUTING, END_ROUTING, routing_block(required, optional, denied))
            if brief is not None:
                text = replace_between(text, BEGIN_BRIEF, END_BRIEF, brief_block(brief))
            claude_path.write_text(text, encoding="utf-8", newline="\n")
    render_claude_skill_pointers(root)
    render_claude_md(root)


def render_claude_skill_pointers(root: Path) -> None:
    pointer_root = root / ".claude/skills"
    if not (root / ".claude/agents").is_dir():
        return
    for skill_dir in discover_skills(root / ".agents/skills"):
        name, description = skill_frontmatter(skill_dir / "SKILL.md")
        pointer = pointer_root / name / "SKILL.md"
        pointer.parent.mkdir(parents=True, exist_ok=True)
        pointer.write_text(claude_pointer_text(name, description), encoding="utf-8", newline="\n")


def validate_repository_skill_state(root: Path) -> None:
    assignments_path = root / "ai/skills/assignments.json"
    lock_path = root / "ai/skills/installed-lock.json"
    assignments = load_json(assignments_path)
    lock = load_json(lock_path)
    if assignments.get("schema_version") != "1.0.0" or not isinstance(assignments.get("roles"), dict):
        fail("invalid skill assignments registry")
    live_dirs = discover_skills(root / ".agents/skills")
    live_paths = {path.name: path for path in live_dirs}
    live = {path.name: directory_sha256(path) for path in live_dirs}
    locked = {item["name"]: item for item in lock.get("skills", [])}
    if set(live) != set(locked):
        fail(f"installed skill lock drift: live={sorted(live)}, locked={sorted(locked)}")
    for name, digest in live.items():
        if locked[name].get("sha256") != digest:
            fail(f"installed skill content hash drift: {name}")
    assigned: set[str] = set()
    for role, mapping in assignments["roles"].items():
        buckets = [mapping.get(key) for key in ("required", "optional", "denied")]
        if any(not isinstance(bucket, list) for bucket in buckets):
            fail(f"invalid assignment buckets for role {role}")
        flattened = [name for bucket in buckets for name in bucket]
        if len(flattened) != len(set(flattened)):
            fail(f"skill appears in multiple assignment modes for role {role}")
        unknown = set(flattened) - set(live)
        if unknown:
            fail(f"role {role} references unknown skills: {sorted(unknown)}")
        assigned.update(mapping["required"])
        assigned.update(mapping["optional"])
    if set(live) - assigned:
        fail(f"installed skills have no required/optional role assignment: {sorted(set(live) - assigned)}")
    reserved = sorted(name for name in live if name.startswith(CLAUDE_COMMAND_PREFIX))
    if reserved:
        fail(f"skill names starting with {CLAUDE_COMMAND_PREFIX!r} are reserved for Claude workflow commands: {reserved}")
    for role in assignments["roles"]:
        brief = role_brief(root, role)
        adapters = [
            f".claude/agents/{role}.md",
            f".opencode/agents/{role}.md",
            f".codex/agents/{role}.toml",
        ]
        if brief is None:
            # An adapter carrying the marker with no source behind it would keep
            # rendering whatever text happened to be there last.
            orphaned = [
                rel for rel in adapters
                if (root / rel).is_file() and BEGIN_BRIEF in (root / rel).read_text(encoding="utf-8")
            ]
            if orphaned:
                fail(f"missing role brief {ROLES_DIR}/{role}.md for adapters: {orphaned}")
            continue
        for rel, wrap in (
            (f".claude/agents/{role}.md", False),
            (f".opencode/agents/{role}.md", False),
            (f".codex/agents/{role}.toml", True),
        ):
            path = root / rel
            if path.is_file() and brief_block(brief, wrap=wrap) not in path.read_text(encoding="utf-8"):
                fail(f"role brief drift: {rel} does not match {ROLES_DIR}/{role}.md")
    claude_md = root / "CLAUDE.md"
    if (root / CLAUDE_APPENDIX).is_file() and claude_md.is_file():
        if claude_md.read_text(encoding="utf-8") != render_claude_md_text(root):
            fail(
                "CLAUDE.md drift: it is generated from AGENTS.md plus "
                f"{CLAUDE_APPENDIX}. Edit those and re-run the configurator."
            )
    for role in assignments["roles"]:
        mapping = assignments["roles"][role]
        expected_routing = routing_block(sorted(mapping["required"]), sorted(mapping["optional"]), sorted(mapping["denied"]))
        codex_path = root / ".codex/agents" / f"{role}.toml"
        if role != "orchestrator" and not codex_path.is_file():
            fail(f"assignment role has no Codex adapter: {role}")
        if codex_path.is_file() and expected_routing not in codex_path.read_text(encoding="utf-8"):
            fail(f"Codex generated skill routing drift: {role}")
        open_path = root / ".opencode/agents" / f"{role}.md"
        if not open_path.is_file():
            fail(f"assignment role has no OpenCode adapter: {role}")
        open_text = open_path.read_text(encoding="utf-8")
        if expected_routing not in open_text:
            fail(f"OpenCode generated skill routing drift: {role}")
        allowed = sorted(set(mapping["required"] + mapping["optional"]))
        permission_lines = [f"    # {BEGIN_PERMISSIONS}", '    "*": deny']
        permission_lines.extend(f"    {name}: allow" for name in allowed)
        permission_lines.append(f"    # {END_PERMISSIONS}")
        if "\n".join(permission_lines) not in open_text:
            fail(f"OpenCode generated skill permission drift: {role}")
        claude_path = root / ".claude/agents" / f"{role}.md"
        if not claude_path.is_file():
            fail(f"assignment role has no Claude Code adapter: {role}")
        claude_text = claude_path.read_text(encoding="utf-8")
        if expected_routing not in claude_text:
            fail(f"Claude Code generated skill routing drift: {role}")
        if claude_permission_block(mapping["required"], mapping["optional"]) not in claude_text:
            fail(f"Claude Code generated skill permission drift: {role}")

    pointer_root = root / ".claude/skills"
    for name in live:
        pointer = pointer_root / name / "SKILL.md"
        if not pointer.is_file():
            fail(f"skill has no Claude Code pointer: {name}")
        _, description = skill_frontmatter(live_paths[name] / "SKILL.md")
        if pointer.read_text(encoding="utf-8") != claude_pointer_text(name, description):
            fail(f"Claude Code skill pointer drift: {name}")
    orphans = sorted(
        path.parent.name
        for path in pointer_root.glob("*/SKILL.md")
        if not path.parent.name.startswith(CLAUDE_COMMAND_PREFIX) and path.parent.name not in live
    )
    if orphans:
        fail(f"Claude Code skill pointers without a live skill: {orphans}")
    print("Skill lock, assignments, and adapter coverage: PASS")


def apply_proposal(root: Path, staging_skills: Path, proposal_path: Path, approval_path: Path) -> None:
    from workflow_tools import validate_json

    scan_path = staging_skills.parent.parent / "skill-scan.json"
    validate_proposal(root, scan_path, proposal_path)
    proposal = validate_json(proposal_path, root / "ai/schemas/skill-routing-proposal.schema.json")
    approval = validate_json(approval_path, root / "ai/schemas/skill-approval.schema.json")
    proposal_hash = hashlib.sha256(proposal_path.read_bytes()).hexdigest()
    if approval["proposal_sha256"] != proposal_hash:
        fail("approval does not match the proposal content hash")
    if approval["decision"] != "APPROVED":
        fail("proposal was not approved")
    if proposal["decision"] != "RECOMMEND_APPROVE":
        fail("skill-governor did not recommend approval")
    if proposal["permission_changes"] or proposal["needs_new_agent"]:
        fail("permission expansion or a new agent requires manual repository changes")
    if proposal["conflicts"]:
        fail("routing proposals with unresolved conflicts require manual repository changes")

    staged = {path.name: path for path in discover_skills(staging_skills)}
    proposed = {item["skill"] for item in proposal["assignments"]}
    if set(staged) != proposed:
        fail(f"proposal does not assign every staged skill: staged={sorted(staged)}, proposed={sorted(proposed)}")
    assignments_path = root / "ai/skills/assignments.json"
    assignments = load_json(assignments_path)
    seen_routes: set[tuple[str, str]] = set()
    for item in proposal["assignments"]:
        role = item["agent"]
        if role not in assignments["roles"]:
            fail(f"proposal references unknown agent role: {role}")
        route = (item["skill"], role)
        if route in seen_routes:
            fail(f"proposal contains a duplicate skill/agent route: {route}")
        seen_routes.add(route)
    positively_routed = {item["skill"] for item in proposal["assignments"] if item["mode"] in {"required", "optional"}}
    if set(staged) - positively_routed:
        fail(f"every promoted skill needs at least one required/optional consumer: {sorted(set(staged) - positively_routed)}")

    for item in proposal["assignments"]:
        mapping = assignments["roles"][item["agent"]]
        for bucket in ("required", "optional", "denied"):
            if item["skill"] in mapping[bucket]:
                mapping[bucket].remove(item["skill"])
        mapping[item["mode"]].append(item["skill"])
        mapping[item["mode"]].sort()

    targets = {name: root / ".agents/skills" / name for name in staged}
    for name, target in targets.items():
        if target.exists():
            fail(f"refusing to overwrite installed skill: {name}")
    pointer_targets = {name: root / ".claude/skills" / name for name in staged}
    for name, pointer_target in pointer_targets.items():
        if pointer_target.exists():
            fail(f"refusing to overwrite an existing Claude Code skill directory: {name}")
    mutable_files = [assignments_path, root / "ai/skills/installed-lock.json"]
    for role in assignments["roles"]:
        mutable_files.extend([
            root / ".codex/agents" / f"{role}.toml",
            root / ".opencode/agents" / f"{role}.md",
            root / ".claude/agents" / f"{role}.md",
        ])
    snapshots = {path: path.read_bytes() for path in mutable_files if path.is_file()}
    lock_path = root / "ai/skills/.apply.lock"
    try:
        with lock_path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(f"pid={os.getpid()}\n")
    except FileExistsError:
        fail(f"another skill promotion is active or left a stale lock: {lock_path}")

    try:
        for name, source_dir in staged.items():
            shutil.copytree(source_dir, targets[name])
        atomic_json_write(assignments_path, assignments)
        render_agent_routing(root, assignments)
        sync_lock(root, source=proposal["source"], source_ref=None)
        validate_repository_skill_state(root)
    except BaseException:
        for target in (*targets.values(), *pointer_targets.values()):
            if target.exists():
                shutil.rmtree(target)
        for path, content in snapshots.items():
            temporary = path.with_name(f".{path.name}.rollback")
            temporary.write_bytes(content)
            temporary.replace(path)
        raise
    finally:
        lock_path.unlink(missing_ok=True)


def validate_proposal(root: Path, scan_path: Path, proposal_path: Path) -> None:
    from workflow_tools import validate_json

    scan = validate_json(scan_path, root / "ai/schemas/skill-scan.schema.json")
    proposal = validate_json(proposal_path, root / "ai/schemas/skill-routing-proposal.schema.json")
    if proposal["source"] != scan["source"]:
        fail("proposal source does not match skill-scan.json")
    if proposal["scan_sha256"] != hashlib.sha256(scan_path.read_bytes()).hexdigest():
        fail("proposal scan_sha256 does not match skill-scan.json")
    scanned = {item["name"] for item in scan["skills"]}
    proposed = {item["skill"] for item in proposal["assignments"]}
    if scanned != proposed:
        fail(f"proposal must classify every scanned skill: scanned={sorted(scanned)}, proposed={sorted(proposed)}")
    roles = set(load_json(root / "ai/skills/assignments.json")["roles"])
    unknown_roles = {item["agent"] for item in proposal["assignments"]} - roles
    if unknown_roles and not proposal["needs_new_agent"]:
        fail(f"proposal references unknown roles without proposing a new agent: {sorted(unknown_roles)}")
    print("Skill routing proposal and scan binding: PASS")


def create_approval(root: Path, proposal_path: Path, output: Path, approved_by: str, notes: str) -> None:
    from workflow_tools import validate_json

    proposal = validate_json(proposal_path, root / "ai/schemas/skill-routing-proposal.schema.json")
    if proposal["decision"] != "RECOMMEND_APPROVE":
        fail("only a RECOMMEND_APPROVE proposal can use the standard approval path")
    atomic_json_write(output, {
        "schema_version": "1.0.0",
        "proposal_sha256": hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
        "decision": "APPROVED",
        "approved_by": approved_by,
        "approved_at": utc_now(),
        "notes": notes,
    })
    validate_json(output, root / "ai/schemas/skill-approval.schema.json")


def main() -> None:
    if len(sys.argv) < 2:
        fail("missing command", 2)
    command = sys.argv[1]
    if command == "scan" and len(sys.argv) == 5:
        scan_skills(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    elif command == "harden-staging" and len(sys.argv) == 3:
        harden_staged_skills(Path(sys.argv[2]))
    elif command == "sync-lock" and len(sys.argv) in {3, 4, 5}:
        sync_lock(Path(sys.argv[2]), sys.argv[3] if len(sys.argv) >= 4 else "repository", sys.argv[4] if len(sys.argv) == 5 else None)
    elif command == "render" and len(sys.argv) == 3:
        root = Path(sys.argv[2])
        render_agent_routing(root, load_json(root / "ai/skills/assignments.json"))
    elif command == "validate" and len(sys.argv) == 3:
        validate_repository_skill_state(Path(sys.argv[2]))
    elif command == "validate-proposal" and len(sys.argv) == 5:
        validate_proposal(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    elif command == "create-approval" and len(sys.argv) in {6, 7}:
        create_approval(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5], sys.argv[6] if len(sys.argv) == 7 else "")
    elif command == "apply" and len(sys.argv) == 6:
        apply_proposal(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5]))
    elif command == "hash-file" and len(sys.argv) == 3:
        print(hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest())
    else:
        fail(f"invalid arguments for command: {command}", 2)


if __name__ == "__main__":
    main()

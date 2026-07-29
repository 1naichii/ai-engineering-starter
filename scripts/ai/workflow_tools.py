#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None


STATES = (
    "DRAFT",
    "SPEC_READY",
    "PLAN_READY",
    "IMPLEMENTING",
    "FAST_GATE_PASSED",
    "REVIEWING",
    "REMEDIATING",
    "VERIFYING",
    "FULL_GATE_PASSED",
    "READY_FOR_HUMAN",
    "MERGED",
    "CANARY",
    "RELEASED",
    "FAILED",
    "NEEDS_HUMAN_DECISION",
)

TRANSITIONS = {
    "DRAFT": {"SPEC_READY", "FAILED", "NEEDS_HUMAN_DECISION"},
    "SPEC_READY": {"PLAN_READY", "FAILED", "NEEDS_HUMAN_DECISION"},
    "PLAN_READY": {"IMPLEMENTING", "FAILED", "NEEDS_HUMAN_DECISION"},
    "IMPLEMENTING": {"FAST_GATE_PASSED", "FAILED", "NEEDS_HUMAN_DECISION"},
    "FAST_GATE_PASSED": {"REVIEWING", "FAILED", "NEEDS_HUMAN_DECISION"},
    "REVIEWING": {"REMEDIATING", "VERIFYING", "FAILED", "NEEDS_HUMAN_DECISION"},
    "REMEDIATING": {"VERIFYING", "FAILED", "NEEDS_HUMAN_DECISION"},
    "VERIFYING": {"FULL_GATE_PASSED", "FAILED", "NEEDS_HUMAN_DECISION"},
    "FULL_GATE_PASSED": {"READY_FOR_HUMAN", "FAILED", "NEEDS_HUMAN_DECISION"},
    "READY_FOR_HUMAN": {"MERGED", "FAILED", "NEEDS_HUMAN_DECISION"},
    "MERGED": {"CANARY", "RELEASED", "FAILED", "NEEDS_HUMAN_DECISION"},
    "CANARY": {"RELEASED", "FAILED", "NEEDS_HUMAN_DECISION"},
    "RELEASED": set(),
    "FAILED": set(),
    "NEEDS_HUMAN_DECISION": {"PLAN_READY", "FAILED"},
}


def fail(message: str, code: int = 1) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(code)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def atomic_json_write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"invalid JSON {path}: {exc}")


def _is_type(value: Any, expected: str) -> bool:
    return {
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "string": isinstance(value, str),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool),
        "boolean": isinstance(value, bool),
        "null": value is None,
    }.get(expected, False)


def _matches_condition(value: Any, schema: dict[str, Any]) -> bool:
    try:
        _validate_value(value, schema, "$")
        return True
    except ValueError:
        return False


RFC3339 = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:(?P<second>[0-9]{2})(?:\.[0-9]+)?(?:[Zz]|[+-][0-9]{2}:[0-9]{2})"
)


def _parse_rfc3339(value: str) -> datetime:
    match = RFC3339.fullmatch(value)
    if match is None:
        raise ValueError("invalid RFC 3339 date-time")
    leap_second = match.group("second") == "60"
    if int(match.group("second")) > 60:
        raise ValueError("invalid RFC 3339 seconds")
    normalized = value.replace("t", "T").replace("z", "Z")
    if leap_second:
        start, end = match.span("second")
        normalized = normalized[:start] + "59" + normalized[end:]
    try:
        parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid RFC 3339 date-time") from exc
    return parsed + (timedelta(seconds=1) if leap_second else timedelta())


def _validate_value(value: Any, schema: dict[str, Any], location: str) -> None:
    expected = schema.get("type")
    if expected is not None:
        allowed = expected if isinstance(expected, list) else [expected]
        if not any(_is_type(value, item) for item in allowed):
            raise ValueError(f"{location}: expected type {allowed}, got {type(value).__name__}")

    if "const" in schema and value != schema["const"]:
        raise ValueError(f"{location}: expected constant {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(f"{location}: value {value!r} is not in enum")

    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            raise ValueError(f"{location}: string is shorter than minLength")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise ValueError(f"{location}: string is longer than maxLength")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            raise ValueError(f"{location}: string does not match {schema['pattern']!r}")
        if schema.get("format") == "date-time":
            try:
                _parse_rfc3339(value)
            except ValueError as exc:
                raise ValueError(f"{location}: invalid RFC 3339 date-time") from exc
        if schema.get("format") == "date":
            try:
                datetime.strptime(value, "%Y-%m-%d")
            except ValueError as exc:
                raise ValueError(f"{location}: invalid date") from exc

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise ValueError(f"{location}: number is below minimum")

    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            raise ValueError(f"{location}: array has too few items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise ValueError(f"{location}: array has too many items")
        if schema.get("uniqueItems"):
            normalized = [json.dumps(item, sort_keys=True) for item in value]
            if len(normalized) != len(set(normalized)):
                raise ValueError(f"{location}: array items are not unique")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(value):
                _validate_value(item, item_schema, f"{location}[{index}]")

    if isinstance(value, dict):
        required = schema.get("required", [])
        missing = [key for key in required if key not in value]
        if missing:
            raise ValueError(f"{location}: missing required keys: {', '.join(missing)}")
        properties = schema.get("properties", {})
        additional = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in properties:
                _validate_value(item, properties[key], f"{location}.{key}")
            elif additional is False:
                raise ValueError(f"{location}: unexpected property {key!r}")
            elif isinstance(additional, dict):
                _validate_value(item, additional, f"{location}.{key}")

    for nested in schema.get("allOf", []):
        _validate_value(value, nested, location)
    condition = schema.get("if")
    if isinstance(condition, dict) and _matches_condition(value, condition):
        consequence = schema.get("then")
        if isinstance(consequence, dict):
            _validate_value(value, consequence, location)


def validate_instance(instance: Any, schema: dict[str, Any], label: str) -> str:
    """Validate already-parsed data. Used for content that is not a JSON file,
    such as the YAML frontmatter of a ticket. Returns the validator's name."""
    try:
        import jsonschema  # type: ignore
    except ModuleNotFoundError:
        try:
            _validate_value(instance, schema, "$")
        except ValueError as exc:
            fail(f"schema validation failed for {label}: {exc}")
        return "Built-in strict schema validation"
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    errors = sorted(validator.iter_errors(instance), key=lambda item: list(item.absolute_path))
    if errors:
        details = "; ".join(f"{'.'.join(map(str, error.absolute_path)) or '$'}: {error.message}" for error in errors[:10])
        fail(f"schema validation failed for {label}: {details}")
    return "JSON Schema"


def validate_json(instance_path: Path, schema_path: Path) -> Any:
    instance = load_json(instance_path)
    schema = load_json(schema_path)
    kind = validate_instance(instance, schema, str(instance_path))
    print(f"{kind}: PASS ({instance_path})")
    return instance


def _yaml_scalar(raw: str) -> Any:
    raw = raw.strip()
    if not raw:
        return {}
    if raw.startswith(("{", "[")):
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON-style YAML scalar: {raw}") from exc
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in {'"', "'"}:
        return raw[1:-1]
    lowered = raw.lower()
    if lowered in {"true", "false"}:
        return lowered == "true"
    if lowered in {"null", "~"}:
        return None
    if re.fullmatch(r"-?[0-9]+", raw):
        return int(raw)
    if re.fullmatch(r"-?[0-9]+\.[0-9]+", raw):
        return float(raw)
    return raw


def parse_frontmatter(path: Path) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        fail(f"missing YAML frontmatter start: {path}")
    try:
        end = lines.index("---", 1)
    except ValueError:
        fail(f"missing YAML frontmatter end: {path}")
    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    pending: tuple[dict[str, Any], str, int] | None = None
    for number, line in enumerate(lines[1:end], start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "\t" in line:
            fail(f"tabs are not allowed in frontmatter: {path}:{number}")
        indent = len(line) - len(line.lstrip(" "))
        entry = re.match(r"^\s*-\s+(.*)$", line)
        if entry:
            if pending is None or indent <= pending[2]:
                fail(f"unexpected YAML sequence entry: {path}:{number}")
            owner, owner_key, owner_indent = pending
            if not isinstance(owner.get(owner_key), list):
                owner[owner_key] = []
                while stack and stack[-1][0] >= owner_indent:
                    stack.pop()
            try:
                owner[owner_key].append(_yaml_scalar(entry.group(1)))
            except ValueError as exc:
                fail(f"{path}:{number}: {exc}")
            continue
        match = re.match(r'^\s*("[^"]+"|\'[^\']+\'|[A-Za-z0-9_*.-]+):(?:\s+(.*))?$', line)
        if not match:
            fail(f"unsupported frontmatter syntax: {path}:{number}: {line.strip()}")
        key = match.group(1).strip('"\'')
        raw = match.group(2)
        while stack and indent <= stack[-1][0]:
            stack.pop()
        if not stack:
            fail(f"invalid indentation in frontmatter: {path}:{number}")
        parent = stack[-1][1]
        if key in parent:
            fail(f"duplicate frontmatter key {key!r}: {path}:{number}")
        if raw is None:
            child: dict[str, Any] = {}
            parent[key] = child
            stack.append((indent, child))
            pending = (parent, key, indent)
        else:
            pending = None
            try:
                parent[key] = _yaml_scalar(raw)
            except ValueError as exc:
                fail(f"{path}:{number}: {exc}")
    return root


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def repository_fingerprint(root: Path) -> str:
    candidates = [root / "AGENTS.md", root / "opencode.json", root / ".codex/config.toml",
                  root / ".claude/settings.json", root / "ai/skills/assignments.json",
                  root / "ai/knowledge/okf-profile.json"]
    for directory, pattern in (("scripts/ai", "*.py"), ("scripts/ai", "*.sh"),
                               ("ai/schemas", "*.json"), (".agents/roles", "*.md")):
        candidates.extend(sorted((root / directory).glob(pattern)))
    digest = hashlib.sha256()
    for path in sorted(set(candidates)):
        if path.is_file():
            digest.update(path.relative_to(root).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def validate_starter(root: Path) -> None:
    required = [
        "README.md", "AGENTS.md", "opencode.json", ".codex/config.toml",
        ".codex/rules/safety.rules", ".codex/agents/skill-governor.toml",
        ".opencode/agents/orchestrator.md", ".opencode/agents/skill-governor.md",
        ".claude/settings.json", ".claude/agents/orchestrator.md", ".claude/agents/skill-governor.md",
        "specs/TEMPLATE.md", "tickets/TEMPLATE.md", "docs/DESIGN.md", "docs/ROADMAP.md",
        "guide/AI_WORKFLOW.md", "guide/AI_RISK_POLICY.md",
        "guide/SKILL_GOVERNANCE.md", "scripts/ai/fast-gate.sh", "scripts/ai/full-gate.sh",
        "scripts/ai/skill_tools.py", "scripts/ai/spec_tools.py", "scripts/ai/okf_tools.py",
        "scripts/ai/render-okf.sh", "scripts/ai/validate-okf.sh", "scripts/ai/validate-specifications.sh",
        ".github/workflows/knowledge-validation.yml",
        "ai/skills/assignments.json", "ai/skills/installed-lock.json", "ai/releases/roadmap.json",
        "ai/knowledge/okf-profile.json", "ai/schemas/roadmap.schema.json", "ai/schemas/ticket.schema.json",
        "ai/schemas/specification.schema.json", "ai/schemas/okf-profile.schema.json", "ai/schemas/okf-trace.schema.json",
        "okf/index.md", "okf/log.md",
    ]
    missing = [item for item in required if not (root / item).is_file()]
    if missing:
        fail("missing required files: " + ", ".join(missing))

    for path in root.rglob("*.json"):
        load_json(path)

    if tomllib is None:
        fail("Python 3.11+ is required for TOML validation", 78)
    for path in root.rglob("*.toml"):
        with path.open("rb") as handle:
            data = tomllib.load(handle)
        if ".codex/agents" in path.as_posix():
            for key in ("name", "description", "developer_instructions"):
                if not data.get(key):
                    fail(f"{path} misses required Codex agent key: {key}")

    with (root / ".codex/config.toml").open("rb") as handle:
        codex_config = tomllib.load(handle)
    agent_config = codex_config.get("agents", {})
    if "max_threads" in agent_config or "max_depth" in agent_config:
        fail("Codex config uses legacy or undocumented agent keys")
    thread_limit = agent_config.get("max_concurrent_threads_per_session")
    if not isinstance(thread_limit, int) or isinstance(thread_limit, bool) or thread_limit < 1:
        fail("Codex agents.max_concurrent_threads_per_session must be a positive integer")

    open_config = load_json(root / "opencode.json")
    if open_config.get("default_agent") != "orchestrator" or open_config.get("subagent_depth") != 1:
        fail("OpenCode baseline must use orchestrator and subagent_depth 1")
    bash_permissions = open_config.get("permission", {}).get("bash")
    if not isinstance(bash_permissions, dict) or next(iter(bash_permissions), None) != "*":
        fail("OpenCode bash permission must place the catch-all rule first")
    for command in ("git stash", "git reset --hard", "git clean", "git push"):
        if bash_permissions.get(command) != "deny":
            fail(f"OpenCode global permission must deny {command!r}")

    rules_text = (root / ".codex/rules/safety.rules").read_text(encoding="utf-8")
    rule_blocks = re.findall(r"prefix_rule\((.*?)\n\)", rules_text, flags=re.DOTALL)
    if not rule_blocks:
        fail("no prefix_rule blocks found in Codex safety rules")
    for index, block in enumerate(rule_blocks, start=1):
        decision = re.search(r'decision\s*=\s*"([^"]+)"', block)
        if "pattern =" not in block or not decision or decision.group(1) not in {"allow", "prompt", "forbidden"}:
            fail(f"Codex rule {index} is invalid")
    for script in ("publish-okf-evidence.sh", "complete-spec.sh", "cleanup-worktree.sh", "update-run-state.sh"):
        matching = [block for block in rule_blocks if f'./scripts/ai/{script}' in block]
        if not matching or not any('decision = "prompt"' in block for block in matching):
            fail(f"Codex safety rules must prompt for post-merge mutation: {script}")

    for path in root.rglob("*.sh"):
        raw = path.read_bytes()
        if b"\r\n" in raw:
            fail(f"shell script must use LF line endings: {path}")
        text = raw.decode("utf-8")
        if not text.startswith("#!/usr/bin/env bash\n") or "set -euo pipefail" not in text:
            fail(f"shell script misses shebang or strict mode: {path}")

    skill_pattern = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    for path in (root / ".agents/skills").glob("*/SKILL.md"):
        data = parse_frontmatter(path)
        name = data.get("name", "")
        if name != path.parent.name or not isinstance(name, str) or not skill_pattern.fullmatch(name):
            fail(f"skill name must match directory and use lowercase-hyphen: {path}")
        if not isinstance(data.get("description"), str) or not data["description"].strip():
            fail(f"skill description is required: {path}")

    read_only_roles = {"architect", "correctness-reviewer", "security-reviewer", "verifier", "failure-triager", "skill-governor"}
    for path in (root / ".opencode/agents").glob("*.md"):
        data = parse_frontmatter(path)
        if not data.get("description") or data.get("mode") not in {"primary", "subagent", "all"}:
            fail(f"invalid OpenCode agent frontmatter: {path}")
        permission = data.get("permission")
        if not isinstance(permission, dict):
            fail(f"OpenCode agent must define permission mapping: {path}")
        if path.stem in read_only_roles and permission.get("edit") != "deny":
            fail(f"read-only OpenCode agent must deny edit: {path}")
        if path.stem in {"implementer", "fixer"}:
            edit = permission.get("edit")
            if not isinstance(edit, dict) or edit.get("okf/**") != "deny" or edit.get("ai/knowledge/traceability/**") != "deny":
                fail(f"write-capable OpenCode role must deny direct edits to generated knowledge: {path}")
        if path.stem != "orchestrator" and permission.get("task") != "deny":
            fail(f"OpenCode subagent must deny nested task delegation: {path}")
        if path.stem == "orchestrator":
            task = permission.get("task")
            if not isinstance(task, dict) or next(iter(task), None) != "*" or task.get("*") != "deny":
                fail("OpenCode orchestrator must use deny-first task whitelist")

    for path in (root / ".opencode/commands").glob("*.md"):
        data = parse_frontmatter(path)
        if not data.get("description") or not data.get("agent"):
            fail(f"invalid OpenCode command frontmatter: {path}")

    write_tools = {"Edit", "Write", "NotebookEdit"}
    claude_agents = sorted((root / ".claude/agents").glob("*.md"))
    if not claude_agents:
        fail("no Claude Code agent adapters found under .claude/agents")
    for path in claude_agents:
        data = parse_frontmatter(path)
        if data.get("name") != path.stem:
            fail(f"Claude Code agent name must match its filename: {path}")
        if not isinstance(data.get("description"), str) or not data["description"].strip():
            fail(f"Claude Code agent description is required: {path}")
        tools = {item.strip() for item in str(data.get("tools", "")).split(",") if item.strip()}
        denied_tools = {item.strip() for item in str(data.get("disallowedTools", "")).split(",") if item.strip()}
        if not tools:
            fail(f"Claude Code agent must declare an explicit tools allowlist: {path}")
        if path.stem in read_only_roles:
            if tools & write_tools:
                fail(f"read-only Claude Code agent must not be granted write tools: {path}")
            if data.get("permissionMode") not in {"dontAsk", "plan"}:
                fail(f"read-only Claude Code agent must use a non-writing permission mode: {path}")
        if path.stem == "orchestrator":
            if tools & write_tools:
                fail("Claude Code orchestrator must not edit application code")
        elif "Agent" not in denied_tools:
            fail(f"Claude Code subagent must deny nested delegation via disallowedTools: {path}")

    for path in (root / ".claude/skills").glob("ai-*/SKILL.md"):
        data = parse_frontmatter(path)
        if not isinstance(data.get("description"), str) or not data["description"].strip():
            fail(f"Claude Code workflow command needs a description: {path}")
        if data.get("disable-model-invocation") is not True:
            fail(f"Claude Code workflow command must be human-invoked only: {path}")

    claude_settings = load_json(root / ".claude/settings.json")
    if claude_settings.get("agent") != "orchestrator":
        fail("Claude Code baseline must run the main thread as the orchestrator agent")
    claude_deny = claude_settings.get("permissions", {}).get("deny")
    if not isinstance(claude_deny, list):
        fail("Claude Code settings must define permissions.deny")
    for command in ("git stash", "git reset --hard", "git clean", "git push"):
        if f"Bash({command})" not in claude_deny or f"Bash({command} *)" not in claude_deny:
            fail(f"Claude Code permissions.deny must forbid {command!r} in bare and argument forms")
    for path_rule in ("Edit(/okf/**)", "Edit(/ai/knowledge/traceability/**)"):
        if path_rule not in claude_deny:
            fail(f"Claude Code permissions.deny must protect generated knowledge: {path_rule}")
    for path_rule in ("Write(/okf/**)", "Write(/ai/knowledge/traceability/**)"):
        if path_rule not in claude_deny:
            fail(f"Claude Code permissions.deny must protect generated knowledge: {path_rule}")

    template_schemas = {
        "run-manifest.json": "run-manifest.schema.json", "plan.json": "plan.schema.json",
        "implementation.json": "implementation.schema.json", "review.json": "review.schema.json",
        "remediation.json": "remediation.schema.json", "verification.json": "verification.schema.json",
        "skill-routing-proposal.json": "skill-routing-proposal.schema.json",
        "human-plan-approval.json": "human-plan-approval.schema.json",
    }
    for template, schema in template_schemas.items():
        validate_json(root / "ai/templates" / template, root / "ai/schemas" / schema)
    validate_json(root / "ai/skills/assignments.json", root / "ai/schemas/skill-assignments.schema.json")
    validate_json(root / "ai/skills/installed-lock.json", root / "ai/schemas/skill-lock.schema.json")
    validate_json(root / "ai/knowledge/okf-profile.json", root / "ai/schemas/okf-profile.schema.json")

    skill_tools = root / "scripts/ai/skill_tools.py"
    namespace: dict[str, Any] = {"__name__": "skill_tools_import"}
    exec(compile(skill_tools.read_text(encoding="utf-8"), str(skill_tools), "exec"), namespace)
    namespace["validate_repository_skill_state"](root)

    # The release registry and the ticket set are part of the starter's
    # structure, not optional add-ons: a run cannot be created, entered into
    # canary, or released without them.
    from okf_tools import validate as validate_okf
    from spec_tools import validate as validate_specs
    from ticket_tools import validate as validate_tickets
    from version_tools import validate as validate_roadmap

    validate_roadmap(root)
    validate_tickets(root)
    validate_specs(root)
    validate_okf(root)
    print("Starter structure/configuration/deep frontmatter/basic shell checks: PASS")


def create_manifest(args: list[str]) -> None:
    if len(args) != 12:
        fail("create-manifest requires root, output, run_id, spec, target_version, base_ref, base_sha, branch, risk, mode, timestamp", 2)
    root, output, run_id, spec, target_version, base_ref, base_sha, branch, risk, mode, timestamp = args[1:]
    # A run is bound to a product version at creation. assert_target refuses a
    # version that is already released or superseded, so work cannot be aimed at
    # a version that has shipped.
    from okf_tools import bundle_hash
    from spec_tools import read_spec
    from version_tools import assert_target

    assert_target(Path(root), target_version)
    spec_data = read_spec(Path(root), Path(root) / spec, require_roadmap_link=True)
    if spec_data["risk"] != risk:
        fail(f"run risk {risk} does not match specification risk {spec_data['risk']}")
    if spec_data["target_version"] != target_version:
        fail(f"run target {target_version} does not match specification target {spec_data['target_version']}")
    snapshot = Path(output).parent / "specification.snapshot.md"
    if not snapshot.is_file():
        fail(f"missing specification snapshot before manifest creation: {snapshot}")
    data = {
        "schema_version": "3.0.0", "run_id": run_id, "specification": spec, "target_version": target_version,
        "base_ref": base_ref, "base_sha": base_sha, "branch": branch, "worktree": str(Path(root).resolve()),
        "head_sha": None, "merge_sha": None, "specification_sha256": file_sha256(snapshot),
        "knowledge_bundle_sha256": bundle_hash(Path(root)), "final_diff_sha256": None,
        "traceability_sha256": None, "published_trace_sha256": None,
        "risk": risk, "state": "SPEC_READY", "mode": mode, "agents": {},
        "required_gates": ["fast", "full", "test-integrity"],
        "configuration_hash": repository_fingerprint(Path(root)),
        "skills_lock_hash": file_sha256(Path(root) / "ai/skills/installed-lock.json"),
        "state_history": [{"state": "SPEC_READY", "at": timestamp, "actor": "create-run"}],
        "created_at": timestamp, "updated_at": timestamp,
    }
    if risk in {"R3", "R4"}:
        data["required_gates"].append("human-plan")
    if risk == "R3":
        data["required_gates"].extend(["security", "canary"])
    atomic_json_write(Path(output), data)


VERSION_GATED_STATES = {"CANARY", "RELEASED"}


def _repository_root_for(manifest_path: Path) -> Path | None:
    """Walk up from a manifest to the repository that owns the roadmap."""
    for candidate in manifest_path.resolve().parents:
        if (candidate / "ai/releases/roadmap.json").is_file():
            return candidate
    return None


def update_state(manifest_path: Path, state: str, actor: str, root: Path | None = None) -> None:
    if state not in STATES:
        fail(f"unknown workflow state: {state}")
    data = load_json(manifest_path)
    validate_manifest_history(data)
    current = data.get("state")
    if current not in TRANSITIONS or state not in TRANSITIONS[current]:
        fail(f"invalid workflow transition: {current} -> {state}")
    # The deployment tail of the state machine is gated on the version registry:
    # a run reaches CANARY or RELEASED only if the version it targets is
    # actually allowed to. Recording a deployment we cannot check is worse than
    # refusing, so a missing roadmap fails rather than defaults to permitted.
    if state in VERSION_GATED_STATES:
        from version_tools import assert_transition

        resolved_root = root or _repository_root_for(manifest_path)
        if resolved_root is None:
            fail(f"cannot reach {state}: no ai/releases/roadmap.json found above {manifest_path}")
        target_version = data.get("target_version")
        if not isinstance(target_version, str) or not target_version:
            fail(f"cannot reach {state}: manifest has no target_version")
        assert_transition(resolved_root, target_version, state)
    if state == "MERGED":
        resolved_root = root or _repository_root_for(manifest_path)
        if resolved_root is None:
            fail(f"cannot reach MERGED: no repository root found above {manifest_path}")
        _validate_published_trace_binding(resolved_root, manifest_path.parent, data, state)
    timestamp = utc_now()
    data["state"] = state
    data["updated_at"] = timestamp
    data.setdefault("state_history", []).append({"state": state, "at": timestamp, "actor": actor})
    atomic_json_write(manifest_path, data)


def record_agent(manifest_path: Path, role: str, provider: str, identifier: str) -> None:
    data = load_json(manifest_path)
    data.setdefault("agents", {})[role] = {"provider": provider, "identifier": identifier, "recorded_at": utc_now()}
    data["updated_at"] = utc_now()
    atomic_json_write(manifest_path, data)


def record_run_evidence(root: Path, manifest_path: Path, final_diff: Path) -> None:
    if not final_diff.is_file():
        fail(f"final diff not found: {final_diff}")
    result = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], text=True, capture_output=True, check=False)
    if result.returncode != 0:
        fail(result.stderr.strip() or "cannot resolve repository HEAD")
    data = load_json(manifest_path)
    data["head_sha"] = result.stdout.strip()
    data["final_diff_sha256"] = file_sha256(final_diff)
    data["updated_at"] = utc_now()
    atomic_json_write(manifest_path, data)


def compare_inventory(before_path: Path, after_path: Path) -> None:
    before, after = load_json(before_path), load_json(after_path)
    failures = []
    for key, label in (("skipped", "skipped tests"), ("test_files", "test files"), ("tests", "test count")):
        if after[key] < before[key] if key != "skipped" else after[key] > before[key]:
            failures.append(f"{label} changed unsafely: {before[key]} -> {after[key]}")
    if before.get("assertions") is not None and after.get("assertions") is not None and after["assertions"] < before["assertions"]:
        failures.append(f"assertions decreased: {before['assertions']} -> {after['assertions']}")
    if failures:
        fail("; ".join(failures))
    print("Test inventory comparison: PASS")


def _required_review_files(risk: str) -> list[str]:
    return ["correctness-review.json"] + (["security-review.json"] if risk in {"R2", "R3", "R4"} else [])


def validate_manifest_history(manifest: dict[str, Any]) -> None:
    history = manifest.get("state_history")
    if not isinstance(history, list) or not history or history[0].get("state") != "SPEC_READY":
        fail("run history must start at SPEC_READY")
    previous_state = history[0]["state"]
    created = _parse_rfc3339(manifest["created_at"])
    previous_at = _parse_rfc3339(history[0]["at"])
    if created > previous_at:
        fail("manifest created_at postdates its first state transition")
    for item in history[1:]:
        state = item.get("state")
        if previous_state not in TRANSITIONS or state not in TRANSITIONS[previous_state]:
            fail(f"run history contains invalid transition: {previous_state} -> {state}")
        timestamp = _parse_rfc3339(item["at"])
        if timestamp < previous_at:
            fail("run history timestamps are not monotonic")
        previous_state, previous_at = state, timestamp
    if previous_state != manifest.get("state"):
        fail("run history final state does not match manifest state")
    updated = _parse_rfc3339(manifest["updated_at"])
    if updated < previous_at or updated < created:
        fail("manifest updated_at predates its creation or final state transition")


def _validate_published_trace_binding(root: Path, run_dir: Path, manifest: dict[str, Any], state: str) -> None:
    if not manifest.get("merge_sha") or not manifest.get("published_trace_sha256"):
        fail(f"run state {state} requires immutable merge and published trace hashes")
    snapshot = run_dir / "specification.snapshot.md"
    if not snapshot.is_file():
        fail(f"run state {state} requires specification.snapshot.md")
    spec_id = parse_frontmatter(snapshot)["id"]
    trace_path = root / "ai/knowledge/traceability" / f"{spec_id}.json"
    if not trace_path.is_file() or file_sha256(trace_path) != manifest["published_trace_sha256"]:
        fail(f"run state {state} is not bound to its durable traceability evidence")
    trace = validate_json(trace_path, root / "ai/schemas/okf-trace.schema.json")
    if trace["run_id"] != manifest["run_id"] or trace["merge_sha"] != manifest["merge_sha"]:
        fail(f"run state {state} does not match its durable traceability evidence")


def validate_run(root: Path, run_dir: Path) -> None:
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.is_file():
        fail(f"missing run manifest: {manifest_path}")
    manifest = validate_json(manifest_path, root / "ai/schemas/run-manifest.schema.json")
    validate_manifest_history(manifest)
    if manifest["configuration_hash"] != repository_fingerprint(root):
        fail("workflow configuration changed after the run was created")
    if manifest["skills_lock_hash"] != file_sha256(root / "ai/skills/installed-lock.json"):
        fail("installed skill lock changed after the run was created")
    snapshot = run_dir / "specification.snapshot.md"
    if not snapshot.is_file() or file_sha256(snapshot) != manifest["specification_sha256"]:
        fail("specification snapshot is missing or does not match the manifest hash")
    state = manifest["state"]
    progression = STATES[:13]
    history_states = [item.get("state") for item in manifest.get("state_history", [])]
    reached = [progression.index(item) for item in history_states if item in progression]
    state_index = progression.index(state) if state in progression else (max(reached) if reached else -1)
    if state_index <= STATES.index("READY_FOR_HUMAN"):
        from okf_tools import current_bundle_hash

        if manifest["knowledge_bundle_sha256"] != current_bundle_hash(root):
            fail("OKF knowledge bundle changed after the run was created")
    mapping = {
        "plan.json": "plan.schema.json", "implementation.json": "implementation.schema.json",
        "correctness-review.json": "review.schema.json", "security-review.json": "review.schema.json",
        "remediation.json": "remediation.schema.json", "verification.json": "verification.schema.json",
        "human-plan-approval.json": "human-plan-approval.schema.json",
        "traceability-draft.json": "okf-trace.schema.json",
    }
    required: list[str] = []
    if state_index >= STATES.index("PLAN_READY"):
        required.append("plan.json")
    if state_index >= STATES.index("IMPLEMENTING") and manifest["risk"] in {"R3", "R4"}:
        required.append("human-plan-approval.json")
    if state_index >= STATES.index("FAST_GATE_PASSED"):
        required.extend(["implementation.json", "fast-gate.log"])
    if state_index >= STATES.index("REVIEWING"):
        required.append("implementation.diff")
    if state_index >= STATES.index("REMEDIATING"):
        required.extend(_required_review_files(manifest["risk"]))
    if state_index >= STATES.index("VERIFYING"):
        required.extend(_required_review_files(manifest["risk"]))
        required.extend(["remediation.json", "final.diff", "full-gate.log"])
    if state_index >= STATES.index("FULL_GATE_PASSED"):
        required.extend(["verification.json", "traceability-draft.json"])

    missing = sorted({name for name in required if not (run_dir / name).is_file()})
    if missing:
        fail(f"run {state} misses required artifacts: {', '.join(missing)}")
    for artifact, schema in mapping.items():
        path = run_dir / artifact
        if path.is_file():
            validate_json(path, root / "ai/schemas" / schema)
    if "human-plan-approval.json" in required:
        verify_plan_approval(root, run_dir / "human-plan-approval.json", run_dir / "plan.json")
    if state_index >= STATES.index("FULL_GATE_PASSED"):
        verification = load_json(run_dir / "verification.json")
        validate_verification_semantics(verification)
        if verification["result"] != "PASS":
            fail(f"run cannot be {state} with verification result {verification['result']}")
        if not manifest.get("head_sha") or manifest.get("final_diff_sha256") != file_sha256(run_dir / "final.diff"):
            fail("run manifest is not bound to HEAD and final.diff")
        if manifest.get("traceability_sha256") != file_sha256(run_dir / "traceability-draft.json"):
            fail("run manifest is not bound to traceability-draft.json")

        from spec_tools import extract_ids
        spec_ids = extract_ids(snapshot)
        implementation = load_json(run_dir / "implementation.json")
        requirement_ids = [item["requirement_id"] for item in implementation["requirement_trace"]]
        if len(requirement_ids) != len(set(requirement_ids)) or set(requirement_ids) != set(spec_ids["requirements"]):
            fail("implementation does not cover every frozen specification requirement exactly once")
        criterion_ids = [item["id"] for item in verification["acceptance_criteria"]]
        if len(criterion_ids) != len(set(criterion_ids)) or set(criterion_ids) != set(spec_ids["acceptance_criteria"]):
            fail("verification does not cover every frozen acceptance criterion exactly once")

        findings: dict[str, dict[str, Any]] = {}
        for name in _required_review_files(manifest["risk"]):
            review = load_json(run_dir / name)
            expected_type = "correctness" if name == "correctness-review.json" else "security"
            if review.get("review_type") != expected_type:
                fail(f"{name} must contain a {expected_type} review")
            if review.get("specification") != manifest["specification"]:
                fail(f"{name} specification does not match the run manifest")
            if review.get("base_ref") != manifest["base_ref"] or review.get("base_sha") != manifest["base_sha"]:
                fail(f"{name} base reference does not match the run manifest")
            if review.get("diff_sha256") != file_sha256(run_dir / "implementation.diff"):
                fail(f"{name} is not bound to implementation.diff")
            for finding in review["findings"]:
                if finding["id"] in findings:
                    fail(f"duplicate review finding id: {finding['id']}")
                findings[finding["id"]] = finding
        checked = [item["finding_id"] for item in verification["finding_checks"]]
        if len(checked) != len(set(checked)) or set(checked) != set(findings):
            fail("verification finding checks do not match original findings exactly")
        remediation = load_json(run_dir / "remediation.json")
        dispositions = {item["finding_id"]: item for item in remediation["dispositions"]}
        if set(dispositions) != set(findings):
            fail("remediation dispositions do not match original findings exactly")
        verification_checks = {item["finding_id"]: item["status"] for item in verification["finding_checks"]}
        for identifier, disposition in dispositions.items():
            expected = "RESOLVED" if disposition["status"] == "ACCEPTED" else "REJECTION_VALID"
            if disposition["status"] == "NEEDS_HUMAN_DECISION" or verification_checks.get(identifier) != expected:
                fail(f"finding {identifier} disposition conflicts with PASS verification")
            if disposition["status"] == "ACCEPTED" and not disposition["regression_tests"]:
                fail(f"accepted finding {identifier} has no regression test")
        plan = load_json(run_dir / "plan.json")
        if any(item.get("specification") != manifest["specification"] for item in (plan, implementation, remediation, verification)):
            fail("run artifact specification does not match the manifest")

        trace_path = run_dir / "traceability-draft.json"
        trace = load_json(trace_path)
        from okf_tools import specification_contract_sha256
        spec_id = parse_frontmatter(snapshot)["id"]
        expected_identity = {
            "specification": spec_id,
            "specification_path": manifest["specification"],
            "target_version": manifest["target_version"],
            "run_id": manifest["run_id"],
            "base_sha": manifest["base_sha"],
            "head_sha": manifest["head_sha"],
            "specification_sha256": manifest["specification_sha256"],
            "specification_contract_sha256": specification_contract_sha256(snapshot),
            "final_diff_sha256": manifest["final_diff_sha256"],
        }
        if any(trace.get(key) != value for key, value in expected_identity.items()):
            fail("traceability draft identity or artifact hashes do not match the run manifest")
        expected_requirements = [
            {"id": item["requirement_id"], "implementation": item["implementation"], "tests": item["tests"]}
            for item in implementation["requirement_trace"]
        ]
        if trace["requirements"] != expected_requirements or trace["acceptance_criteria"] != verification["acceptance_criteria"]:
            fail("traceability draft does not match implementation or acceptance evidence")
        checks = {item["finding_id"]: item for item in verification["finding_checks"]}
        expected_findings = [
            {"id": identifier, "severity": findings[identifier]["severity"], "status": checks[identifier]["status"]}
            for identifier in sorted(findings)
        ]
        if trace["findings"] != expected_findings:
            fail("traceability draft findings do not match review and verification evidence")
        diff_paths = sorted(set(re.findall(
            r"^diff --git a/[^\s]+ b/([^\s]+)$",
            (run_dir / "final.diff").read_text(encoding="utf-8", errors="replace"),
            flags=re.MULTILINE,
        )))
        reviewed_paths = sorted(item["path"] for item in trace["reviewed_files"])
        if not diff_paths or reviewed_paths != diff_paths:
            fail("traceability reviewed files do not match final.diff")
        if trace["workflow_status"] != "READY_FOR_HUMAN" or trace["merge_sha"] is not None:
            fail("traceability draft contains premature merge state")
        if trace["gates"] != {
            "fast": "PASS", "full": "PASS", "test_integrity": verification["test_integrity"],
            "scope": verification["scope_check"],
        }:
            fail("traceability draft gate evidence does not match verification")
    if state_index >= STATES.index("MERGED"):
        _validate_published_trace_binding(root, run_dir, manifest, state)
    print(f"Run artifacts required for {state}: PASS ({run_dir})")


def extract_artifact(log_path: Path, output_path: Path, schema_path: Path) -> None:
    text = log_path.read_text(encoding="utf-8", errors="replace")
    matches = re.findall(r"BEGIN_AI_ARTIFACT\s*(\{.*?\})\s*END_AI_ARTIFACT", text, flags=re.DOTALL)
    if not matches:
        fail(f"no BEGIN_AI_ARTIFACT/END_AI_ARTIFACT block in {log_path}")
    try:
        data = json.loads(matches[-1])
    except json.JSONDecodeError as exc:
        fail(f"invalid structured artifact in {log_path}: {exc}")
    atomic_json_write(output_path, data)
    validate_json(output_path, schema_path)


def make_empty_remediation(output: Path, specification: str) -> None:
    atomic_json_write(output, {
        "schema_version": "1.0.0", "specification": specification, "dispositions": [],
        "changed_files": [], "gate_result": "NOT_RUN", "remaining_risks": [],
    })


def validate_verification_semantics(data: dict[str, Any]) -> None:
    result = data.get("result")
    if result not in {"PASS", "FAIL", "NEEDS_HUMAN_DECISION"}:
        fail("invalid verification result")
    criteria = data.get("acceptance_criteria", [])
    findings = data.get("finding_checks", [])
    if result == "PASS":
        if any(item.get("status") != "PASS" for item in criteria):
            fail("verification PASS contains a non-PASS acceptance criterion")
        if any(item.get("status") not in {"RESOLVED", "REJECTION_VALID"} for item in findings):
            fail("verification PASS contains an unresolved finding")
        if data.get("test_integrity") != "PASS" or data.get("scope_check") != "PASS" or data.get("blockers"):
            fail("verification PASS conflicts with test integrity, scope, or blockers")
    if result == "FAIL" and not data.get("blockers"):
        fail("verification FAIL requires at least one blocker")


def verification_result(path: Path) -> None:
    data = load_json(path)
    validate_verification_semantics(data)
    result = data["result"]
    print(result)


def manifest_field(path: Path, field: str) -> None:
    data = load_json(path)
    value = data.get(field)
    if not isinstance(value, (str, int, float, bool)) or value == "":
        fail(f"manifest field is missing or not scalar: {field}")
    print(value)


def manifest_last_actor(path: Path) -> None:
    data = load_json(path)
    history = data.get("state_history")
    if not isinstance(history, list) or not history or not isinstance(history[-1].get("actor"), str):
        fail("manifest has no state_history actor")
    print(history[-1]["actor"])


def json_field(path: Path, field: str) -> None:
    data = load_json(path)
    value = data.get(field)
    if not isinstance(value, (str, int, float, bool)) or value == "":
        fail(f"JSON field is missing or not scalar: {field}")
    print(value)


def verify_plan_approval(root: Path, approval_path: Path, plan_path: Path) -> None:
    approval = validate_json(approval_path, root / "ai/schemas/human-plan-approval.schema.json")
    plan = load_json(plan_path)
    if approval["decision"] != "APPROVED":
        fail("human plan approval is not APPROVED")
    if approval["specification"] != plan.get("specification"):
        fail("human plan approval specification does not match plan.json")
    if approval["plan_sha256"] != file_sha256(plan_path):
        fail("human plan approval does not match plan.json")
    print("Human plan approval: PASS")


def create_plan_approval(plan_path: Path, output: Path, approved_by: str, notes: str) -> None:
    plan = load_json(plan_path)
    specification = plan.get("specification")
    if not isinstance(specification, str) or not specification:
        fail("plan.json has no specification")
    atomic_json_write(output, {
        "schema_version": "1.0.0",
        "specification": specification,
        "plan_sha256": file_sha256(plan_path),
        "decision": "APPROVED",
        "approved_by": approved_by,
        "approved_at": utc_now(),
        "notes": notes,
    })


def reviews_need_remediation(paths: list[Path]) -> None:
    needs = any(load_json(path).get("result") == "FINDINGS" for path in paths)
    print("yes" if needs else "no")


def resolve_inside(root: Path, target: Path) -> None:
    root_resolved, target_resolved = root.resolve(), target.resolve()
    try:
        target_resolved.relative_to(root_resolved)
    except ValueError:
        fail(f"target is outside allowed root: {target_resolved}")
    if target_resolved == root_resolved:
        fail("target must be a child of the allowed root")
    print(target_resolved)


def main() -> None:
    if len(sys.argv) < 2:
        fail("missing command", 2)
    command, args = sys.argv[1], sys.argv[1:]
    if command == "validate-starter" and len(args) == 2:
        validate_starter(Path(args[1]))
    elif command == "validate-json" and len(args) == 3:
        validate_json(Path(args[1]), Path(args[2]))
    elif command == "create-manifest":
        create_manifest(args)
    elif command == "update-state" and len(args) in {3, 4, 5}:
        update_state(
            Path(args[1]), args[2],
            args[3] if len(args) >= 4 else "workflow",
            Path(args[4]) if len(args) == 5 else None,
        )
    elif command == "record-agent" and len(args) == 5:
        record_agent(Path(args[1]), args[2], args[3], args[4])
    elif command == "record-run-evidence" and len(args) == 4:
        record_run_evidence(Path(args[1]), Path(args[2]), Path(args[3]))
    elif command == "compare-inventory" and len(args) == 3:
        compare_inventory(Path(args[1]), Path(args[2]))
    elif command == "validate-run" and len(args) == 3:
        validate_run(Path(args[1]), Path(args[2]))
    elif command == "extract-artifact" and len(args) == 4:
        extract_artifact(Path(args[1]), Path(args[2]), Path(args[3]))
    elif command == "make-empty-remediation" and len(args) == 3:
        make_empty_remediation(Path(args[1]), args[2])
    elif command == "verification-result" and len(args) == 2:
        verification_result(Path(args[1]))
    elif command == "manifest-field" and len(args) == 3:
        manifest_field(Path(args[1]), args[2])
    elif command == "manifest-last-actor" and len(args) == 2:
        manifest_last_actor(Path(args[1]))
    elif command == "json-field" and len(args) == 3:
        json_field(Path(args[1]), args[2])
    elif command == "verify-plan-approval" and len(args) == 4:
        verify_plan_approval(Path(args[1]), Path(args[2]), Path(args[3]))
    elif command == "create-plan-approval" and len(args) in {4, 5}:
        create_plan_approval(Path(args[1]), Path(args[2]), args[3], args[4] if len(args) == 5 else "")
    elif command == "reviews-need-remediation" and len(args) >= 2:
        reviews_need_remediation([Path(item) for item in args[1:]])
    elif command == "fingerprint" and len(args) == 2:
        print(repository_fingerprint(Path(args[1])))
    elif command == "resolve-inside" and len(args) == 3:
        resolve_inside(Path(args[1]), Path(args[2]))
    else:
        fail(f"invalid arguments for command: {command}", 2)


if __name__ == "__main__":
    main()

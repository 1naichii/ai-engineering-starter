#!/usr/bin/env python3
"""Schema and semantic validation for feature specifications."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

from workflow_tools import fail, load_json, parse_frontmatter, validate_instance


SCHEMA = "ai/schemas/specification.schema.json"
TEMPLATE = "specs/TEMPLATE.md"
FOLDER_STATUS = {
    "draft": "DRAFT",
    "ready": "READY",
    "active": "ACTIVE",
    "completed": "COMPLETED",
}
ID_PATTERNS = {
    "requirements": re.compile(r"^\s*`(REQ-[0-9]{3,})`:\s+", re.MULTILINE),
    "acceptance_criteria": re.compile(r"^\s*`(AC-[0-9]{3,})`:\s+", re.MULTILINE),
    "invariants": re.compile(r"`?(INV-[A-Z0-9][A-Z0-9-]*-[0-9]{3,})`?"),
}


def specification_files(root: Path) -> list[Path]:
    paths: list[Path] = []
    for folder in FOLDER_STATUS:
        paths.extend(sorted((root / "specs" / folder).glob("*.md")))
    return paths


def body_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        fail(f"missing YAML frontmatter start: {path}")
    end = text.find("\n---\n", 4)
    if end < 0:
        fail(f"missing YAML frontmatter end: {path}")
    return text[end + 5 :]


def extract_ids(path: Path) -> dict[str, list[str]]:
    body = body_text(path)
    result: dict[str, list[str]] = {}
    for name, pattern in ID_PATTERNS.items():
        values = pattern.findall(body)
        duplicates = sorted({item for item in values if values.count(item) > 1})
        if duplicates and name != "invariants":
            fail(f"{path}: duplicate {name.replace('_', ' ')} IDs: {', '.join(duplicates)}")
        result[name] = list(dict.fromkeys(values))
    return result


def _section(body: str, heading: str) -> str | None:
    match = re.search(
        rf"^##\s+{re.escape(heading)}\s*$\n(.*?)(?=^##\s+|\Z)",
        body,
        flags=re.MULTILINE | re.DOTALL | re.IGNORECASE,
    )
    return match.group(1).strip() if match else None


def _placeholders(body: str) -> list[str]:
    found: list[str] = []
    fenced = False
    for line in body.splitlines():
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        found.extend(match.group(0) for match in re.finditer(r"\[(?![ xX]\])([A-Za-z][^\]\n]*)\](?!\()", line))
    return found


def read_spec(root: Path, path: Path, require_roadmap_link: bool = False) -> dict[str, Any]:
    if not path.is_file():
        fail(f"specification not found: {path}")
    header = parse_frontmatter(path)
    validate_instance(header, load_json(root / SCHEMA), path.relative_to(root).as_posix())
    relative = path.relative_to(root).as_posix()
    folder = path.parent.name
    expected_status = FOLDER_STATUS.get(folder)
    if expected_status and header["status"] != expected_status:
        fail(f"{relative}: status {header['status']} does not belong in specs/{folder}/ (expected {expected_status})")
    if path != root / TEMPLATE and not path.name.startswith(f"{header['id']}-") and path.stem != header["id"]:
        fail(f"{relative}: filename does not start with specification id {header['id']}")

    roadmap = load_json(root / "ai/releases/roadmap.json")
    versions = {entry["version"]: entry for entry in roadmap["versions"]}
    if header["target_version"] not in versions:
        fail(f"{relative}: target_version {header['target_version']} is not in ai/releases/roadmap.json")
    if require_roadmap_link and relative not in versions[header["target_version"]]["specs"]:
        fail(f"{relative}: target version {header['target_version']} does not link this specification")

    for ticket in header["related_tickets"]:
        if not (root / ticket).is_file():
            fail(f"{relative}: related ticket does not exist: {ticket}")

    ids = extract_ids(path)
    if expected_status in {"READY", "ACTIVE", "COMPLETED"}:
        if header["product_owner"].strip().lower() == "unassigned" or header["engineering_owner"].strip().lower() == "unassigned":
            fail(f"{relative}: approved specification needs assigned product and engineering owners")
        if not ids["requirements"]:
            fail(f"{relative}: an approved specification needs at least one REQ-* requirement")
        if not ids["acceptance_criteria"]:
            fail(f"{relative}: an approved specification needs at least one AC-* acceptance criterion")
        unresolved = _section(body_text(path), "Unresolved decisions")
        decisions = [line.strip().lower() for line in (unresolved or "").splitlines() if line.strip().startswith("-")]
        if decisions != ["- none"]:
            fail(f"{relative}: approved specification has unresolved or missing decisions")
        placeholders = _placeholders(body_text(path))
        if placeholders:
            fail(f"{relative}: approved specification still contains placeholders: {', '.join(placeholders[:5])}")

    invariant_source = (root / "docs/INVARIANTS.md").read_text(encoding="utf-8")
    missing_invariants = [item for item in ids["invariants"] if item not in invariant_source]
    if missing_invariants:
        fail(f"{relative}: unknown invariant IDs: {', '.join(missing_invariants)}")
    header["ids"] = ids
    header["path"] = relative
    return header


def validate(root: Path) -> None:
    template = root / TEMPLATE
    read_spec(root, template)
    seen: dict[str, Path] = {}
    count = 0
    for path in specification_files(root):
        spec = read_spec(root, path, require_roadmap_link=path.parent.name in {"ready", "active", "completed"})
        identifier = spec["id"]
        if identifier in seen:
            fail(f"duplicate specification id {identifier}: {path} and {seen[identifier]}")
        seen[identifier] = path
        count += 1
    print(f"Specifications: PASS ({count} live specifications)")


def field(root: Path, path: Path, name: str) -> None:
    spec = read_spec(root, path, require_roadmap_link=path.parent.name in {"ready", "active", "completed"})
    value = spec.get(name)
    if not isinstance(value, (str, int, float, bool)) or value == "":
        fail(f"specification field is missing or not scalar: {name}")
    print(value)


def set_status(root: Path, path: Path, status: str) -> None:
    if status not in FOLDER_STATUS.values():
        fail(f"invalid specification status: {status}", 2)
    text = path.read_text(encoding="utf-8")
    updated, count = re.subn(r"^status:\s+.*$", f"status: {status}", text, count=1, flags=re.MULTILINE)
    if count != 1:
        fail(f"could not update specification status: {path}")
    path.write_text(updated, encoding="utf-8", newline="\n")


def main() -> None:
    if len(sys.argv) < 3:
        fail("usage: spec_tools.py <command> <root> [args]", 2)
    command, root = sys.argv[1], Path(sys.argv[2])
    args = sys.argv[3:]
    if command == "validate" and not args:
        validate(root)
    elif command == "field" and len(args) == 2:
        field(root, root / args[0], args[1])
    elif command == "set-status" and len(args) == 2:
        set_status(root, root / args[0], args[1])
    else:
        fail(f"invalid arguments for command: {command}", 2)


if __name__ == "__main__":
    main()

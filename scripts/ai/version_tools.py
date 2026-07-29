#!/usr/bin/env python3
"""Product version registry.

`ai/releases/roadmap.json` is the source of truth for which product versions
exist, what each one contains, and whether it is planned, in canary, or
released. `docs/ROADMAP.md` is rendered from it and drifts are a failure, in the
same way `CLAUDE.md` is rendered from `AGENTS.md`.

The registry exists so the workflow can refuse a state transition, not merely
document one: `update-run-state.sh ... CANARY` asks this module whether the
run's target version is allowed to enter canary, and a run whose target version
is already released cannot be created at all.

Agents do not hand-edit the registry. `add-version`, `set-status`, and `link`
are the only writers, so every change to the shipping plan is a command with an
actor rather than a diff nobody reviewed.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from workflow_tools import atomic_json_write, fail, load_json, utc_now, validate_instance, validate_json


SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
ROADMAP_PATH = "ai/releases/roadmap.json"
RENDER_PATH = "docs/ROADMAP.md"
OPEN_STATUSES = ("planned", "in_progress", "canary")
# A version may only move forward, and only along an edge a human can explain.
# superseded is the one escape hatch: a plan that was abandoned stays on record.
STATUS_TRANSITIONS = {
    "planned": {"in_progress", "superseded"},
    "in_progress": {"canary", "released", "superseded"},
    "canary": {"released", "in_progress", "superseded"},
    "released": {"superseded"},
    "superseded": set(),
}


def semver_key(version: str) -> tuple[int, int, int]:
    match = SEMVER.match(version)
    if not match:
        fail(f"not a 1.x.x version: {version}")
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


def roadmap_path(root: Path) -> Path:
    path = root / ROADMAP_PATH
    if not path.is_file():
        fail(f"missing release roadmap: {path}")
    return path


def load_roadmap(root: Path) -> dict[str, Any]:
    return validate_json(roadmap_path(root), root / "ai/schemas/roadmap.schema.json")


def validate_document(root: Path, roadmap: dict[str, Any]) -> None:
    """Check a registry that is still in memory.

    Every writer below validates before it persists. Writing first and checking
    afterwards leaves a registry that fails to load at all, which takes out
    every later command including the one that would fix it.
    """
    validate_instance(roadmap, load_json(root / "ai/schemas/roadmap.schema.json"), ROADMAP_PATH)
    check_semantics(root, roadmap)


def commit(root: Path, roadmap: dict[str, Any]) -> None:
    validate_document(root, roadmap)
    atomic_json_write(roadmap_path(root), roadmap)
    render(root)


def find_version(roadmap: dict[str, Any], version: str) -> dict[str, Any]:
    for entry in roadmap["versions"]:
        if entry["version"] == version:
            return entry
    fail(f"version is not in the roadmap: {version}")
    raise AssertionError("unreachable")


def check_semantics(root: Path, roadmap: dict[str, Any]) -> None:
    """Rules a JSON Schema cannot express."""
    versions = roadmap["versions"]
    names = [entry["version"] for entry in versions]
    if len(names) != len(set(names)):
        fail("roadmap contains duplicate versions")
    keys = [semver_key(name) for name in names]
    if keys != sorted(keys):
        fail("roadmap versions must be listed in ascending order")

    in_canary = [entry["version"] for entry in versions if entry["status"] == "canary"]
    if len(in_canary) > 1:
        fail(f"only one version may be in canary at a time: {in_canary}")

    for index, entry in enumerate(versions):
        version, status = entry["version"], entry["status"]
        if status == "canary":
            if not entry.get("canary"):
                fail(f"{version} is in canary without a canary cohort and stop conditions")
            if not entry.get("canary_at"):
                fail(f"{version} is in canary without canary_at")
        if status == "released":
            if not entry.get("released_at"):
                fail(f"{version} is released without released_at")
            if not entry.get("canary_at") and not entry.get("skip_canary"):
                fail(f"{version} is released without a canary and without skip_canary")
            if entry.get("skip_canary") and not (entry.get("skip_reason") or "").strip():
                fail(f"{version} skips canary without a skip_reason")
            # Releasing 1.2.0 while 1.1.0 is still open means the version number
            # no longer tells you what is in production.
            unreleased = [
                item["version"] for item in versions[:index]
                if item["status"] in OPEN_STATUSES
            ]
            if unreleased:
                fail(f"{version} is released while earlier versions are still open: {unreleased}")

        for reference in entry["specs"] + entry["tickets"]:
            if not (root / reference).is_file():
                fail(f"{version} references a path that does not exist: {reference}")

    if not [entry for entry in versions if entry["status"] in OPEN_STATUSES]:
        fail("roadmap has no open version; add the next one with add-version")


def current_version(roadmap: dict[str, Any]) -> str:
    """The lowest version still open — the default target for a new run."""
    open_versions = [entry["version"] for entry in roadmap["versions"] if entry["status"] in OPEN_STATUSES]
    if not open_versions:
        fail("roadmap has no open version")
    return min(open_versions, key=semver_key)


def render_text(roadmap: dict[str, Any]) -> str:
    marks = {
        "planned": "planned",
        "in_progress": "in progress",
        "canary": "**canary**",
        "released": "released",
        "superseded": "superseded",
    }
    lines = [
        f"# {roadmap['product']} — Release Roadmap",
        "",
        "Generated from `ai/releases/roadmap.json` by",
        "`scripts/ai/version_tools.py render`. Do not edit this file; edit the",
        "registry through `add-version`, `set-status`, and `link`.",
        "",
        f"Next version to target: **{current_version(roadmap)}**",
        "",
        "| Version | Status | Theme | Entry gate | Specs | Tickets |",
        "|---|---|---|---|---:|---:|",
    ]
    for entry in roadmap["versions"]:
        lines.append(
            f"| {entry['version']} | {marks[entry['status']]} | {entry['theme']} | "
            f"{entry['entry_gate']} | {len(entry['specs'])} | {len(entry['tickets'])} |"
        )
    lines.append("")

    for entry in roadmap["versions"]:
        lines.extend([f"## {entry['version']} — {entry['theme']}", ""])
        lines.append(f"- Status: {marks[entry['status']]}")
        lines.append(f"- Entry gate: {entry['entry_gate']}")
        if entry.get("rollback_owner"):
            lines.append(f"- Rollback owner: {entry['rollback_owner']}")
        if entry.get("canary_at"):
            lines.append(f"- Entered canary: {entry['canary_at']}")
        if entry.get("released_at"):
            lines.append(f"- Released: {entry['released_at']}")
        if entry.get("skip_canary"):
            lines.append(f"- Canary skipped: {entry.get('skip_reason') or 'no reason recorded'}")
        canary = entry.get("canary")
        if canary:
            lines.append(f"- Canary cohort: {canary['cohort']}")
            lines.append("- Success thresholds:")
            lines.extend(f"  - {item}" for item in canary["success_thresholds"])
            lines.append("- Stop conditions:")
            lines.extend(f"  - {item}" for item in canary["stop_conditions"])
        if entry["specs"]:
            lines.append("- Specifications:")
            lines.extend(f"  - `{item}`" for item in entry["specs"])
        if entry["tickets"]:
            lines.append("- Tickets:")
            lines.extend(f"  - `{item}`" for item in entry["tickets"])
        if entry.get("notes"):
            lines.append(f"- Notes: {entry['notes']}")
        lines.append("")
    return "\n".join(lines)


def render(root: Path) -> None:
    roadmap = load_roadmap(root)
    check_semantics(root, roadmap)
    (root / RENDER_PATH).write_text(render_text(roadmap), encoding="utf-8", newline="\n")
    print(f"Rendered {RENDER_PATH}")


def validate(root: Path) -> None:
    roadmap = load_roadmap(root)
    check_semantics(root, roadmap)
    rendered = root / RENDER_PATH
    if not rendered.is_file():
        fail(f"missing generated roadmap view: {RENDER_PATH}")
    if rendered.read_text(encoding="utf-8") != render_text(roadmap):
        fail(
            f"{RENDER_PATH} drift: it is generated from {ROADMAP_PATH}. "
            "Change the registry and re-run: python3 scripts/ai/version_tools.py render ."
        )
    print(f"Release roadmap and generated view: PASS ({len(roadmap['versions'])} versions)")


def assert_target(root: Path, version: str) -> None:
    """A new run may only target a version that is still open."""
    entry = find_version(load_roadmap(root), version)
    if entry["status"] not in OPEN_STATUSES:
        fail(f"cannot target version {version}: its roadmap status is '{entry['status']}'")
    print(f"Target version {version}: {entry['status']}")


def assert_transition(root: Path, version: str, state: str) -> None:
    """Gate the deployment tail of the run state machine on the registry."""
    entry = find_version(load_roadmap(root), version)
    status = entry["status"]
    if state == "CANARY":
        if status not in {"in_progress", "canary"}:
            fail(f"run cannot enter CANARY: version {version} is '{status}', expected in_progress")
        if not entry.get("canary"):
            fail(f"version {version} has no canary cohort or stop conditions defined")
    elif state == "RELEASED":
        if status == "released":
            return
        if status == "canary":
            return
        if status == "in_progress" and entry.get("skip_canary") and (entry.get("skip_reason") or "").strip():
            return
        fail(
            f"run cannot enter RELEASED: version {version} is '{status}' and does not "
            "record a canary or an explained skip_canary"
        )
    else:
        fail(f"no version rule for state: {state}")


def add_version(root: Path, version: str, theme: str, entry_gate: str) -> None:
    roadmap = load_roadmap(root)
    semver_key(version)
    if any(entry["version"] == version for entry in roadmap["versions"]):
        fail(f"version already exists: {version}")
    roadmap["versions"].append({
        "version": version,
        "status": "planned",
        "theme": theme,
        "entry_gate": entry_gate,
        "specs": [],
        "tickets": [],
        "canary": None,
        "skip_canary": False,
        "skip_reason": None,
        "rollback_owner": None,
        "canary_at": None,
        "released_at": None,
        "notes": None,
    })
    roadmap["versions"].sort(key=lambda entry: semver_key(entry["version"]))
    commit(root, roadmap)
    print(f"Added version {version} (planned)")


def set_status(root: Path, version: str, status: str, actor: str) -> None:
    roadmap = load_roadmap(root)
    entry = find_version(roadmap, version)
    current = entry["status"]
    if status == current:
        print(f"{version} is already {status}")
        return
    if status not in STATUS_TRANSITIONS.get(current, set()):
        fail(f"invalid version transition for {version}: {current} -> {status}")
    entry["status"] = status
    if status == "canary":
        entry["canary_at"] = entry.get("canary_at") or utc_now()
    if status == "released":
        entry["released_at"] = entry.get("released_at") or utc_now()
    note = f"{current} -> {status} by {actor} at {utc_now()}"
    entry["notes"] = f"{entry['notes']}; {note}" if entry.get("notes") else note
    commit(root, roadmap)
    print(f"{version}: {current} -> {status}")


def link(root: Path, version: str, reference: str) -> None:
    roadmap = load_roadmap(root)
    entry = find_version(roadmap, version)
    if reference.startswith("specs/"):
        bucket = "specs"
        expected = "specs/<draft|ready|active|completed>/<name>.md"
    elif reference.startswith("tickets/"):
        bucket = "tickets"
        expected = "tickets/<open|triaged|closed>/<name>.md"
    else:
        fail(f"only specs/ and tickets/ paths can be linked to a version: {reference}")
    if len(Path(reference).parts) != 3 or not reference.endswith(".md"):
        fail(f"expected {expected}, got: {reference}")
    if not (root / reference).is_file():
        fail(f"path does not exist: {reference}")
    if bucket == "specs":
        from spec_tools import read_spec

        spec = read_spec(root, root / reference)
        if spec["target_version"] != version:
            fail(f"{reference} targets {spec['target_version']}, not roadmap version {version}")
    if reference in entry[bucket]:
        print(f"{version} already lists {reference}")
        return
    entry[bucket].append(reference)
    entry[bucket].sort()
    commit(root, roadmap)
    print(f"{version}: linked {reference}")


def unlink(root: Path, version: str, reference: str) -> None:
    """Used when a spec or ticket path moves, e.g. active -> completed."""
    roadmap = load_roadmap(root)
    entry = find_version(roadmap, version)
    for bucket in ("specs", "tickets"):
        if reference in entry[bucket]:
            entry[bucket].remove(reference)
            commit(root, roadmap)
            print(f"{version}: unlinked {reference}")
            return
    fail(f"{version} does not list {reference}")


def move_reference(root: Path, version: str, old: str, new: str) -> None:
    roadmap = load_roadmap(root)
    entry = find_version(roadmap, version)
    for bucket in ("specs", "tickets"):
        if old in entry[bucket]:
            if not (root / new).is_file():
                fail(f"replacement path does not exist: {new}")
            entry[bucket].remove(old)
            entry[bucket].append(new)
            entry[bucket].sort()
            commit(root, roadmap)
            print(f"{version}: moved reference {old} -> {new}")
            return
    fail(f"{version} does not list {old}")


def main() -> None:
    if len(sys.argv) < 3:
        fail("usage: version_tools.py <command> <root> [args]", 2)
    command, root = sys.argv[1], Path(sys.argv[2])
    args = sys.argv[3:]
    if command == "validate" and not args:
        validate(root)
    elif command == "render" and not args:
        render(root)
    elif command == "current" and not args:
        print(current_version(load_roadmap(root)))
    elif command == "status" and len(args) == 1:
        print(find_version(load_roadmap(root), args[0])["status"])
    elif command == "assert-target" and len(args) == 1:
        assert_target(root, args[0])
    elif command == "assert-transition" and len(args) == 2:
        assert_transition(root, args[0], args[1])
    elif command == "add-version" and len(args) == 3:
        add_version(root, args[0], args[1], args[2])
    elif command == "set-status" and len(args) == 3:
        set_status(root, args[0], args[1], args[2])
    elif command == "link" and len(args) == 2:
        link(root, args[0], args[1])
    elif command == "unlink" and len(args) == 2:
        unlink(root, args[0], args[1])
    elif command == "move-reference" and len(args) == 3:
        move_reference(root, args[0], args[1], args[2])
    else:
        fail(f"invalid arguments for command: {command}", 2)


if __name__ == "__main__":
    main()

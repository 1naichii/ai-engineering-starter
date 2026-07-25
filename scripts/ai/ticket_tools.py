#!/usr/bin/env python3
"""Defect tickets.

A ticket is the intake path for something that is wrong: a failing behavior, a
contradiction in a specification, a UI that does not match `docs/DESIGN.md`. It
is deliberately not a specification — most defects need a fix, not a product
decision, and the ones that do need a product decision get promoted rather than
quietly rewritten into one.

Tickets bind to the version registry through `fix_version`, so "what is broken"
and "what ships next" cannot drift apart: `validate` refuses a ticket scheduled
into a version that does not exist.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

from workflow_tools import fail, load_json, parse_frontmatter, utc_now, validate_instance


TICKETS_DIR = "tickets"
TEMPLATE = "tickets/TEMPLATE.md"
SCHEMA = "ai/schemas/ticket.schema.json"
FOLDER_STATUS = {
    "open": {"OPEN"},
    "triaged": {"TRIAGED", "SCHEDULED"},
    "closed": {"CLOSED"},
}
TICKET_ID = re.compile(r"^TICKET-(\d{3,})$")
SLUG = re.compile(r"[^a-z0-9]+")


def ticket_files(root: Path) -> list[Path]:
    paths: list[Path] = []
    for folder in FOLDER_STATUS:
        paths.extend(sorted((root / TICKETS_DIR / folder).glob("*.md")))
    return paths


def read_header(path: Path) -> dict[str, Any]:
    header = parse_frontmatter(path)
    if not isinstance(header, dict) or not header:
        fail(f"ticket has no frontmatter fields: {path}")
    return header


def roadmap_versions(root: Path) -> set[str]:
    path = root / "ai/releases/roadmap.json"
    if not path.is_file():
        fail(f"missing release roadmap: {path}")
    return {entry["version"] for entry in load_json(path)["versions"]}


def validate(root: Path) -> None:
    template = root / TEMPLATE
    if not template.is_file():
        fail(f"missing ticket template: {TEMPLATE}")
    schema = load_json(root / SCHEMA)
    versions = roadmap_versions(root)
    seen: dict[str, Path] = {}
    counts = {"OPEN": 0, "TRIAGED": 0, "SCHEDULED": 0, "CLOSED": 0}

    for path in ticket_files(root):
        relative = path.relative_to(root).as_posix()
        header = read_header(path)
        validate_instance(header, schema, relative)

        identifier = header["id"]
        if not path.name.startswith(f"{identifier}-") and path.stem != identifier:
            fail(f"{relative}: filename does not start with its id {identifier}")
        if identifier in seen:
            fail(f"duplicate ticket id {identifier}: {relative} and {seen[identifier].relative_to(root).as_posix()}")
        seen[identifier] = path

        folder = path.parent.name
        status = header["status"]
        if status not in FOLDER_STATUS[folder]:
            expected = " or ".join(sorted(FOLDER_STATUS[folder]))
            fail(f"{relative}: status {status} does not belong in {folder}/ (expected {expected})")
        counts[status] += 1

        fix_version = header["fix_version"]
        if fix_version is not None and fix_version not in versions:
            fail(f"{relative}: fix_version {fix_version} is not in the roadmap")
        if status != "OPEN":
            if fix_version is None:
                fail(f"{relative}: a ticket past OPEN needs a fix_version")
            if header["owner"].strip().lower() in {"", "unassigned"}:
                fail(f"{relative}: a ticket past OPEN needs an owner")
        if status == "SCHEDULED" and not header.get("promoted_spec"):
            fail(f"{relative}: SCHEDULED requires the specification it was promoted into")
        if status == "CLOSED" and not header.get("closed_as"):
            fail(f"{relative}: a CLOSED ticket needs closed_as")
        promoted = header.get("promoted_spec")
        if promoted and not (root / promoted).is_file():
            fail(f"{relative}: promoted_spec path does not exist: {promoted}")

    unscheduled = [
        f"{header['id']} ({header['severity']})"
        for path in ticket_files(root)
        for header in [read_header(path)]
        if header["status"] != "CLOSED"
        and header["fix_version"] is None
        and header["severity"] in {"critical", "high"}
    ]
    summary = ", ".join(f"{count} {status.lower()}" for status, count in counts.items() if count)
    print(f"Tickets: PASS ({summary or 'none'})")
    if unscheduled:
        # A warning, not a failure: filing a critical defect must never be
        # harder than not filing it. release-planner turns this into a release
        # stop condition, which is where the decision belongs.
        print(f"TICKET WARNING: critical/high tickets with no fix_version: {', '.join(unscheduled)}")


def next_id(root: Path) -> str:
    highest = 0
    for path in ticket_files(root):
        match = TICKET_ID.match(read_header(path)["id"])
        if match:
            highest = max(highest, int(match.group(1)))
    return f"TICKET-{highest + 1:03d}"


def create(root: Path, severity: str, title: str, ticket_type: str, found_in: str, source: str, artifact: str, owner: str, today: str) -> None:
    if severity not in {"critical", "high", "medium", "low"}:
        fail(f"invalid severity: {severity}", 2)
    if ticket_type not in {"bug", "defect-in-spec", "doc-defect", "design-defect", "regression"}:
        fail(f"invalid type: {ticket_type}", 2)
    if not title.strip():
        fail("ticket title is required", 2)
    identifier = next_id(root)
    # Truncate at a word boundary. A mid-word cut ("...closing-bala") makes the
    # filename unreadable, and the directory listing is how people find tickets.
    slug = SLUG.sub("-", title.lower()).strip("-")
    if len(slug) > 60:
        slug = slug[:60].rsplit("-", 1)[0]
    slug = slug.strip("-") or "untitled"
    target = root / TICKETS_DIR / "open" / f"{identifier}-{slug}.md"
    if target.exists():
        fail(f"ticket already exists: {target}")

    text = (root / TEMPLATE).read_text(encoding="utf-8")
    safe_title = title.replace('"', "'")
    replacements = {
        "id: TICKET-000": f"id: {identifier}",
        "title: One sentence naming the wrong behavior, not the suspected cause": f'title: "{safe_title}"',
        "severity: medium": f"severity: {severity}",
        "type: bug": f"type: {ticket_type}",
        "found_in: unreleased": f"found_in: {found_in}",
        "source: manual": f"source: {source}",
        "affected_artifact: path/that/misbehaves": f"affected_artifact: {artifact}",
        "owner: unassigned": f"owner: {owner}",
        "created: YYYY-MM-DD": f"created: {today}",
        "updated: null": f"updated: {today}",
        "# TICKET-000 — [Title]": f"# {identifier} — {safe_title}",
        "| YYYY-MM-DD | [who] | Opened |": f"| {today} | {owner} | Opened |",
    }
    for old, new in replacements.items():
        if old not in text:
            fail(f"ticket template no longer contains the expected line: {old!r}")
        text = text.replace(old, new, 1)
    target.write_text(text, encoding="utf-8", newline="\n")
    print(target.relative_to(root).as_posix())


def promote(root: Path, ticket: Path, spec: str) -> None:
    """Bind a triaged ticket to the specification written from it."""
    if not ticket.is_file():
        fail(f"ticket not found: {ticket}")
    if not (root / spec).is_file():
        fail(f"specification not found: {spec}")
    header = read_header(ticket)
    if header["fix_version"] is None:
        fail(f"{header['id']} has no fix_version; schedule it with the release-planner first")
    if header["owner"].strip().lower() in {"", "unassigned"}:
        fail(f"{header['id']} has no owner")

    text = ticket.read_text(encoding="utf-8")
    text = re.sub(r"^status: .*$", "status: SCHEDULED", text, count=1, flags=re.MULTILINE)
    text = re.sub(r"^promoted_spec: .*$", f"promoted_spec: {spec}", text, count=1, flags=re.MULTILINE)
    text = re.sub(r"^updated: .*$", f"updated: {utc_now()[:10]}", text, count=1, flags=re.MULTILINE)
    ticket.write_text(text, encoding="utf-8", newline="\n")
    print(f"{header['id']}: SCHEDULED -> {spec}")


def main() -> None:
    if len(sys.argv) < 3:
        fail("usage: ticket_tools.py <command> <root> [args]", 2)
    command, root = sys.argv[1], Path(sys.argv[2])
    args = sys.argv[3:]
    if command == "validate" and not args:
        validate(root)
    elif command == "next-id" and not args:
        print(next_id(root))
    elif command == "create" and len(args) == 8:
        create(root, args[0], args[1], args[2], args[3], args[4], args[5], args[6], args[7])
    elif command == "promote" and len(args) == 2:
        promote(root, Path(args[0]), args[1])
    else:
        fail(f"invalid arguments for command: {command}", 2)


if __name__ == "__main__":
    main()

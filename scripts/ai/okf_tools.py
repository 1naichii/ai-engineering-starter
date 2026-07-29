#!/usr/bin/env python3
"""Render and validate the repository's OKF v0.2 engineering bundle."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote

from spec_tools import extract_ids, read_spec
from workflow_tools import (
    atomic_json_write,
    fail,
    file_sha256,
    load_json,
    parse_frontmatter,
    utc_now,
    validate_instance,
    validate_json,
)


PROFILE = "ai/knowledge/okf-profile.json"
PROFILE_SCHEMA = "ai/schemas/okf-profile.schema.json"
TRACE_SCHEMA = "ai/schemas/okf-trace.schema.json"
BUNDLE_DIR = "okf"
ID_REFERENCE = re.compile(r"\b(?:SPEC-[0-9]{3,}|REQ-[0-9]{3,}|AC-[0-9]{3,}|TICKET-[0-9]{3,}|INV-[A-Z0-9][A-Z0-9-]*-[0-9]{3,})\b")
MARKDOWN_LINK = re.compile(r"(\[[^\]]+\]\()([^)#]+\.md)(#[^)]*)?(\))")


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "concept"


def _path_slug(value: str) -> str:
    return f"{_slug(value)}-{hashlib.sha256(value.encode('utf-8')).hexdigest()[:10]}"


def _resource(path: str) -> str:
    return "repo:///" + quote(path, safe="/-._~")


def _strip_frontmatter(text: str) -> str:
    if not text.startswith("---\n"):
        return text
    end = text.find("\n---\n", 4)
    return text[end + 5 :] if end >= 0 else text


def _title(body: str, fallback: str) -> str:
    match = re.search(r"^#\s+(.+?)\s*$", body, flags=re.MULTILINE)
    return match.group(1).strip() if match else fallback


def _description(body: str, fallback: str) -> str:
    for paragraph in re.split(r"\n\s*\n", body):
        value = " ".join(line.strip() for line in paragraph.splitlines()).strip()
        if value and not value.startswith(("#", "```", "|", ">")):
            return value[:240]
    return fallback


def _as_datetime(value: Any) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    return f"{value}T00:00:00Z" if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) else value


def _profile(root: Path) -> dict[str, Any]:
    return validate_json(root / PROFILE, root / PROFILE_SCHEMA)


def _excluded(relative: str, patterns: list[str]) -> bool:
    path = PurePosixPath(relative)
    return any(path.match(pattern) for pattern in patterns)


def _source_files(root: Path, patterns: list[str], excludes: list[str]) -> list[Path]:
    found: dict[str, Path] = {}
    for pattern in patterns:
        for path in root.glob(pattern):
            if path.is_file():
                relative = path.relative_to(root).as_posix()
                if not _excluded(relative, excludes):
                    found[relative] = path
    return [found[key] for key in sorted(found)]


def _concept(
    output: str,
    concept_type: str,
    canonical_id: str,
    title: str,
    description: str,
    authority: str,
    source_path: str,
    body: str,
    *,
    tags: list[str] | None = None,
    status: str = "stable",
    generated_at: str | None = None,
    verified: list[dict[str, str]] | None = None,
    engineering: dict[str, Any] | None = None,
) -> dict[str, Any]:
    metadata = {
        "type": concept_type,
        "title": title,
        "description": description,
        "resource": _resource(source_path),
        "tags": tags or [],
        "status": status,
        "generated": {"by": "process:okf-renderer"},
        "sources": [{"id": "canonical", "resource": _resource(source_path), "title": title}],
        "engineering": {
            "canonical_id": canonical_id,
            "authority": authority,
            "source_path": source_path,
            **(engineering or {}),
        },
    }
    if generated_at:
        metadata["generated"]["at"] = generated_at
    if verified:
        metadata["verified"] = verified
    return {"output": output, "id": canonical_id, "metadata": metadata, "body": body.strip() + "\n", "relations": []}


def _markdown_concepts(root: Path, profile: dict[str, Any]) -> list[dict[str, Any]]:
    concepts: list[dict[str, Any]] = []
    excludes = profile["exclude"]
    groups = (
        ("intent", "Project Intent", "exploratory", "draft"),
        ("foundation", "Product Foundation", "canonical", "stable"),
    )
    for group, concept_type, authority, status in groups:
        for path in _source_files(root, profile["sources"][group], excludes):
            relative = path.relative_to(root).as_posix()
            body = _strip_frontmatter(path.read_text(encoding="utf-8"))
            name = path.stem.lower()
            canonical_id = f"{group.upper()}-{re.sub(r'[^A-Z0-9]+', '-', path.stem.upper()).strip('-')}"
            concepts.append(_concept(
                f"{group}/{name}.md", concept_type, canonical_id,
                _title(body, path.stem), _description(body, f"Generated projection of {relative}."),
                authority, relative, body, tags=[group], status=status,
            ))

            if relative == "docs/INVARIANTS.md":
                for match in re.finditer(r"^`(INV-[A-Z0-9][A-Z0-9-]*-[0-9]{3,})`:\s*(.+)$", body, flags=re.MULTILINE):
                    identifier, statement = match.groups()
                    concepts.append(_concept(
                        f"invariants/{identifier}.md", "Invariant", identifier, identifier,
                        statement.strip("[] "), "canonical", relative,
                        f"# {identifier}\n\n{statement.strip()}\n",
                        tags=["invariant"], engineering={"relations": [{"kind": "defined_by", "target": f"/{group}/{name}.md"}]},
                    ))

    for path in _source_files(root, profile["sources"]["specifications"], excludes):
        spec = read_spec(root, path, require_roadmap_link=True)
        body = _strip_frontmatter(path.read_text(encoding="utf-8"))
        status = "stable" if spec["status"] in {"READY", "ACTIVE", "COMPLETED"} else "draft"
        concepts.append(_concept(
            f"specifications/{spec['id']}.md", "Feature Specification", spec["id"], spec["title"],
            _description(body, f"Feature contract {spec['id']}."), "canonical", spec["path"], body,
            tags=["specification", spec["status"].lower()], status=status,
            engineering={"workflow_status": spec["status"], "target_version": spec["target_version"]},
        ))

    for path in _source_files(root, profile["sources"]["tickets"], excludes):
        header = parse_frontmatter(path)
        relative = path.relative_to(root).as_posix()
        body = _strip_frontmatter(path.read_text(encoding="utf-8"))
        okf_status = "deprecated" if header["status"] == "CLOSED" else "stable"
        concepts.append(_concept(
            f"tickets/{header['id']}.md", "Defect Ticket", header["id"], header["title"],
            _description(body, f"Defect record {header['id']}."), "canonical", relative, body,
            tags=["ticket", header["severity"], header["status"].lower()], status=okf_status,
            generated_at=_as_datetime(header.get("updated") or header.get("created")),
            engineering={"workflow_status": header["status"], "target_version": header.get("fix_version")},
        ))
    return concepts


def _release_concepts(root: Path, profile: dict[str, Any]) -> list[dict[str, Any]]:
    roadmap_path = profile["sources"]["roadmap"]
    roadmap = load_json(root / roadmap_path)
    concepts: list[dict[str, Any]] = []
    for release in roadmap["versions"]:
        version = release["version"]
        body = [
            f"# Release {version} - {release['theme']}", "",
            f"- Status: `{release['status']}`", f"- Entry gate: {release['entry_gate']}",
        ]
        if release["specs"]:
            body.extend(["", "## Specifications", ""] + [f"- `{item}`" for item in release["specs"]])
        if release["tickets"]:
            body.extend(["", "## Tickets", ""] + [f"- `{item}`" for item in release["tickets"]])
        concepts.append(_concept(
            f"releases/{version}.md", "Release", f"RELEASE-{version}", f"Release {version}",
            release["theme"], "canonical", roadmap_path, "\n".join(body) + "\n",
            tags=["release", release["status"]],
            status="deprecated" if release["status"] == "superseded" else "stable",
            generated_at=release.get("released_at") or release.get("canary_at"),
            engineering={"workflow_status": release["status"], "version": version},
        ))
    return concepts


def _trace_concepts(root: Path, profile: dict[str, Any]) -> list[dict[str, Any]]:
    concepts: list[dict[str, Any]] = []
    code_nodes: dict[str, dict[str, Any]] = {}
    test_nodes: dict[str, dict[str, Any]] = {}
    for path in _source_files(root, profile["sources"]["traceability"], profile["exclude"]):
        trace = validate_trace(root, path)
        spec_id = trace["specification"]
        evidence_id = f"EVIDENCE-{spec_id}"
        findings = "\n".join(f"- `{item['id']}`: {item['status']} ({item['severity']})" for item in trace["findings"]) or "- None"
        concepts.append(_concept(
            f"evidence/{spec_id}.md", "Release Evidence", evidence_id, f"Release evidence for {spec_id}",
            f"Sanitized verification evidence for {spec_id} in {trace['target_version']}.", "evidence",
            path.relative_to(root).as_posix(),
            f"# Release Evidence for {spec_id}\n\n- Run: `{trace['run_id']}`\n- Base commit: `{trace['base_sha']}`\n- Head commit: `{trace['head_sha']}`\n- Merge commit: `{trace['merge_sha'] or 'not merged'}`\n- Final diff SHA-256: `{trace['final_diff_sha256']}`\n\n## Findings\n\n{findings}\n",
            tags=["evidence", "verification"], generated_at=trace["verified_at"],
            verified=[{"by": "process:full-gate", "at": trace["verified_at"]}] +
                     ([{"by": f"human:{trace['human_approved_by']}", "at": trace["human_approved_at"]}] if trace["human_approved_by"] else []),
            engineering={"workflow_status": trace["workflow_status"], "target_version": trace["target_version"]},
        ))
        for requirement in trace["requirements"]:
            requirement_id = requirement["id"]
            canonical_id = f"{spec_id}#{requirement_id}"
            implementation_lines: list[str] = []
            test_lines: list[str] = []
            relations: list[dict[str, str]] = [
                {"kind": "defined_by", "target": f"/specifications/{spec_id}.md"},
                {"kind": "verified_by", "target": f"/evidence/{spec_id}.md"},
                {"kind": "ships_in", "target": f"/releases/{trace['target_version']}.md"},
            ]
            for location in requirement["implementation"]:
                source = location["path"]
                node = code_nodes.setdefault(source, {"symbols": set(), "requirements": set()})
                node["symbols"].add(location["symbol"])
                node["requirements"].add(canonical_id)
                output = f"code/{_path_slug(source)}.md"
                implementation_lines.append(f"- [`{location['symbol']}`](/code/{_path_slug(source)}.md) in `{source}`")
                relations.append({"kind": "implemented_by", "target": f"/{output}"})
            for test in requirement["tests"]:
                source = test["path"]
                node = test_nodes.setdefault(source, {"ids": set(), "requirements": set()})
                node["ids"].add(test["id"])
                node["requirements"].add(canonical_id)
                output = f"tests/{_path_slug(source)}.md"
                test_lines.append(f"- [`{test['id']}`](/tests/{_path_slug(source)}.md) in `{source}`")
                relations.append({"kind": "tested_by", "target": f"/{output}"})
            concept = _concept(
                f"requirements/{spec_id}-{requirement_id}.md", "Requirement Trace", canonical_id,
                f"{spec_id} / {requirement_id}", f"Implementation and test trace for {canonical_id}.", "evidence",
                path.relative_to(root).as_posix(),
                f"# {spec_id} / {requirement_id}\n\nDefined by [{spec_id}](/specifications/{spec_id}.md).\n\n## Implementation\n\n" +
                "\n".join(implementation_lines) + "\n\n## Tests\n\n" + "\n".join(test_lines) +
                f"\n\n## Release\n\nShips in [{trace['target_version']}](/releases/{trace['target_version']}.md).\n",
                tags=["requirement", "traceability"], generated_at=trace["verified_at"],
                verified=[{"by": "process:full-gate", "at": trace["verified_at"]}],
                engineering={"workflow_status": trace["workflow_status"], "target_version": trace["target_version"], "relations": relations},
            )
            concepts.append(concept)
        for criterion in trace["acceptance_criteria"]:
            criterion_id = criterion["id"]
            concepts.append(_concept(
                f"requirements/{spec_id}-{criterion_id}.md", "Acceptance Evidence", f"{spec_id}#{criterion_id}",
                f"{spec_id} / {criterion_id}", criterion["evidence"], "evidence", path.relative_to(root).as_posix(),
                f"# {spec_id} / {criterion_id}\n\n- Status: `{criterion['status']}`\n- Evidence: {_markdown_text(criterion['evidence'])}\n\nSee [{spec_id}](/specifications/{spec_id}.md) and its [release evidence](/evidence/{spec_id}.md).\n",
                tags=["acceptance-criterion", "verification"], generated_at=trace["verified_at"],
                verified=[{"by": "process:full-gate", "at": trace["verified_at"]}],
                engineering={"workflow_status": "PASS", "target_version": trace["target_version"]},
            ))
    for source, data in sorted(code_nodes.items()):
        symbols = "\n".join(f"- `{item}`" for item in sorted(data["symbols"]))
        requirements = "\n".join(f"- `{item}`" for item in sorted(data["requirements"]))
        concepts.append(_concept(
            f"code/{_path_slug(source)}.md", "Code Module", f"CODE:{source}", source, f"Code locations traced to approved requirements in {source}.",
            "implementation", source, f"# `{source}`\n\n## Symbols\n\n{symbols}\n\n## Requirements\n\n{requirements}\n",
            tags=["code", "traceability"], engineering={"repository_path": source},
        ))
    for source, data in sorted(test_nodes.items()):
        tests = "\n".join(f"- `{item}`" for item in sorted(data["ids"]))
        requirements = "\n".join(f"- `{item}`" for item in sorted(data["requirements"]))
        concepts.append(_concept(
            f"tests/{_path_slug(source)}.md", "Test Suite", f"TEST:{source}", source, f"Tests traced to approved requirements in {source}.",
            "verification", source, f"# `{source}`\n\n## Test IDs\n\n{tests}\n\n## Requirements\n\n{requirements}\n",
            tags=["test", "traceability"], engineering={"repository_path": source},
        ))
    return concepts


def _rewrite_links(body: str, source_path: str, source_outputs: dict[str, str]) -> str:
    source_parent = PurePosixPath(source_path).parent
    def replace(match: re.Match[str]) -> str:
        target = match.group(2)
        if "://" in target or target.startswith("/"):
            return match.group(0)
        resolved = (source_parent / target).as_posix()
        normalized = PurePosixPath(resolved)
        parts: list[str] = []
        for part in normalized.parts:
            if part == "..":
                if parts:
                    parts.pop()
            elif part != ".":
                parts.append(part)
        canonical = "/".join(parts)
        output = source_outputs.get(canonical)
        if not output:
            return match.group(0)
        return f"{match.group(1)}/{output}{match.group(3) or ''}{match.group(4)}"
    return MARKDOWN_LINK.sub(replace, body)


def _render_concept(concept: dict[str, Any], id_outputs: dict[str, str], source_outputs: dict[str, str]) -> str:
    metadata = concept["metadata"]
    lines = ["---"]
    for key in ("type", "title", "description", "resource", "tags", "status", "generated", "verified", "stale_after", "sources", "engineering"):
        if key in metadata:
            lines.append(f"{key}: {_json(metadata[key])}")
    lines.extend(["---", "", "> Generated by `scripts/ai/okf_tools.py`; edit the canonical source, not this file.", ""])
    body = _rewrite_links(concept["body"], metadata["engineering"]["source_path"], source_outputs)
    references = sorted(set(ID_REFERENCE.findall(body)))
    linked = [item for item in references if item in id_outputs and id_outputs[item] != concept["output"]]
    if linked:
        body += "\n## Related Concepts\n\n" + "\n".join(f"- [{item}](/{id_outputs[item]})" for item in linked) + "\n"
    return "\n".join(lines) + body.rstrip() + "\n"


def expected_bundle(root: Path) -> dict[str, str]:
    profile = _profile(root)
    concepts = _markdown_concepts(root, profile) + _release_concepts(root, profile) + _trace_concepts(root, profile)
    outputs: dict[str, dict[str, Any]] = {}
    ids: dict[str, str] = {}
    sources: dict[str, str] = {}
    for concept in concepts:
        if concept["output"] in outputs:
            fail(f"duplicate OKF output path: {concept['output']}")
        if concept["id"] in ids:
            fail(f"duplicate OKF canonical id: {concept['id']}")
        outputs[concept["output"]] = concept
        ids[concept["id"]] = concept["output"]
        sources[concept["metadata"]["engineering"]["source_path"]] = concept["output"]

    rendered = {path: _render_concept(concept, ids, sources) for path, concept in outputs.items()}
    groups: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for path, concept in outputs.items():
        groups.setdefault(PurePosixPath(path).parent.as_posix(), []).append((path, concept))
    for group, entries in groups.items():
        title = group.replace("-", " ").title()
        lines = [f"# {title}", ""]
        for path, concept in sorted(entries):
            lines.append(f"- [{concept['metadata']['title']}]({PurePosixPath(path).name}) - {concept['metadata']['description']}")
        index_path = f"{group}/index.md"
        if index_path in rendered:
            fail(f"generated group index collides with a canonical concept: {index_path}")
        rendered[index_path] = "\n".join(lines) + "\n"

    root_lines = ["---", f"okf_version: {_json(profile['okf_version'])}", "---", "", "# Engineering Knowledge Bundle", "",
                  "Generated, human- and agent-readable projections of the repository's canonical engineering knowledge.", ""]
    for group in sorted(groups):
        root_lines.append(f"- [{group.replace('-', ' ').title()}]({group}/) - {len(groups[group])} concepts")
    rendered["index.md"] = "\n".join(root_lines) + "\n"
    rendered["log.md"] = (
        "# Knowledge Bundle Update Log\n\n"
        f"## {profile['bundle_initialized']}\n\n"
        "- **Initialization**: Established the deterministic OKF v0.2 engineering knowledge bundle.\n"
    )
    return dict(sorted(rendered.items()))


def bundle_hash(root: Path) -> str:
    digest = hashlib.sha256()
    for path, content in expected_bundle(root).items():
        digest.update(path.encode("utf-8"))
        digest.update(b"\0")
        digest.update(content.encode("utf-8"))
    return digest.hexdigest()


def current_bundle_hash(root: Path) -> str:
    bundle = root / BUNDLE_DIR
    if not bundle.is_dir():
        fail(f"missing OKF bundle: {bundle}")
    digest = hashlib.sha256()
    for path in sorted(item for item in bundle.rglob("*") if item.is_file()):
        relative = path.relative_to(bundle).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()


def render(root: Path) -> None:
    expected = expected_bundle(root)
    bundle = root / BUNDLE_DIR
    temporary = Path(tempfile.mkdtemp(prefix=".okf-render-", dir=root))
    backup = Path(tempfile.mkdtemp(prefix=".okf-backup-", dir=root))
    backup.rmdir()
    try:
        for relative, content in expected.items():
            target = temporary / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
        if bundle.exists():
            bundle.replace(backup)
        temporary.replace(bundle)
        if backup.exists():
            shutil.rmtree(backup)
    except BaseException:
        if temporary.exists():
            shutil.rmtree(temporary)
        if backup.exists() and not bundle.exists():
            backup.replace(bundle)
        raise
    print(f"Rendered {len(expected)} OKF files under {BUNDLE_DIR}/")


def validate(root: Path) -> None:
    expected = expected_bundle(root)
    bundle = root / BUNDLE_DIR
    actual_files = [path for path in bundle.rglob("*") if path.is_file()] if bundle.is_dir() else []
    non_markdown = sorted(path.relative_to(bundle).as_posix() for path in actual_files if path.suffix != ".md")
    if non_markdown:
        fail("unexpected non-Markdown files in generated OKF bundle: " + ", ".join(non_markdown))
    actual = {path.relative_to(bundle).as_posix(): path.read_text(encoding="utf-8") for path in actual_files}
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    changed = sorted(path for path in set(expected) & set(actual) if expected[path] != actual[path])
    if missing or extra or changed:
        details = []
        if missing:
            details.append("missing: " + ", ".join(missing))
        if extra:
            details.append("unexpected: " + ", ".join(extra))
        if changed:
            details.append("drifted: " + ", ".join(changed))
        fail("OKF bundle drift; run bash scripts/ai/render-okf.sh (" + "; ".join(details) + ")")

    for relative in sorted(actual):
        path = bundle / relative
        if path.name not in {"index.md", "log.md"}:
            header = parse_frontmatter(path)
            if not isinstance(header.get("type"), str) or not header["type"].strip():
                fail(f"OKF concept has no type: {path}")
        for target in re.findall(r"\]\((/[^)#]+\.md)(?:#[^)]*)?\)", actual[relative]):
            if target.lstrip("/") not in actual:
                fail(f"broken required OKF link in {relative}: {target}")
        if re.search(r"ai[\\/]runs[\\/]", actual[relative], flags=re.IGNORECASE):
            fail(f"raw run path leaked into OKF bundle: {relative}")
    log_text = actual.get("log.md", "")
    if re.search(r"^## [0-9]{4}-[0-9]{2}-[0-9]{2}$", log_text, flags=re.MULTILINE) is None:
        fail("OKF log.md must contain ISO date-grouped history")
    print(f"OKF v0.2 bundle: PASS ({len(actual)} files, sha256 {bundle_hash(root)})")


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], text=True, capture_output=True, check=False)
    if result.returncode != 0:
        fail(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout.strip()


def _git_bytes(root: Path, *args: str) -> bytes:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)
    if result.returncode != 0:
        fail(result.stderr.decode("utf-8", errors="replace").strip() or f"git {' '.join(args)} failed")
    return result.stdout


def _safe_repository_path(root: Path, value: str) -> Path:
    if "\\" in value or value.startswith("/") or re.match(r"^[A-Za-z]:", value) or ".." in PurePosixPath(value).parts:
        fail(f"repository path must be normalized, relative, and POSIX: {value}")
    resolved = (root / value).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        fail(f"repository path escapes the root: {value}")
    return resolved


def _markdown_text(value: str) -> str:
    return re.sub(r"([\\`*_{}\[\]<>])", r"\\\1", value)


def _sanitize_public_text(value: str, label: str) -> None:
    if "\n" in value or "\r" in value or len(value) > 500:
        fail(f"{label} must be a single line of at most 500 characters")
    forbidden = (
        r"ai[\\/]runs[\\/]",
        r"(?i)\b(?:api[_-]?key|access[_-]?token|authorization|password|secret)\b\s*[:=]\s*\S+",
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        r"[A-Za-z]:[\\/]",
        r"(?i)file://",
        r"(?i)https?://",
        r"(?:^|\s)/(?:Users|home|etc|var|tmp)/",
        r"<[^>]+>",
        r"!?\[[^\]]*\]\(",
        r"-----BEGIN [A-Z ]+-----",
        r"\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{20,}|sk-[A-Za-z0-9]{20,})\b",
        r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b",
        r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{8,}",
    )
    if any(re.search(pattern, value) for pattern in forbidden):
        fail(f"{label} contains sensitive, local, raw-run, or active-content data")


def _sanitize_trace(root: Path, trace: dict[str, Any]) -> None:
    approver = trace.get("human_approved_by")
    if approver is not None and re.fullmatch(r"[A-Za-z0-9._-]{1,64}", approver) is None:
        fail("human approver must be a non-personal stable identifier")
    allowed_test_evidence: set[str] = set()
    for requirement in trace["requirements"]:
        for location in requirement["implementation"]:
            _safe_repository_path(root, location["path"])
            _sanitize_public_text(location["symbol"], f"{requirement['id']} implementation symbol")
            if re.search(r"[`\[\]()]", location["symbol"]):
                fail(f"{requirement['id']} implementation symbol contains Markdown delimiter data")
        for location in requirement["tests"]:
            _safe_repository_path(root, location["path"])
            _sanitize_public_text(location["id"], f"{requirement['id']} test identifier")
            if re.search(r"[`\[\]()]", location["id"]):
                fail(f"{requirement['id']} test identifier contains Markdown delimiter data")
            allowed_test_evidence.add(f"{location['path']}::{location['id']}")
    for criterion in trace["acceptance_criteria"]:
        _sanitize_public_text(criterion["evidence"], f"{criterion['id']} evidence")
        if criterion["evidence"] not in allowed_test_evidence:
            fail(f"{criterion['id']} public evidence must be an exact reviewed test path and identifier")
    for reviewed in trace["reviewed_files"]:
        _safe_repository_path(root, reviewed["path"])


def specification_contract_sha256(path: Path) -> str:
    header = parse_frontmatter(path).copy()
    header.pop("status", None)
    header.pop("updated", None)
    payload = json.dumps(header, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n" + _strip_frontmatter(path.read_text(encoding="utf-8"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _frozen_spec(root: Path, run_dir: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    snapshot = run_dir / "specification.snapshot.md"
    if not snapshot.is_file() or file_sha256(snapshot) != manifest["specification_sha256"]:
        fail("specification snapshot is missing or does not match the run manifest")
    header = parse_frontmatter(snapshot)
    validate_instance(header, load_json(root / "ai/schemas/specification.schema.json"), str(snapshot))
    if header["target_version"] != manifest["target_version"] or header["risk"] != manifest["risk"]:
        fail("frozen specification metadata does not match the run manifest")
    header["ids"] = extract_ids(snapshot)
    return header


def _changed_paths(root: Path, base_sha: str, commit: str | None = None) -> list[str]:
    names = [item for item in _git(root, "diff", "--name-only", base_sha, *([commit] if commit else []), "--").splitlines() if item]
    if commit is None:
        names.extend(item for item in _git(root, "ls-files", "--others", "--exclude-standard").splitlines() if item)
    return sorted(set(names))


def _worktree_mode(root: Path, name: str, path: Path) -> str:
    if path.is_symlink():
        fail(f"reviewed repository paths must not be symbolic links: {name}")
    tracked = _git(root, "ls-files", "--stage", "--", name)
    filemode = _git(root, "config", "--bool", "core.filemode") if tracked else "true"
    if tracked and filemode == "false":
        return tracked.split()[0]
    return "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"


def _reviewed_files(root: Path, manifest: dict[str, Any]) -> list[dict[str, str | None]]:
    names = _changed_paths(root, manifest["base_sha"])
    result: list[dict[str, str | None]] = []
    for name in names:
        path = _safe_repository_path(root, name)
        result.append({
            "path": name,
            "blob_oid": _git(root, "hash-object", "--path", name, name) if path.is_file() else None,
            "mode": _worktree_mode(root, name, path) if path.is_file() else None,
        })
    if not result:
        fail("traceability evidence requires at least one reviewed changed file")
    return result


def _verification_time(manifest: dict[str, Any]) -> str:
    verifying = [item["at"] for item in manifest["state_history"] if item.get("state") == "VERIFYING"]
    return verifying[-1] if verifying else manifest["updated_at"]


def _current_diff(root: Path, base_sha: str) -> bytes:
    content = _git_bytes(root, "diff", "--binary", base_sha, "--")
    untracked = _git_bytes(root, "ls-files", "--others", "--exclude-standard", "-z").split(b"\0")
    for encoded in (item for item in untracked if item):
        name = encoded.decode("utf-8")
        result = subprocess.run(
            ["git", "-C", str(root), "diff", "--binary", "--no-index", "--", "/dev/null", name],
            capture_output=True,
            check=False,
        )
        if result.returncode not in {0, 1}:
            fail(result.stderr.decode("utf-8", errors="replace").strip() or f"cannot diff untracked path: {name}")
        content += result.stdout
    return content


def _tree_entry(root: Path, commit: str, path: str) -> tuple[str, str] | None:
    entry = _git(root, "ls-tree", commit, "--", path)
    if not entry:
        return None
    metadata = entry.split("\t", 1)[0].split()
    if len(metadata) != 3 or metadata[1] != "blob":
        fail(f"reviewed merge path is not a regular blob: {path}")
    return metadata[0], metadata[2]


def _validate_trace_data(root: Path, trace: dict[str, Any], label: str) -> dict[str, Any]:
    validate_instance(trace, load_json(root / TRACE_SCHEMA), label)
    _sanitize_trace(root, trace)
    spec_path = _safe_repository_path(root, trace["specification_path"])
    if not spec_path.is_file():
        matches = [item for item in (root / "specs").glob("*/*.md") if parse_frontmatter(item).get("id") == trace["specification"]]
        if len(matches) != 1:
            fail(f"trace {label} cannot resolve specification {trace['specification']}")
        spec_path = matches[0]
    spec = read_spec(root, spec_path, require_roadmap_link=True)
    if spec["id"] != trace["specification"] or spec["target_version"] != trace["target_version"]:
        fail(f"trace {label} does not match its specification identity/version")
    if specification_contract_sha256(spec_path) != trace["specification_contract_sha256"]:
        fail(f"trace {label} does not match the current specification contract")
    expected_requirements = set(spec["ids"]["requirements"])
    actual_requirements = [item["id"] for item in trace["requirements"]]
    if len(actual_requirements) != len(set(actual_requirements)) or set(actual_requirements) != expected_requirements:
        fail(f"trace {label} contains duplicate requirement evidence")
    expected_criteria = set(spec["ids"]["acceptance_criteria"])
    actual_criteria = [item["id"] for item in trace["acceptance_criteria"]]
    if len(actual_criteria) != len(set(actual_criteria)) or set(actual_criteria) != expected_criteria:
        fail(f"trace {label} contains duplicate acceptance evidence")
    if trace["workflow_status"] == "MERGED":
        if not trace["merge_sha"] or not trace["human_approved_by"] or not trace["human_approved_at"]:
            fail(f"trace {label} marks MERGED without merge and human approval evidence")
    elif trace["merge_sha"] or trace["human_approved_by"] or trace["human_approved_at"]:
        fail(f"trace {label} contains merge or approval evidence before MERGED")
    commit = trace["merge_sha"] or trace["head_sha"]
    reviewed_paths = [item["path"] for item in trace["reviewed_files"]]
    if len(reviewed_paths) != len(set(reviewed_paths)):
        fail(f"trace {label} contains duplicate reviewed paths")
    actual_paths = _changed_paths(root, trace["base_sha"], commit if trace["merge_sha"] else None)
    if actual_paths != sorted(reviewed_paths):
        fail(f"trace {label} reviewed path set does not match the exact changed path set")
    reviewed = {item["path"]: item for item in trace["reviewed_files"]}
    for requirement in trace["requirements"]:
        for kind, locations in (("implementation", requirement["implementation"]), ("tests", requirement["tests"])):
            for location in locations:
                repository_path = location["path"]
                if repository_path not in reviewed or reviewed[repository_path]["blob_oid"] is None:
                    fail(f"trace {label} maps {kind} evidence to an unchanged or deleted path: {repository_path}")
                if trace["merge_sha"]:
                    content = _git_bytes(root, "show", f"{commit}:{repository_path}").decode("utf-8", errors="replace")
                elif _safe_repository_path(root, repository_path).is_file():
                    content = _safe_repository_path(root, repository_path).read_text(encoding="utf-8", errors="replace")
                else:
                    fail(f"trace {label} references missing path: {repository_path}")
                identifier = location["symbol"] if kind == "implementation" else location["id"]
                needle = re.split(r"::|\.", identifier)[-1]
                if re.search(rf"(?<![A-Za-z0-9_$]){re.escape(needle)}(?![A-Za-z0-9_$])", content) is None:
                    fail(f"trace {label} cannot find {kind} identifier {identifier!r} in {repository_path}")
    for reviewed in trace["reviewed_files"]:
        repository_path = reviewed["path"]
        if trace["merge_sha"]:
            entry = _tree_entry(root, commit, repository_path)
            if reviewed["blob_oid"] is None:
                if entry is not None:
                    fail(f"reviewed deletion is present in merge commit: {repository_path}")
            else:
                if entry != (reviewed["mode"], reviewed["blob_oid"]):
                    fail(f"merge commit does not contain the reviewed file content: {repository_path}")
        else:
            current = _safe_repository_path(root, repository_path)
            current_oid = _git(root, "hash-object", "--path", repository_path, repository_path) if current.is_file() else None
            current_mode = _worktree_mode(root, repository_path, current) if current.is_file() else None
            if (current_mode, current_oid) != (reviewed["mode"], reviewed["blob_oid"]):
                fail(f"working tree no longer matches reviewed file content: {repository_path}")
    return trace


def validate_trace(root: Path, path: Path) -> dict[str, Any]:
    return _validate_trace_data(root, load_json(path), str(path))


def _verification_semantics(verification: dict[str, Any]) -> None:
    if verification["result"] == "PASS":
        if any(item["status"] != "PASS" for item in verification["acceptance_criteria"]):
            fail("verification PASS contains a non-PASS acceptance criterion")
        if any(item["status"] not in {"RESOLVED", "REJECTION_VALID"} for item in verification["finding_checks"]):
            fail("verification PASS contains an unresolved finding")
        if verification["test_integrity"] != "PASS" or verification["scope_check"] != "PASS" or verification["blockers"]:
            fail("verification PASS is inconsistent with integrity, scope, or blockers")


def trace_run(root: Path, run_dir: Path, output: Path) -> None:
    manifest = validate_json(run_dir / "manifest.json", root / "ai/schemas/run-manifest.schema.json")
    implementation = validate_json(run_dir / "implementation.json", root / "ai/schemas/implementation.schema.json")
    verification = validate_json(run_dir / "verification.json", root / "ai/schemas/verification.schema.json")
    _verification_semantics(verification)
    if verification["result"] != "PASS":
        fail("only a PASS verification can produce traceability evidence")
    spec = _frozen_spec(root, run_dir, manifest)
    requirement_ids = [item["requirement_id"] for item in implementation["requirement_trace"]]
    if len(requirement_ids) != len(set(requirement_ids)) or set(requirement_ids) != set(spec["ids"]["requirements"]):
        fail("implementation evidence does not cover every specification requirement exactly once")
    criterion_ids = [item["id"] for item in verification["acceptance_criteria"]]
    if len(criterion_ids) != len(set(criterion_ids)) or set(criterion_ids) != set(spec["ids"]["acceptance_criteria"]):
        fail("verification evidence does not cover every specification acceptance criterion exactly once")

    findings: dict[str, dict[str, Any]] = {}
    review_names = ["correctness-review.json"] + (["security-review.json"] if manifest["risk"] in {"R2", "R3", "R4"} else [])
    for name in review_names:
        review_path = run_dir / name
        if not review_path.is_file():
            fail(f"traceability evidence requires {name}")
        review = validate_json(review_path, root / "ai/schemas/review.schema.json")
        expected_type = "correctness" if name == "correctness-review.json" else "security"
        if review["review_type"] != expected_type:
            fail(f"{name} must contain a {expected_type} review")
        if review["base_ref"] != manifest["base_ref"] or review["base_sha"] != manifest["base_sha"]:
            fail(f"{name} base reference does not match the run manifest")
        if review["diff_sha256"] != file_sha256(run_dir / "implementation.diff"):
            fail(f"{name} is not bound to implementation.diff")
        for finding in review["findings"]:
            if finding["id"] in findings:
                fail(f"duplicate review finding id: {finding['id']}")
            findings[finding["id"]] = finding
    checks = {item["finding_id"]: item for item in verification["finding_checks"]}
    if set(checks) != set(findings):
        fail("verification finding checks do not match the original review findings")
    remediation = validate_json(run_dir / "remediation.json", root / "ai/schemas/remediation.schema.json")
    dispositions = {item["finding_id"]: item for item in remediation["dispositions"]}
    if set(dispositions) != set(findings):
        fail("remediation dispositions do not match the original review findings")
    for identifier, disposition in dispositions.items():
        expected = "RESOLVED" if disposition["status"] == "ACCEPTED" else "REJECTION_VALID"
        if disposition["status"] == "NEEDS_HUMAN_DECISION" or checks[identifier]["status"] != expected:
            fail(f"finding {identifier} disposition conflicts with PASS verification")
        if disposition["status"] == "ACCEPTED" and not disposition["regression_tests"]:
            fail(f"accepted finding {identifier} has no regression test")

    for required_log in ("fast-gate.log", "full-gate.log"):
        log = run_dir / required_log
        marker = "FAST GATE: PASS" if required_log == "fast-gate.log" else "FULL GATE: PASS"
        lines = [line.strip() for line in log.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()] if log.is_file() else []
        if not lines or lines[-1] != marker:
            fail(f"traceability evidence requires a passing {required_log}")
    final_diff = run_dir / "final.diff"
    snapshot = run_dir / "specification.snapshot.md"
    if not final_diff.is_file():
        fail("traceability evidence requires final.diff")
    if not manifest.get("head_sha") or manifest.get("final_diff_sha256") != file_sha256(final_diff):
        fail("run manifest is not bound to HEAD and final.diff")
    if _git(root, "rev-parse", "HEAD") != manifest["head_sha"]:
        fail("repository HEAD changed after final.diff was recorded")
    if final_diff.read_bytes() != _current_diff(root, manifest["base_sha"]):
        fail("working tree changed after final.diff was recorded or the base ref moved")
    data = {
        "schema_version": "1.0.0",
        "specification": spec["id"],
        "specification_path": manifest["specification"],
        "target_version": manifest["target_version"],
        "run_id": manifest["run_id"],
        "base_sha": manifest["base_sha"],
        "head_sha": manifest["head_sha"],
        "merge_sha": None,
        "specification_sha256": manifest["specification_sha256"],
        "specification_contract_sha256": specification_contract_sha256(snapshot),
        "final_diff_sha256": file_sha256(final_diff),
        "requirements": [
            {"id": item["requirement_id"], "implementation": item["implementation"], "tests": item["tests"]}
            for item in implementation["requirement_trace"]
        ],
        "acceptance_criteria": verification["acceptance_criteria"],
        "findings": [
            {"id": identifier, "severity": findings[identifier]["severity"], "status": checks[identifier]["status"]}
            for identifier in sorted(findings)
        ],
        "reviewed_files": _reviewed_files(root, manifest),
        "gates": {"fast": "PASS", "full": "PASS", "test_integrity": verification["test_integrity"], "scope": verification["scope_check"]},
        "workflow_status": "READY_FOR_HUMAN",
        "verified_at": _verification_time(manifest),
        "human_approved_by": None,
        "human_approved_at": None,
    }
    _sanitize_trace(root, data)
    validate_instance(data, load_json(root / TRACE_SCHEMA), str(output))
    atomic_json_write(output, data)
    manifest["traceability_sha256"] = file_sha256(output)
    manifest["updated_at"] = utc_now()
    atomic_json_write(run_dir / "manifest.json", manifest)
    print(f"Traceability draft: PASS ({output})")


def publish_run(root: Path, run_dir: Path, merge_sha: str, approved_by: str, integration_ref: str) -> None:
    from workflow_tools import validate_run

    if re.fullmatch(r"[A-Za-z0-9._-]{1,64}", approved_by) is None:
        fail("human approver must be a non-personal stable identifier", 2)
    validate_run(root, run_dir)
    manifest = load_json(run_dir / "manifest.json")
    if manifest["state"] != "READY_FOR_HUMAN":
        fail(f"evidence publication requires READY_FOR_HUMAN, got {manifest['state']}")
    validate(root)
    if re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", merge_sha) is None:
        fail("merge SHA must be a full immutable object ID", 2)
    resolved_merge = _git(root, "rev-parse", f"{merge_sha}^{{commit}}")
    if resolved_merge != merge_sha:
        fail("merge SHA did not resolve to the supplied immutable object ID")
    _git(root, "merge-base", "--is-ancestor", manifest["base_sha"], resolved_merge)
    resolved_integration = _git(root, "rev-parse", f"{integration_ref}^{{commit}}")
    _git(root, "merge-base", "--is-ancestor", resolved_merge, resolved_integration)
    draft = run_dir / "traceability-draft.json"
    trace = validate_json(draft, root / TRACE_SCHEMA)
    if manifest.get("traceability_sha256") != file_sha256(draft):
        fail("traceability draft does not match the hash bound in the run manifest")
    trace["merge_sha"] = resolved_merge
    trace["human_approved_by"] = approved_by
    trace["human_approved_at"] = utc_now()
    trace["workflow_status"] = "MERGED"
    current = [item for item in (root / "specs").glob("*/*.md") if parse_frontmatter(item).get("id") == trace["specification"]]
    if len(current) == 1:
        trace["specification_path"] = current[0].relative_to(root).as_posix()
    target = root / "ai/knowledge/traceability" / f"{trace['specification']}.json"
    if target.exists():
        fail(f"durable traceability evidence already exists and cannot be replaced: {target}")
    _validate_trace_data(root, trace, str(target))
    previous_trace = target.read_bytes() if target.is_file() else None
    previous_manifest = (run_dir / "manifest.json").read_bytes()
    manifest["merge_sha"] = resolved_merge
    manifest["updated_at"] = utc_now()
    validate_instance(manifest, load_json(root / "ai/schemas/run-manifest.schema.json"), str(run_dir / "manifest.json"))
    try:
        atomic_json_write(target, trace)
        render(root)
        validate(root)
        manifest["published_trace_sha256"] = file_sha256(target)
        validate_instance(manifest, load_json(root / "ai/schemas/run-manifest.schema.json"), str(run_dir / "manifest.json"))
        atomic_json_write(run_dir / "manifest.json", manifest)
    except BaseException:
        if previous_trace is None:
            target.unlink(missing_ok=True)
        else:
            target.write_bytes(previous_trace)
        (run_dir / "manifest.json").write_bytes(previous_manifest)
        render(root)
        raise
    print(f"Published sanitized traceability evidence: {target.relative_to(root).as_posix()}")


def main() -> None:
    if len(sys.argv) < 3:
        fail("usage: okf_tools.py <render|validate|hash|current-hash|contract-hash|trace-run|publish-run> <root> [args]", 2)
    command, root = sys.argv[1], Path(sys.argv[2])
    args = sys.argv[3:]
    if command == "render" and not args:
        render(root)
    elif command == "validate" and not args:
        validate(root)
    elif command == "hash" and not args:
        print(bundle_hash(root))
    elif command == "current-hash" and not args:
        print(current_bundle_hash(root))
    elif command == "contract-hash" and len(args) == 1:
        print(specification_contract_sha256(Path(args[0])))
    elif command == "trace-run" and len(args) == 2:
        trace_run(root, Path(args[0]), Path(args[1]))
    elif command == "publish-run" and len(args) == 4:
        publish_run(root, Path(args[0]), args[1], args[2], args[3])
    else:
        fail(f"invalid arguments for command: {command}", 2)


if __name__ == "__main__":
    main()

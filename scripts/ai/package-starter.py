#!/usr/bin/env python3
from __future__ import annotations

import sys
import zipfile
import hashlib
from pathlib import Path


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    output = Path(sys.argv[2] if len(sys.argv) > 2 else root.with_suffix(".zip")).resolve()
    if not (root / "AGENTS.md").is_file():
        raise SystemExit(f"not a starter root: {root}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(root.rglob("*")):
            if path.is_dir() or path == output:
                continue
            relative = path.relative_to(root.parent)
            if "ai/runs" in path.as_posix() and path.name not in {".gitkeep", "README.md"}:
                continue
            if any(segment in path.as_posix() for segment in ("ai/skills/staging", "ai/skills/proposals", "ai/skills/approvals")) and path.name != ".gitkeep":
                continue
            if "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            info = zipfile.ZipInfo.from_file(path, arcname=relative.as_posix())
            mode = 0o755 if path.suffix in {".sh", ".py"} else 0o644
            info.external_attr = (mode & 0xFFFF) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes(), compresslevel=9)
    required_members = {
        f"{root.name}/AGENTS.md",
        f"{root.name}/README.md",
        f"{root.name}/.codex/config.toml",
        f"{root.name}/opencode.json",
        f"{root.name}/.claude/settings.json",
        f"{root.name}/.claude/agents/orchestrator.md",
        f"{root.name}/scripts/ai/run-workflow.sh",
        f"{root.name}/scripts/ai/skill_tools.py",
    }
    with zipfile.ZipFile(output, "r") as archive:
        corrupt_member = archive.testzip()
        if corrupt_member is not None:
            raise SystemExit(f"corrupt ZIP member: {corrupt_member}")
        missing = required_members.difference(archive.namelist())
        if missing:
            raise SystemExit(f"ZIP is missing required members: {sorted(missing)}")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(output)
    print(f"bytes={output.stat().st_size}")
    print(f"sha256={digest}")


if __name__ == "__main__":
    main()

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/ai"))


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


okf = load_module("okf_tools_under_test", ROOT / "scripts/ai/okf_tools.py")
specs = load_module("spec_tools_under_test", ROOT / "scripts/ai/spec_tools.py")
import workflow_tools as workflow_module


def knowledge_sandbox(directory: str) -> Path:
    root = Path(directory) / "starter"
    root.mkdir()
    shutil.copy2(ROOT / ".gitignore", root / ".gitignore")
    for source in ("blueprint", "docs", "specs", "tickets"):
        shutil.copytree(ROOT / source, root / source)
    shutil.copytree(ROOT / "ai/schemas", root / "ai/schemas")
    shutil.copytree(ROOT / "ai/releases", root / "ai/releases")
    shutil.copytree(ROOT / "ai/knowledge", root / "ai/knowledge")
    return root


def valid_spec(status: str = "ACTIVE") -> str:
    return f"""---
schema_version: 1.0.0
id: SPEC-001
title: Example feature
status: {status}
risk: R2
product_owner: product-owner
engineering_owner: engineering-owner
created: 2026-07-29
updated: 2026-07-29
target_version: 1.0.0
related_tickets: []
related_issues: []
---

# SPEC-001 - Example feature

## Unresolved decisions

- None

## Functional requirements

`REQ-001`: Run the example operation.

`REQ-002`: Return a stable result.

## Affected invariants

- `INV-DATA-001`

## Acceptance criteria

`AC-001`: The example operation runs.

`AC-002`: The result is stable.
"""


class OkfToolsTests(unittest.TestCase):
    def test_render_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = knowledge_sandbox(directory)
            okf.render(root)
            first = {path.relative_to(root / "okf").as_posix(): path.read_bytes() for path in (root / "okf").rglob("*.md")}
            okf.render(root)
            second = {path.relative_to(root / "okf").as_posix(): path.read_bytes() for path in (root / "okf").rglob("*.md")}
            self.assertEqual(first, second)

    def test_hand_edit_is_detected_as_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = knowledge_sandbox(directory)
            okf.render(root)
            (root / "okf/index.md").write_text("hand edit\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                okf.validate(root)

    def test_non_markdown_file_in_bundle_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = knowledge_sandbox(directory)
            okf.render(root)
            (root / "okf/raw-token.txt").write_text("not generated\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                okf.validate(root)

    def test_canonical_index_cannot_be_overwritten_by_group_index(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = knowledge_sandbox(directory)
            (root / "docs/index.md").write_text("# Canonical index\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                okf.expected_bundle(root)

    def test_sensitive_release_evidence_is_rejected(self) -> None:
        with self.assertRaises(SystemExit):
            okf._sanitize_public_text("authorization: bearer-secret", "AC-001 evidence")
        with self.assertRaises(SystemExit):
            okf._sanitize_public_text("![proof](https://attacker.invalid/pixel)", "AC-001 evidence")

    def test_approved_template_placeholders_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = knowledge_sandbox(directory)
            source = (root / "specs/TEMPLATE.md").read_text(encoding="utf-8")
            source = source.replace("id: SPEC-000", "id: SPEC-001", 1)
            source = source.replace("status: DRAFT", "status: ACTIVE", 1)
            source = source.replace("product_owner: unassigned", "product_owner: owner", 1)
            source = source.replace("engineering_owner: unassigned", "engineering_owner: owner", 1)
            source = source.replace("# SPEC-000", "# SPEC-001", 1)
            target = root / "specs/active/SPEC-001-placeholder.md"
            target.write_text(source, encoding="utf-8")
            roadmap = json.loads((root / "ai/releases/roadmap.json").read_text(encoding="utf-8"))
            roadmap["versions"][0]["specs"] = ["specs/active/SPEC-001-placeholder.md"]
            (root / "ai/releases/roadmap.json").write_text(json.dumps(roadmap), encoding="utf-8")
            with self.assertRaises(SystemExit):
                specs.validate(root)

    def test_specification_status_and_roadmap_link_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = knowledge_sandbox(directory)
            source = valid_spec()
            target = root / "specs/active/SPEC-001-example.md"
            target.write_text(source, encoding="utf-8")
            roadmap_path = root / "ai/releases/roadmap.json"
            roadmap = json.loads(roadmap_path.read_text(encoding="utf-8"))
            roadmap["versions"][0]["specs"] = ["specs/active/SPEC-001-example.md"]
            roadmap_path.write_text(json.dumps(roadmap), encoding="utf-8")
            specs.validate(root)

            target.write_text(source.replace("status: ACTIVE", "status: READY", 1), encoding="utf-8")
            with self.assertRaises(SystemExit):
                specs.validate(root)

    def test_trace_publish_renders_requirement_code_and_test_concepts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = knowledge_sandbox(directory)
            spec_text = valid_spec()
            spec_path = root / "specs/active/SPEC-001-example.md"
            spec_path.write_text(spec_text, encoding="utf-8")
            roadmap_path = root / "ai/releases/roadmap.json"
            roadmap = json.loads(roadmap_path.read_text(encoding="utf-8"))
            roadmap["versions"][0]["specs"] = ["specs/active/SPEC-001-example.md"]
            roadmap_path.write_text(json.dumps(roadmap), encoding="utf-8")
            okf.render(root)

            def git(*args: str) -> str:
                result = subprocess.run(
                    ["git", "-C", str(root), *args], text=True, capture_output=True, check=False,
                )
                if result.returncode != 0:
                    raise RuntimeError(result.stderr)
                return result.stdout.strip()

            git("init")
            git("add", ".")
            git("-c", "user.name=Test", "-c", "user.email=test@invalid.example", "commit", "-m", "base")
            base_sha = git("rev-parse", "HEAD")
            (root / "src").mkdir()
            (root / "tests").mkdir()
            (root / "src/example.ts").write_text("export function runExample() {}\n", encoding="utf-8")
            (root / "tests/example.test.ts").write_text("test('runs-example', () => {})\n", encoding="utf-8")

            run_dir = root / "ai/runs/SPEC-001-test"
            run_dir.mkdir(parents=True)
            snapshot = run_dir / "specification.snapshot.md"
            shutil.copy2(spec_path, snapshot)
            final_diff = run_dir / "final.diff"
            final_diff.write_bytes(okf._current_diff(root, base_sha))
            manifest = json.loads((ROOT / "ai/templates/run-manifest.json").read_text(encoding="utf-8"))
            manifest.update({
                "run_id": "SPEC-001-test", "specification": "specs/active/SPEC-001-example.md",
                "branch": "agent/spec-001", "state": "VERIFYING", "base_sha": base_sha,
                "head_sha": base_sha,
                "specification_sha256": okf.file_sha256(snapshot), "knowledge_bundle_sha256": okf.bundle_hash(root),
                "final_diff_sha256": okf.file_sha256(final_diff),
            })
            (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            implementation = json.loads((ROOT / "ai/templates/implementation.json").read_text(encoding="utf-8"))
            implementation["specification"] = manifest["specification"]
            second_trace = json.loads(json.dumps(implementation["requirement_trace"][0]))
            second_trace["requirement_id"] = "REQ-002"
            implementation["requirement_trace"].append(second_trace)
            (run_dir / "implementation.json").write_text(json.dumps(implementation), encoding="utf-8")
            verification = {
                "schema_version": "2.0.0", "specification": manifest["specification"], "result": "PASS",
                "acceptance_criteria": [
                    {"id": "AC-001", "status": "PASS", "evidence": "tests/example.test.ts::runs-example"},
                    {"id": "AC-002", "status": "PASS", "evidence": "tests/example.test.ts::runs-example"}
                ],
                "finding_checks": [], "test_integrity": "PASS", "gate_evidence": ["full-gate.log: PASS"],
                "scope_check": "PASS", "blockers": [], "remaining_risks": []
            }
            (run_dir / "verification.json").write_text(json.dumps(verification), encoding="utf-8")
            remediation = json.loads((ROOT / "ai/templates/remediation.json").read_text(encoding="utf-8"))
            remediation["specification"] = manifest["specification"]
            (run_dir / "remediation.json").write_text(json.dumps(remediation), encoding="utf-8")
            shutil.copy2(final_diff, run_dir / "implementation.diff")
            review = json.loads((ROOT / "ai/templates/review.json").read_text(encoding="utf-8"))
            review["specification"] = manifest["specification"]
            review["base_ref"] = manifest["base_ref"]
            review["base_sha"] = base_sha
            review["diff_sha256"] = okf.file_sha256(run_dir / "implementation.diff")
            (run_dir / "correctness-review.json").write_text(json.dumps(review), encoding="utf-8")
            security_review = json.loads(json.dumps(review))
            security_review["review_type"] = "security"
            (run_dir / "security-review.json").write_text(json.dumps(security_review), encoding="utf-8")
            (run_dir / "fast-gate.log").write_text("FAST GATE: PASS\n", encoding="utf-8")
            (run_dir / "full-gate.log").write_text("FULL GATE: PASS\n", encoding="utf-8")

            original_validate_run = workflow_module.validate_run
            workflow_module.validate_run = lambda _root, _run_dir: None
            try:
                draft = run_dir / "traceability-draft.json"
                (root / "drift.ts").write_text("export const drift = true;\n", encoding="utf-8")
                with self.assertRaises(SystemExit):
                    okf.trace_run(root, run_dir, draft)
                (root / "drift.ts").unlink()
                (run_dir / "full-gate.log").write_text("lint: PASS\nFULL GATE: FAIL\n", encoding="utf-8")
                with self.assertRaises(SystemExit):
                    okf.trace_run(root, run_dir, draft)
                (run_dir / "full-gate.log").write_text("FULL GATE: PASS\n", encoding="utf-8")
                security_review["review_type"] = "correctness"
                (run_dir / "security-review.json").write_text(json.dumps(security_review), encoding="utf-8")
                with self.assertRaises(SystemExit):
                    okf.trace_run(root, run_dir, draft)
                security_review["review_type"] = "security"
                (run_dir / "security-review.json").write_text(json.dumps(security_review), encoding="utf-8")
                review["diff_sha256"] = "0" * 64
                (run_dir / "correctness-review.json").write_text(json.dumps(review), encoding="utf-8")
                with self.assertRaises(SystemExit):
                    okf.trace_run(root, run_dir, draft)
                review["diff_sha256"] = okf.file_sha256(run_dir / "implementation.diff")
                (run_dir / "correctness-review.json").write_text(json.dumps(review), encoding="utf-8")
                okf.trace_run(root, run_dir, draft)
                invalid_lifecycle = json.loads(draft.read_text(encoding="utf-8"))
                invalid_lifecycle["workflow_status"] = "MERGED"
                with self.assertRaises(SystemExit):
                    okf.validate_instance(invalid_lifecycle, okf.load_json(root / "ai/schemas/okf-trace.schema.json"), "trace")
                manifest["state"] = "READY_FOR_HUMAN"
                manifest["traceability_sha256"] = okf.file_sha256(draft)
                (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
                git("add", "src", "tests")
                git("-c", "user.name=Test", "-c", "user.email=test@invalid.example", "commit", "-m", "feature")
                merge_sha = git("rev-parse", "HEAD")
                git("update-ref", "refs/remotes/origin/main", merge_sha)
                (root / "unreviewed.ts").write_text("export const backdoor = true;\n", encoding="utf-8")
                git("add", "unreviewed.ts")
                git("-c", "user.name=Test", "-c", "user.email=test@invalid.example", "commit", "-m", "unreviewed")
                with self.assertRaises(SystemExit):
                    okf.publish_run(root, run_dir, git("rev-parse", "HEAD"), "reviewer", "origin/main")
                with self.assertRaises(SystemExit):
                    okf.publish_run(root, run_dir, "HEAD", "reviewer", "origin/main")
                okf.publish_run(root, run_dir, merge_sha, "reviewer", "origin/main")
                okf.validate(root)
                with self.assertRaises(SystemExit):
                    okf.publish_run(root, run_dir, merge_sha, "reviewer", "origin/main")
            finally:
                workflow_module.validate_run = original_validate_run
            self.assertTrue((root / "okf/requirements/SPEC-001-REQ-001.md").is_file())
            self.assertTrue((root / f"okf/code/{okf._path_slug('src/example.ts')}.md").is_file())
            self.assertTrue((root / f"okf/tests/{okf._path_slug('tests/example.test.ts')}.md").is_file())
            published_manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(published_manifest["merge_sha"], merge_sha)
            self.assertEqual(
                published_manifest["published_trace_sha256"],
                okf.file_sha256(root / "ai/knowledge/traceability/SPEC-001.json"),
            )


if __name__ == "__main__":
    unittest.main()

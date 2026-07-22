from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


workflow = load_module("workflow_tools_under_test", ROOT / "scripts/ai/workflow_tools.py")
skills = load_module("skill_tools_under_test", ROOT / "scripts/ai/skill_tools.py")


class WorkflowToolsTests(unittest.TestCase):
    def test_transition_table_accepts_only_adjacent_stage(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text((ROOT / "ai/templates/run-manifest.json").read_text(encoding="utf-8"), encoding="utf-8")
            workflow.update_state(manifest, "PLAN_READY", "test")
            self.assertEqual(json.loads(manifest.read_text(encoding="utf-8"))["state"], "PLAN_READY")

            invalid = Path(directory) / "invalid.json"
            invalid.write_text((ROOT / "ai/templates/run-manifest.json").read_text(encoding="utf-8"), encoding="utf-8")
            with self.assertRaises(SystemExit):
                workflow.update_state(invalid, "IMPLEMENTING", "test")

    def test_builtin_schema_rejects_missing_nested_requirement(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            plan = json.loads((ROOT / "ai/templates/plan.json").read_text(encoding="utf-8"))
            del plan["scope_summary"]
            path = Path(directory) / "plan.json"
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaises(SystemExit):
                workflow.validate_json(path, ROOT / "ai/schemas/plan.schema.json")

    def test_extract_artifact_requires_markers_and_valid_schema(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            payload = (ROOT / "ai/templates/review.json").read_text(encoding="utf-8")
            log = temp / "review.log"
            output = temp / "review.json"
            log.write_text(f"progress\nBEGIN_AI_ARTIFACT\n{payload}\nEND_AI_ARTIFACT\n", encoding="utf-8")
            workflow.extract_artifact(log, output, ROOT / "ai/schemas/review.schema.json")
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["result"], "PASS")

    def test_run_validation_fails_closed_on_missing_plan(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run_dir = Path(directory)
            manifest = json.loads((ROOT / "ai/templates/run-manifest.json").read_text(encoding="utf-8"))
            manifest["state"] = "PLAN_READY"
            (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(SystemExit):
                workflow.validate_run(ROOT, run_dir)

    def test_skill_registry_matches_live_content_and_adapters(self) -> None:
        skills.validate_repository_skill_state(ROOT)

    def test_claude_adapter_routing_drift_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory) / "starter"
            shutil.copytree(ROOT, temp, ignore=shutil.ignore_patterns("__pycache__", ".git", ".worktrees"))
            skills.validate_repository_skill_state(temp)
            adapter = temp / ".claude/agents/implementer.md"
            adapter.write_text(
                adapter.read_text(encoding="utf-8").replace(
                    "Required skills: feature-implementation",
                    "Required skills: feature-implementation, security-review",
                ),
                encoding="utf-8",
            )
            with self.assertRaises(SystemExit):
                skills.validate_repository_skill_state(temp)

    def test_read_only_claude_agent_cannot_be_granted_write_tools(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory) / "starter"
            shutil.copytree(ROOT, temp, ignore=shutil.ignore_patterns("__pycache__", ".git", ".worktrees"))
            adapter = temp / ".claude/agents/correctness-reviewer.md"
            adapter.write_text(
                adapter.read_text(encoding="utf-8").replace(
                    "tools: Read, Grep, Glob, Bash",
                    "tools: Read, Grep, Glob, Bash, Edit",
                ),
                encoding="utf-8",
            )
            with self.assertRaises(SystemExit):
                workflow.validate_starter(temp)

    def test_frontmatter_parser_reads_yaml_sequences(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "agent.md"
            path.write_text(
                "---\nname: demo\nskills:\n  - alpha\n  - beta\nmodel: inherit\n---\n\nbody\n",
                encoding="utf-8",
            )
            data = workflow.parse_frontmatter(path)
            self.assertEqual(data["skills"], ["alpha", "beta"])
            self.assertEqual(data["model"], "inherit")

    def test_skill_proposal_is_bound_to_exact_scan(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            staged = temp / ".agents/skills"
            staged.mkdir(parents=True)
            shutil.copytree(ROOT / ".agents/skills/skill-governance", staged / "skill-governance")
            scan = temp / "skill-scan.json"
            proposal = temp / "proposal.json"
            skills.scan_skills(staged, "owner/repository", scan)
            data = json.loads((ROOT / "ai/templates/skill-routing-proposal.json").read_text(encoding="utf-8"))
            data["source"] = "owner/repository"
            data["assignments"] = [
                {
                    "skill": "skill-governance",
                    "agent": "skill-governor",
                    "mode": "required",
                    "rationale": "Governance is mandatory for the governor."
                }
            ]
            data["scan_sha256"] = "0" * 64
            proposal.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(SystemExit):
                skills.validate_proposal(ROOT, scan, proposal)


if __name__ == "__main__":
    unittest.main()

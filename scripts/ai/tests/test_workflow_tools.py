from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
# version_tools and ticket_tools import workflow_tools by name, and
# validate_starter imports both. Make that work whichever entry point runs the
# suite, not only `python3 scripts/ai/run-unit-tests.py`.
sys.path.insert(0, str(ROOT / "scripts/ai"))


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


workflow = load_module("workflow_tools_under_test", ROOT / "scripts/ai/workflow_tools.py")
skills = load_module("skill_tools_under_test", ROOT / "scripts/ai/skill_tools.py")
versions = load_module("version_tools_under_test", ROOT / "scripts/ai/version_tools.py")
tickets = load_module("ticket_tools_under_test", ROOT / "scripts/ai/ticket_tools.py")


def sandbox(directory: str) -> Path:
    """The parts of the repository the registry tools read, so a test may mutate
    them. Deliberately not a full copytree — these cases run per assertion, and
    copying the whole starter each time cost more than the suite."""
    temp = Path(directory) / "starter"
    shutil.copytree(ROOT / "ai/schemas", temp / "ai/schemas")
    shutil.copytree(ROOT / "ai/releases", temp / "ai/releases")
    (temp / "docs").mkdir(parents=True)
    (temp / "tickets").mkdir()
    shutil.copy2(ROOT / "tickets/TEMPLATE.md", temp / "tickets/TEMPLATE.md")
    for folder in ("open", "triaged", "closed"):
        (temp / "tickets" / folder).mkdir()
    versions.render(temp)
    return temp


def write_roadmap(root: Path, entries: list[dict]) -> None:
    (root / "ai/releases/roadmap.json").write_text(
        json.dumps({"schema_version": "1.0.0", "product": "Test", "versions": entries}, indent=2),
        encoding="utf-8",
    )


def version_entry(version: str, status: str, **overrides) -> dict:
    entry = {
        "version": version, "status": status, "theme": "t", "entry_gate": "g",
        "specs": [], "tickets": [], "canary": None, "skip_canary": False,
        "skip_reason": None, "rollback_owner": None, "canary_at": None,
        "released_at": None, "notes": None,
    }
    entry.update(overrides)
    return entry


CANARY_BLOCK = {"cohort": "5%", "success_thresholds": ["error_rate < 0.5%"], "stop_conditions": ["error_rate > 1%"]}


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

    def test_manifest_history_rejects_impossible_transition(self) -> None:
        manifest = json.loads((ROOT / "ai/templates/run-manifest.json").read_text(encoding="utf-8"))
        manifest["state"] = "IMPLEMENTING"
        manifest["state_history"].append({
            "state": "IMPLEMENTING", "at": "2026-07-20T00:01:00Z", "actor": "test"
        })
        manifest["updated_at"] = "2026-07-20T00:01:00Z"
        with self.assertRaises(SystemExit):
            workflow.validate_manifest_history(manifest)

    def test_manifest_history_rejects_creation_after_first_state(self) -> None:
        manifest = json.loads((ROOT / "ai/templates/run-manifest.json").read_text(encoding="utf-8"))
        manifest["created_at"] = "2026-07-20T00:01:00Z"
        with self.assertRaises(SystemExit):
            workflow.validate_manifest_history(manifest)

    def test_merged_transition_requires_published_trace(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest = json.loads((ROOT / "ai/templates/run-manifest.json").read_text(encoding="utf-8"))
            states = [
                "SPEC_READY", "PLAN_READY", "IMPLEMENTING", "FAST_GATE_PASSED", "REVIEWING",
                "VERIFYING", "FULL_GATE_PASSED", "READY_FOR_HUMAN",
            ]
            manifest["state"] = "READY_FOR_HUMAN"
            manifest["state_history"] = [
                {"state": state, "at": f"2026-07-20T00:{index:02d}:00Z", "actor": "test"}
                for index, state in enumerate(states)
            ]
            manifest["created_at"] = manifest["state_history"][0]["at"]
            manifest["updated_at"] = manifest["state_history"][-1]["at"]
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(SystemExit):
                workflow.update_state(path, "MERGED", "test", ROOT)

    def test_rfc3339_parser_accepts_case_and_leap_second(self) -> None:
        lower = workflow._parse_rfc3339("2026-07-29t12:00:00z")
        leap = workflow._parse_rfc3339("1990-12-31T23:59:60Z")
        self.assertEqual(lower.isoformat(), "2026-07-29T12:00:00+00:00")
        self.assertEqual(leap.isoformat(), "1991-01-01T00:00:00+00:00")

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

    def test_legacy_implementation_evidence_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "implementation.json"
            path.write_text(json.dumps({
                "schema_version": "1.0.0",
                "specification": "specs/active/SPEC-001.md",
                "status": "IMPLEMENTED",
                "requirements_implemented": ["REQ-001"],
                "files_changed": ["src/example.ts"],
                "tests_added": ["tests/example.test.ts"],
                "commands_run": [],
                "deviations": [],
                "remaining_risks": [],
            }), encoding="utf-8")
            with self.assertRaises(SystemExit):
                workflow.validate_json(path, ROOT / "ai/schemas/implementation.schema.json")

    def test_verification_pass_rejects_unverifiable_criterion(self) -> None:
        data = json.loads((ROOT / "ai/templates/verification.json").read_text(encoding="utf-8"))
        data.update({
            "result": "PASS", "test_integrity": "PASS", "scope_check": "PASS", "blockers": [],
            "acceptance_criteria": [{"id": "AC-001", "status": "NOT_VERIFIABLE", "evidence": "missing"}],
        })
        with self.assertRaises(SystemExit):
            workflow.validate_verification_semantics(data)

    def test_verification_pass_rejects_unresolved_finding(self) -> None:
        data = json.loads((ROOT / "ai/templates/verification.json").read_text(encoding="utf-8"))
        data.update({
            "result": "PASS", "test_integrity": "PASS", "scope_check": "PASS", "blockers": [],
            "acceptance_criteria": [{"id": "AC-001", "status": "PASS", "evidence": "test"}],
            "finding_checks": [{"finding_id": "CR-001", "status": "UNRESOLVED", "evidence": "still present"}],
        })
        with self.assertRaises(SystemExit):
            workflow.validate_verification_semantics(data)

    def test_consistent_verification_pass_is_accepted(self) -> None:
        data = json.loads((ROOT / "ai/templates/verification.json").read_text(encoding="utf-8"))
        data.update({
            "result": "PASS", "test_integrity": "PASS", "scope_check": "PASS", "blockers": [],
            "acceptance_criteria": [{"id": "AC-001", "status": "PASS", "evidence": "test"}],
            "finding_checks": [{"finding_id": "CR-001", "status": "RESOLVED", "evidence": "diff"}],
        })
        workflow.validate_verification_semantics(data)

    def test_run_validation_fails_closed_on_missing_plan(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run_dir = Path(directory)
            manifest = json.loads((ROOT / "ai/templates/run-manifest.json").read_text(encoding="utf-8"))
            manifest["state"] = "PLAN_READY"
            manifest["state_history"].append({
                "state": "PLAN_READY", "at": "2026-07-20T00:01:00Z", "actor": "architect"
            })
            manifest["updated_at"] = "2026-07-20T00:01:00Z"
            manifest["configuration_hash"] = workflow.repository_fingerprint(ROOT)
            manifest["skills_lock_hash"] = workflow.file_sha256(ROOT / "ai/skills/installed-lock.json")
            from okf_tools import current_bundle_hash
            manifest["knowledge_bundle_sha256"] = current_bundle_hash(ROOT)
            snapshot = run_dir / "specification.snapshot.md"
            shutil.copy2(ROOT / "specs/TEMPLATE.md", snapshot)
            manifest["specification_sha256"] = workflow.file_sha256(snapshot)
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


class VersionRegistryTests(unittest.TestCase):
    def test_only_one_version_may_be_in_canary(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            write_roadmap(root, [
                version_entry("1.0.0", "canary", canary=CANARY_BLOCK, canary_at="2026-07-25T00:00:00Z"),
                version_entry("1.1.0", "canary", canary=CANARY_BLOCK, canary_at="2026-07-25T00:00:00Z"),
            ])
            with self.assertRaises(SystemExit):
                versions.check_semantics(root, versions.load_roadmap(root))

    def test_release_is_refused_while_an_earlier_version_is_open(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            write_roadmap(root, [
                version_entry("1.0.0", "in_progress"),
                version_entry("1.1.0", "released", canary_at="2026-07-25T00:00:00Z", released_at="2026-07-26T00:00:00Z"),
            ])
            with self.assertRaises(SystemExit):
                versions.check_semantics(root, versions.load_roadmap(root))

    def test_release_without_canary_needs_an_explained_skip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            write_roadmap(root, [
                version_entry("1.0.0", "released", released_at="2026-07-26T00:00:00Z", skip_canary=True),
                version_entry("1.1.0", "planned"),
            ])
            with self.assertRaises(SystemExit):
                versions.check_semantics(root, versions.load_roadmap(root))

            write_roadmap(root, [
                version_entry(
                    "1.0.0", "released", released_at="2026-07-26T00:00:00Z",
                    skip_canary=True, skip_reason="internal-only release, no external cohort exists",
                ),
                version_entry("1.1.0", "planned"),
            ])
            versions.check_semantics(root, versions.load_roadmap(root))

    def test_a_refused_write_leaves_the_registry_loadable(self) -> None:
        # Regression: the writers used to persist first and validate after, so a
        # rejected change left a registry that no later command could even load.
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            before = (root / "ai/releases/roadmap.json").read_text(encoding="utf-8")
            with self.assertRaises(SystemExit):
                versions.link(root, "1.0.0", "specs/TEMPLATE.md")
            self.assertEqual((root / "ai/releases/roadmap.json").read_text(encoding="utf-8"), before)

            versions.set_status(root, "1.0.0", "in_progress", "test")
            with self.assertRaises(SystemExit):
                versions.set_status(root, "1.0.0", "released", "test")
            self.assertEqual(versions.find_version(versions.load_roadmap(root), "1.0.0")["status"], "in_progress")
            versions.validate(root)

    def test_generated_view_drift_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            versions.validate(root)
            (root / "docs/ROADMAP.md").write_text("hand-edited\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                versions.validate(root)


class VersionGatedStateTests(unittest.TestCase):
    def _manifest(self, root: Path, state: str, target_version: str = "1.0.0") -> Path:
        data = json.loads((ROOT / "ai/templates/run-manifest.json").read_text(encoding="utf-8"))
        data["state"] = state
        data["target_version"] = target_version
        progression = [
            "SPEC_READY", "PLAN_READY", "IMPLEMENTING", "FAST_GATE_PASSED",
            "REVIEWING", "VERIFYING", "FULL_GATE_PASSED", "READY_FOR_HUMAN", "MERGED",
        ]
        if state in progression:
            data["state_history"] = [
                {"state": item, "at": f"2026-07-20T00:{index:02d}:00Z", "actor": "test"}
                for index, item in enumerate(progression[: progression.index(state) + 1])
            ]
            data["updated_at"] = data["state_history"][-1]["at"]
        path = root / "ai/runs/test-run/manifest.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_canary_is_refused_when_the_version_is_not_in_progress(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            manifest = self._manifest(root, "MERGED")
            with self.assertRaises(SystemExit):
                workflow.update_state(manifest, "CANARY", "test", root)

    def test_canary_is_refused_without_a_defined_cohort(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            write_roadmap(root, [version_entry("1.0.0", "in_progress")])
            manifest = self._manifest(root, "MERGED")
            with self.assertRaises(SystemExit):
                workflow.update_state(manifest, "CANARY", "test", root)

    def test_canary_is_allowed_for_an_in_progress_version_with_a_cohort(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            write_roadmap(root, [version_entry("1.0.0", "in_progress", canary=CANARY_BLOCK)])
            manifest = self._manifest(root, "MERGED")
            workflow.update_state(manifest, "CANARY", "test", root)
            self.assertEqual(json.loads(manifest.read_text(encoding="utf-8"))["state"], "CANARY")

    def test_released_is_refused_for_a_version_that_never_entered_canary(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            write_roadmap(root, [version_entry("1.0.0", "in_progress")])
            manifest = self._manifest(root, "MERGED")
            with self.assertRaises(SystemExit):
                workflow.update_state(manifest, "RELEASED", "test", root)

    def test_a_run_cannot_target_a_released_version(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            write_roadmap(root, [
                version_entry("1.0.0", "released", canary_at="2026-07-25T00:00:00Z", released_at="2026-07-26T00:00:00Z"),
                version_entry("1.1.0", "planned"),
            ])
            with self.assertRaises(SystemExit):
                versions.assert_target(root, "1.0.0")
            versions.assert_target(root, "1.1.0")


class TicketTests(unittest.TestCase):
    def _ticket(self, root: Path, folder: str, name: str, **overrides) -> Path:
        header = {
            "id": "TICKET-001", "title": "Hold expires mid-confirmation", "status": "OPEN",
            "severity": "high", "type": "bug", "found_in": "unreleased", "fix_version": "null",
            "source": "manual", "affected_artifact": "specs/TEMPLATE.md", "promoted_spec": "null",
            "owner": "unassigned", "created": "2026-07-25", "updated": "null", "closed_as": "null",
        }
        header.update(overrides)
        path = root / "tickets" / folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        body = "\n".join(f"{key}: {value}" for key, value in header.items())
        path.write_text(f"---\n{body}\n---\n\n# {header['id']}\n", encoding="utf-8")
        return path

    def test_fix_version_must_exist_in_the_roadmap(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            self._ticket(root, "open", "TICKET-001-hold.md", fix_version="9.9.9")
            with self.assertRaises(SystemExit):
                tickets.validate(root)

    def test_status_must_agree_with_the_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            self._ticket(root, "open", "TICKET-001-hold.md", status="CLOSED", closed_as="fixed")
            with self.assertRaises(SystemExit):
                tickets.validate(root)

    def test_a_triaged_ticket_needs_a_fix_version_and_an_owner(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            self._ticket(root, "triaged", "TICKET-001-hold.md", status="TRIAGED", fix_version="1.0.0")
            with self.assertRaises(SystemExit):
                tickets.validate(root)

            self._ticket(
                root, "triaged", "TICKET-001-hold.md",
                status="TRIAGED", fix_version="1.0.0", owner="dana",
            )
            tickets.validate(root)

    def test_duplicate_ids_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            self._ticket(root, "open", "TICKET-001-hold.md")
            self._ticket(root, "closed", "TICKET-001-other.md", status="CLOSED", closed_as="fixed", owner="dana", fix_version="1.0.0")
            with self.assertRaises(SystemExit):
                tickets.validate(root)

    def test_slug_truncates_at_a_word_boundary(self) -> None:
        # Regression: a flat [:60] cut produced "...closing-bala.md".
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            tickets.create(
                root, "high",
                "Statement API and support tool report different closing balances for the same account-day",
                "bug", "unreleased", "manual", "specs/TEMPLATE.md", "dana", "2026-07-25",
            )
            name = next(iter((root / "tickets/open").glob("*.md"))).name
            self.assertLessEqual(len(name), 60 + len("TICKET-001-") + len(".md"))
            self.assertFalse(name.replace(".md", "").endswith("-"))
            self.assertNotIn("-bala.md", name)
            tickets.validate(root)

    def test_promoted_spec_is_required_only_once_scheduled(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            (root / "specs/draft").mkdir(parents=True)
            (root / "specs/draft/SPEC-009-hold.md").write_text("# SPEC-009\n", encoding="utf-8")
            self._ticket(
                root, "triaged", "TICKET-001-hold.md",
                status="SCHEDULED", fix_version="1.0.0", owner="dana",
            )
            with self.assertRaises(SystemExit):
                tickets.validate(root)

            self._ticket(
                root, "triaged", "TICKET-001-hold.md",
                status="SCHEDULED", fix_version="1.0.0", owner="dana",
                promoted_spec="specs/draft/SPEC-009-hold.md",
            )
            tickets.validate(root)

    def test_created_ticket_validates_and_takes_the_next_id(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = sandbox(directory)
            self._ticket(root, "open", "TICKET-001-hold.md")
            self.assertEqual(tickets.next_id(root), "TICKET-002")
            tickets.create(
                root, "medium", "Filter chip does not clear", "bug",
                "unreleased", "manual", "docs/DESIGN.md", "dana", "2026-07-25",
            )
            tickets.validate(root)


if __name__ == "__main__":
    unittest.main()

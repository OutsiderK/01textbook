from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

import recommend  # noqa: E402
import validate_run  # noqa: E402


REQUEST_ID = "test-request-001"


def score(value: int, confidence: float, evidence_id: str) -> dict:
    return {
        "score": value,
        "confidence": confidence,
        "evidence_refs": [evidence_id],
        "rationale": "Representative content and metadata were inspected."
    }


def gate(value: bool, evidence_id: str) -> dict:
    return {
        "value": value,
        "evidence_refs": [evidence_id],
        "rationale": "The exact condition was directly checked."
    }


def candidate(
    candidate_id: str,
    title: str,
    scores: int,
    g1_depth: int,
    g2_depth: int,
    hours: float,
) -> dict:
    evidence_id = f"ev-{candidate_id}"
    return {
        "id": candidate_id,
        "title": title,
        "canonical_url": f"https://example.org/{candidate_id}",
        "authors": ["Example Author"],
        "publisher": "Example University",
        "edition": "1",
        "publication_date": "2025-01-01",
        "last_updated": "2026-01-01",
        "resource_type": "course_site",
        "ecosystem": f"ecosystem-{candidate_id}",
        "languages": ["zh-CN"],
        "intended_level": "beginner",
        "required_hours": hours,
        "supplement_hours": 3,
        "route_summary": "Follow the ordered modules and complete the assessments.",
        "access": {
            "learner_access": "verified",
            "audit_access": "verified",
            "price": 0,
            "currency": "CNY",
            "account_required": False,
            "region_limits": [],
            "offline": False
        },
        "accessibility_features": [],
        "license": {"name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/", "adaptation": "allowed"},
        "provenance": {
            "identity_verified": gate(True, evidence_id),
            "official_or_primary": True,
            "verification_method": "Canonical institutional page"
        },
        "gates": {
            "reachable": gate(True, evidence_id),
            "inspectable": gate(True, evidence_id),
            "hard_constraints_met": gate(True, evidence_id),
            "no_known_critical_errors": gate(True, evidence_id)
        },
        "outcome_coverage": [
            {"outcome_id": "g1", "depth": g1_depth, "confidence": 0.95, "evidence_refs": [evidence_id], "rationale": "Direct module and assessment match."},
            {"outcome_id": "g2", "depth": g2_depth, "confidence": 0.90, "evidence_refs": [evidence_id], "rationale": "Direct module and assessment match."}
        ],
        "prerequisite_support": [
            {"node_id": "p1", "status": "covered", "confidence": 0.90, "evidence_refs": [evidence_id], "rationale": "Introductory bridge is included."}
        ],
        "feature_support": [
            {"feature_id": "practice", "status": "full", "confidence": 0.90, "evidence_refs": [evidence_id], "rationale": "Exercises and feedback were sampled."}
        ],
        "criteria": {
            key: score(scores if key != "authority_accuracy" else min(4, scores + 1), 0.90, evidence_id)
            for key in recommend.SEMANTIC_CRITERIA
        },
        "downstream": {
            "spine_fit": score(scores, 0.90, evidence_id),
            "evidence_backbone_fit": score(scores, 0.90, evidence_id),
            "adaptation_fit": score(scores, 0.90, evidence_id)
        },
        "risks": [],
        "support_roles": ["spine", "practice"]
    }


def fixtures() -> dict[str, dict]:
    candidates = [
        candidate("a", "Qualified Path", 3, 3, 2, 24),
        candidate("b", "Shiny but Incomplete", 4, 2, 2, 20),
        candidate("c", "Small Supplement", 2, 1, 2, 6),
    ]
    evidence = [
        {
            "id": f"ev-{item['id']}",
            "candidate_id": item["id"],
            "url": item["canonical_url"],
            "locator": "syllabus and representative assessment",
            "claim": "Identity, sequence, access, outcomes, practice, and license were inspected.",
            "observation_type": "direct_inspection",
            "observed_at": "2026-08-01T00:00:00Z"
        }
        for item in candidates
    ]
    return {
        "learning-contract.json": {
            "schema_version": "learning-contract.v1",
            "request_id": REQUEST_ID,
            "topic": "Test topic",
            "goal_summary": "Demonstrate two outcomes.",
            "outcomes": [
                {"id": "g1", "statement": "Apply the core method independently.", "priority": "must", "weight": 5, "required_depth": 3, "assessment": "Solve unseen tasks."},
                {"id": "g2", "statement": "Explain the supporting concept.", "priority": "should", "weight": 3, "required_depth": 2, "assessment": "Give a correct explanation."}
            ],
            "learner": {"current_level": "beginner", "known_topics": [], "gaps": ["p1"], "baseline_evidence": [], "languages": ["zh-CN"], "domain_context": "test"},
            "time": {"total_hours": 30, "hours_per_week": 5, "deadline": None, "session_minutes": 45},
            "constraints": {"max_cost": 0, "currency": "CNY", "offline_required": False, "allowed_languages": ["zh-CN"], "blocked_formats": [], "accessibility_needs": [], "device_limits": [], "region": "CN", "freshness": "standard"},
            "preferences": {"format_rank": ["course_site"], "theory_practice": "balanced", "interaction": "self_paced", "example_context": "test"},
            "resource_requirements": [{"id": "practice", "priority": "must", "weight": 4}],
            "risk_level": "medium",
            "downstream_mode": "both",
            "user_statements": ["I need a test path."],
            "assumptions": [],
            "unknowns": []
        },
        "knowledge-map.json": {
            "schema_version": "knowledge-map.v1", "request_id": REQUEST_ID,
            "nodes": [
                {"id": "p1", "label": "Prerequisite", "kind": "prerequisite", "outcome_id": None, "learner_status": "gap", "critical": True},
                {"id": "n1", "label": "Outcome one", "kind": "outcome", "outcome_id": "g1", "learner_status": "gap", "critical": True},
                {"id": "n2", "label": "Outcome two", "kind": "outcome", "outcome_id": "g2", "learner_status": "gap", "critical": False}
            ],
            "edges": [
                {"from": "n1", "to": "p1", "relation": "requires"},
                {"from": "n2", "to": "p1", "relation": "requires"}
            ]
        },
        "query-log.json": {
            "schema_version": "query-log.v1", "request_id": REQUEST_ID,
            "search_status": "complete",
            "closure_checks": {key: True for key in recommend.SEARCH_CHECKS},
            "landscape_exception": None,
            "queries": [
                {"id": "q1", "query": "test course syllabus exercises", "tool": "web", "ecosystem": "institutional", "executed_at": "2026-08-01T00:00:00Z", "result_count": 10, "selected_candidate_ids": ["a", "b", "c"]}
            ]
        },
        "evidence-ledger.json": {"schema_version": "evidence-ledger.v1", "request_id": REQUEST_ID, "records": evidence},
        "candidate-catalog.json": {"schema_version": "candidate-catalog.v1", "request_id": REQUEST_ID, "candidates": candidates}
    }


def write_fixtures(run_dir: Path, values: dict[str, dict]) -> None:
    for name, value in values.items():
        (run_dir / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class RecommendationTests(unittest.TestCase):
    def test_review_gate_and_qualified_selection(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_fixtures(run_dir, fixtures())
            draft, _ = recommend.run(run_dir)
            self.assertEqual(draft["decision_status"], "draft_pending_review")
            self.assertEqual(draft["main"]["qualification"], "conditional")

            review = {
                "schema_version": "semantic-review.v1",
                "request_id": REQUEST_ID,
                "input_digest": draft["input_digest"],
                "reviewed_candidate_ids": [item["candidate_id"] for item in draft["scorecards"][:3]],
                "checks": {key: True for key in recommend.REVIEW_CHECKS},
                "findings": [],
                "completed_at": "2026-08-02T00:00:00Z"
            }
            (run_dir / "semantic-review.json").write_text(json.dumps(review) + "\n", encoding="utf-8")
            decision, _ = recommend.run(run_dir)
            self.assertEqual(decision["decision_status"], "ready_for_user_confirmation")
            self.assertEqual(decision["main"]["candidate_id"], "a")
            self.assertEqual(decision["main"]["qualification"], "qualified")
            self.assertFalse(decision["supplements"])
            validation, status = validate_run.validate(run_dir, require_ready=True)
            self.assertEqual(status, 0, validation["errors"])
            self.assertTrue(validation["valid"])

    def test_missing_must_depth_cannot_qualify(self) -> None:
        values = fixtures()
        for item in values["candidate-catalog.json"]["candidates"]:
            for coverage in item["outcome_coverage"]:
                if coverage["outcome_id"] == "g1":
                    coverage["depth"] = 2
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_fixtures(run_dir, values)
            data, context = recommend.load_inputs(run_dir)
            draft = recommend.build_decision(run_dir, data, context)
            review = {
                "schema_version": "semantic-review.v1", "request_id": REQUEST_ID,
                "input_digest": draft["input_digest"],
                "reviewed_candidate_ids": [item["candidate_id"] for item in draft["scorecards"]],
                "checks": {key: True for key in recommend.REVIEW_CHECKS}, "findings": [],
                "completed_at": "2026-08-02T00:00:00Z"
            }
            (run_dir / "semantic-review.json").write_text(json.dumps(review) + "\n", encoding="utf-8")
            decision, _ = recommend.run(run_dir)
            self.assertEqual(decision["main"]["qualification"], "conditional")
            self.assertEqual(decision["decision_status"], "needs_search_or_scope_change")
            self.assertIn("must_outcome:g1", decision["main"]["qualification_failures"])

    def test_minimal_supplement_closes_should_feature(self) -> None:
        values = fixtures()
        values["learning-contract.json"]["resource_requirements"].append(
            {"id": "lab", "priority": "should", "weight": 3}
        )
        for item in values["candidate-catalog.json"]["candidates"]:
            is_supplement = item["id"] == "c"
            item["feature_support"].append({
                "feature_id": "lab",
                "status": "full" if is_supplement else "none",
                "confidence": 0.9,
                "evidence_refs": [f"ev-{item['id']}"],
                "rationale": "The lab presence was directly checked."
            })
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_fixtures(run_dir, values)
            data, context = recommend.load_inputs(run_dir)
            draft = recommend.build_decision(run_dir, data, context)
            review = {
                "schema_version": "semantic-review.v1", "request_id": REQUEST_ID,
                "input_digest": draft["input_digest"],
                "reviewed_candidate_ids": [item["candidate_id"] for item in draft["scorecards"]],
                "checks": {key: True for key in recommend.REVIEW_CHECKS}, "findings": [],
                "completed_at": "2026-08-02T00:00:00Z"
            }
            (run_dir / "semantic-review.json").write_text(json.dumps(review) + "\n", encoding="utf-8")
            decision, _ = recommend.run(run_dir)
            self.assertEqual(decision["main"]["candidate_id"], "a")
            self.assertEqual(decision["main"]["qualification"], "qualified")
            self.assertEqual([item["candidate_id"] for item in decision["supplements"]], ["c"])
            self.assertEqual(decision["supplements"][0]["covered_needs"][0]["need_id"], "feature:lab")

    def test_foreign_evidence_reference_fails_closed(self) -> None:
        values = fixtures()
        values["candidate-catalog.json"]["candidates"][0]["criteria"]["learner_fit"]["evidence_refs"] = ["ev-b"]
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_fixtures(run_dir, values)
            with self.assertRaises(recommend.ValidationError) as caught:
                recommend.load_inputs(run_dir)
            self.assertIn("belongs to", "\n".join(caught.exception.errors))

    def test_cycle_fails_closed(self) -> None:
        values = fixtures()
        values["knowledge-map.json"]["edges"].append({"from": "p1", "to": "n1", "relation": "requires"})
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_fixtures(run_dir, values)
            with self.assertRaises(recommend.ValidationError) as caught:
                recommend.load_inputs(run_dir)
            self.assertIn("acyclic", "\n".join(caught.exception.errors))

    def test_unknown_schema_field_fails_closed(self) -> None:
        values = fixtures()
        values["learning-contract.json"]["hidden_preference"] = "must not be accepted"
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_fixtures(run_dir, values)
            with self.assertRaises(recommend.ValidationError) as caught:
                recommend.load_inputs(run_dir)
            self.assertIn("additional property not allowed", "\n".join(caught.exception.errors))


if __name__ == "__main__":
    unittest.main()

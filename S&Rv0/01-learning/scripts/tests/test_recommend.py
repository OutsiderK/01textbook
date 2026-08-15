from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

import init_run  # noqa: E402
import recommend  # noqa: E402
import validate_run  # noqa: E402


REQUEST_ID = "v2-test-001"
NOW = "2026-08-01T00:00:00Z"


def evidence(candidate_id: str) -> list[dict]:
    url = f"https://example.org/{candidate_id}"
    definitions = [
        ("id", "canonical_identity", "creator", "title and edition", "Canonical identity verified."),
        ("access", "access_check", "creator", "access page", "Free access works in the target region."),
        ("toc", "syllabus_toc", "creator", "syllabus", "Sequence and prerequisites are listed."),
        ("i1", "direct_instruction", "creator", "module 1", "Representative instruction was checked."),
        ("i2", "direct_instruction", "creator", "module 5", "Later instruction was checked."),
        ("assess", "assessment_sample", "creator", "final task", "An independent task and feedback were checked."),
        ("duration1", "duration_basis", "creator", "module duration table", "Content duration was observed."),
        ("duration2", "duration_basis", "independent", "learner pacing note", "Practice duration was corroborated."),
        ("errata", "maintenance_errata", "creator", "errata and update log", "No critical unresolved error found."),
        ("license", "license", "creator", "license notice", "Reuse terms were inspected."),
        ("community", "community_discussion", "community", "learner discussion", "Specific pacing friction was reported."),
        ("expert", "independent_expert", "independent", "independent review", "Representative correctness was corroborated."),
    ]
    return [
        {
            "id": f"ev-{candidate_id}-{suffix}",
            "candidate_id": candidate_id,
            "url": url if suffix not in {"duration2", "community", "expert"}
            else f"https://reviews.example.net/{candidate_id}/{suffix}",
            "locator": locator,
            "observed_claim": claim,
            "evidence_type": kind,
            "independence": independence,
            "observed_at": NOW,
        }
        for suffix, kind, independence, locator, claim in definitions
    ]


def refs(candidate_id: str, *suffixes: str) -> list[str]:
    return [f"ev-{candidate_id}-{suffix}" for suffix in suffixes]


def judgment(candidate_id: str, key: str, raw_score: int) -> dict:
    mapping = {
        "learner_fit": ("high", refs(candidate_id, "toc", "i1")),
        "instructional_coherence": ("high", refs(candidate_id, "toc", "i1", "i2")),
        "practice_feedback": ("high", refs(candidate_id, "i1", "assess")),
        "authority_accuracy": ("high", refs(candidate_id, "i1", "errata", "expert")),
        "usability_access": ("high", refs(candidate_id, "access", "i1")),
        "currency_maintenance": ("high", refs(candidate_id, "id", "errata")),
        "community_fit": ("medium", refs(candidate_id, "community")),
        "modality_fit": ("high", refs(candidate_id, "i1", "i2")),
        "spine_fit": ("high", refs(candidate_id, "toc", "i1", "assess")),
        "audit_fit": ("high", refs(candidate_id, "i1", "i2")),
        "adaptation_fit": ("high", refs(candidate_id, "id", "license")),
    }
    confidence, evidence_refs = mapping[key]
    return {
        "score": raw_score,
        "confidence": confidence,
        "evidence_refs": evidence_refs,
        "rationale": "Anchored judgment from the cited representative evidence.",
    }


def gate(candidate_id: str, value: bool, suffix: str) -> dict:
    return {
        "value": value,
        "evidence_refs": refs(candidate_id, suffix),
        "rationale": "The exact gate was checked.",
    }


def candidate(
    candidate_id: str,
    title: str,
    raw_score: int,
    g1_depth: int,
    g2_depth: int,
    route_hours: float,
    supplement_hours: float,
    lab_status: str,
) -> dict:
    content_hours = route_hours * 0.65
    practice_hours = route_hours - content_hours
    authority_score = max(3, raw_score)
    core_unit_id = f"{candidate_id}-route"
    supplement_unit_id = f"{candidate_id}-supplement"
    route_units = [
        {
            "id": core_unit_id,
            "title": "Core route",
            "content_hours": content_hours,
            "practice_hours": practice_hours,
            "confidence": "high",
            "required": True,
            "evidence_refs": refs(candidate_id, "duration1", "duration2"),
        }
    ]
    if supplement_hours:
        route_units.append({
            "id": supplement_unit_id,
            "title": "Focused supplement route",
            "content_hours": supplement_hours / 3,
            "practice_hours": supplement_hours * 2 / 3,
            "confidence": "high",
            "required": False,
            "evidence_refs": refs(candidate_id, "duration1", "duration2"),
        })
    return {
        "id": candidate_id,
        "title": title,
        "canonical_url": f"https://example.org/{candidate_id}",
        "creators": ["Example Author"],
        "publisher": "Example University",
        "edition": "1",
        "version": "2026",
        "last_updated": "2026-07-01",
        "resource_type": "course_site",
        "ecosystem": f"ecosystem-{candidate_id}",
        "languages": ["zh-CN"],
        "intended_level": "beginner",
        "support_roles": ["spine", "practice"],
        "accessibility_features": [],
        "compatible_devices": ["desktop", "mobile"],
        "required_tools": [],
        "route_summary": "Complete the ordered modules and all required tasks.",
        "route_units": route_units,
        "supplement": {
            "hours": supplement_hours,
            "primary_job": "lab_project" if supplement_hours else "none",
            "evidence_refs": refs(candidate_id, "duration1") if supplement_hours else [],
            "route_unit_ids": [supplement_unit_id] if supplement_hours else [],
        },
        "access": {
            "learner_access": "verified",
            "audit_access": "verified",
            "price": 0,
            "currency": "CNY",
            "account_required": False,
            "available_regions": [],
            "offline": False,
        },
        "license": {
            "name": "CC BY 4.0",
            "url": "https://creativecommons.org/licenses/by/4.0/",
            "adaptation": "allowed",
        },
        "provenance": {
            "identity_verified": gate(candidate_id, True, "id"),
            "official_or_primary": True,
        },
        "gates": {
            "reachable": gate(candidate_id, True, "access"),
            "inspectable": gate(candidate_id, True, "i1"),
            "hard_constraints_met": gate(candidate_id, True, "access"),
            "no_known_critical_errors": gate(candidate_id, True, "errata"),
        },
        "outcome_coverage": [
            {
                "outcome_id": "g1",
                "depth": g1_depth,
                "confidence": "high",
                "evidence_refs": refs(candidate_id, "i1", "assess"),
                "route_unit_ids": [core_unit_id],
                "rationale": "Instruction and an aligned assessment were inspected.",
            },
            {
                "outcome_id": "g2",
                "depth": g2_depth,
                "confidence": "high",
                "evidence_refs": refs(candidate_id, "i2", "assess"),
                "route_unit_ids": [core_unit_id],
                "rationale": "Later instruction and assessment were inspected.",
            },
        ],
        "prerequisite_support": [
            {
                "node_id": "p1",
                "status": "covered",
                "confidence": "high",
                "evidence_refs": refs(candidate_id, "toc", "i1"),
                "route_unit_ids": [core_unit_id],
                "rationale": "The entry bridge was inspected.",
            }
        ],
        "feature_support": [
            {
                "feature_id": "practice",
                "status": "full",
                "confidence": "high",
                "evidence_refs": refs(candidate_id, "i1", "assess"),
                "route_unit_ids": [core_unit_id],
                "rationale": "Aligned practice and feedback were inspected.",
            },
            {
                "feature_id": "lab",
                "status": lab_status,
                "confidence": "high",
                "evidence_refs": refs(candidate_id, "i1", "assess"),
                "route_unit_ids": [supplement_unit_id] if supplement_hours else [core_unit_id],
                "rationale": "Lab support was directly checked.",
            },
        ],
        "criteria": {
            key: judgment(candidate_id, key, authority_score if key == "authority_accuracy" else raw_score)
            for key in recommend.SEMANTIC_CRITERIA
        },
        "downstream": {
            key: judgment(candidate_id, key, raw_score) for key in recommend.DOWNSTREAM_KEYS
        },
        "risks": [],
        "material_weakness": {
            "description": "Some learners report that the pacing is dense.",
            "evidence_refs": refs(candidate_id, "community"),
        },
    }


def fixtures() -> dict[str, dict]:
    candidates = [
        candidate("a", "Qualified Path", 3, 3, 2, 24, 0, "none"),
        candidate("b", "Shiny but Incomplete", 4, 2, 2, 20, 0, "none"),
        candidate("c", "Focused Lab", 2, 1, 2, 12, 3, "full"),
    ]
    all_evidence = [record for item in candidates for record in evidence(item["id"])]
    query_specs = [
        ("q-main", "main_path", "institutional", ["g1", "p1"]),
        ("q-outcome", "outcome", "books", ["g1", "g2"]),
        ("q-prereq", "prerequisite", "institutional", ["p1"]),
        ("q-assess", "assessment", "interactive", ["g1"]),
        ("q-alt", "alternative", "books", ["g1"]),
        ("q-community", "community", "forums", ["g1"]),
        ("q-negative", "disconfirmation", "forums", ["g1"]),
        ("q-authority", "authority", "official", ["g1"]),
        ("q-constraint", "constraint", "official", ["g1"]),
    ]
    queries = [
        {
            "id": query_id,
            "query": f"test query for {family}",
            "family": family,
            "ecosystem": ecosystem,
            "executed_at": NOW,
            "target_ids": targets,
            "selected_candidate_ids": ["a", "b", "c"],
        }
        for query_id, family, ecosystem, targets in query_specs
    ]
    return {
        "learning-brief.json": {
            "schema_version": "learning-brief.v2",
            "request_id": REQUEST_ID,
            "topic": "Test topic",
            "goal_summary": "Demonstrate two outcomes.",
            "outcomes": [
                {
                    "id": "g1", "statement": "Apply the method independently.",
                    "priority": "must", "weight": 5, "required_depth": 3,
                    "mastery_evidence": "Solve unseen tasks correctly.",
                },
                {
                    "id": "g2", "statement": "Explain the supporting concept.",
                    "priority": "should", "weight": 3, "required_depth": 2,
                    "mastery_evidence": "Give a correct causal explanation.",
                },
            ],
            "learner": {
                "current_level": "beginner", "baseline_confidence": "medium",
                "known_topics": [], "gaps": ["p1"], "baseline_evidence": [],
                "languages": ["zh-CN"], "domain_context": "test",
            },
            "time": {
                "total_hours": 30, "hours_per_week": 5,
                "deadline": None, "session_minutes": 45,
            },
            "constraints": {
                "max_cost": 0, "currency": "CNY", "offline_required": False,
                "allowed_languages": ["zh-CN"], "blocked_formats": [],
                "accessibility_needs": [], "device_limits": [], "available_tools": [],
                "region": "CN", "freshness": "standard",
            },
            "preferences": {
                "format_rank": ["course_site"], "theory_practice": "balanced",
                "interaction": "self_paced", "example_context": "test",
            },
            "resource_requirements": [
                {"id": "practice", "description": "Practice with feedback", "priority": "must", "weight": 4},
                {"id": "lab", "description": "Optional applied lab", "priority": "should", "weight": 3},
            ],
            "risk_level": "medium",
            "downstream_mode": "both",
            "user_statements": ["I need a tested route."],
            "assumptions": [],
            "unknowns": [],
        },
        "target-map.json": {
            "schema_version": "target-map.v2", "request_id": REQUEST_ID,
            "map_status": "frozen", "frozen_at": NOW, "revision_notes": [],
            "nodes": [
                {"id": "p1", "label": "Prerequisite", "kind": "prerequisite", "learner_status": "gap", "importance": "critical"},
                {"id": "n1", "label": "Outcome one", "kind": "outcome", "outcome_id": "g1", "learner_status": "gap", "importance": "critical"},
                {"id": "n2", "label": "Outcome two", "kind": "outcome", "outcome_id": "g2", "learner_status": "gap", "importance": "supporting"},
            ],
            "edges": [
                {"from": "n1", "to": "p1", "relation": "requires", "confidence": "high", "basis": "source_consensus", "evidence_refs": ["ev-a-toc"]},
                {"from": "n2", "to": "p1", "relation": "requires", "confidence": "high", "basis": "source_consensus", "evidence_refs": ["ev-a-toc"]},
            ],
        },
        "research-catalog.json": {
            "schema_version": "research-catalog.v2", "request_id": REQUEST_ID,
            "search_status": "complete", "landscape_exception": None,
            "queries": queries, "evidence": all_evidence,
            "candidates": candidates, "blocking_gaps": [],
        },
    }


def write_inputs(run_dir: Path, values: dict[str, dict]) -> None:
    for name, value in values.items():
        (run_dir / name).write_text(
            json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


def write_review(run_dir: Path, draft: dict) -> None:
    review = {
        "schema_version": "semantic-review.v2",
        "request_id": REQUEST_ID,
        "input_digest": draft["input_digest"],
        "reviewed_candidate_ids": [item["candidate_id"] for item in draft["scorecards"][:3]],
        "checks": {key: True for key in recommend.REVIEW_CHECKS},
        "findings": [],
        "completed_at": NOW,
    }
    (run_dir / "semantic-review.json").write_text(json.dumps(review) + "\n", encoding="utf-8")


class RecommendationV2Tests(unittest.TestCase):
    def test_end_to_end_review_selection_and_supplement(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_inputs(run_dir, fixtures())
            draft, _, _ = recommend.run(run_dir)
            self.assertEqual(draft["decision_status"], "draft_pending_review")
            write_review(run_dir, draft)
            decision, _, handoff = recommend.run(run_dir)
            self.assertEqual(decision["decision_status"], "ready_for_user_confirmation")
            self.assertEqual(decision["main"]["candidate_id"], "a")
            self.assertEqual(decision["main"]["qualification"], "qualified")
            self.assertEqual([item["candidate_id"] for item in decision["supplements"]], ["c"])
            self.assertEqual(decision["supplements"][0]["primary_job"], "lab_project")
            self.assertEqual(handoff["status"], "pending_user_confirmation")
            validation, status = validate_run.validate(run_dir, require_ready=True)
            self.assertEqual(status, 0, validation["errors"])

    def test_missing_must_depth_cannot_be_averaged_away(self) -> None:
        values = fixtures()
        for item in values["research-catalog.json"]["candidates"]:
            next(row for row in item["outcome_coverage"] if row["outcome_id"] == "g1")["depth"] = 2
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_inputs(run_dir, values)
            data, ctx = recommend.load_inputs(run_dir)
            draft = recommend.build_decision(run_dir, data, ctx)
            write_review(run_dir, draft)
            decision, _, _ = recommend.run(run_dir)
            self.assertEqual(decision["main"]["qualification"], "conditional")
            self.assertIn("must_outcome:g1", decision["main"]["qualification_failures"])

    def test_weak_coverage_evidence_caps_confidence(self) -> None:
        values = fixtures()
        main = values["research-catalog.json"]["candidates"][0]
        row = next(item for item in main["outcome_coverage"] if item["outcome_id"] == "g1")
        row["evidence_refs"] = refs("a", "toc")
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_inputs(run_dir, values)
            data, ctx = recommend.load_inputs(run_dir)
            search = recommend.compute_search_closure(ctx)
            card = recommend.score_candidate(main, ctx, search)
            detail = next(item for item in card["outcomes"] if item["outcome_id"] == "g1")
            self.assertEqual(detail["used_confidence"], "low")
            self.assertTrue(detail["confidence_capped"])

    def test_declared_complete_does_not_bypass_computed_search_closure(self) -> None:
        values = fixtures()
        values["research-catalog.json"]["queries"] = [
            item for item in values["research-catalog.json"]["queries"]
            if item["family"] != "community"
        ]
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_inputs(run_dir, values)
            data, ctx = recommend.load_inputs(run_dir)
            decision = recommend.build_decision(run_dir, data, ctx)
            self.assertFalse(decision["search_closure"]["complete"])
            self.assertIn("community", decision["search_closure"]["missing_query_families"])

    def test_spine_requires_two_instruction_locations(self) -> None:
        values = fixtures()
        for record in values["research-catalog.json"]["evidence"]:
            if record["id"] == "ev-a-i2":
                record["locator"] = "module 1"
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_inputs(run_dir, values)
            data, ctx = recommend.load_inputs(run_dir)
            card = recommend.score_candidate(
                ctx["candidates"]["a"], ctx, recommend.compute_search_closure(ctx)
            )
            self.assertIn(
                "inspection_requires_two_instruction_locations",
                card["qualification_failures"],
            )

    def test_high_risk_requires_high_currency(self) -> None:
        values = fixtures()
        values["learning-brief.json"]["risk_level"] = "high"
        main = values["research-catalog.json"]["candidates"][0]
        main["criteria"]["authority_accuracy"]["score"] = 4
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_inputs(run_dir, values)
            data, ctx = recommend.load_inputs(run_dir)
            card = recommend.score_candidate(
                ctx["candidates"]["a"], ctx, recommend.compute_search_closure(ctx)
            )
            self.assertIn("high_risk_currency_floor", card["qualification_failures"])

    def test_foreign_evidence_reference_fails_closed(self) -> None:
        values = fixtures()
        values["research-catalog.json"]["candidates"][0]["criteria"]["learner_fit"]["evidence_refs"] = refs("b", "i1")
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_inputs(run_dir, values)
            with self.assertRaises(recommend.ValidationError) as caught:
                recommend.load_inputs(run_dir)
            self.assertIn("belongs to", "\n".join(caught.exception.errors))

    def test_approval_binds_exact_decision_and_route(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_inputs(run_dir, fixtures())
            draft, _, _ = recommend.run(run_dir)
            write_review(run_dir, draft)
            decision, _, _ = recommend.run(run_dir)
            approval = {
                "schema_version": "approval.v2",
                "request_id": REQUEST_ID,
                "decision_digest": recommend.decision_digest(decision),
                "candidate_id": decision["main"]["candidate_id"],
                "route_unit_ids": decision["main"]["route_unit_ids"],
                "approval_actor": "user",
                "approval_text": "确认采用该主线和所列单元。",
                "approved_at": NOW,
            }
            (run_dir / "approval.json").write_text(json.dumps(approval) + "\n", encoding="utf-8")
            _, _, handoff = recommend.run(run_dir)
            self.assertEqual(handoff["status"], "approved")
            validation, status = validate_run.validate(
                run_dir, require_ready=True, require_approved=True
            )
            self.assertEqual(status, 0, validation["errors"])

    def test_cycle_fails_closed(self) -> None:
        values = fixtures()
        values["target-map.json"]["edges"].append({
            "from": "p1", "to": "n1", "relation": "requires",
            "confidence": "high", "basis": "source_consensus", "evidence_refs": ["ev-a-toc"],
        })
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            write_inputs(run_dir, values)
            with self.assertRaises(recommend.ValidationError) as caught:
                recommend.load_inputs(run_dir)
            self.assertIn("acyclic", "\n".join(caught.exception.errors))

    def test_initializer_refuses_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            run_dir = Path(raw)
            init_run.initialize(run_dir, "id", "topic", 10, "zh-CN", "CN")
            with self.assertRaises(FileExistsError):
                init_run.initialize(run_dir, "id", "topic", 10, "zh-CN", "CN")


if __name__ == "__main__":
    unittest.main()

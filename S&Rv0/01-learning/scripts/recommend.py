#!/usr/bin/env python3
"""Deterministic v2 harness for 01-Learning resource recommendations.

The Agent owns discovery and semantic judgment. This script owns structural and
cross-artifact validation, confidence caps, hard gates, scoring, deterministic
selection, supplement set cover, report rendering, and downstream handoff.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse


POLICY_VERSION = "01-learning-recommendation.v2"
INPUT_FILES = ("learning-brief.json", "target-map.json", "research-catalog.json")
CRITERION_WEIGHTS = {
    "outcome_coverage": 30,
    "learner_fit": 12,
    "instructional_coherence": 12,
    "practice_feedback": 12,
    "authority_accuracy": 12,
    "time_feasibility": 8,
    "usability_access": 5,
    "currency_maintenance": 4,
    "community_fit": 3,
    "modality_fit": 2,
}
SEMANTIC_CRITERIA = (
    "learner_fit",
    "instructional_coherence",
    "practice_feedback",
    "authority_accuracy",
    "usability_access",
    "currency_maintenance",
    "community_fit",
    "modality_fit",
)
DOWNSTREAM_KEYS = ("spine_fit", "audit_fit", "adaptation_fit")
DOWNSTREAM_WEIGHTS = {
    "resource_led": {"spine_fit": 0.65, "audit_fit": 0.25, "adaptation_fit": 0.10},
    "model_led": {"spine_fit": 0.15, "audit_fit": 0.55, "adaptation_fit": 0.30},
    "both": {"spine_fit": 0.45, "audit_fit": 0.35, "adaptation_fit": 0.20},
}
PRIORITY_FACTOR = {"must": 3.0, "should": 2.0, "could": 1.0}
CONFIDENCE_VALUE = {"low": 0.60, "medium": 0.80, "high": 0.95}
CONFIDENCE_ORDER = {"low": 0, "medium": 1, "high": 2}
RISK_PENALTY = {"low": 1.0, "medium": 3.0, "high": 8.0, "critical": 20.0}
QUERY_FAMILIES = {
    "main_path", "outcome", "prerequisite", "assessment", "alternative",
    "community", "disconfirmation", "authority", "constraint",
}
REQUIRED_QUERY_FAMILIES = {
    "main_path", "outcome", "assessment", "alternative", "community",
    "disconfirmation", "authority",
}
EVIDENCE_TYPES = {
    "canonical_identity", "creator_metadata", "syllabus_toc",
    "direct_instruction", "assessment_sample", "access_check",
    "duration_basis", "maintenance_errata", "license",
    "independent_expert", "community_discussion", "outcome_data",
}
DIRECT_TYPES = {
    "direct_instruction", "assessment_sample", "access_check",
    "duration_basis", "maintenance_errata", "license", "outcome_data",
}
REVIEW_CHECKS = (
    "winner_weakest_component_rechecked",
    "must_outcome_locators_rechecked",
    "critical_prerequisites_rechecked",
    "access_version_duration_rechecked",
    "runner_up_difference_rechecked",
    "disconfirming_evidence_rechecked",
    "no_snippet_or_memory_evidence",
)


class ValidationError(Exception):
    """Raised when an input or generated artifact violates the contract."""

    def __init__(self, errors: Iterable[str]):
        self.errors = list(errors)
        super().__init__("\n".join(self.errors))


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _require(condition: bool, errors: list[str], message: str) -> None:
    if not condition:
        errors.append(message)


def _obj(value: Any, errors: list[str], path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        errors.append(f"{path}: expected object")
        return {}
    return value


def _array(value: Any, errors: list[str], path: str) -> list[Any]:
    if not isinstance(value, list):
        errors.append(f"{path}: expected array")
        return []
    return value


def _valid_uri(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    parsed = urlparse(value)
    return bool(parsed.scheme and (parsed.netloc or parsed.scheme in {"doi", "urn"}))


def _valid_datetime(value: Any) -> bool:
    if not isinstance(value, str) or "T" not in value:
        return False
    try:
        dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _id_map(items: Any, errors: list[str], path: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for index, raw in enumerate(_array(items, errors, path)):
        item = _obj(raw, errors, f"{path}[{index}]")
        item_id = item.get("id")
        _require(isinstance(item_id, str) and bool(item_id), errors, f"{path}[{index}].id: required")
        if isinstance(item_id, str) and item_id:
            _require(item_id not in result, errors, f"{path}: duplicate id {item_id!r}")
            result[item_id] = item
    return result


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValidationError([f"missing required artifact: {path.name}"]) from exc
    except json.JSONDecodeError as exc:
        raise ValidationError([f"{path.name}: invalid JSON: {exc}"]) from exc
    if not isinstance(value, dict):
        raise ValidationError([f"{path.name}: root must be an object"])
    return value


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def input_digest(data: dict[str, dict[str, Any]]) -> str:
    digest = hashlib.sha256()
    for name in INPUT_FILES:
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(canonical_bytes(data[name]) + b"\0")
    return "sha256:" + digest.hexdigest()


def file_digest(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _validate_brief(brief: dict[str, Any], errors: list[str]) -> tuple[dict[str, Any], dict[str, Any]]:
    _require(brief.get("schema_version") == "learning-brief.v2", errors,
             "learning-brief.schema_version: expected learning-brief.v2")
    for key in ("request_id", "topic", "goal_summary"):
        _require(isinstance(brief.get(key), str) and bool(brief.get(key)), errors,
                 f"learning-brief.{key}: required")

    outcomes = _id_map(brief.get("outcomes"), errors, "learning-brief.outcomes")
    _require(bool(outcomes), errors, "learning-brief.outcomes: at least one outcome required")
    has_must = False
    for outcome_id, outcome in outcomes.items():
        prefix = f"learning-brief.outcomes[{outcome_id}]"
        for key in ("statement", "mastery_evidence"):
            _require(isinstance(outcome.get(key), str) and bool(outcome.get(key)), errors,
                     f"{prefix}.{key}: required")
        _require(outcome.get("priority") in PRIORITY_FACTOR, errors, f"{prefix}.priority: invalid")
        has_must = has_must or outcome.get("priority") == "must"
        _require(isinstance(outcome.get("weight"), int) and 1 <= outcome.get("weight", 0) <= 5,
                 errors, f"{prefix}.weight: expected integer 1..5")
        _require(isinstance(outcome.get("required_depth"), int)
                 and 1 <= outcome.get("required_depth", 0) <= 4,
                 errors, f"{prefix}.required_depth: expected integer 1..4")
    _require(has_must, errors, "learning-brief.outcomes: at least one must outcome required")

    features = _id_map(brief.get("resource_requirements", []), errors,
                       "learning-brief.resource_requirements")
    for feature_id, feature in features.items():
        prefix = f"learning-brief.resource_requirements[{feature_id}]"
        _require(isinstance(feature.get("description"), str) and bool(feature.get("description")),
                 errors, f"{prefix}.description: required")
        _require(feature.get("priority") in PRIORITY_FACTOR, errors, f"{prefix}.priority: invalid")
        _require(isinstance(feature.get("weight"), int) and 1 <= feature.get("weight", 0) <= 5,
                 errors, f"{prefix}.weight: expected integer 1..5")

    learner = _obj(brief.get("learner"), errors, "learning-brief.learner")
    _require(learner.get("baseline_confidence") in CONFIDENCE_VALUE, errors,
             "learning-brief.learner.baseline_confidence: invalid")
    for key in ("known_topics", "gaps", "baseline_evidence", "languages"):
        _require(isinstance(learner.get(key), list)
                 and all(isinstance(item, str) for item in learner.get(key, [])),
                 errors, f"learning-brief.learner.{key}: expected string array")
    _require(bool(learner.get("languages")), errors,
             "learning-brief.learner.languages: at least one language required")

    time = _obj(brief.get("time"), errors, "learning-brief.time")
    _require(_is_number(time.get("total_hours")) and time.get("total_hours", 0) > 0,
             errors, "learning-brief.time.total_hours: expected positive number")
    if time.get("hours_per_week") is not None:
        _require(_is_number(time.get("hours_per_week")) and time.get("hours_per_week", 0) > 0,
                 errors, "learning-brief.time.hours_per_week: expected positive number or null")
    if time.get("session_minutes") is not None:
        _require(_is_number(time.get("session_minutes")) and time.get("session_minutes", 0) > 0,
                 errors, "learning-brief.time.session_minutes: expected positive number or null")

    constraints = _obj(brief.get("constraints"), errors, "learning-brief.constraints")
    for key in ("allowed_languages", "blocked_formats", "accessibility_needs",
                "device_limits", "available_tools"):
        _require(isinstance(constraints.get(key), list)
                 and all(isinstance(item, str) for item in constraints.get(key, [])),
                 errors, f"learning-brief.constraints.{key}: expected string array")
    _require(bool(constraints.get("allowed_languages")), errors,
             "learning-brief.constraints.allowed_languages: at least one language required")
    _require(constraints.get("max_cost") is None or
             (_is_number(constraints.get("max_cost")) and constraints.get("max_cost", -1) >= 0),
             errors, "learning-brief.constraints.max_cost: expected nonnegative number or null")
    _require(isinstance(constraints.get("offline_required"), bool), errors,
             "learning-brief.constraints.offline_required: expected boolean")
    _require(constraints.get("freshness") in {"standard", "fast_moving"}, errors,
             "learning-brief.constraints.freshness: invalid")

    preferences = _obj(brief.get("preferences"), errors, "learning-brief.preferences")
    _require(isinstance(preferences.get("format_rank"), list)
             and all(isinstance(item, str) for item in preferences.get("format_rank", [])),
             errors, "learning-brief.preferences.format_rank: expected string array")
    _require(brief.get("risk_level") in {"low", "medium", "high"}, errors,
             "learning-brief.risk_level: invalid")
    _require(brief.get("downstream_mode") in DOWNSTREAM_WEIGHTS, errors,
             "learning-brief.downstream_mode: invalid")
    _require(isinstance(brief.get("user_statements"), list)
             and all(isinstance(item, str) for item in brief.get("user_statements", [])),
             errors, "learning-brief.user_statements: expected string array")

    assumptions = _id_map(brief.get("assumptions", []), errors, "learning-brief.assumptions")
    for assumption_id, assumption in assumptions.items():
        prefix = f"learning-brief.assumptions[{assumption_id}]"
        _require(assumption.get("status") in {"proposed", "accepted"}, errors,
                 f"{prefix}.status: invalid")
        for key in ("statement", "reason"):
            _require(isinstance(assumption.get(key), str) and bool(assumption.get(key)), errors,
                     f"{prefix}.{key}: required")
    unknowns = _id_map(brief.get("unknowns", []), errors, "learning-brief.unknowns")
    for unknown_id, unknown in unknowns.items():
        prefix = f"learning-brief.unknowns[{unknown_id}]"
        _require(isinstance(unknown.get("question"), str) and bool(unknown.get("question")),
                 errors, f"{prefix}.question: required")
        _require(isinstance(unknown.get("blocking"), bool), errors, f"{prefix}.blocking: expected boolean")
    return outcomes, features


def _validate_target_map(
    target: dict[str, Any], outcomes: dict[str, Any], errors: list[str]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    _require(target.get("schema_version") == "target-map.v2", errors,
             "target-map.schema_version: expected target-map.v2")
    _require(target.get("map_status") in {"provisional", "frozen"}, errors,
             "target-map.map_status: invalid")
    if target.get("map_status") == "frozen":
        _require(_valid_datetime(target.get("frozen_at")), errors,
                 "target-map.frozen_at: valid date-time required when frozen")
    _require(isinstance(target.get("revision_notes"), list)
             and all(isinstance(item, str) for item in target.get("revision_notes", [])),
             errors, "target-map.revision_notes: expected string array")

    nodes = _id_map(target.get("nodes"), errors, "target-map.nodes")
    _require(bool(nodes), errors, "target-map.nodes: at least one node required")
    mapped = {outcome_id: 0 for outcome_id in outcomes}
    for node_id, node in nodes.items():
        prefix = f"target-map.nodes[{node_id}]"
        _require(isinstance(node.get("label"), str) and bool(node.get("label")), errors,
                 f"{prefix}.label: required")
        _require(node.get("kind") in {"outcome", "prerequisite", "concept"}, errors,
                 f"{prefix}.kind: invalid")
        _require(node.get("learner_status") in {"mastered", "partial", "gap", "unknown"}, errors,
                 f"{prefix}.learner_status: invalid")
        _require(node.get("importance") in {"critical", "supporting", "enrichment"}, errors,
                 f"{prefix}.importance: invalid")
        if node.get("kind") == "outcome":
            outcome_id = node.get("outcome_id")
            _require(outcome_id in outcomes, errors, f"{prefix}.outcome_id: unknown {outcome_id!r}")
            if outcome_id in mapped:
                mapped[outcome_id] += 1
    for outcome_id, count in mapped.items():
        _require(count == 1, errors,
                 f"target-map.nodes: outcome {outcome_id!r} must appear exactly once (found {count})")

    edges = _array(target.get("edges"), errors, "target-map.edges")
    adjacency: dict[str, list[str]] = {node_id: [] for node_id in nodes}
    indegree = {node_id: 0 for node_id in nodes}
    seen_edges: set[tuple[str, str]] = set()
    valid_edges: list[dict[str, Any]] = []
    for index, raw in enumerate(edges):
        edge = _obj(raw, errors, f"target-map.edges[{index}]")
        source, destination = edge.get("from"), edge.get("to")
        _require(edge.get("relation") == "requires", errors,
                 f"target-map.edges[{index}].relation: expected requires")
        _require(source in nodes, errors, f"target-map.edges[{index}].from: unknown {source!r}")
        _require(destination in nodes, errors, f"target-map.edges[{index}].to: unknown {destination!r}")
        _require(source != destination, errors, f"target-map.edges[{index}]: self edge")
        _require(edge.get("confidence") in CONFIDENCE_VALUE, errors,
                 f"target-map.edges[{index}].confidence: invalid")
        _require(edge.get("basis") in {"user_evidence", "source_consensus", "domain_standard", "model_hypothesis"},
                 errors, f"target-map.edges[{index}].basis: invalid")
        _require(isinstance(edge.get("evidence_refs"), list)
                 and all(isinstance(item, str) for item in edge.get("evidence_refs", [])),
                 errors, f"target-map.edges[{index}].evidence_refs: expected string array")
        if source in nodes and destination in nodes and source != destination:
            _require((source, destination) not in seen_edges, errors,
                     f"target-map.edges[{index}]: duplicate edge {source!r}->{destination!r}")
            seen_edges.add((source, destination))
            adjacency[source].append(destination)
            indegree[destination] += 1
            valid_edges.append(edge)
    queue = sorted(node_id for node_id, degree in indegree.items() if degree == 0)
    visited = 0
    while queue:
        current = queue.pop(0)
        visited += 1
        for destination in sorted(adjacency[current]):
            indegree[destination] -= 1
            if indegree[destination] == 0:
                queue.append(destination)
                queue.sort()
    _require(visited == len(nodes), errors, "target-map: requires graph must be acyclic")
    return nodes, valid_edges


def _verify_refs(
    refs: Any,
    candidate_id: str,
    evidence: dict[str, dict[str, Any]],
    errors: list[str],
    path: str,
    required: bool = True,
) -> list[str]:
    if not isinstance(refs, list) or not all(isinstance(ref, str) and ref for ref in refs):
        errors.append(f"{path}: expected evidence ID array")
        return []
    if required and not refs:
        errors.append(f"{path}: at least one evidence reference required")
    for ref in refs:
        if ref not in evidence:
            errors.append(f"{path}: unknown evidence {ref!r}")
        elif evidence[ref].get("candidate_id") != candidate_id:
            errors.append(
                f"{path}: evidence {ref!r} belongs to {evidence[ref].get('candidate_id')!r}"
            )
    return refs


def _validate_judgment(
    raw: Any,
    candidate_id: str,
    evidence: dict[str, dict[str, Any]],
    errors: list[str],
    path: str,
) -> dict[str, Any]:
    item = _obj(raw, errors, path)
    _require(isinstance(item.get("score"), int) and 0 <= item.get("score", -1) <= 4,
             errors, f"{path}.score: expected integer 0..4")
    _require(item.get("confidence") in CONFIDENCE_VALUE, errors, f"{path}.confidence: invalid")
    _require(isinstance(item.get("rationale"), str) and bool(item.get("rationale")),
             errors, f"{path}.rationale: required")
    _verify_refs(item.get("evidence_refs"), candidate_id, evidence, errors,
                 f"{path}.evidence_refs")
    return item


def _validate_gate(
    raw: Any,
    candidate_id: str,
    evidence: dict[str, dict[str, Any]],
    errors: list[str],
    path: str,
    expected_types: set[str],
) -> dict[str, Any]:
    item = _obj(raw, errors, path)
    _require(isinstance(item.get("value"), bool), errors, f"{path}.value: expected boolean")
    _require(isinstance(item.get("rationale"), str) and bool(item.get("rationale")),
             errors, f"{path}.rationale: required")
    refs = _verify_refs(item.get("evidence_refs"), candidate_id, evidence, errors,
                        f"{path}.evidence_refs")
    types = {evidence.get(ref, {}).get("evidence_type") for ref in refs}
    _require(bool(types.intersection(expected_types)), errors,
             f"{path}: evidence must include one of {sorted(expected_types)!r}")
    return item


def _validate_research(
    research: dict[str, Any],
    outcomes: dict[str, Any],
    features: dict[str, Any],
    nodes: dict[str, Any],
    edges: list[dict[str, Any]],
    errors: list[str],
) -> tuple[
    dict[str, dict[str, Any]],
    dict[str, dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    _require(research.get("schema_version") == "research-catalog.v2", errors,
             "research-catalog.schema_version: expected research-catalog.v2")
    _require(research.get("search_status") in {"complete", "incomplete"}, errors,
             "research-catalog.search_status: invalid")
    _require(research.get("landscape_exception") is None
             or isinstance(research.get("landscape_exception"), str), errors,
             "research-catalog.landscape_exception: expected string or null")

    raw_evidence = _id_map(research.get("evidence"), errors, "research-catalog.evidence")
    for evidence_id, record in raw_evidence.items():
        prefix = f"research-catalog.evidence[{evidence_id}]"
        _require(isinstance(record.get("candidate_id"), str) and bool(record.get("candidate_id")),
                 errors, f"{prefix}.candidate_id: required")
        _require(_valid_uri(record.get("url")), errors, f"{prefix}.url: valid URI required")
        for key in ("locator", "observed_claim"):
            _require(isinstance(record.get(key), str) and bool(record.get(key)), errors,
                     f"{prefix}.{key}: required")
        _require(record.get("evidence_type") in EVIDENCE_TYPES, errors,
                 f"{prefix}.evidence_type: invalid or prohibited")
        _require(record.get("independence") in {"creator", "independent", "community"},
                 errors, f"{prefix}.independence: invalid")
        _require(_valid_datetime(record.get("observed_at")), errors,
                 f"{prefix}.observed_at: valid date-time required")
        if "excerpt" in record:
            _require(isinstance(record.get("excerpt"), str), errors, f"{prefix}.excerpt: expected string")

    candidates = _id_map(research.get("candidates"), errors, "research-catalog.candidates")
    _require(bool(candidates), errors, "research-catalog.candidates: at least one candidate required")
    for candidate_id, candidate in candidates.items():
        prefix = f"research-catalog.candidates[{candidate_id}]"
        for key in ("title", "canonical_url", "resource_type", "ecosystem", "route_summary"):
            _require(isinstance(candidate.get(key), str) and bool(candidate.get(key)),
                     errors, f"{prefix}.{key}: required")
        _require(_valid_uri(candidate.get("canonical_url")), errors,
                 f"{prefix}.canonical_url: valid URI required")
        for key in ("creators", "languages", "support_roles", "accessibility_features",
                    "compatible_devices", "required_tools"):
            _require(isinstance(candidate.get(key), list)
                     and all(isinstance(item, str) for item in candidate.get(key, [])),
                     errors, f"{prefix}.{key}: expected string array")
        _require(bool(candidate.get("languages")), errors, f"{prefix}.languages: nonempty required")
        _require(set(candidate.get("support_roles", [])).issubset(
            {"spine", "prerequisite_bridge", "practice", "outcome_gap", "lab_project",
             "visual_explanation", "reference_authority"}), errors,
            f"{prefix}.support_roles: invalid role")

        access = _obj(candidate.get("access"), errors, f"{prefix}.access")
        _require(access.get("learner_access") in {"verified", "unverified", "blocked"},
                 errors, f"{prefix}.access.learner_access: invalid")
        _require(access.get("audit_access") in {"verified", "unverified", "blocked"},
                 errors, f"{prefix}.access.audit_access: invalid")
        _require(access.get("price") is None
                 or (_is_number(access.get("price")) and access.get("price", -1) >= 0),
                 errors, f"{prefix}.access.price: nonnegative number or null required")
        _require(isinstance(access.get("offline"), bool), errors,
                 f"{prefix}.access.offline: expected boolean")
        _require(isinstance(access.get("available_regions"), list)
                 and all(isinstance(item, str) for item in access.get("available_regions", [])),
                 errors, f"{prefix}.access.available_regions: expected string array")

        license_data = _obj(candidate.get("license"), errors, f"{prefix}.license")
        _require(license_data.get("adaptation") in {"allowed", "restricted", "prohibited", "unknown"},
                 errors, f"{prefix}.license.adaptation: invalid")
        _require(license_data.get("url") is None or _valid_uri(license_data.get("url")), errors,
                 f"{prefix}.license.url: URI or null required")

        provenance = _obj(candidate.get("provenance"), errors, f"{prefix}.provenance")
        _validate_gate(provenance.get("identity_verified"), candidate_id, raw_evidence,
                       errors, f"{prefix}.provenance.identity_verified",
                       {"canonical_identity"})
        _require(isinstance(provenance.get("official_or_primary"), bool), errors,
                 f"{prefix}.provenance.official_or_primary: expected boolean")

        gates = _obj(candidate.get("gates"), errors, f"{prefix}.gates")
        gate_types = {
            "reachable": {"access_check"},
            "inspectable": {"direct_instruction", "assessment_sample"},
            "hard_constraints_met": {"access_check", "creator_metadata"},
            "no_known_critical_errors": {"maintenance_errata", "direct_instruction", "independent_expert"},
        }
        for gate_name, expected_types in gate_types.items():
            _validate_gate(gates.get(gate_name), candidate_id, raw_evidence, errors,
                           f"{prefix}.gates.{gate_name}", expected_types)

        route_units = _array(candidate.get("route_units"), errors, f"{prefix}.route_units")
        _require(bool(route_units), errors, f"{prefix}.route_units: at least one unit required")
        route_ids: set[str] = set()
        for index, raw in enumerate(route_units):
            unit = _obj(raw, errors, f"{prefix}.route_units[{index}]")
            unit_id = unit.get("id")
            _require(isinstance(unit_id, str) and bool(unit_id), errors,
                     f"{prefix}.route_units[{index}].id: required")
            if isinstance(unit_id, str):
                _require(unit_id not in route_ids, errors, f"{prefix}.route_units: duplicate {unit_id!r}")
                route_ids.add(unit_id)
            _require(isinstance(unit.get("title"), str) and bool(unit.get("title")), errors,
                     f"{prefix}.route_units[{index}].title: required")
            _require(_is_number(unit.get("content_hours")) and unit.get("content_hours", -1) >= 0,
                     errors, f"{prefix}.route_units[{index}].content_hours: nonnegative required")
            _require(_is_number(unit.get("practice_hours")) and unit.get("practice_hours", -1) >= 0,
                     errors, f"{prefix}.route_units[{index}].practice_hours: nonnegative required")
            _require(unit.get("confidence") in CONFIDENCE_VALUE, errors,
                     f"{prefix}.route_units[{index}].confidence: invalid")
            _require(isinstance(unit.get("required"), bool), errors,
                     f"{prefix}.route_units[{index}].required: expected boolean")
            refs = _verify_refs(unit.get("evidence_refs"), candidate_id, raw_evidence, errors,
                                f"{prefix}.route_units[{index}].evidence_refs")
            types = {raw_evidence.get(ref, {}).get("evidence_type") for ref in refs}
            _require("duration_basis" in types, errors,
                     f"{prefix}.route_units[{index}]: duration_basis evidence required")
        _require(any(unit.get("required") for unit in route_units if isinstance(unit, dict)),
                 errors, f"{prefix}.route_units: at least one required unit required")
        supplement = _obj(candidate.get("supplement"), errors, f"{prefix}.supplement")
        _require(_is_number(supplement.get("hours")) and supplement.get("hours", -1) >= 0,
                 errors, f"{prefix}.supplement.hours: nonnegative required")
        _require(supplement.get("primary_job") in {
            "prerequisite_bridge", "omitted_outcome", "practice_feedback", "lab_project",
            "visual_explanation", "reference_authority", "none",
        }, errors, f"{prefix}.supplement.primary_job: invalid")
        _verify_refs(supplement.get("evidence_refs"), candidate_id, raw_evidence, errors,
                     f"{prefix}.supplement.evidence_refs", required=supplement.get("hours", 0) > 0)
        supplement_route_ids = supplement.get("route_unit_ids")
        _require(isinstance(supplement_route_ids, list)
                 and all(item in route_ids for item in supplement_route_ids), errors,
                 f"{prefix}.supplement.route_unit_ids: expected known route-unit IDs")
        if supplement.get("hours", 0) > 0 and isinstance(supplement_route_ids, list):
            _require(bool(supplement_route_ids), errors,
                     f"{prefix}.supplement.route_unit_ids: nonempty when hours > 0")
            supplement_sum = sum(
                float(unit.get("content_hours", 0)) + float(unit.get("practice_hours", 0))
                for unit in route_units if unit.get("id") in supplement_route_ids
            )
            _require(abs(supplement_sum - float(supplement["hours"])) <= 1e-6, errors,
                     f"{prefix}.supplement.hours: must equal selected route-unit hours")

        coverage_seen: set[str] = set()
        for index, raw in enumerate(_array(candidate.get("outcome_coverage"), errors,
                                           f"{prefix}.outcome_coverage")):
            item = _obj(raw, errors, f"{prefix}.outcome_coverage[{index}]")
            outcome_id = item.get("outcome_id")
            _require(outcome_id in outcomes, errors,
                     f"{prefix}.outcome_coverage[{index}].outcome_id: unknown {outcome_id!r}")
            _require(outcome_id not in coverage_seen, errors,
                     f"{prefix}.outcome_coverage: duplicate {outcome_id!r}")
            if isinstance(outcome_id, str):
                coverage_seen.add(outcome_id)
            _require(isinstance(item.get("depth"), int) and 0 <= item.get("depth", -1) <= 4,
                     errors, f"{prefix}.outcome_coverage[{index}].depth: expected 0..4")
            _require(item.get("confidence") in CONFIDENCE_VALUE, errors,
                     f"{prefix}.outcome_coverage[{index}].confidence: invalid")
            _require(isinstance(item.get("rationale"), str) and bool(item.get("rationale")), errors,
                     f"{prefix}.outcome_coverage[{index}].rationale: required")
            _verify_refs(item.get("evidence_refs"), candidate_id, raw_evidence, errors,
                         f"{prefix}.outcome_coverage[{index}].evidence_refs")
            _require(isinstance(item.get("route_unit_ids"), list)
                     and bool(item.get("route_unit_ids"))
                     and all(unit_id in route_ids for unit_id in item.get("route_unit_ids", [])),
                     errors, f"{prefix}.outcome_coverage[{index}].route_unit_ids: known nonempty IDs required")

        prereq_seen: set[str] = set()
        for index, raw in enumerate(_array(candidate.get("prerequisite_support", []), errors,
                                           f"{prefix}.prerequisite_support")):
            item = _obj(raw, errors, f"{prefix}.prerequisite_support[{index}]")
            node_id = item.get("node_id")
            _require(node_id in nodes and nodes.get(node_id, {}).get("kind") != "outcome", errors,
                     f"{prefix}.prerequisite_support[{index}].node_id: unknown {node_id!r}")
            _require(node_id not in prereq_seen, errors,
                     f"{prefix}.prerequisite_support: duplicate {node_id!r}")
            if isinstance(node_id, str):
                prereq_seen.add(node_id)
            _require(item.get("status") in {"covered", "partial", "missing", "unknown"},
                     errors, f"{prefix}.prerequisite_support[{index}].status: invalid")
            _require(item.get("confidence") in CONFIDENCE_VALUE, errors,
                     f"{prefix}.prerequisite_support[{index}].confidence: invalid")
            _require(isinstance(item.get("rationale"), str) and bool(item.get("rationale")), errors,
                     f"{prefix}.prerequisite_support[{index}].rationale: required")
            _verify_refs(item.get("evidence_refs"), candidate_id, raw_evidence, errors,
                         f"{prefix}.prerequisite_support[{index}].evidence_refs")
            _require(isinstance(item.get("route_unit_ids"), list)
                     and bool(item.get("route_unit_ids"))
                     and all(unit_id in route_ids for unit_id in item.get("route_unit_ids", [])),
                     errors, f"{prefix}.prerequisite_support[{index}].route_unit_ids: known nonempty IDs required")

        feature_seen: set[str] = set()
        for index, raw in enumerate(_array(candidate.get("feature_support", []), errors,
                                           f"{prefix}.feature_support")):
            item = _obj(raw, errors, f"{prefix}.feature_support[{index}]")
            feature_id = item.get("feature_id")
            _require(feature_id in features, errors,
                     f"{prefix}.feature_support[{index}].feature_id: unknown {feature_id!r}")
            _require(feature_id not in feature_seen, errors,
                     f"{prefix}.feature_support: duplicate {feature_id!r}")
            if isinstance(feature_id, str):
                feature_seen.add(feature_id)
            _require(item.get("status") in {"full", "partial", "none", "unknown"}, errors,
                     f"{prefix}.feature_support[{index}].status: invalid")
            _require(item.get("confidence") in CONFIDENCE_VALUE, errors,
                     f"{prefix}.feature_support[{index}].confidence: invalid")
            _require(isinstance(item.get("rationale"), str) and bool(item.get("rationale")), errors,
                     f"{prefix}.feature_support[{index}].rationale: required")
            _verify_refs(item.get("evidence_refs"), candidate_id, raw_evidence, errors,
                         f"{prefix}.feature_support[{index}].evidence_refs")
            _require(isinstance(item.get("route_unit_ids"), list)
                     and bool(item.get("route_unit_ids"))
                     and all(unit_id in route_ids for unit_id in item.get("route_unit_ids", [])),
                     errors, f"{prefix}.feature_support[{index}].route_unit_ids: known nonempty IDs required")

        criteria = _obj(candidate.get("criteria"), errors, f"{prefix}.criteria")
        for key in SEMANTIC_CRITERIA:
            _validate_judgment(criteria.get(key), candidate_id, raw_evidence, errors,
                               f"{prefix}.criteria.{key}")
        downstream = _obj(candidate.get("downstream"), errors, f"{prefix}.downstream")
        for key in DOWNSTREAM_KEYS:
            _validate_judgment(downstream.get(key), candidate_id, raw_evidence, errors,
                               f"{prefix}.downstream.{key}")

        risks = _id_map(candidate.get("risks", []), errors, f"{prefix}.risks")
        for risk_id, risk in risks.items():
            risk_prefix = f"{prefix}.risks[{risk_id}]"
            _require(risk.get("severity") in RISK_PENALTY, errors, f"{risk_prefix}.severity: invalid")
            _require(isinstance(risk.get("resolved"), bool), errors,
                     f"{risk_prefix}.resolved: expected boolean")
            _require(isinstance(risk.get("description"), str) and bool(risk.get("description")),
                     errors, f"{risk_prefix}.description: required")
            _verify_refs(risk.get("evidence_refs"), candidate_id, raw_evidence, errors,
                         f"{risk_prefix}.evidence_refs")
        weakness = _obj(candidate.get("material_weakness"), errors, f"{prefix}.material_weakness")
        _require(isinstance(weakness.get("description"), str) and bool(weakness.get("description")),
                 errors, f"{prefix}.material_weakness.description: required")
        _verify_refs(weakness.get("evidence_refs"), candidate_id, raw_evidence, errors,
                     f"{prefix}.material_weakness.evidence_refs")

    for evidence_id, record in raw_evidence.items():
        _require(record.get("candidate_id") in candidates, errors,
                 f"research-catalog.evidence[{evidence_id}].candidate_id: unknown candidate")

    queries = _array(research.get("queries"), errors, "research-catalog.queries")
    _require(bool(queries), errors, "research-catalog.queries: at least one query required")
    query_ids: set[str] = set()
    valid_target_ids = set(outcomes) | set(nodes)
    for index, raw in enumerate(queries):
        query = _obj(raw, errors, f"research-catalog.queries[{index}]")
        query_id = query.get("id")
        _require(isinstance(query_id, str) and bool(query_id), errors,
                 f"research-catalog.queries[{index}].id: required")
        if isinstance(query_id, str):
            _require(query_id not in query_ids, errors,
                     f"research-catalog.queries: duplicate id {query_id!r}")
            query_ids.add(query_id)
        for key in ("query", "ecosystem"):
            _require(isinstance(query.get(key), str) and bool(query.get(key)), errors,
                     f"research-catalog.queries[{index}].{key}: required")
        _require(query.get("family") in QUERY_FAMILIES, errors,
                 f"research-catalog.queries[{index}].family: invalid")
        _require(_valid_datetime(query.get("executed_at")), errors,
                 f"research-catalog.queries[{index}].executed_at: valid date-time required")
        _require(isinstance(query.get("target_ids"), list)
                 and all(item in valid_target_ids for item in query.get("target_ids", [])),
                 errors, f"research-catalog.queries[{index}].target_ids: unknown target")
        _require(isinstance(query.get("selected_candidate_ids"), list)
                 and all(item in candidates for item in query.get("selected_candidate_ids", [])),
                 errors, f"research-catalog.queries[{index}].selected_candidate_ids: unknown candidate")

    blocking_gaps = _array(research.get("blocking_gaps", []), errors,
                           "research-catalog.blocking_gaps")
    gap_ids: set[str] = set()
    for index, raw in enumerate(blocking_gaps):
        gap = _obj(raw, errors, f"research-catalog.blocking_gaps[{index}]")
        gap_id = gap.get("id")
        _require(isinstance(gap_id, str) and bool(gap_id), errors,
                 f"research-catalog.blocking_gaps[{index}].id: required")
        if isinstance(gap_id, str):
            _require(gap_id not in gap_ids, errors, f"research-catalog.blocking_gaps: duplicate {gap_id!r}")
            gap_ids.add(gap_id)
        _require(isinstance(gap.get("description"), str) and bool(gap.get("description")), errors,
                 f"research-catalog.blocking_gaps[{index}].description: required")
        _require(isinstance(gap.get("resolved"), bool), errors,
                 f"research-catalog.blocking_gaps[{index}].resolved: expected boolean")
        _require(isinstance(gap.get("target_ids"), list)
                 and all(item in valid_target_ids for item in gap.get("target_ids", [])),
                 errors, f"research-catalog.blocking_gaps[{index}].target_ids: unknown target")

    for index, edge in enumerate(edges):
        for ref in edge.get("evidence_refs", []):
            _require(ref in raw_evidence, errors,
                     f"target-map.edges[{index}].evidence_refs: unknown evidence {ref!r}")
    return candidates, raw_evidence, queries, blocking_gaps


def validate_inputs(data: dict[str, dict[str, Any]]) -> dict[str, Any]:
    errors: list[str] = []
    brief = data["learning-brief.json"]
    request_id = brief.get("request_id")
    for name, artifact in data.items():
        _require(artifact.get("request_id") == request_id, errors,
                 f"{name}.request_id: expected {request_id!r}")
    outcomes, features = _validate_brief(brief, errors)
    nodes, edges = _validate_target_map(data["target-map.json"], outcomes, errors)
    candidates, evidence, queries, blocking_gaps = _validate_research(
        data["research-catalog.json"], outcomes, features, nodes, edges, errors
    )
    if errors:
        raise ValidationError(errors)
    return {
        "brief": brief,
        "target": data["target-map.json"],
        "research": data["research-catalog.json"],
        "outcomes": outcomes,
        "features": features,
        "nodes": nodes,
        "edges": edges,
        "candidates": candidates,
        "evidence": evidence,
        "queries": queries,
        "blocking_gaps": blocking_gaps,
    }


def load_inputs(run_dir: Path) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    data = {name: load_json(run_dir / name) for name in INPUT_FILES}
    return data, validate_inputs(data)


def _evidence_cap(
    refs: list[str],
    evidence: dict[str, dict[str, Any]],
    context: str,
) -> str:
    records = [evidence[ref] for ref in refs if ref in evidence]
    types = {item.get("evidence_type") for item in records}
    distinct_locators = {(item.get("url"), item.get("locator")) for item in records}
    independent_urls = {
        item.get("url") for item in records if item.get("independence") == "independent"
    }
    has_direct = bool(types.intersection(DIRECT_TYPES))
    generic_high = has_direct and (len(distinct_locators) >= 2 or bool(independent_urls))
    generic_medium = has_direct or len(independent_urls) >= 2

    high = generic_high
    medium = generic_medium
    if context == "outcome":
        high = {"direct_instruction", "assessment_sample"}.issubset(types)
        medium = "direct_instruction" in types or "assessment_sample" in types
    elif context == "prerequisite":
        high = "direct_instruction" in types and (
            "syllabus_toc" in types or "assessment_sample" in types
        )
        medium = "direct_instruction" in types or "syllabus_toc" in types
    elif context == "feature":
        high = "assessment_sample" in types and len(distinct_locators) >= 2
        medium = bool(types.intersection({"assessment_sample", "direct_instruction"}))
    elif context == "route_duration":
        high = "duration_basis" in types and len(distinct_locators) >= 2
        medium = "duration_basis" in types
    elif context == "learner_fit":
        high = {"syllabus_toc", "direct_instruction"}.issubset(types) and len(distinct_locators) >= 2
        medium = bool(types.intersection({"syllabus_toc", "direct_instruction"}))
    elif context == "instructional_coherence":
        high = {"syllabus_toc", "direct_instruction"}.issubset(types) and len(distinct_locators) >= 2
        medium = bool(types.intersection({"syllabus_toc", "direct_instruction"}))
    elif context == "practice_feedback":
        high = {"assessment_sample", "direct_instruction"}.issubset(types)
        medium = "assessment_sample" in types
    elif context == "authority_accuracy":
        high = "direct_instruction" in types and bool(
            types.intersection({"maintenance_errata", "independent_expert", "outcome_data"})
        )
        medium = bool(types.intersection({"direct_instruction", "independent_expert"}))
    elif context == "usability_access":
        high = "access_check" in types and len(distinct_locators) >= 2
        medium = "access_check" in types
    elif context == "currency_maintenance":
        high = "maintenance_errata" in types and bool(
            types.intersection({"canonical_identity", "creator_metadata", "independent_expert"})
        )
        medium = "maintenance_errata" in types or "creator_metadata" in types
    elif context == "community_fit":
        high = "outcome_data" in types and "community_discussion" in types
        medium = "community_discussion" in types or "outcome_data" in types
    elif context == "modality_fit":
        high = "direct_instruction" in types and len(distinct_locators) >= 2
        medium = "direct_instruction" in types or "access_check" in types
    elif context == "spine_fit":
        high = {"syllabus_toc", "direct_instruction", "assessment_sample"}.issubset(types)
        medium = {"syllabus_toc", "direct_instruction"}.issubset(types)
    elif context == "audit_fit":
        high = "direct_instruction" in types and len(distinct_locators) >= 2
        medium = bool(types.intersection({"syllabus_toc", "direct_instruction"}))
    elif context == "adaptation_fit":
        high = "license" in types and len(distinct_locators) >= 2
        medium = "license" in types

    return "high" if high else "medium" if medium else "low"


def _used_confidence(
    declared: str,
    refs: list[str],
    evidence: dict[str, dict[str, Any]],
    context: str,
) -> tuple[str, str, bool]:
    cap = _evidence_cap(refs, evidence, context)
    used = min((declared, cap), key=lambda item: CONFIDENCE_ORDER[item])
    return used, cap, used != declared


def _support_maps(candidate: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    outcomes = {item["outcome_id"]: item for item in candidate.get("outcome_coverage", [])}
    prereqs = {item["node_id"]: item for item in candidate.get("prerequisite_support", [])}
    features = {item["feature_id"]: item for item in candidate.get("feature_support", [])}
    return outcomes, prereqs, features


def _route_hours(candidate: dict[str, Any]) -> float:
    return sum(
        float(unit.get("content_hours", 0)) + float(unit.get("practice_hours", 0))
        for unit in candidate.get("route_units", []) if unit.get("required")
    )


def _route_confidence(candidate: dict[str, Any], ctx: dict[str, Any]) -> tuple[float, list[dict[str, Any]]]:
    details: list[dict[str, Any]] = []
    values: list[float] = []
    for unit in candidate.get("route_units", []):
        if not unit.get("required"):
            continue
        used, cap, capped = _used_confidence(
            unit["confidence"], unit.get("evidence_refs", []), ctx["evidence"], "route_duration"
        )
        values.append(CONFIDENCE_VALUE[used])
        details.append({
            "unit_id": unit["id"],
            "declared_confidence": unit["confidence"],
            "evidence_cap": cap,
            "used_confidence": used,
            "capped": capped,
        })
    return (min(values) if values else 0.0), details


def _constraint_failures(candidate: dict[str, Any], brief: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    constraints = brief["constraints"]
    access = candidate["access"]
    if access.get("learner_access") != "verified":
        failures.append("learner_access_not_verified")
    if access.get("audit_access") != "verified":
        failures.append("audit_access_not_verified")
    if not set(constraints.get("allowed_languages", [])).intersection(candidate.get("languages", [])):
        failures.append("language_constraint_failed")
    max_cost = constraints.get("max_cost")
    if max_cost is not None:
        if access.get("price") is None:
            failures.append("cost_unknown_under_budget")
        elif access["price"] > max_cost:
            failures.append("budget_constraint_failed")
    region = constraints.get("region")
    regions = access.get("available_regions", [])
    if region and regions and region not in regions:
        failures.append("region_constraint_failed")
    if constraints.get("offline_required") and not access.get("offline"):
        failures.append("offline_constraint_failed")
    if candidate.get("resource_type") in constraints.get("blocked_formats", []):
        failures.append("blocked_format")
    missing_accessibility = sorted(
        set(constraints.get("accessibility_needs", []))
        - set(candidate.get("accessibility_features", []))
    )
    if missing_accessibility:
        failures.append("missing_accessibility:" + ",".join(missing_accessibility))
    device_limits = set(constraints.get("device_limits", []))
    compatible = set(candidate.get("compatible_devices", []))
    if device_limits and not device_limits.intersection(compatible):
        failures.append("device_constraint_failed")
    missing_tools = sorted(
        set(candidate.get("required_tools", [])) - set(constraints.get("available_tools", []))
    )
    if missing_tools:
        failures.append("unavailable_tools:" + ",".join(missing_tools))
    return failures


def _basic_failures(candidate: dict[str, Any], brief: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    if not candidate["provenance"]["identity_verified"]["value"]:
        failures.append("identity_not_verified")
    for gate_name in ("reachable", "inspectable", "hard_constraints_met", "no_known_critical_errors"):
        if not candidate["gates"][gate_name]["value"]:
            failures.append(f"gate:{gate_name}")
    failures.extend(_constraint_failures(candidate, brief))
    unresolved = [risk for risk in candidate.get("risks", []) if not risk.get("resolved")]
    if any(risk.get("severity") == "critical" for risk in unresolved):
        failures.append("unresolved_critical_risk")
    if _route_hours(candidate) <= 0:
        failures.append("route_duration_missing")
    return sorted(set(failures))


def _inspection_packet_failures(candidate: dict[str, Any], ctx: dict[str, Any]) -> list[str]:
    records = [
        item for item in ctx["evidence"].values()
        if item.get("candidate_id") == candidate["id"]
    ]
    types = {item.get("evidence_type") for item in records}
    direct_instruction_locations = {
        (item.get("url"), item.get("locator")) for item in records
        if item.get("evidence_type") == "direct_instruction"
    }
    failures: list[str] = []
    required_types = {
        "canonical_identity", "syllabus_toc", "assessment_sample",
        "access_check", "duration_basis",
    }
    for evidence_type in sorted(required_types - types):
        failures.append(f"inspection_missing:{evidence_type}")
    if len(direct_instruction_locations) < 2:
        failures.append("inspection_requires_two_instruction_locations")
    return failures


def compute_search_closure(ctx: dict[str, Any]) -> dict[str, Any]:
    queries = ctx["queries"]
    families = {item["family"] for item in queries}
    ecosystems = {item["ecosystem"] for item in queries}
    targeted = {target for item in queries for target in item.get("target_ids", [])}
    candidate_ecosystems = {item.get("ecosystem") for item in ctx["candidates"].values()}
    inspected_spines = []
    for candidate_id, candidate in ctx["candidates"].items():
        types = {
            record.get("evidence_type") for record in ctx["evidence"].values()
            if record.get("candidate_id") == candidate_id
        }
        if "spine" in candidate.get("support_roles", []) and "direct_instruction" in types:
            inspected_spines.append(candidate_id)
    must_ids = {
        outcome_id for outcome_id, outcome in ctx["outcomes"].items()
        if outcome.get("priority") == "must"
    }
    critical_ids = {
        node_id for node_id, node in ctx["nodes"].items()
        if node.get("kind") != "outcome"
        and node.get("importance") == "critical"
        and node.get("learner_status") in {"gap", "unknown"}
    }
    evidenced_must: set[str] = set()
    for candidate in ctx["candidates"].values():
        for item in candidate.get("outcome_coverage", []):
            if item.get("outcome_id") in must_ids and item.get("depth", 0) > 0 and item.get("evidence_refs"):
                evidenced_must.add(item["outcome_id"])
    unresolved_gaps = [item["id"] for item in ctx["blocking_gaps"] if not item.get("resolved")]
    landscape_exception = ctx["research"].get("landscape_exception")
    checks = {
        "spine_breadth": len(inspected_spines) >= 3 or bool(landscape_exception),
        "ecosystem_breadth": len(ecosystems) >= 3 or bool(landscape_exception),
        "candidate_diversity": len(candidate_ecosystems) >= 2 or bool(landscape_exception),
        "query_family_coverage": REQUIRED_QUERY_FAMILIES.issubset(families),
        "must_outcomes_targeted": must_ids.issubset(targeted),
        "critical_gaps_targeted": critical_ids.issubset(targeted),
        "must_outcomes_evidenced": must_ids.issubset(evidenced_must),
        "no_blocking_research_gaps": not unresolved_gaps,
        "declared_complete": ctx["research"].get("search_status") == "complete",
    }
    return {
        "complete": all(checks.values()),
        "checks": checks,
        "query_families": sorted(families),
        "query_ecosystems": sorted(ecosystems),
        "inspected_spine_ids": sorted(inspected_spines),
        "missing_query_families": sorted(REQUIRED_QUERY_FAMILIES - families),
        "untargeted_must_outcome_ids": sorted(must_ids - targeted),
        "untargeted_critical_node_ids": sorted(critical_ids - targeted),
        "unevidenced_must_outcome_ids": sorted(must_ids - evidenced_must),
        "unresolved_gap_ids": sorted(unresolved_gaps),
    }


def _time_raw_score(route_hours: float, total_hours: float) -> int:
    ratio = route_hours / total_hours
    if ratio <= 1.0:
        return 4
    if ratio <= 1.10:
        return 3
    if ratio <= 1.25:
        return 2
    if ratio <= 1.50:
        return 1
    return 0


def score_candidate(candidate: dict[str, Any], ctx: dict[str, Any], search: dict[str, Any]) -> dict[str, Any]:
    outcomes, features, nodes = ctx["outcomes"], ctx["features"], ctx["nodes"]
    outcome_map, prereq_map, feature_map = _support_maps(candidate)
    required_route_ids = {
        unit["id"] for unit in candidate.get("route_units", []) if unit.get("required")
    }
    outcome_details: list[dict[str, Any]] = []
    weighted_sum = 0.0
    weight_total = 0.0
    qualification_failures = _basic_failures(candidate, ctx["brief"])
    if "spine" in candidate.get("support_roles", []):
        qualification_failures.extend(_inspection_packet_failures(candidate, ctx))

    for outcome_id, outcome in outcomes.items():
        support = outcome_map.get(outcome_id, {})
        depth = int(support.get("depth", 0))
        refs = support.get("evidence_refs", [])
        declared = support.get("confidence", "low")
        used, cap, capped = _used_confidence(declared, refs, ctx["evidence"], "outcome")
        coefficient = CONFIDENCE_VALUE[used] if support else 0.0
        route_included = bool(required_route_ids.intersection(support.get("route_unit_ids", [])))
        depth_ratio = min(depth / float(outcome["required_depth"]), 1.0)
        effective_ratio = depth_ratio * coefficient if route_included else 0.0
        weight = float(outcome["weight"]) * PRIORITY_FACTOR[outcome["priority"]]
        weighted_sum += weight * effective_ratio
        weight_total += weight
        passed = depth >= outcome["required_depth"] and coefficient >= 0.80 and route_included
        if outcome["priority"] == "must" and not passed:
            qualification_failures.append(f"must_outcome:{outcome_id}")
        outcome_details.append({
            "outcome_id": outcome_id,
            "priority": outcome["priority"],
            "required_depth": outcome["required_depth"],
            "observed_depth": depth,
            "declared_confidence": declared if support else None,
            "evidence_cap": cap if support else None,
            "used_confidence": used if support else None,
            "confidence_capped": capped if support else False,
            "route_included": route_included,
            "route_unit_ids": support.get("route_unit_ids", []),
            "effective_ratio": round(effective_ratio, 6),
            "passed": passed,
            "evidence_refs": refs,
        })
    coverage = weighted_sum / weight_total if weight_total else 0.0
    if coverage < 0.85:
        qualification_failures.append("weighted_coverage_below_0.85")

    prereq_details: list[dict[str, Any]] = []
    for node_id, node in nodes.items():
        if node.get("kind") == "outcome" or node.get("learner_status") not in {"gap", "unknown"}:
            continue
        support = prereq_map.get(node_id, {})
        refs = support.get("evidence_refs", [])
        declared = support.get("confidence", "low")
        used, cap, capped = _used_confidence(declared, refs, ctx["evidence"], "prerequisite")
        coefficient = CONFIDENCE_VALUE[used] if support else 0.0
        route_included = bool(required_route_ids.intersection(support.get("route_unit_ids", [])))
        passed = support.get("status") == "covered" and coefficient >= 0.80 and route_included
        critical = node.get("importance") == "critical"
        if critical and not passed:
            qualification_failures.append(f"critical_prerequisite:{node_id}")
        prereq_details.append({
            "node_id": node_id,
            "importance": node.get("importance"),
            "status": support.get("status", "unknown"),
            "declared_confidence": declared if support else None,
            "evidence_cap": cap if support else None,
            "used_confidence": used if support else None,
            "confidence_capped": capped if support else False,
            "route_included": route_included,
            "route_unit_ids": support.get("route_unit_ids", []),
            "passed": passed,
            "evidence_refs": refs,
        })

    feature_details: list[dict[str, Any]] = []
    for feature_id, feature in features.items():
        support = feature_map.get(feature_id, {})
        refs = support.get("evidence_refs", [])
        declared = support.get("confidence", "low")
        used, cap, capped = _used_confidence(declared, refs, ctx["evidence"], "feature")
        coefficient = CONFIDENCE_VALUE[used] if support else 0.0
        route_included = bool(required_route_ids.intersection(support.get("route_unit_ids", [])))
        passed = support.get("status") == "full" and coefficient >= 0.80 and route_included
        if feature["priority"] == "must" and not passed:
            qualification_failures.append(f"must_feature:{feature_id}")
        feature_details.append({
            "feature_id": feature_id,
            "priority": feature["priority"],
            "status": support.get("status", "unknown"),
            "declared_confidence": declared if support else None,
            "evidence_cap": cap if support else None,
            "used_confidence": used if support else None,
            "confidence_capped": capped if support else False,
            "route_included": route_included,
            "route_unit_ids": support.get("route_unit_ids", []),
            "passed": passed,
            "evidence_refs": refs,
        })

    route_hours = _route_hours(candidate)
    route_confidence, route_confidence_details = _route_confidence(candidate, ctx)
    total_hours = float(ctx["brief"]["time"]["total_hours"])
    time_score = _time_raw_score(route_hours, total_hours)
    if route_hours > total_hours * 1.10:
        qualification_failures.append("route_exceeds_110_percent_time")
    if route_confidence < 0.80:
        qualification_failures.append("route_duration_confidence_below_medium")

    semantic_details: dict[str, dict[str, Any]] = {}
    components = {"outcome_coverage": coverage}
    for key in SEMANTIC_CRITERIA:
        judgment = candidate["criteria"][key]
        used, cap, capped = _used_confidence(
            judgment["confidence"], judgment["evidence_refs"], ctx["evidence"], key
        )
        coefficient = CONFIDENCE_VALUE[used]
        effective = (float(judgment["score"]) / 4.0) * coefficient
        components[key] = effective
        semantic_details[key] = {
            "raw_score": judgment["score"],
            "declared_confidence": judgment["confidence"],
            "evidence_cap": cap,
            "used_confidence": used,
            "confidence_capped": capped,
            "effective": round(effective, 6),
            "evidence_refs": judgment["evidence_refs"],
            "rationale": judgment["rationale"],
        }
    components["time_feasibility"] = (time_score / 4.0) * route_confidence

    sequence = semantic_details["instructional_coherence"]
    if sequence["raw_score"] < 3 or CONFIDENCE_VALUE[sequence["used_confidence"]] < 0.80:
        qualification_failures.append("instructional_coherence_floor")
    authority = semantic_details["authority_accuracy"]
    risk_level = ctx["brief"]["risk_level"]
    if risk_level == "high":
        if authority["raw_score"] < 4 or authority["used_confidence"] != "high":
            qualification_failures.append("high_risk_authority_floor")
        if not candidate["provenance"].get("official_or_primary"):
            qualification_failures.append("high_risk_primary_source_required")
        independent_types = {
            record.get("evidence_type") for record in ctx["evidence"].values()
            if record.get("candidate_id") == candidate["id"]
            and record.get("independence") == "independent"
        }
        if not independent_types.intersection({"independent_expert", "outcome_data"}):
            qualification_failures.append("high_risk_independent_corroboration_required")
    elif authority["raw_score"] < 3 or authority["used_confidence"] != "high":
        qualification_failures.append("authority_accuracy_floor")

    currency = semantic_details["currency_maintenance"]
    if risk_level == "high" and (
        currency["raw_score"] < 4 or currency["used_confidence"] != "high"
    ):
        qualification_failures.append("high_risk_currency_floor")
    if ctx["brief"]["constraints"].get("freshness") == "fast_moving":
        required_score = 4 if risk_level == "high" else 3
        if currency["raw_score"] < required_score or currency["used_confidence"] != "high":
            qualification_failures.append("fast_moving_currency_floor")

    unresolved_risks = [risk for risk in candidate.get("risks", []) if not risk.get("resolved")]
    if any(risk.get("severity") == "high" for risk in unresolved_risks):
        qualification_failures.append("unresolved_high_risk")
    blocking_unknowns = [
        item["id"] for item in ctx["brief"].get("unknowns", []) if item.get("blocking")
    ]
    if blocking_unknowns:
        qualification_failures.append("blocking_contract_unknowns")
    if ctx["target"].get("map_status") != "frozen":
        qualification_failures.append("target_map_not_frozen")
    for edge in ctx["edges"]:
        target_node = nodes.get(edge.get("to"), {})
        if (target_node.get("importance") == "critical"
                and edge.get("basis") == "model_hypothesis"
                and edge.get("confidence") == "low"):
            qualification_failures.append("unresolved_critical_dependency_hypothesis")
    if not search["complete"]:
        qualification_failures.append("search_incomplete")

    base_score = sum(CRITERION_WEIGHTS[key] * components[key] for key in CRITERION_WEIGHTS)
    risk_penalty = min(
        20.0,
        sum(RISK_PENALTY[risk["severity"]] for risk in unresolved_risks),
    )
    robust_score = max(0.0, base_score - risk_penalty)

    downstream_components: dict[str, float] = {}
    downstream_details: dict[str, dict[str, Any]] = {}
    for key in DOWNSTREAM_KEYS:
        judgment = candidate["downstream"][key]
        used, cap, capped = _used_confidence(
            judgment["confidence"], judgment["evidence_refs"], ctx["evidence"], key
        )
        value = (float(judgment["score"]) / 4.0) * CONFIDENCE_VALUE[used]
        downstream_components[key] = value
        downstream_details[key] = {
            "raw_score": judgment["score"],
            "declared_confidence": judgment["confidence"],
            "evidence_cap": cap,
            "used_confidence": used,
            "confidence_capped": capped,
            "effective": round(value, 6),
            "evidence_refs": judgment["evidence_refs"],
        }
    mode_weights = DOWNSTREAM_WEIGHTS[ctx["brief"]["downstream_mode"]]
    downstream_score = 100.0 * sum(
        mode_weights[key] * downstream_components[key] for key in DOWNSTREAM_KEYS
    )
    component_points = {
        key: round(CRITERION_WEIGHTS[key] * components[key], 6) for key in CRITERION_WEIGHTS
    }
    low_confidence_decisive = any(
        detail.get("used_confidence") == "low"
        and CRITERION_WEIGHTS.get(key, 0) >= 8
        for key, detail in semantic_details.items()
    )
    return {
        "candidate_id": candidate["id"],
        "title": candidate["title"],
        "basic_failures": _basic_failures(candidate, ctx["brief"]),
        "qualification_failures": sorted(set(qualification_failures)),
        "base_score": round(base_score, 6),
        "risk_penalty": round(risk_penalty, 6),
        "robust_score": round(robust_score, 6),
        "coverage": round(coverage, 6),
        "route_hours": round(route_hours, 6),
        "time_raw_score": time_score,
        "route_duration_confidence": round(route_confidence, 6),
        "route_confidence_details": route_confidence_details,
        "component_points": component_points,
        "semantic_details": semantic_details,
        "outcomes": outcome_details,
        "prerequisites": prereq_details,
        "features": feature_details,
        "unresolved_risk_ids": [risk["id"] for risk in unresolved_risks],
        "blocking_unknown_ids": blocking_unknowns,
        "downstream_score": round(downstream_score, 6),
        "downstream_components": {
            key: round(value * 100.0, 6) for key, value in downstream_components.items()
        },
        "downstream_details": downstream_details,
        "low_confidence_decisive": low_confidence_decisive,
    }


def _pick(pool: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, list[str]]:
    if not pool:
        return None, []
    maximum = max(item["robust_score"] for item in pool)
    tie_pool = [item for item in pool if item["robust_score"] >= maximum - 3.0]
    tie_pool.sort(key=lambda item: (
        -item["downstream_score"], -item["coverage"], item["route_hours"], item["candidate_id"]
    ))
    return tie_pool[0], [item["candidate_id"] for item in tie_pool]


def _review_status(
    run_dir: Path,
    request_id: str,
    digest: str,
    required_candidate_ids: list[str],
) -> tuple[bool, dict[str, Any]]:
    path = run_dir / "semantic-review.json"
    if not path.exists():
        return False, {"status": "missing", "failures": ["semantic_review_missing"]}
    try:
        review = load_json(path)
    except ValidationError as exc:
        return False, {"status": "invalid", "failures": exc.errors}
    failures: list[str] = []
    if review.get("schema_version") != "semantic-review.v2":
        failures.append("semantic_review_schema_version")
    if review.get("request_id") != request_id:
        failures.append("semantic_review_request_id")
    if review.get("input_digest") != digest:
        failures.append("semantic_review_stale_input_digest")
    reviewed = review.get("reviewed_candidate_ids", [])
    if not isinstance(reviewed, list) or not set(required_candidate_ids).issubset(set(reviewed)):
        failures.append("semantic_review_missing_top_candidates")
    checks = review.get("checks", {})
    if not isinstance(checks, dict) or not all(checks.get(key) is True for key in REVIEW_CHECKS):
        failures.append("semantic_review_checks_incomplete")
    if not _valid_datetime(review.get("completed_at")):
        failures.append("semantic_review_completed_at_invalid")
    findings = review.get("findings", [])
    if not isinstance(findings, list):
        failures.append("semantic_review_findings_invalid")
        findings = []
    for index, finding in enumerate(findings):
        if not isinstance(finding, dict):
            failures.append(f"semantic_review_finding_{index}_invalid")
            continue
        if finding.get("candidate_id") not in required_candidate_ids:
            failures.append(f"semantic_review_finding_{index}_unknown_candidate")
        if finding.get("severity") not in RISK_PENALTY:
            failures.append(f"semantic_review_finding_{index}_severity")
        if not isinstance(finding.get("description"), str) or not finding.get("description"):
            failures.append(f"semantic_review_finding_{index}_description")
        if not isinstance(finding.get("resolved"), bool):
            failures.append(f"semantic_review_finding_{index}_resolved")
        elif not finding.get("resolved") and finding.get("severity") in {"high", "critical"}:
            failures.append("semantic_review_unresolved_blocking_finding")
    return not failures, {
        "status": "complete" if not failures else "invalid",
        "failures": sorted(set(failures)),
    }


def _support_level(
    candidate: dict[str, Any],
    need: dict[str, Any],
    ctx: dict[str, Any],
    as_supplement: bool = False,
) -> float:
    outcomes, prereqs, features = _support_maps(candidate)
    included_route_ids = (
        set(candidate.get("supplement", {}).get("route_unit_ids", []))
        if as_supplement
        else {unit["id"] for unit in candidate.get("route_units", []) if unit.get("required")}
    )
    if need["kind"] == "outcome":
        item = outcomes.get(need["source_id"], {})
        if not item or not included_route_ids.intersection(item.get("route_unit_ids", [])):
            return 0.0
        used, _, _ = _used_confidence(
            item["confidence"], item["evidence_refs"], ctx["evidence"], "outcome"
        )
        raw = min(float(item.get("depth", 0)) / float(need["required_depth"]), 1.0)
        return raw * CONFIDENCE_VALUE[used]
    if need["kind"] == "prerequisite":
        item = prereqs.get(need["source_id"], {})
        if not item or not included_route_ids.intersection(item.get("route_unit_ids", [])):
            return 0.0
        used, _, _ = _used_confidence(
            item["confidence"], item["evidence_refs"], ctx["evidence"], "prerequisite"
        )
        factor = {"covered": 1.0, "partial": 0.5, "missing": 0.0, "unknown": 0.0}.get(
            item.get("status"), 0.0
        )
        return factor * CONFIDENCE_VALUE[used]
    item = features.get(need["source_id"], {})
    if not item or not included_route_ids.intersection(item.get("route_unit_ids", [])):
        return 0.0
    used, _, _ = _used_confidence(
        item["confidence"], item["evidence_refs"], ctx["evidence"], "feature"
    )
    factor = {"full": 1.0, "partial": 0.5, "none": 0.0, "unknown": 0.0}.get(
        item.get("status"), 0.0
    )
    return factor * CONFIDENCE_VALUE[used]


def _residual_needs(main: dict[str, Any], ctx: dict[str, Any]) -> list[dict[str, Any]]:
    needs: list[dict[str, Any]] = []
    for outcome_id, outcome in ctx["outcomes"].items():
        if outcome["priority"] == "must":
            continue
        need = {
            "id": f"outcome:{outcome_id}",
            "kind": "outcome",
            "source_id": outcome_id,
            "required_depth": outcome["required_depth"],
            "priority": outcome["priority"],
            "weight": float(outcome["weight"]) * PRIORITY_FACTOR[outcome["priority"]],
        }
        current = _support_level(main, need, ctx)
        if current < 0.80:
            need["current_level"] = current
            needs.append(need)
    for node_id, node in ctx["nodes"].items():
        if (node.get("kind") == "outcome"
                or node.get("importance") == "critical"
                or node.get("learner_status") not in {"gap", "unknown", "partial"}):
            continue
        need = {
            "id": f"prerequisite:{node_id}",
            "kind": "prerequisite",
            "source_id": node_id,
            "priority": "should" if node.get("importance") == "supporting" else "could",
            "weight": 3.0 if node.get("importance") == "supporting" else 1.0,
        }
        current = _support_level(main, need, ctx)
        if current < 0.80:
            need["current_level"] = current
            needs.append(need)
    for feature_id, feature in ctx["features"].items():
        if feature["priority"] == "must":
            continue
        need = {
            "id": f"feature:{feature_id}",
            "kind": "feature",
            "source_id": feature_id,
            "priority": feature["priority"],
            "weight": float(feature["weight"]) * PRIORITY_FACTOR[feature["priority"]],
        }
        current = _support_level(main, need, ctx)
        if current < 0.80:
            need["current_level"] = current
            needs.append(need)
    return needs


def select_supplements(
    main: dict[str, Any] | None,
    scorecards: dict[str, dict[str, Any]],
    ctx: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], float]:
    if main is None:
        return [], [], 0.0
    needs = _residual_needs(main, ctx)
    levels = {need["id"]: float(need["current_level"]) for need in needs}
    total_hours = float(ctx["brief"]["time"]["total_hours"])
    remaining_allowance = max(0.0, total_hours * 1.10 - _route_hours(main))
    budget = min(remaining_allowance, total_hours * 0.35)
    hours_used = 0.0
    selected: list[dict[str, Any]] = []
    available: dict[str, dict[str, Any]] = {}
    for candidate_id, candidate in ctx["candidates"].items():
        if candidate_id == main["id"] or scorecards[candidate_id]["basic_failures"]:
            continue
        hours = float(candidate["supplement"].get("hours", 0))
        if hours <= 0 or candidate["supplement"].get("primary_job") == "none":
            continue
        authority = scorecards[candidate_id]["semantic_details"]["authority_accuracy"]
        if authority["raw_score"] < 2 or CONFIDENCE_VALUE[authority["used_confidence"]] < 0.80:
            continue
        available[candidate_id] = candidate

    while available and len(selected) < 3:
        ranked: list[tuple[float, float, str, list[dict[str, Any]]]] = []
        for candidate_id, candidate in available.items():
            hours = float(candidate["supplement"]["hours"])
            if hours_used + hours > budget + 1e-9:
                continue
            covered: list[dict[str, Any]] = []
            marginal_gain = 0.0
            for need in needs:
                before = levels[need["id"]]
                after = max(before, _support_level(candidate, need, ctx, as_supplement=True))
                gain = max(0.0, after - before)
                if gain > 1e-9:
                    marginal_gain += need["weight"] * gain
                    covered.append({"need_id": need["id"], "gain": round(gain, 6)})
            if marginal_gain <= 0:
                continue
            card = scorecards[candidate_id]
            authority_effective = card["semantic_details"]["authority_accuracy"]["effective"]
            job = candidate["supplement"]["primary_job"]
            role_keys = {
                "practice_feedback": ["practice_feedback"],
                "prerequisite_bridge": ["learner_fit", "instructional_coherence"],
                "omitted_outcome": ["learner_fit", "practice_feedback"],
                "lab_project": ["practice_feedback"],
                "visual_explanation": ["learner_fit", "modality_fit"],
                "reference_authority": ["authority_accuracy", "currency_maintenance"],
            }.get(job, ["learner_fit"])
            role_effective = max(card["semantic_details"][key]["effective"] for key in role_keys)
            quality = 0.6 * authority_effective + 0.4 * role_effective
            utility = marginal_gain * (0.7 + 0.3 * quality) / (1.0 + hours / 8.0)
            ranked.append((utility, hours, candidate_id, covered))
        if not ranked:
            break
        ranked.sort(key=lambda item: (-item[0], item[1], item[2]))
        utility, hours, candidate_id, covered = ranked[0]
        candidate = available.pop(candidate_id)
        for coverage in covered:
            need = next(item for item in needs if item["id"] == coverage["need_id"])
            levels[need["id"]] = max(
                levels[need["id"]], _support_level(candidate, need, ctx, as_supplement=True)
            )
        selected.append({
            "candidate_id": candidate_id,
            "title": candidate["title"],
            "primary_job": candidate["supplement"]["primary_job"],
            "hours": round(hours, 6),
            "route_unit_ids": candidate["supplement"]["route_unit_ids"],
            "covered_needs": covered,
            "utility": round(utility, 6),
        })
        hours_used += hours
    remaining = [
        {
            "need_id": need["id"],
            "priority": need["priority"],
            "remaining_fraction": round(max(0.0, 0.80 - levels[need["id"]]) / 0.80, 6),
        }
        for need in needs if levels[need["id"]] < 0.80
    ]
    return selected, remaining, round(budget, 6)


def _decisive_differences(
    main: dict[str, Any], runner: dict[str, Any] | None
) -> list[dict[str, Any]]:
    if runner is None:
        return []
    items = []
    for key in CRITERION_WEIGHTS:
        difference = main["component_points"][key] - runner["component_points"][key]
        items.append({
            "criterion": key,
            "main_points": main["component_points"][key],
            "runner_up_points": runner["component_points"][key],
            "difference": round(difference, 6),
        })
    items.sort(key=lambda item: (-abs(item["difference"]), item["criterion"]))
    return items[:4]


def build_decision(
    run_dir: Path,
    data: dict[str, dict[str, Any]],
    ctx: dict[str, Any],
) -> dict[str, Any]:
    digest = input_digest(data)
    search = compute_search_closure(ctx)
    scorecards_list = [score_candidate(candidate, ctx, search) for candidate in ctx["candidates"].values()]
    scorecards_list.sort(key=lambda item: (-item["robust_score"], item["candidate_id"]))
    review_ids = [item["candidate_id"] for item in scorecards_list[:3]]
    review_complete, review = _review_status(
        run_dir, ctx["brief"]["request_id"], digest, review_ids
    )
    if not review_complete:
        for card in scorecards_list:
            card["qualification_failures"] = sorted(set(
                card["qualification_failures"] + ["semantic_review_incomplete"]
            ))

    cards = {item["candidate_id"]: item for item in scorecards_list}
    qualified_pool = [item for item in scorecards_list if not item["qualification_failures"]]
    selected_card, tie_pool = _pick(qualified_pool)
    selection_pool = qualified_pool
    qualification = "qualified"
    if selected_card is None:
        conditional_pool = [item for item in scorecards_list if not item["basic_failures"]]
        selected_card, tie_pool = _pick(conditional_pool)
        selection_pool = conditional_pool
        qualification = "conditional" if selected_card else "none"

    selected_candidate = (
        ctx["candidates"].get(selected_card["candidate_id"]) if selected_card else None
    )
    supplements, remaining_gaps, supplement_budget = select_supplements(
        selected_candidate, cards, ctx
    )
    if not review_complete:
        status = "draft_pending_review"
    elif qualification == "qualified" and search["complete"]:
        status = "ready_for_user_confirmation"
    else:
        status = "needs_search_or_scope_change"

    main = None
    stability = {"label": "none", "score_margin": None, "near_tie_ids": []}
    if selected_card and selected_candidate:
        alternatives = [
            item for item in selection_pool if item["candidate_id"] != selected_card["candidate_id"]
        ]
        runner = max(alternatives, key=lambda item: item["robust_score"]) if alternatives else None
        margin = selected_card["robust_score"] - runner["robust_score"] if runner else None
        if qualification != "qualified" or selected_card["low_confidence_decisive"]:
            stability_label = "fragile"
        elif len(tie_pool) > 1:
            stability_label = "near_tie"
        elif margin is not None and margin > 6:
            stability_label = "clear"
        else:
            stability_label = "moderate"
        stability = {
            "label": stability_label,
            "score_margin": round(margin, 6) if margin is not None else None,
            "near_tie_ids": tie_pool,
            "decisive_component_differences": _decisive_differences(selected_card, runner),
        }
        main = {
            "candidate_id": selected_candidate["id"],
            "title": selected_candidate["title"],
            "canonical_url": selected_candidate["canonical_url"],
            "qualification": qualification,
            "qualification_failures": selected_card["qualification_failures"],
            "robust_score": selected_card["robust_score"],
            "coverage": selected_card["coverage"],
            "route_hours": selected_card["route_hours"],
            "route_unit_ids": [
                unit["id"] for unit in selected_candidate["route_units"] if unit.get("required")
            ],
            "route_summary": selected_candidate["route_summary"],
        }

    return {
        "schema_version": "recommendation-decision.v2",
        "policy_version": POLICY_VERSION,
        "request_id": ctx["brief"]["request_id"],
        "input_files": list(INPUT_FILES),
        "input_digest": digest,
        "decision_status": status,
        "search_closure": search,
        "semantic_review": review,
        "weights": CRITERION_WEIGHTS,
        "confidence_coefficients": CONFIDENCE_VALUE,
        "main": main,
        "selection_basis": (
            "qualified_pool_first" if qualification == "qualified"
            else "basic_eligible_conditional_pool" if qualification == "conditional"
            else "no_basic_eligible_candidate"
        ),
        "selection_stability": stability,
        "supplements": supplements,
        "supplement_budget_hours": supplement_budget,
        "remaining_optional_gaps": remaining_gaps,
        "scorecards": scorecards_list,
    }


def _fmt(value: float) -> str:
    return f"{value:.1f}"


def render_markdown(decision: dict[str, Any], ctx: dict[str, Any]) -> str:
    candidates = ctx["candidates"]
    evidence = ctx["evidence"]
    cards = {item["candidate_id"]: item for item in decision["scorecards"]}
    lines = [f"# 学习资料推荐：{ctx['brief']['topic']}", ""]
    lines.append(f"决策状态：`{decision['decision_status']}`。")
    lines.append("")
    main = decision["main"]
    if main is None:
        lines.extend([
            "## 主推荐", "",
            "暂无可信的主推荐：所有已检查候选都未通过身份、访问、审计、硬约束或关键风险基础门槛。",
            "",
        ])
    else:
        candidate = candidates[main["candidate_id"]]
        card = cards[main["candidate_id"]]
        lines.extend([
            "## 主推荐", "",
            f"[{candidate['title']}]({candidate['canonical_url']}) — `{main['qualification']}`", "",
            f"建议路线：{candidate['route_summary']}（{main['route_hours']:g} 小时）。", "",
            f"稳健分 {_fmt(card['robust_score'])}/100；置信度修正后的总体目标覆盖率 "
            f"{_fmt(card['coverage'] * 100)}%。选择稳定性：`{decision['selection_stability']['label']}`。",
            "",
        ])
        differences = decision["selection_stability"].get("decisive_component_differences", [])
        if differences:
            decisive = "；".join(
                f"{item['criterion']} {item['difference']:+.1f} 分"
                for item in differences[:3]
            )
            lines.append(f"相对最强备选的主要差异：{decisive}。")
        else:
            strongest = sorted(
                card["component_points"].items(), key=lambda item: (-item[1], item[0])
            )[:3]
            lines.append("主要依据：" + "；".join(f"{key} {_fmt(value)} 分" for key, value in strongest) + "。")
        lines.append("")
        if main["qualification_failures"]:
            lines.append("尚未通过的门槛：" + "、".join(
                f"`{item}`" for item in main["qualification_failures"]
            ) + "。")
            lines.append("")
        higher_ineligible = [
            item for item in decision["scorecards"]
            if item["candidate_id"] != main["candidate_id"]
            and item["robust_score"] > card["robust_score"]
            and item["qualification_failures"]
        ]
        if higher_ineligible:
            item = higher_ineligible[0]
            lines.append(
                f"筛选说明：先过资格门槛、再比较分数。“{item['title']}”虽有更高综合分 "
                f"{_fmt(item['robust_score'])}，但因 "
                f"{', '.join(item['qualification_failures'][:3])} 未进入合格选择池。"
            )
            lines.append("")

        lines.extend(["### 必须目标", ""])
        must_rows = [
            item for item in card["outcomes"]
            if ctx["outcomes"][item["outcome_id"]]["priority"] == "must"
        ]
        for item in must_rows:
            locators = "；".join(
                evidence[ref]["locator"] for ref in item["evidence_refs"] if ref in evidence
            )
            verdict = "通过" if item["passed"] else "未通过"
            lines.append(
                f"- `{item['outcome_id']}`：深度 {item['observed_depth']}/{item['required_depth']}，"
                f"置信度 `{item['used_confidence'] or 'none'}`，{verdict}；证据位置：{locators or '无'}。"
            )
        lines.append("")

        critical = [item for item in card["prerequisites"] if item["importance"] == "critical"]
        if critical:
            lines.extend(["### 关键前置", ""])
            for item in critical:
                verdict = "通过" if item["passed"] else "未通过"
                lines.append(
                    f"- `{item['node_id']}`：`{item['status']}` / "
                    f"`{item['used_confidence'] or 'none'}`，{verdict}。"
                )
            lines.append("")

        access = candidate["access"]
        price = "未知" if access.get("price") is None else (
            f"{access['price']:g} {access.get('currency') or ''}".strip()
        )
        lines.append(
            f"访问与复用：学习者访问 `{access['learner_access']}`，审计访问 "
            f"`{access['audit_access']}`，价格 {price}；许可 "
            f"`{candidate['license'].get('name', 'unknown')}`，改编 "
            f"`{candidate['license']['adaptation']}`。"
        )
        lines.append("")
        lines.append(f"诚实弱点：{candidate['material_weakness']['description']}")
        lines.append("")
        inspected = [
            item for item in evidence.values()
            if item["candidate_id"] == candidate["id"]
            and item["evidence_type"] in {
                "direct_instruction", "assessment_sample", "access_check",
                "duration_basis", "maintenance_errata", "community_discussion",
            }
        ]
        inspected_text = "；".join(
            f"{item['evidence_type']} @ {item['locator']}" for item in inspected[:8]
        )
        lines.append("直接核查：" + (inspected_text if inspected_text else "无可列示记录") + "。")
        lines.append("")
        downstream = card["downstream_components"]
        lines.append(
            "下游适配（独立于学习质量）：主线 {:.1f}，知识图谱审计 {:.1f}，合法改编 {:.1f}。".format(
                downstream["spine_fit"], downstream["audit_fit"], downstream["adaptation_fit"]
            )
        )
        lines.append("")

    lines.extend(["## 最小补充集", ""])
    if not decision["supplements"]:
        lines.append("当前可证实的可选缺口与时间约束下，不增加补充资料。")
    else:
        for supplement in decision["supplements"]:
            candidate = candidates[supplement["candidate_id"]]
            needs = "、".join(item["need_id"] for item in supplement["covered_needs"])
            lines.append(
                f"- [{candidate['title']}]({candidate['canonical_url']})："
                f"只用于 `{supplement['primary_job']}`，{supplement['hours']:g} 小时；覆盖 {needs}。"
            )
    lines.append("")
    if decision["remaining_optional_gaps"]:
        lines.append("仍未闭合的可选缺口：" + "、".join(
            item["need_id"] for item in decision["remaining_optional_gaps"]
        ) + "。")
        lines.append("")

    lines.extend(["## 主要备选", ""])
    alternatives = [
        item for item in decision["scorecards"]
        if main is None or item["candidate_id"] != main["candidate_id"]
    ][:3]
    if not alternatives:
        lines.append("没有其他完成核查的候选。")
    else:
        for card in alternatives:
            candidate = candidates[card["candidate_id"]]
            blockers = "无资格阻断" if not card["qualification_failures"] else "、".join(
                card["qualification_failures"][:4]
            )
            lines.append(
                f"- [{candidate['title']}]({candidate['canonical_url']})：稳健分 "
                f"{_fmt(card['robust_score'])}，覆盖 {_fmt(card['coverage'] * 100)}%；"
                f"关键取舍：{blockers}。"
            )
    lines.append("")

    closure = decision["search_closure"]
    if not closure["complete"]:
        failed = [key for key, value in closure["checks"].items() if not value]
        lines.extend(["## 尚需检索", "", "未完成：" + "、".join(f"`{item}`" for item in failed) + "。", ""])

    lines.extend(["## 确认", ""])
    if decision["decision_status"] == "ready_for_user_confirmation" and main:
        lines.append(
            f"请确认是否采用“{main['title']}”以及上述 {main['route_hours']:g} 小时、"
            f"单元 {', '.join(main['route_unit_ids'])} 的路线作为教学主线。"
        )
    else:
        lines.append("结果尚未达到可批准状态；请先完成列出的检索、证据、复核或范围修正。")
    lines.append("")
    return "\n".join(lines)


def generated_bytes(value: dict[str, Any]) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def decision_digest(decision: dict[str, Any]) -> str:
    return "sha256:" + hashlib.sha256(generated_bytes(decision)).hexdigest()


def approval_status(
    run_dir: Path,
    decision: dict[str, Any],
) -> tuple[bool, list[str], dict[str, Any] | None]:
    path = run_dir / "approval.json"
    if not path.exists():
        return False, ["approval_missing"], None
    try:
        approval = load_json(path)
    except ValidationError as exc:
        return False, exc.errors, None
    errors: list[str] = []
    if approval.get("schema_version") != "approval.v2":
        errors.append("approval_schema_version")
    if approval.get("request_id") != decision.get("request_id"):
        errors.append("approval_request_id")
    if approval.get("decision_digest") != decision_digest(decision):
        errors.append("approval_decision_digest")
    if approval.get("approval_actor") != "user":
        errors.append("approval_actor_must_be_user")
    if not isinstance(approval.get("approval_text"), str) or not approval.get("approval_text"):
        errors.append("approval_text_required")
    if not _valid_datetime(approval.get("approved_at")):
        errors.append("approval_approved_at_invalid")
    main = decision.get("main")
    if decision.get("decision_status") != "ready_for_user_confirmation" or not main:
        errors.append("decision_not_ready_for_approval")
    else:
        if approval.get("candidate_id") != main.get("candidate_id"):
            errors.append("approval_candidate_id")
        if approval.get("route_unit_ids") != main.get("route_unit_ids"):
            errors.append("approval_route_unit_ids")
    return not errors, sorted(set(errors)), approval


def build_handoff(
    run_dir: Path,
    decision: dict[str, Any],
    ctx: dict[str, Any],
) -> dict[str, Any]:
    approved, approval_errors, approval = approval_status(run_dir, decision)
    main = decision.get("main")
    candidate_ids: list[str] = []
    if main:
        candidate_ids.append(main["candidate_id"])
    candidate_ids.extend(item["candidate_id"] for item in decision["supplements"])
    selected_candidates = [ctx["candidates"][candidate_id] for candidate_id in candidate_ids]
    source_map = [
        {
            "evidence_id": record["id"],
            "candidate_id": record["candidate_id"],
            "url": record["url"],
            "locator": record["locator"],
            "observed_claim": record["observed_claim"],
            "evidence_type": record["evidence_type"],
        }
        for record in ctx["evidence"].values()
        if record["candidate_id"] in candidate_ids
    ]
    source_map.sort(key=lambda item: (item["candidate_id"], item["evidence_id"]))

    resource_led: dict[str, Any] | None = None
    if main:
        main_candidate = ctx["candidates"][main["candidate_id"]]
        resource_led = {
            "main_candidate_id": main["candidate_id"],
            "route_summary": main["route_summary"],
            "route_hours": main["route_hours"],
            "route_units": [
                {
                    **unit,
                    "content_hours": round(float(unit["content_hours"]), 6),
                    "practice_hours": round(float(unit["practice_hours"]), 6),
                }
                for unit in main_candidate["route_units"] if unit.get("required")
            ],
            "supplements": decision["supplements"],
        }

    model_nodes: list[dict[str, Any]] = []
    for node_id, node in ctx["nodes"].items():
        support: list[dict[str, Any]] = []
        for candidate in selected_candidates:
            if node.get("kind") == "outcome":
                entry = next((
                    item for item in candidate.get("outcome_coverage", [])
                    if item.get("outcome_id") == node.get("outcome_id")
                ), None)
                if entry:
                    support.append({
                        "candidate_id": candidate["id"],
                        "status": f"depth_{entry['depth']}",
                        "route_unit_ids": entry["route_unit_ids"],
                        "evidence_refs": entry["evidence_refs"],
                    })
            else:
                entry = next((
                    item for item in candidate.get("prerequisite_support", [])
                    if item.get("node_id") == node_id
                ), None)
                if entry:
                    support.append({
                        "candidate_id": candidate["id"],
                        "status": entry["status"],
                        "route_unit_ids": entry["route_unit_ids"],
                        "evidence_refs": entry["evidence_refs"],
                    })
        model_nodes.append({
            "node_id": node_id,
            "kind": node.get("kind"),
            "outcome_id": node.get("outcome_id"),
            "support": support,
        })
    model_nodes.sort(key=lambda item: item["node_id"])

    return {
        "schema_version": "learning-source-handoff.v2",
        "policy_version": POLICY_VERSION,
        "request_id": decision["request_id"],
        "decision_digest": decision_digest(decision),
        "status": "approved" if approved else "pending_user_confirmation",
        "approval_errors": [] if approved else approval_errors,
        "approval": approval if approved else None,
        "main_candidate_id": main["candidate_id"] if main else None,
        "resource_led": resource_led,
        "model_led": {
            "target_map_file": "target-map.json",
            "knowledge_node_support": model_nodes,
            "remaining_optional_gaps": decision["remaining_optional_gaps"],
        },
        "source_map": source_map,
        "rights_note": (
            "Learner access does not imply quotation, adaptation, translation, or redistribution rights. "
            "Apply each source's recorded license independently."
        ),
    }


def run(run_dir: Path) -> tuple[dict[str, Any], str, dict[str, Any]]:
    data, ctx = load_inputs(run_dir)
    decision = build_decision(run_dir, data, ctx)
    markdown = render_markdown(decision, ctx)
    decision_path = run_dir / "decision.json"
    markdown_path = run_dir / "recommendation.md"
    approval_path = run_dir / "approval.json"
    if approval_path.exists() and decision_path.exists():
        existing_decision = load_json(decision_path)
        if existing_decision != decision:
            raise ValidationError([
                "approved run is immutable: recomputed decision differs from decision.json"
            ])
        if markdown_path.exists() and markdown_path.read_text(encoding="utf-8") != markdown:
            raise ValidationError([
                "approved run is immutable: recomputed recommendation differs from recommendation.md"
            ])
    write_json(decision_path, decision)
    markdown_path.write_text(markdown, encoding="utf-8")
    handoff = build_handoff(run_dir, decision, ctx)
    write_json(run_dir / "handoff.json", handoff)
    return decision, markdown, handoff


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="Directory containing the three v2 authoring inputs")
    args = parser.parse_args()
    try:
        decision, _, handoff = run(args.run_dir.resolve())
    except ValidationError as exc:
        print(json.dumps({"ok": False, "errors": exc.errors}, ensure_ascii=False, indent=2),
              file=sys.stderr)
        return 2
    print(json.dumps({
        "ok": True,
        "decision_status": decision["decision_status"],
        "main": decision["main"],
        "input_digest": decision["input_digest"],
        "handoff_status": handoff["status"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

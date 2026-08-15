#!/usr/bin/env python3
"""Deterministic ranking and report generation for 01-learning.

The Agent owns semantic inspection and anchored judgments. This script owns
cross-artifact validation, exact evidence references, scoring, gates,
tie-breaking, minimal supplement selection, and deterministic rendering.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Iterable

import schema_validate


POLICY_VERSION = "01-learning-recommendation.v1"
INPUT_FILES = (
    "learning-contract.json",
    "knowledge-map.json",
    "query-log.json",
    "evidence-ledger.json",
    "candidate-catalog.json",
)
SCHEMA_FILES = {
    "learning-contract.json": "learning-contract.v1.schema.json",
    "knowledge-map.json": "knowledge-map.v1.schema.json",
    "query-log.json": "query-log.v1.schema.json",
    "evidence-ledger.json": "evidence-ledger.v1.schema.json",
    "candidate-catalog.json": "candidate-catalog.v1.schema.json",
}
CRITERION_WEIGHTS = {
    "outcome_coverage": 28,
    "learner_fit": 12,
    "sequence_coherence": 12,
    "practice_feedback": 11,
    "authority_accuracy": 12,
    "time_fit": 8,
    "accessibility_usability": 7,
    "currency_maintenance": 4,
    "evidence_traceability": 4,
    "modality_fit": 2,
}
SEMANTIC_CRITERIA = tuple(
    key for key in CRITERION_WEIGHTS if key not in {"outcome_coverage", "time_fit"}
)
DOWNSTREAM_KEYS = ("spine_fit", "evidence_backbone_fit", "adaptation_fit")
DOWNSTREAM_WEIGHTS = {
    "resource_led": {"spine_fit": 0.65, "evidence_backbone_fit": 0.25, "adaptation_fit": 0.10},
    "model_led": {"spine_fit": 0.15, "evidence_backbone_fit": 0.55, "adaptation_fit": 0.30},
    "both": {"spine_fit": 0.45, "evidence_backbone_fit": 0.35, "adaptation_fit": 0.20},
}
PRIORITY_FACTOR = {"must": 3.0, "should": 2.0, "could": 1.0}
RISK_PENALTY = {"low": 1.0, "medium": 3.0, "high": 8.0, "critical": 20.0}
REVIEW_CHECKS = (
    "winner_weakest_criterion_rechecked",
    "must_outcome_locators_rechecked",
    "access_version_hours_rechecked",
    "top_alternative_rejections_rechecked",
    "no_search_snippet_evidence",
)
SEARCH_CHECKS = (
    "spine_breadth_checked",
    "ecosystem_diversity_checked",
    "must_outcomes_searched",
    "critical_gaps_searched",
    "winner_disconfirmation_searched",
    "top_candidate_rechecked",
)


class ValidationError(Exception):
    """Raised when the deterministic input boundary is invalid."""

    def __init__(self, errors: Iterable[str]):
        self.errors = list(errors)
        super().__init__("\n".join(self.errors))


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _require(condition: bool, errors: list[str], message: str) -> None:
    if not condition:
        errors.append(message)


def _dict(value: Any, errors: list[str], path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        errors.append(f"{path}: expected object")
        return {}
    return value


def _list(value: Any, errors: list[str], path: str) -> list[Any]:
    if not isinstance(value, list):
        errors.append(f"{path}: expected array")
        return []
    return value


def _unique_ids(items: list[Any], errors: list[str], path: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for index, raw in enumerate(items):
        item = _dict(raw, errors, f"{path}[{index}]")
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


def digest_inputs(data: dict[str, dict[str, Any]]) -> str:
    digest = hashlib.sha256()
    for name in INPUT_FILES:
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(canonical_bytes(data[name]) + b"\0")
    return "sha256:" + digest.hexdigest()


def file_digest(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _validate_contract(contract: dict[str, Any], errors: list[str]) -> tuple[dict[str, Any], dict[str, Any]]:
    _require(contract.get("schema_version") == "learning-contract.v1", errors,
             "learning-contract.json.schema_version: expected learning-contract.v1")
    _require(isinstance(contract.get("request_id"), str) and bool(contract.get("request_id")), errors,
             "learning-contract.json.request_id: required")
    outcomes = _unique_ids(_list(contract.get("outcomes"), errors, "contract.outcomes"), errors, "contract.outcomes")
    _require(bool(outcomes), errors, "contract.outcomes: at least one outcome is required")
    for outcome_id, outcome in outcomes.items():
        prefix = f"contract.outcomes[{outcome_id}]"
        _require(isinstance(outcome.get("statement"), str) and bool(outcome.get("statement")), errors,
                 f"{prefix}.statement: required")
        _require(outcome.get("priority") in PRIORITY_FACTOR, errors,
                 f"{prefix}.priority: expected must, should, or could")
        _require(_is_number(outcome.get("weight")) and 1 <= outcome.get("weight", 0) <= 5, errors,
                 f"{prefix}.weight: expected number from 1 to 5")
        _require(isinstance(outcome.get("required_depth"), int) and 1 <= outcome.get("required_depth", 0) <= 4,
                 errors, f"{prefix}.required_depth: expected integer from 1 to 4")
        _require(isinstance(outcome.get("assessment"), str) and bool(outcome.get("assessment")), errors,
                 f"{prefix}.assessment: required")
    features = _unique_ids(
        _list(contract.get("resource_requirements", []), errors, "contract.resource_requirements"),
        errors,
        "contract.resource_requirements",
    )
    for feature_id, feature in features.items():
        prefix = f"contract.resource_requirements[{feature_id}]"
        _require(feature.get("priority") in PRIORITY_FACTOR, errors,
                 f"{prefix}.priority: expected must, should, or could")
        _require(_is_number(feature.get("weight")) and 1 <= feature.get("weight", 0) <= 5, errors,
                 f"{prefix}.weight: expected number from 1 to 5")
    time = _dict(contract.get("time"), errors, "contract.time")
    _require(_is_number(time.get("total_hours")) and time.get("total_hours", 0) > 0, errors,
             "contract.time.total_hours: expected positive number")
    constraints = _dict(contract.get("constraints"), errors, "contract.constraints")
    allowed_languages = constraints.get("allowed_languages")
    _require(isinstance(allowed_languages, list) and all(isinstance(x, str) and x for x in allowed_languages),
             errors, "contract.constraints.allowed_languages: expected nonempty strings")
    _require(contract.get("risk_level") in {"low", "medium", "high"}, errors,
             "contract.risk_level: expected low, medium, or high")
    _require(contract.get("downstream_mode") in DOWNSTREAM_WEIGHTS, errors,
             "contract.downstream_mode: expected resource_led, model_led, or both")
    for key in ("user_statements", "assumptions", "unknowns"):
        _require(isinstance(contract.get(key), list), errors, f"contract.{key}: expected array")
    return outcomes, features


def _validate_knowledge_map(
    knowledge: dict[str, Any], outcomes: dict[str, Any], errors: list[str]
) -> dict[str, dict[str, Any]]:
    _require(knowledge.get("schema_version") == "knowledge-map.v1", errors,
             "knowledge-map.json.schema_version: expected knowledge-map.v1")
    nodes = _unique_ids(_list(knowledge.get("nodes"), errors, "knowledge.nodes"), errors, "knowledge.nodes")
    edges = _list(knowledge.get("edges"), errors, "knowledge.edges")
    mapped: dict[str, int] = {key: 0 for key in outcomes}
    for node_id, node in nodes.items():
        prefix = f"knowledge.nodes[{node_id}]"
        _require(node.get("kind") in {"outcome", "prerequisite", "concept"}, errors,
                 f"{prefix}.kind: invalid")
        _require(node.get("learner_status") in {"mastered", "partial", "gap", "unknown"}, errors,
                 f"{prefix}.learner_status: invalid")
        _require(isinstance(node.get("critical"), bool), errors, f"{prefix}.critical: expected boolean")
        if node.get("kind") == "outcome":
            outcome_id = node.get("outcome_id")
            _require(outcome_id in outcomes, errors, f"{prefix}.outcome_id: unknown outcome {outcome_id!r}")
            if outcome_id in mapped:
                mapped[outcome_id] += 1
    for outcome_id, count in mapped.items():
        _require(count == 1, errors,
                 f"knowledge.nodes: outcome {outcome_id!r} must appear exactly once (found {count})")

    adjacency: dict[str, list[str]] = {node_id: [] for node_id in nodes}
    indegree = {node_id: 0 for node_id in nodes}
    seen_edges: set[tuple[str, str]] = set()
    for index, raw in enumerate(edges):
        edge = _dict(raw, errors, f"knowledge.edges[{index}]")
        source, target = edge.get("from"), edge.get("to")
        _require(edge.get("relation") == "requires", errors,
                 f"knowledge.edges[{index}].relation: expected requires")
        _require(source in nodes, errors, f"knowledge.edges[{index}].from: unknown node {source!r}")
        _require(target in nodes, errors, f"knowledge.edges[{index}].to: unknown node {target!r}")
        _require(source != target, errors, f"knowledge.edges[{index}]: self edge")
        if source in nodes and target in nodes and source != target:
            _require((source, target) not in seen_edges, errors,
                     f"knowledge.edges[{index}]: duplicate edge {source!r}->{target!r}")
            seen_edges.add((source, target))
            adjacency[source].append(target)
            indegree[target] += 1
    queue = sorted(node_id for node_id, degree in indegree.items() if degree == 0)
    visited = 0
    while queue:
        current = queue.pop(0)
        visited += 1
        for target in sorted(adjacency[current]):
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
                queue.sort()
    _require(visited == len(nodes), errors, "knowledge-map.json: requires graph must be acyclic")
    return nodes


def _validate_query_log(query: dict[str, Any], errors: list[str]) -> bool:
    _require(query.get("schema_version") == "query-log.v1", errors,
             "query-log.json.schema_version: expected query-log.v1")
    _require(query.get("search_status") in {"complete", "incomplete"}, errors,
             "query-log.search_status: expected complete or incomplete")
    closure = _dict(query.get("closure_checks"), errors, "query-log.closure_checks")
    for key in SEARCH_CHECKS:
        _require(isinstance(closure.get(key), bool), errors,
                 f"query-log.closure_checks.{key}: expected boolean")
    queries = _list(query.get("queries"), errors, "query-log.queries")
    _require(bool(queries), errors, "query-log.queries: at least one query required")
    for index, raw in enumerate(queries):
        item = _dict(raw, errors, f"query-log.queries[{index}]")
        for key in ("id", "query", "ecosystem", "executed_at"):
            _require(isinstance(item.get(key), str) and bool(item.get(key)), errors,
                     f"query-log.queries[{index}].{key}: required")
        _require(isinstance(item.get("selected_candidate_ids"), list), errors,
                 f"query-log.queries[{index}].selected_candidate_ids: expected array")
    return query.get("search_status") == "complete" and all(closure.get(key) is True for key in SEARCH_CHECKS)


def _validate_evidence(evidence: dict[str, Any], errors: list[str]) -> dict[str, dict[str, Any]]:
    _require(evidence.get("schema_version") == "evidence-ledger.v1", errors,
             "evidence-ledger.json.schema_version: expected evidence-ledger.v1")
    records = _unique_ids(_list(evidence.get("records"), errors, "evidence.records"), errors, "evidence.records")
    for evidence_id, record in records.items():
        prefix = f"evidence.records[{evidence_id}]"
        for key in ("candidate_id", "url", "locator", "claim", "observation_type", "observed_at"):
            _require(isinstance(record.get(key), str) and bool(record.get(key)), errors,
                     f"{prefix}.{key}: required")
        _require(record.get("observation_type") != "search_snippet", errors,
                 f"{prefix}.observation_type: search snippets cannot be decision evidence")
    return records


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
            errors.append(f"{path}: evidence {ref!r} belongs to {evidence[ref].get('candidate_id')!r}")
    return refs


def _validate_score(
    raw: Any,
    candidate_id: str,
    evidence: dict[str, dict[str, Any]],
    errors: list[str],
    path: str,
) -> dict[str, Any]:
    score = _dict(raw, errors, path)
    _require(isinstance(score.get("score"), int) and 0 <= score.get("score", -1) <= 4, errors,
             f"{path}.score: expected integer from 0 to 4")
    _require(_is_number(score.get("confidence")) and 0 <= score.get("confidence", -1) <= 1, errors,
             f"{path}.confidence: expected number from 0 to 1")
    _require(isinstance(score.get("rationale"), str) and bool(score.get("rationale")), errors,
             f"{path}.rationale: required")
    _verify_refs(score.get("evidence_refs"), candidate_id, evidence, errors, f"{path}.evidence_refs")
    return score


def _validate_gate(
    raw: Any,
    candidate_id: str,
    evidence: dict[str, dict[str, Any]],
    errors: list[str],
    path: str,
) -> dict[str, Any]:
    gate = _dict(raw, errors, path)
    _require(isinstance(gate.get("value"), bool), errors, f"{path}.value: expected boolean")
    _require(isinstance(gate.get("rationale"), str) and bool(gate.get("rationale")), errors,
             f"{path}.rationale: required")
    _verify_refs(gate.get("evidence_refs"), candidate_id, evidence, errors, f"{path}.evidence_refs")
    return gate


def _validate_catalog(
    catalog: dict[str, Any],
    contract: dict[str, Any],
    outcomes: dict[str, Any],
    features: dict[str, Any],
    nodes: dict[str, Any],
    evidence: dict[str, dict[str, Any]],
    query: dict[str, Any],
    errors: list[str],
) -> dict[str, dict[str, Any]]:
    _require(catalog.get("schema_version") == "candidate-catalog.v1", errors,
             "candidate-catalog.json.schema_version: expected candidate-catalog.v1")
    candidates = _unique_ids(_list(catalog.get("candidates"), errors, "catalog.candidates"), errors,
                             "catalog.candidates")
    _require(bool(candidates), errors, "catalog.candidates: at least one candidate required")
    for candidate_id, candidate in candidates.items():
        prefix = f"catalog.candidates[{candidate_id}]"
        for key in ("title", "canonical_url", "resource_type", "ecosystem", "route_summary"):
            _require(isinstance(candidate.get(key), str) and bool(candidate.get(key)), errors,
                     f"{prefix}.{key}: required")
        for key in ("authors", "languages", "support_roles", "accessibility_features"):
            _require(isinstance(candidate.get(key), list) and all(isinstance(x, str) for x in candidate.get(key, [])),
                     errors, f"{prefix}.{key}: expected string array")
        _require(_is_number(candidate.get("required_hours")) and candidate.get("required_hours", 0) > 0,
                 errors, f"{prefix}.required_hours: expected positive number")
        _require(_is_number(candidate.get("supplement_hours")) and candidate.get("supplement_hours", -1) >= 0,
                 errors, f"{prefix}.supplement_hours: expected nonnegative number")
        access = _dict(candidate.get("access"), errors, f"{prefix}.access")
        _require(access.get("learner_access") in {"verified", "unverified", "blocked"}, errors,
                 f"{prefix}.access.learner_access: invalid")
        _require(access.get("audit_access") in {"verified", "unverified", "blocked"}, errors,
                 f"{prefix}.access.audit_access: invalid")
        _require(access.get("price") is None or (_is_number(access.get("price")) and access.get("price", -1) >= 0),
                 errors, f"{prefix}.access.price: expected nonnegative number or null")
        _require(isinstance(access.get("offline"), bool), errors, f"{prefix}.access.offline: expected boolean")
        license_data = _dict(candidate.get("license"), errors, f"{prefix}.license")
        _require(license_data.get("adaptation") in {"allowed", "restricted", "prohibited", "unknown"}, errors,
                 f"{prefix}.license.adaptation: invalid")

        provenance = _dict(candidate.get("provenance"), errors, f"{prefix}.provenance")
        _validate_gate(provenance.get("identity_verified"), candidate_id, evidence, errors,
                       f"{prefix}.provenance.identity_verified")
        _require(isinstance(provenance.get("verification_method"), str) and provenance.get("verification_method"),
                 errors, f"{prefix}.provenance.verification_method: required")

        gates = _dict(candidate.get("gates"), errors, f"{prefix}.gates")
        for key in ("reachable", "inspectable", "hard_constraints_met", "no_known_critical_errors"):
            _validate_gate(gates.get(key), candidate_id, evidence, errors, f"{prefix}.gates.{key}")

        coverage_ids: set[str] = set()
        for index, raw in enumerate(_list(candidate.get("outcome_coverage"), errors, f"{prefix}.outcome_coverage")):
            item = _dict(raw, errors, f"{prefix}.outcome_coverage[{index}]")
            outcome_id = item.get("outcome_id")
            _require(outcome_id in outcomes, errors,
                     f"{prefix}.outcome_coverage[{index}].outcome_id: unknown {outcome_id!r}")
            _require(outcome_id not in coverage_ids, errors,
                     f"{prefix}.outcome_coverage: duplicate outcome {outcome_id!r}")
            if isinstance(outcome_id, str):
                coverage_ids.add(outcome_id)
            _require(isinstance(item.get("depth"), int) and 0 <= item.get("depth", -1) <= 4, errors,
                     f"{prefix}.outcome_coverage[{index}].depth: expected 0..4")
            _require(_is_number(item.get("confidence")) and 0 <= item.get("confidence", -1) <= 1, errors,
                     f"{prefix}.outcome_coverage[{index}].confidence: expected 0..1")
            _verify_refs(item.get("evidence_refs"), candidate_id, evidence, errors,
                         f"{prefix}.outcome_coverage[{index}].evidence_refs")

        prereq_ids: set[str] = set()
        for index, raw in enumerate(_list(candidate.get("prerequisite_support", []), errors,
                                           f"{prefix}.prerequisite_support")):
            item = _dict(raw, errors, f"{prefix}.prerequisite_support[{index}]")
            node_id = item.get("node_id")
            _require(node_id in nodes and nodes.get(node_id, {}).get("kind") != "outcome", errors,
                     f"{prefix}.prerequisite_support[{index}].node_id: unknown prerequisite {node_id!r}")
            _require(node_id not in prereq_ids, errors,
                     f"{prefix}.prerequisite_support: duplicate node {node_id!r}")
            if isinstance(node_id, str):
                prereq_ids.add(node_id)
            _require(item.get("status") in {"covered", "partial", "missing", "unknown"}, errors,
                     f"{prefix}.prerequisite_support[{index}].status: invalid")
            _require(_is_number(item.get("confidence")) and 0 <= item.get("confidence", -1) <= 1, errors,
                     f"{prefix}.prerequisite_support[{index}].confidence: expected 0..1")
            _verify_refs(item.get("evidence_refs"), candidate_id, evidence, errors,
                         f"{prefix}.prerequisite_support[{index}].evidence_refs")

        feature_ids: set[str] = set()
        for index, raw in enumerate(_list(candidate.get("feature_support", []), errors,
                                           f"{prefix}.feature_support")):
            item = _dict(raw, errors, f"{prefix}.feature_support[{index}]")
            feature_id = item.get("feature_id")
            _require(feature_id in features, errors,
                     f"{prefix}.feature_support[{index}].feature_id: unknown {feature_id!r}")
            _require(feature_id not in feature_ids, errors,
                     f"{prefix}.feature_support: duplicate feature {feature_id!r}")
            if isinstance(feature_id, str):
                feature_ids.add(feature_id)
            _require(item.get("status") in {"full", "partial", "none", "unknown"}, errors,
                     f"{prefix}.feature_support[{index}].status: invalid")
            _require(_is_number(item.get("confidence")) and 0 <= item.get("confidence", -1) <= 1, errors,
                     f"{prefix}.feature_support[{index}].confidence: expected 0..1")
            _verify_refs(item.get("evidence_refs"), candidate_id, evidence, errors,
                         f"{prefix}.feature_support[{index}].evidence_refs")

        criteria = _dict(candidate.get("criteria"), errors, f"{prefix}.criteria")
        for key in SEMANTIC_CRITERIA:
            _validate_score(criteria.get(key), candidate_id, evidence, errors, f"{prefix}.criteria.{key}")
        downstream = _dict(candidate.get("downstream"), errors, f"{prefix}.downstream")
        for key in DOWNSTREAM_KEYS:
            _validate_score(downstream.get(key), candidate_id, evidence, errors, f"{prefix}.downstream.{key}")
        for index, raw in enumerate(_list(candidate.get("risks", []), errors, f"{prefix}.risks")):
            risk = _dict(raw, errors, f"{prefix}.risks[{index}]")
            _require(risk.get("severity") in RISK_PENALTY, errors,
                     f"{prefix}.risks[{index}].severity: invalid")
            _require(isinstance(risk.get("resolved"), bool), errors,
                     f"{prefix}.risks[{index}].resolved: expected boolean")
            _require(isinstance(risk.get("description"), str) and risk.get("description"), errors,
                     f"{prefix}.risks[{index}].description: required")
            _verify_refs(risk.get("evidence_refs"), candidate_id, evidence, errors,
                         f"{prefix}.risks[{index}].evidence_refs")

    for evidence_id, record in evidence.items():
        _require(record.get("candidate_id") in candidates, errors,
                 f"evidence.records[{evidence_id}].candidate_id: unknown candidate {record.get('candidate_id')!r}")
    for index, item in enumerate(query.get("queries", [])):
        for candidate_id in item.get("selected_candidate_ids", []):
            _require(candidate_id in candidates, errors,
                     f"query-log.queries[{index}].selected_candidate_ids: unknown {candidate_id!r}")
    spine_count = sum("spine" in candidate.get("support_roles", []) for candidate in candidates.values())
    if spine_count < 3:
        _require(isinstance(query.get("landscape_exception"), str) and bool(query.get("landscape_exception")),
                 errors, "query-log.landscape_exception: required when fewer than three spine candidates exist")
    return candidates


def validate_inputs(data: dict[str, dict[str, Any]]) -> dict[str, Any]:
    errors: list[str] = []
    contract = data["learning-contract.json"]
    request_id = contract.get("request_id")
    for name, artifact in data.items():
        _require(artifact.get("request_id") == request_id, errors,
                 f"{name}.request_id: expected {request_id!r}")
    outcomes, features = _validate_contract(contract, errors)
    nodes = _validate_knowledge_map(data["knowledge-map.json"], outcomes, errors)
    search_ready = _validate_query_log(data["query-log.json"], errors)
    evidence = _validate_evidence(data["evidence-ledger.json"], errors)
    candidates = _validate_catalog(
        data["candidate-catalog.json"], contract, outcomes, features, nodes, evidence,
        data["query-log.json"], errors,
    )
    if errors:
        raise ValidationError(errors)
    return {
        "contract": contract,
        "outcomes": outcomes,
        "features": features,
        "nodes": nodes,
        "search_ready": search_ready,
        "evidence": evidence,
        "candidates": candidates,
    }


def load_inputs(run_dir: Path) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    data = {name: load_json(run_dir / name) for name in INPUT_FILES}
    schema_dir = Path(__file__).resolve().parent / "schemas"
    schema_errors: list[str] = []
    for name, value in data.items():
        try:
            schema_validate.validate_file(value, schema_dir / SCHEMA_FILES[name], name)
        except schema_validate.SchemaValidationError as exc:
            schema_errors.extend(exc.errors)
    if schema_errors:
        raise ValidationError(schema_errors)
    return data, validate_inputs(data)


def _score_value(item: dict[str, Any]) -> float:
    return float(item.get("score", 0)) * float(item.get("confidence", 0))


def _coverage_maps(candidate: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    outcomes = {item["outcome_id"]: item for item in candidate.get("outcome_coverage", [])}
    prereqs = {item["node_id"]: item for item in candidate.get("prerequisite_support", [])}
    features = {item["feature_id"]: item for item in candidate.get("feature_support", [])}
    return outcomes, prereqs, features


def _constraint_failures(candidate: dict[str, Any], contract: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    constraints = contract["constraints"]
    access = candidate["access"]
    if access["learner_access"] != "verified":
        failures.append("learner_access_not_verified")
    if access["audit_access"] != "verified":
        failures.append("audit_access_not_verified")
    allowed_languages = set(constraints.get("allowed_languages", []))
    if allowed_languages and not allowed_languages.intersection(candidate.get("languages", [])):
        failures.append("language_constraint_failed")
    max_cost = constraints.get("max_cost")
    if max_cost is not None:
        price = access.get("price")
        if price is None:
            failures.append("cost_unknown_under_budget_constraint")
        elif price > max_cost:
            failures.append("budget_constraint_failed")
    if constraints.get("offline_required") and not access.get("offline"):
        failures.append("offline_constraint_failed")
    if candidate.get("resource_type") in constraints.get("blocked_formats", []):
        failures.append("blocked_format")
    missing_accessibility = sorted(
        set(constraints.get("accessibility_needs", [])) - set(candidate.get("accessibility_features", []))
    )
    if missing_accessibility:
        failures.append("missing_accessibility:" + ",".join(missing_accessibility))
    return failures


def _time_score(required_hours: float, total_hours: float) -> int:
    ratio = required_hours / total_hours
    if ratio <= 1.0:
        return 4
    if ratio <= 1.10:
        return 3
    if ratio <= 1.25:
        return 2
    if ratio <= 1.50:
        return 1
    return 0


def score_candidate(candidate: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:
    contract, outcomes, features, nodes = ctx["contract"], ctx["outcomes"], ctx["features"], ctx["nodes"]
    outcome_map, prereq_map, feature_map = _coverage_maps(candidate)
    weighted_sum = 0.0
    weight_total = 0.0
    must_failures: list[str] = []
    outcome_details: list[dict[str, Any]] = []
    for outcome_id, outcome in outcomes.items():
        item = outcome_map.get(outcome_id, {})
        depth = float(item.get("depth", 0))
        confidence = float(item.get("confidence", 0))
        raw_ratio = min(depth / float(outcome["required_depth"]), 1.0)
        effective_ratio = raw_ratio * confidence
        weight = float(outcome["weight"]) * PRIORITY_FACTOR[outcome["priority"]]
        weighted_sum += weight * effective_ratio
        weight_total += weight
        if outcome["priority"] == "must" and (
            depth < outcome["required_depth"] or confidence < 0.70
        ):
            must_failures.append(f"must_outcome:{outcome_id}")
        outcome_details.append({
            "outcome_id": outcome_id,
            "required_depth": outcome["required_depth"],
            "observed_depth": int(depth),
            "confidence": round(confidence, 6),
            "effective_ratio": round(effective_ratio, 6),
            "evidence_refs": item.get("evidence_refs", []),
        })
    coverage = weighted_sum / weight_total if weight_total else 0.0

    basic_failures: list[str] = []
    if not candidate["provenance"]["identity_verified"]["value"]:
        basic_failures.append("identity_not_verified")
    for gate_name in ("reachable", "inspectable", "hard_constraints_met", "no_known_critical_errors"):
        if not candidate["gates"][gate_name]["value"]:
            basic_failures.append(f"gate:{gate_name}")
    basic_failures.extend(_constraint_failures(candidate, contract))

    qualification_failures = list(basic_failures) + must_failures
    if coverage < 0.85:
        qualification_failures.append("weighted_coverage_below_0.85")
    if candidate["required_hours"] > contract["time"]["total_hours"] * 1.10:
        qualification_failures.append("route_exceeds_110_percent_time")

    critical_prereqs: list[dict[str, Any]] = []
    for node_id, node in nodes.items():
        if node.get("kind") == "outcome" or not node.get("critical"):
            continue
        if node.get("learner_status") not in {"gap", "unknown"}:
            continue
        support = prereq_map.get(node_id, {})
        passed = support.get("status") == "covered" and support.get("confidence", 0) >= 0.70
        critical_prereqs.append({"node_id": node_id, "passed": passed})
        if not passed:
            qualification_failures.append(f"critical_prerequisite:{node_id}")

    feature_details: list[dict[str, Any]] = []
    for feature_id, feature in features.items():
        support = feature_map.get(feature_id, {})
        status, confidence = support.get("status", "unknown"), float(support.get("confidence", 0))
        passed = status == "full" and confidence >= 0.70
        feature_details.append({"feature_id": feature_id, "status": status,
                                "confidence": round(confidence, 6), "passed": passed})
        if feature["priority"] == "must" and not passed:
            qualification_failures.append(f"must_feature:{feature_id}")

    sequence = candidate["criteria"]["sequence_coherence"]
    if sequence["score"] < 3 or sequence["confidence"] < 0.65:
        qualification_failures.append("sequence_coherence_floor")
    authority = candidate["criteria"]["authority_accuracy"]
    if contract["risk_level"] == "high":
        if authority["score"] < 4 or authority["confidence"] < 0.85:
            qualification_failures.append("high_risk_authority_floor")
        if not candidate["provenance"].get("official_or_primary"):
            qualification_failures.append("high_risk_primary_source_required")
        observation_types = {
            record.get("observation_type")
            for record in ctx["evidence"].values()
            if record.get("candidate_id") == candidate["id"]
        }
        if "independent_review" not in observation_types:
            qualification_failures.append("high_risk_independent_corroboration_required")
    elif authority["score"] < 3 or authority["confidence"] < 0.75:
        qualification_failures.append("authority_accuracy_floor")
    currency = candidate["criteria"]["currency_maintenance"]
    if contract["constraints"].get("freshness") == "fast_moving":
        required_score = 4 if contract["risk_level"] == "high" else 3
        required_confidence = 0.85 if contract["risk_level"] == "high" else 0.75
        if currency["score"] < required_score or currency["confidence"] < required_confidence:
            qualification_failures.append("fast_moving_currency_floor")

    unresolved_risks = [risk for risk in candidate.get("risks", []) if not risk.get("resolved")]
    for risk in unresolved_risks:
        if risk["severity"] == "critical":
            basic_failures.append("unresolved_critical_risk")
            qualification_failures.append("unresolved_critical_risk")
        elif risk["severity"] == "high":
            qualification_failures.append("unresolved_high_risk")
    if not ctx["search_ready"]:
        qualification_failures.append("search_incomplete")

    time_score = _time_score(candidate["required_hours"], contract["time"]["total_hours"])
    components = {"outcome_coverage": coverage, "time_fit": time_score / 4.0}
    for key in SEMANTIC_CRITERIA:
        components[key] = _score_value(candidate["criteria"][key]) / 4.0
    base_score = sum(CRITERION_WEIGHTS[key] * components[key] for key in CRITERION_WEIGHTS)
    risk_penalty = min(sum(RISK_PENALTY[risk["severity"]] for risk in unresolved_risks), 20.0)
    robust_score = max(0.0, base_score - risk_penalty)

    downstream_weights = DOWNSTREAM_WEIGHTS[contract["downstream_mode"]]
    downstream_components = {
        key: _score_value(candidate["downstream"][key]) / 4.0 for key in DOWNSTREAM_KEYS
    }
    downstream_score = 100.0 * sum(
        downstream_weights[key] * downstream_components[key] for key in DOWNSTREAM_KEYS
    )
    return {
        "candidate_id": candidate["id"],
        "title": candidate["title"],
        "base_score": round(base_score, 6),
        "risk_penalty": round(risk_penalty, 6),
        "robust_score": round(robust_score, 6),
        "coverage": round(coverage, 6),
        "time_score": time_score,
        "downstream_score": round(downstream_score, 6),
        "downstream_components": {key: round(value * 100.0, 6) for key, value in downstream_components.items()},
        "component_points": {
            key: round(CRITERION_WEIGHTS[key] * components[key], 6) for key in CRITERION_WEIGHTS
        },
        "basic_failures": sorted(set(basic_failures)),
        "qualification_failures": sorted(set(qualification_failures)),
        "outcomes": outcome_details,
        "critical_prerequisites": critical_prereqs,
        "features": feature_details,
        "required_hours": candidate["required_hours"],
        "unresolved_risks": [risk["id"] for risk in unresolved_risks],
    }


def _pick(pool: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, list[str]]:
    if not pool:
        return None, []
    maximum = max(item["robust_score"] for item in pool)
    tie_pool = [item for item in pool if item["robust_score"] >= maximum - 3.0]
    tie_pool.sort(key=lambda item: (
        -item["downstream_score"], -item["coverage"], item["required_hours"], item["candidate_id"]
    ))
    return tie_pool[0], [item["candidate_id"] for item in tie_pool]


def _support_level(candidate: dict[str, Any], need: dict[str, Any]) -> float:
    outcomes, prereqs, features = _coverage_maps(candidate)
    if need["kind"] == "outcome":
        item = outcomes.get(need["source_id"], {})
        raw = min(float(item.get("depth", 0)) / float(need["required_depth"]), 1.0)
        confidence = float(item.get("confidence", 0))
        return 1.0 if raw >= 1.0 and confidence >= 0.70 else raw * confidence
    if need["kind"] == "prerequisite":
        item = prereqs.get(need["source_id"], {})
        if item.get("status") == "covered" and float(item.get("confidence", 0)) >= 0.70:
            return 1.0
        factor = {"covered": 1.0, "partial": 0.5, "missing": 0.0, "unknown": 0.0}.get(item.get("status"), 0.0)
        return factor * float(item.get("confidence", 0))
    item = features.get(need["source_id"], {})
    if item.get("status") == "full" and float(item.get("confidence", 0)) >= 0.70:
        return 1.0
    factor = {"full": 1.0, "partial": 0.5, "none": 0.0, "unknown": 0.0}.get(item.get("status"), 0.0)
    return factor * float(item.get("confidence", 0))


def _build_needs(main: dict[str, Any], ctx: dict[str, Any]) -> list[dict[str, Any]]:
    needs: list[dict[str, Any]] = []
    for outcome_id, outcome in ctx["outcomes"].items():
        need = {
            "id": f"goal:{outcome_id}", "kind": "outcome", "source_id": outcome_id,
            "required_depth": outcome["required_depth"],
            "weight": float(outcome["weight"]) * PRIORITY_FACTOR[outcome["priority"]],
            "priority": outcome["priority"],
        }
        level = _support_level(main, need)
        if level < 0.999999:
            need["current_level"] = level
            needs.append(need)
    for node_id, node in ctx["nodes"].items():
        if node.get("kind") == "outcome" or node.get("learner_status") not in {"gap", "unknown"}:
            continue
        need = {
            "id": f"prereq:{node_id}", "kind": "prerequisite", "source_id": node_id,
            "weight": 6.0 if node.get("critical") else 2.0,
            "priority": "must" if node.get("critical") else "should",
        }
        level = _support_level(main, need)
        if level < 0.999999:
            need["current_level"] = level
            needs.append(need)
    for feature_id, feature in ctx["features"].items():
        need = {
            "id": f"feature:{feature_id}", "kind": "feature", "source_id": feature_id,
            "weight": float(feature["weight"]) * PRIORITY_FACTOR[feature["priority"]],
            "priority": feature["priority"],
        }
        level = _support_level(main, need)
        if level < 0.999999:
            need["current_level"] = level
            needs.append(need)
    return needs


def select_supplements(
    main: dict[str, Any] | None,
    candidates: dict[str, dict[str, Any]],
    scorecards: dict[str, dict[str, Any]],
    ctx: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], float]:
    if main is None:
        return [], [], 0.0
    needs = _build_needs(main, ctx)
    levels = {need["id"]: float(need["current_level"]) for need in needs}
    total_hours = float(ctx["contract"]["time"]["total_hours"])
    remaining_allowance = max(0.0, total_hours * 1.10 - float(main["required_hours"]))
    supplement_budget = min(remaining_allowance, total_hours * 0.35)
    hours_used = 0.0
    selected: list[dict[str, Any]] = []
    available = {
        candidate_id: candidate for candidate_id, candidate in candidates.items()
        if candidate_id != main["id"]
        and not scorecards[candidate_id]["basic_failures"]
        and candidate["criteria"]["authority_accuracy"]["score"] >= 2
        and candidate["criteria"]["authority_accuracy"]["confidence"] >= 0.60
        and candidate["supplement_hours"] > 0
    }
    while available and len(selected) < 3:
        ranked: list[tuple[float, str, list[dict[str, Any]], float]] = []
        for candidate_id, candidate in available.items():
            hours = float(candidate["supplement_hours"])
            if hours_used + hours > supplement_budget + 1e-9:
                continue
            covered: list[dict[str, Any]] = []
            marginal_gain = 0.0
            for need in needs:
                before = levels[need["id"]]
                after = max(before, _support_level(candidate, need))
                gain = max(0.0, after - before)
                if gain > 1e-9:
                    marginal_gain += need["weight"] * gain
                    covered.append({"need_id": need["id"], "gain": round(gain, 6)})
            if marginal_gain <= 0:
                continue
            authority = _score_value(candidate["criteria"]["authority_accuracy"]) / 4.0
            role_values = [
                _score_value(candidate["criteria"]["practice_feedback"]) / 4.0,
                _score_value(candidate["criteria"]["learner_fit"]) / 4.0,
                _score_value(candidate["criteria"]["evidence_traceability"]) / 4.0,
            ]
            role_quality = max(role_values)
            quality = 0.6 * authority + 0.4 * role_quality
            utility = marginal_gain * (0.7 + 0.3 * quality) / (1.0 + hours / 8.0)
            ranked.append((utility, candidate_id, covered, hours))
        if not ranked:
            break
        ranked.sort(key=lambda item: (-item[0], item[3], item[1]))
        utility, candidate_id, covered, hours = ranked[0]
        candidate = available.pop(candidate_id)
        for cover in covered:
            need = next(item for item in needs if item["id"] == cover["need_id"])
            levels[need["id"]] = max(levels[need["id"]], _support_level(candidate, need))
        selected.append({
            "candidate_id": candidate_id,
            "title": candidate["title"],
            "supplement_hours": hours,
            "covered_needs": covered,
            "utility": round(utility, 6),
        })
        hours_used += hours
    remaining = [
        {
            "need_id": need["id"],
            "priority": need["priority"],
            "remaining_fraction": round(max(0.0, 1.0 - levels[need["id"]]), 6),
        }
        for need in needs if levels[need["id"]] < 0.999999
    ]
    return selected, remaining, round(supplement_budget, 6)


def _review_status(
    run_dir: Path,
    request_id: str,
    input_digest: str,
    required_candidate_ids: list[str],
) -> tuple[bool, dict[str, Any]]:
    path = run_dir / "semantic-review.json"
    if not path.exists():
        return False, {"status": "missing", "failures": ["semantic_review_missing"]}
    try:
        review = load_json(path)
    except ValidationError as exc:
        return False, {"status": "invalid", "failures": exc.errors}
    try:
        schema_validate.validate_file(
            review,
            Path(__file__).resolve().parent / "schemas" / "semantic-review.v1.schema.json",
            "semantic-review.json",
        )
    except schema_validate.SchemaValidationError as exc:
        return False, {"status": "invalid", "failures": exc.errors}
    failures: list[str] = []
    if review.get("schema_version") != "semantic-review.v1":
        failures.append("semantic_review_schema_version")
    if review.get("request_id") != request_id:
        failures.append("semantic_review_request_id")
    if review.get("input_digest") != input_digest:
        failures.append("semantic_review_stale_input_digest")
    reviewed = review.get("reviewed_candidate_ids", [])
    if not isinstance(reviewed, list) or not set(required_candidate_ids).issubset(set(reviewed)):
        failures.append("semantic_review_missing_top_candidates")
    checks = review.get("checks", {})
    if not isinstance(checks, dict) or not all(checks.get(key) is True for key in REVIEW_CHECKS):
        failures.append("semantic_review_checks_incomplete")
    findings = review.get("findings", [])
    if not isinstance(findings, list):
        failures.append("semantic_review_findings_invalid")
        findings = []
    for finding in findings:
        if not isinstance(finding, dict):
            failures.append("semantic_review_finding_invalid")
        elif not finding.get("resolved") and finding.get("severity") in {"high", "critical"}:
            failures.append("semantic_review_unresolved_blocking_finding")
    return not failures, {"status": "complete" if not failures else "invalid", "failures": failures}


def build_decision(run_dir: Path, data: dict[str, dict[str, Any]], ctx: dict[str, Any]) -> dict[str, Any]:
    input_digest = digest_inputs(data)
    scorecards_list = [score_candidate(candidate, ctx) for candidate in ctx["candidates"].values()]
    scorecards_list.sort(key=lambda item: (-item["robust_score"], item["candidate_id"]))
    required_review_ids = [item["candidate_id"] for item in scorecards_list[:3]]
    review_complete, review = _review_status(
        run_dir, ctx["contract"]["request_id"], input_digest, required_review_ids
    )
    for scorecard in scorecards_list:
        if not review_complete:
            scorecard["qualification_failures"] = sorted(set(
                scorecard["qualification_failures"] + ["semantic_review_incomplete"]
            ))
    scorecards = {item["candidate_id"]: item for item in scorecards_list}
    qualified_pool = [item for item in scorecards_list if not item["qualification_failures"]]
    main_scorecard, tie_pool = _pick(qualified_pool)
    selection_pool = qualified_pool
    qualification = "qualified"
    if main_scorecard is None:
        conditional_pool = [item for item in scorecards_list if not item["basic_failures"]]
        main_scorecard, tie_pool = _pick(conditional_pool)
        selection_pool = conditional_pool
        qualification = "conditional" if main_scorecard else "none"
    main_candidate = ctx["candidates"].get(main_scorecard["candidate_id"]) if main_scorecard else None
    supplements, remaining_gaps, supplement_budget = select_supplements(
        main_candidate, ctx["candidates"], scorecards, ctx
    )
    if not review_complete:
        decision_status = "draft_pending_review"
    elif ctx["search_ready"] and qualification == "qualified":
        decision_status = "ready_for_user_confirmation"
    else:
        decision_status = "needs_search_or_scope_change"
    main = None
    if main_candidate and main_scorecard:
        alternative_scores = [
            item["robust_score"] for item in selection_pool
            if item["candidate_id"] != main_scorecard["candidate_id"]
        ]
        robust_gap = (
            main_scorecard["robust_score"] - max(alternative_scores)
            if alternative_scores else None
        )
        main = {
            "candidate_id": main_candidate["id"],
            "title": main_candidate["title"],
            "canonical_url": main_candidate["canonical_url"],
            "qualification": qualification,
            "qualification_failures": main_scorecard["qualification_failures"],
            "robust_score": main_scorecard["robust_score"],
            "coverage": main_scorecard["coverage"],
            "required_hours": main_candidate["required_hours"],
            "route_summary": main_candidate["route_summary"],
            "tie_pool": tie_pool,
            "selection_indifference_band": 3.0,
            "robust_score_gap_to_best_alternative": round(robust_gap, 6) if robust_gap is not None else None,
        }
    return {
        "schema_version": "recommendation-decision.v1",
        "policy_version": POLICY_VERSION,
        "request_id": ctx["contract"]["request_id"],
        "input_files": list(INPUT_FILES),
        "input_digest": input_digest,
        "decision_status": decision_status,
        "search_ready": ctx["search_ready"],
        "semantic_review": review,
        "weights": CRITERION_WEIGHTS,
        "main": main,
        "supplements": supplements,
        "supplement_budget_hours": supplement_budget,
        "remaining_gaps": remaining_gaps,
        "scorecards": scorecards_list,
    }


def _fmt(value: float) -> str:
    return f"{value:.1f}"


def render_markdown(decision: dict[str, Any], ctx: dict[str, Any]) -> str:
    candidates = ctx["candidates"]
    scorecards = {item["candidate_id"]: item for item in decision["scorecards"]}
    lines = [f"# 学习资料推荐：{ctx['contract']['topic']}", ""]
    lines.append(f"决策状态：`{decision['decision_status']}`。")
    lines.append("")
    main = decision["main"]
    if main is None:
        lines.extend([
            "## 主推荐", "", "暂无可用的可信主推荐。所有候选均违反基础访问、来源或硬约束，不能组成学习路线。", ""
        ])
    else:
        candidate = candidates[main["candidate_id"]]
        card = scorecards[main["candidate_id"]]
        lines.extend([
            "## 主推荐", "",
            f"[{candidate['title']}]({candidate['canonical_url']}) — **{main['qualification']}**",
            "",
            f"建议路线：{candidate['route_summary']}（{candidate['required_hours']:g} 小时）。",
            "",
            f"稳健分 {_fmt(card['robust_score'])}/100；置信度修正后的目标覆盖率 {_fmt(card['coverage'] * 100)}%。",
            "",
        ])
        if main["robust_score_gap_to_best_alternative"] is not None:
            lines.append(
                "与选择池中最高分备选的稳健分差为 {}；绝对值不超过 {} 时按下游适配打破平局。".format(
                    _fmt(main["robust_score_gap_to_best_alternative"]),
                    _fmt(main["selection_indifference_band"]),
                )
            )
            lines.append("")
        if card["qualification_failures"]:
            lines.append("尚未通过的门槛：" + "、".join(f"`{item}`" for item in card["qualification_failures"]) + "。")
            lines.append("")
        strongest = sorted(card["component_points"].items(), key=lambda item: (-item[1], item[0]))[:3]
        weakest = sorted(card["component_points"].items(), key=lambda item: (item[1], item[0]))[:2]
        lines.append("主要依据：" + "；".join(f"{key} {_fmt(value)} 分" for key, value in strongest) + "。")
        lines.append("")
        lines.append("主要弱点：" + "；".join(f"{key} {_fmt(value)} 分" for key, value in weakest) + "。")
        lines.append("")
        access = candidate["access"]
        license_data = candidate["license"]
        price = "未知" if access.get("price") is None else f"{access['price']:g} {access.get('currency', '')}".strip()
        lines.append(
            f"访问与复用：学习者访问 `{access['learner_access']}`，价格 {price}，"
            f"许可 `{license_data.get('name', 'unknown')}`，改编 `{license_data['adaptation']}`。"
        )
        lines.append("")
        downstream = card["downstream_components"]
        lines.append(
            "下游适配：主线 {:.1f}，证据骨架 {:.1f}，改编 {:.1f}。".format(
                downstream["spine_fit"], downstream["evidence_backbone_fit"], downstream["adaptation_fit"]
            )
        )
        lines.append("")

    lines.extend(["## 最小补充集", ""])
    if not decision["supplements"]:
        lines.append("在当前时间约束和可证实缺口下，不增加补充资料。")
        lines.append("")
    else:
        for supplement in decision["supplements"]:
            candidate = candidates[supplement["candidate_id"]]
            need_ids = "、".join(item["need_id"] for item in supplement["covered_needs"])
            lines.append(
                f"- [{candidate['title']}]({candidate['canonical_url']})：{supplement['supplement_hours']:g} 小时；"
                f"只用于 {need_ids}。"
            )
        lines.append("")
    if decision["remaining_gaps"]:
        lines.append("仍未闭合：" + "、".join(item["need_id"] for item in decision["remaining_gaps"]) + "。")
        lines.append("")

    lines.extend(["## 主要备选", ""])
    alternatives = [item for item in decision["scorecards"] if not main or item["candidate_id"] != main["candidate_id"]][:3]
    if not alternatives:
        lines.append("没有其他已验证候选。")
    else:
        for item in alternatives:
            candidate = candidates[item["candidate_id"]]
            blockers = "无资格阻断" if not item["qualification_failures"] else "、".join(item["qualification_failures"][:3])
            lines.append(
                f"- [{candidate['title']}]({candidate['canonical_url']})：稳健分 {_fmt(item['robust_score'])}，"
                f"覆盖 {_fmt(item['coverage'] * 100)}%；关键取舍：{blockers}。"
            )
    lines.append("")
    lines.extend(["## 确认", ""])
    if decision["decision_status"] != "ready_for_user_confirmation":
        lines.append("该结果尚未完成搜索/语义复核，不能请求用户批准。")
    elif main and main["qualification"] != "none":
        lines.append(
            f"请确认是否采用“{main['title']}”及上述 {main['required_hours']:g} 小时路线作为教学主线。"
        )
    else:
        lines.append("当前没有可批准的主线；需要继续检索或放宽明确约束。")
    lines.append("")
    return "\n".join(lines)


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run(run_dir: Path) -> tuple[dict[str, Any], str]:
    data, ctx = load_inputs(run_dir)
    decision = build_decision(run_dir, data, ctx)
    try:
        schema_validate.validate_file(
            decision,
            Path(__file__).resolve().parent / "schemas" / "recommendation-decision.v1.schema.json",
            "decision.json",
        )
    except schema_validate.SchemaValidationError as exc:
        raise ValidationError(exc.errors) from exc
    markdown = render_markdown(decision, ctx)
    decision_path = run_dir / "decision.json"
    markdown_path = run_dir / "recommendation.md"
    approval_path = run_dir / "approval.json"
    if approval_path.exists() and decision_path.exists():
        existing = load_json(decision_path)
        if existing != decision:
            raise ValidationError(["approved run is immutable: computed decision differs from decision.json"])
        if markdown_path.exists() and markdown_path.read_text(encoding="utf-8") != markdown:
            raise ValidationError(["approved run is immutable: computed recommendation differs from recommendation.md"])
        return decision, markdown
    write_json(decision_path, decision)
    markdown_path.write_text(markdown, encoding="utf-8")
    return decision, markdown


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="Directory containing the five required input artifacts")
    args = parser.parse_args()
    try:
        decision, _ = run(args.run_dir.resolve())
    except ValidationError as exc:
        print(json.dumps({"ok": False, "errors": exc.errors}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2
    print(json.dumps({
        "ok": True,
        "decision_status": decision["decision_status"],
        "main": decision["main"],
        "input_digest": decision["input_digest"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

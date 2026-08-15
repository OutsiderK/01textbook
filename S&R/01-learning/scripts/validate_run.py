#!/usr/bin/env python3
"""Validate a complete 01-learning run and reproduce its generated decision."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import recommend
import schema_validate


def _approval_errors(run_dir: Path, decision: dict[str, Any]) -> list[str]:
    path = run_dir / "approval.json"
    if not path.exists():
        return []
    errors: list[str] = []
    try:
        approval = recommend.load_json(path)
    except recommend.ValidationError as exc:
        return exc.errors
    try:
        schema_validate.validate_file(
            approval,
            Path(__file__).resolve().parent / "schemas" / "approval.v1.schema.json",
            "approval.json",
        )
    except schema_validate.SchemaValidationError as exc:
        return exc.errors
    if approval.get("schema_version") != "approval.v1":
        errors.append("approval.json.schema_version: expected approval.v1")
    if approval.get("request_id") != decision.get("request_id"):
        errors.append("approval.json.request_id: does not match decision")
    if approval.get("approval_actor") != "user":
        errors.append("approval.json.approval_actor: only user approval is valid")
    if not isinstance(approval.get("approval_text"), str) or not approval.get("approval_text"):
        errors.append("approval.json.approval_text: original text required")
    if decision.get("decision_status") != "ready_for_user_confirmation":
        errors.append("approval.json: decision was not ready for confirmation")
    main = decision.get("main")
    if not main or main.get("qualification") == "none":
        errors.append("approval.json: decision has no approvable main")
    elif approval.get("candidate_id") != main.get("candidate_id"):
        errors.append("approval.json.candidate_id: does not match decision main")
    decision_path = run_dir / "decision.json"
    if decision_path.exists() and approval.get("decision_digest") != recommend.file_digest(decision_path):
        errors.append("approval.json.decision_digest: does not bind exact decision.json bytes")
    return errors


def validate(run_dir: Path, require_ready: bool = False) -> tuple[dict[str, Any], int]:
    errors: list[str] = []
    decision: dict[str, Any] | None = None
    try:
        data, ctx = recommend.load_inputs(run_dir)
        computed = recommend.build_decision(run_dir, data, ctx)
        schema_validate.validate_file(
            computed,
            Path(__file__).resolve().parent / "schemas" / "recommendation-decision.v1.schema.json",
            "decision.json",
        )
        rendered = recommend.render_markdown(computed, ctx)
        decision_path = run_dir / "decision.json"
        markdown_path = run_dir / "recommendation.md"
        if not decision_path.exists():
            errors.append("decision.json: missing; run recommend.py")
        else:
            decision = recommend.load_json(decision_path)
            if decision != computed:
                errors.append("decision.json: differs from deterministic recomputation")
        if not markdown_path.exists():
            errors.append("recommendation.md: missing; run recommend.py")
        elif markdown_path.read_text(encoding="utf-8") != rendered:
            errors.append("recommendation.md: differs from deterministic rendering")
        errors.extend(_approval_errors(run_dir, computed))
        decision = computed
        if require_ready and computed.get("decision_status") != "ready_for_user_confirmation":
            errors.append("decision is not ready_for_user_confirmation")
    except (recommend.ValidationError, schema_validate.SchemaValidationError) as exc:
        errors.extend(exc.errors)

    validation = {
        "schema_version": "run-validation.v1",
        "valid": not errors,
        "require_ready": require_ready,
        "policy_version": recommend.POLICY_VERSION,
        "errors": errors,
        "input_digest": decision.get("input_digest") if decision else None,
        "decision_status": decision.get("decision_status") if decision else None,
        "decision_digest": (
            recommend.file_digest(run_dir / "decision.json") if (run_dir / "decision.json").exists() else None
        ),
    }
    try:
        schema_validate.validate_file(
            validation,
            Path(__file__).resolve().parent / "schemas" / "run-validation.v1.schema.json",
            "validation.json",
        )
    except schema_validate.SchemaValidationError as exc:
        validation["valid"] = False
        validation["errors"].extend(exc.errors)
    recommend.write_json(run_dir / "validation.json", validation)
    return validation, 0 if not errors else 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--require-ready", action="store_true", help="Fail unless the decision is ready for user confirmation")
    args = parser.parse_args()
    validation, status = validate(args.run_dir.resolve(), require_ready=args.require_ready)
    stream = sys.stdout if status == 0 else sys.stderr
    print(json.dumps(validation, ensure_ascii=False, indent=2), file=stream)
    return status


if __name__ == "__main__":
    raise SystemExit(main())

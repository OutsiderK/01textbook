#!/usr/bin/env python3
"""Recompute and validate a complete 01-Learning v2 recommendation run."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import recommend


def validate(
    run_dir: Path,
    require_ready: bool = False,
    require_approved: bool = False,
) -> tuple[dict[str, Any], int]:
    errors: list[str] = []
    decision: dict[str, Any] | None = None
    handoff: dict[str, Any] | None = None
    try:
        data, ctx = recommend.load_inputs(run_dir)
        decision = recommend.build_decision(run_dir, data, ctx)
        markdown = recommend.render_markdown(decision, ctx)
        handoff = recommend.build_handoff(run_dir, decision, ctx)

        decision_path = run_dir / "decision.json"
        markdown_path = run_dir / "recommendation.md"
        handoff_path = run_dir / "handoff.json"
        if not decision_path.exists():
            errors.append("decision.json: missing; run recommend.py")
        elif recommend.load_json(decision_path) != decision:
            errors.append("decision.json: differs from deterministic recomputation")
        if not markdown_path.exists():
            errors.append("recommendation.md: missing; run recommend.py")
        elif markdown_path.read_text(encoding="utf-8") != markdown:
            errors.append("recommendation.md: differs from deterministic rendering")
        if not handoff_path.exists():
            errors.append("handoff.json: missing; run recommend.py")
        elif recommend.load_json(handoff_path) != handoff:
            errors.append("handoff.json: differs from deterministic recomputation")

        approval_exists = (run_dir / "approval.json").exists()
        approved, approval_errors, _ = recommend.approval_status(run_dir, decision)
        if approval_exists and not approved:
            errors.extend(f"approval.json: {item}" for item in approval_errors)
        if require_ready and decision.get("decision_status") != "ready_for_user_confirmation":
            errors.append("decision is not ready_for_user_confirmation")
        if require_approved and not approved:
            errors.append("decision does not have a valid user approval")
        if require_approved and handoff.get("status") != "approved":
            errors.append("handoff is not approved")
    except recommend.ValidationError as exc:
        errors.extend(exc.errors)

    validation = {
        "schema_version": "run-validation.v2",
        "valid": not errors,
        "require_ready": require_ready,
        "require_approved": require_approved,
        "policy_version": recommend.POLICY_VERSION,
        "errors": errors,
        "input_digest": decision.get("input_digest") if decision else None,
        "decision_status": decision.get("decision_status") if decision else None,
        "decision_digest": recommend.decision_digest(decision) if decision else None,
        "handoff_status": handoff.get("status") if handoff else None,
    }
    recommend.write_json(run_dir / "validation.json", validation)
    return validation, 0 if not errors else 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--require-ready", action="store_true")
    parser.add_argument("--require-approved", action="store_true")
    args = parser.parse_args()
    validation, status = validate(
        args.run_dir.resolve(),
        require_ready=args.require_ready,
        require_approved=args.require_approved,
    )
    stream = sys.stdout if status == 0 else sys.stderr
    print(json.dumps(validation, ensure_ascii=False, indent=2), file=stream)
    return status


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Create a non-destructive 01-Learning v2 run skeleton."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


AUTHORING_FILES = ("learning-brief.json", "target-map.json", "research-catalog.json")


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def initialize(
    run_dir: Path,
    request_id: str,
    topic: str,
    total_hours: float,
    language: str,
    region: str,
) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    existing = [name for name in AUTHORING_FILES if (run_dir / name).exists()]
    if existing:
        raise FileExistsError(
            "refusing to overwrite existing authoring files: " + ", ".join(existing)
        )
    brief = {
        "schema_version": "learning-brief.v2",
        "request_id": request_id,
        "topic": topic,
        "goal_summary": "TODO: state the learner's intended real-world performance.",
        "outcomes": [
            {
                "id": "g1",
                "statement": "TODO: Given conditions, the learner can perform an observable action.",
                "priority": "must",
                "weight": 5,
                "required_depth": 3,
                "mastery_evidence": "TODO: describe an assessment or artifact that would demonstrate success.",
            }
        ],
        "learner": {
            "current_level": "unknown",
            "baseline_confidence": "low",
            "known_topics": [],
            "gaps": [],
            "baseline_evidence": [],
            "languages": [language],
            "domain_context": "TODO",
        },
        "time": {
            "total_hours": total_hours,
            "hours_per_week": None,
            "deadline": None,
            "session_minutes": None,
        },
        "constraints": {
            "max_cost": None,
            "currency": None,
            "offline_required": False,
            "allowed_languages": [language],
            "blocked_formats": [],
            "accessibility_needs": [],
            "device_limits": [],
            "available_tools": [],
            "region": region,
            "freshness": "standard",
        },
        "preferences": {
            "format_rank": [],
            "theory_practice": "balanced",
            "interaction": "self_paced",
            "example_context": "TODO",
        },
        "resource_requirements": [],
        "risk_level": "low",
        "downstream_mode": "both",
        "user_statements": [],
        "assumptions": [],
        "unknowns": [],
    }
    target = {
        "schema_version": "target-map.v2",
        "request_id": request_id,
        "map_status": "provisional",
        "frozen_at": None,
        "revision_notes": [],
        "nodes": [
            {
                "id": "goal-g1",
                "label": "TODO: outcome label",
                "kind": "outcome",
                "outcome_id": "g1",
                "learner_status": "gap",
                "importance": "critical",
            }
        ],
        "edges": [],
    }
    research = {
        "schema_version": "research-catalog.v2",
        "request_id": request_id,
        "search_status": "incomplete",
        "landscape_exception": None,
        "queries": [],
        "evidence": [],
        "candidates": [],
        "blocking_gaps": [
            {
                "id": "gap-initial-research",
                "description": "Discovery and representative source inspection have not been completed.",
                "target_ids": ["g1"],
                "resolved": False,
            }
        ],
    }
    write_json(run_dir / "learning-brief.json", brief)
    write_json(run_dir / "target-map.json", target)
    write_json(run_dir / "research-catalog.json", research)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--request-id", required=True)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--total-hours", required=True, type=float)
    parser.add_argument("--language", default="zh-CN")
    parser.add_argument("--region", default="CN")
    args = parser.parse_args()
    if args.total_hours <= 0:
        parser.error("--total-hours must be positive")
    try:
        initialize(
            args.run_dir.resolve(), args.request_id, args.topic,
            args.total_hours, args.language, args.region,
        )
    except FileExistsError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps({
        "ok": True,
        "run_dir": str(args.run_dir.resolve()),
        "created": list(AUTHORING_FILES),
        "next": "Complete the contract and target map, research candidates, then run recommend.py.",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

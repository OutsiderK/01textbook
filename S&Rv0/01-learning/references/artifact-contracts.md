# Artifact contracts

## Contents

1. General integrity rules
2. Learning brief
3. Target map
4. Research catalog
5. Semantic review
6. Generated artifacts
7. Approval and revision

## 1. General integrity rules

Use UTF-8 JSON and the exact v2 schema-version strings. Use stable IDs made of
letters, digits, `.`, `_`, and `-`. Keep `request_id` identical across all
artifacts. Candidate and evidence references are exact; never fuzzy-match a
title.

The Python harness is the executable contract. `scripts/init_run.py` creates
the minimum authoring structure. Generated files must never be hand-edited.

## 2. `learning-brief.json`

Use `learning-brief.v2`. Required groups are:

- topic and `goal_summary`;
- at least one measurable outcome, with at least one `must`;
- learner baseline, languages, context, and baseline confidence;
- positive total hours and optional weekly/deadline/session details;
- constraints and preferences;
- resource requirements;
- risk level and downstream mode;
- user statements, assumptions, and unknowns.

Each assumption has `id`, `statement`, `reason`, and `status` (`proposed` or
`accepted`). Each unknown has `id`, `question`, and `blocking`. A blocking
unknown prevents ready status.

## 3. `target-map.json`

Use `target-map.v2`.

- Every contract outcome appears exactly once as an `outcome` node.
- Other nodes are `prerequisite` or `concept`.
- `from` is the dependent and `to` is what it requires.
- All nodes/edges exist, IDs are unique, and the graph is acyclic.
- A frozen map has `frozen_at` and no unresolved low-confidence critical edge
  based only on `model_hypothesis`.

An outcome node has `outcome_id`; other nodes use `importance`. Every node has
learner state. Edges carry confidence, basis, and optional evidence refs.

## 4. `research-catalog.json`

Use `research-catalog.v2` with four arrays.

### Queries

Each query has `id`, exact `query`, `family`, `ecosystem`, `executed_at`,
`target_ids`, and `selected_candidate_ids`. `target_ids` refer to outcome IDs
or target-map node IDs. Search closure is recomputed; the declared
`search_status` is only an Agent assertion.

### Evidence

Each record follows [discovery-evidence.md](discovery-evidence.md). Evidence
belongs to exactly one candidate. A candidate may cite only its own records.

### Candidates

Each candidate contains:

- identity, creator, canonical URL, type, ecosystem, language, edition/version;
- support roles and route units;
- a supplement plan naming its exact route-unit IDs and hours;
- access, license, provenance and four basic evidence-backed gates;
- outcome, prerequisite, and feature support;
- eight semantic judgments (coverage and time are derived);
- downstream `spine_fit`, `audit_fit`, and `adaptation_fit` judgments;
- risks and a material weakness.

Evidence-backed boolean:

```json
{
  "value": true,
  "evidence_refs": ["ev-access"],
  "rationale": "Opened the complete route under the learner's constraints."
}
```

Evidence-backed score:

```json
{
  "score": 3,
  "confidence": "high",
  "evidence_refs": ["ev-sample-1", "ev-assessment"],
  "rationale": "The inspected sequence and tasks align to the target."
}
```

Coverage support:

```json
{
  "outcome_id": "g1",
  "depth": 3,
  "confidence": "high",
  "evidence_refs": ["ev-unit", "ev-task"],
  "route_unit_ids": ["unit-3", "unit-4"],
  "rationale": "Instruction plus an unseen task supports independent use."
}
```

Route units have `id`, `title`, `content_hours`, `practice_hours`, `required`,
`confidence`, and `evidence_refs`. Outcome, prerequisite, and feature support
must name the exact route units that supply it. The harness counts coverage only
when those units are part of the proposed main route. A supplement names its own
route-unit IDs, and its declared hours must equal their summed content and
practice hours.

### Blocking gaps

Each gap has `id`, `description`, `target_ids`, and `resolved`. Any unresolved
gap blocks computed search closure.

## 5. `semantic-review.json`

Create only after the first deterministic pass. Use `semantic-review.v2` and
bind it to `decision.json.input_digest`:

```json
{
  "schema_version": "semantic-review.v2",
  "request_id": "...",
  "input_digest": "sha256:...",
  "reviewed_candidate_ids": ["main", "runner-up", "third"],
  "checks": {
    "winner_weakest_component_rechecked": true,
    "must_outcome_locators_rechecked": true,
    "critical_prerequisites_rechecked": true,
    "access_version_duration_rechecked": true,
    "runner_up_difference_rechecked": true,
    "disconfirming_evidence_rechecked": true,
    "no_snippet_or_memory_evidence": true
  },
  "findings": [],
  "completed_at": "2026-01-01T00:00:00Z"
}
```

A finding has `id`, `candidate_id`, `severity`, `description`, and `resolved`.
Unresolved high/critical findings block readiness. Any changed authoring input
invalidates the review digest.

## 6. Generated artifacts

`recommend.py` deterministically emits:

- `decision.json`: policy version, input digest, computed search closure,
  scorecards, gates, main, stability, supplements, and remaining gaps;
- `recommendation.md`: user-facing explanation and confirmation request;
- `handoff.json`: both resource-led and model-led handoff views, with status
  `pending_user_confirmation` or `approved`;
- `validation.json` is emitted by `validate_run.py`.

Re-running on identical authoring inputs and review produces byte-stable JSON
apart from no runtime timestamp fields in generated artifacts.

## 7. Approval and revision

Create `approval.json` only after explicit confirmation:

```json
{
  "schema_version": "approval.v2",
  "request_id": "...",
  "decision_digest": "sha256:<exact decision.json bytes>",
  "candidate_id": "...",
  "route_unit_ids": ["unit-1", "unit-2"],
  "approval_actor": "user",
  "approval_text": "<original user text>",
  "approved_at": "<ISO-8601>"
}
```

The selected candidate and exact required route-unit IDs must match the
decision. Approval is invalid if the decision is not ready. A changed contract,
map, catalog, selected route, edition, access state, evidence, or decision
requires a new run/revision and new approval.

# Artifact contracts

## Contents

1. General rules
2. Input artifacts
3. Semantic review
4. Generated decision
5. Approval
6. Revision and integrity

## 1. General rules

Use UTF-8 JSON with exact `schema_version` values. Use stable IDs containing
letters, digits, `_`, `.`, or `-`. Keep `request_id` identical across every
artifact. Resolve all evidence and candidate references exactly; no fuzzy title
matching is allowed.

The JSON Schemas in `scripts/schemas/` define field types and enumerations. The
Python harness adds cross-artifact checks that JSON Schema cannot express.

## 2. Input artifacts

### `learning-contract.json`

Use `learning-contract.v1`. See `learning-contract.md`. Outcome IDs and resource
requirement IDs must be unique. `total_hours` must be positive. Preserve user
statements, assumptions, and unknowns.

### `knowledge-map.json`

Use `knowledge-map.v1`. Each outcome ID must appear exactly once as an outcome
node. Edges use `from` = dependent and `to` = prerequisite. Nodes and edges
must form an acyclic directed graph. A critical node with learner status `gap`
or `unknown` becomes a main-candidate coverage requirement.

### `query-log.json`

Use `query-log.v1`. Record:

- `search_status`: `complete` or `incomplete`;
- all six closure booleans;
- a nonempty `landscape_exception` if fewer than three viable spines exist;
- queries with exact text, ecosystem, execution time, and selected IDs.

The six closure keys are:

```text
spine_breadth_checked
ecosystem_diversity_checked
must_outcomes_searched
critical_gaps_searched
winner_disconfirmation_searched
top_candidate_rechecked
```

### `evidence-ledger.json`

Use `evidence-ledger.v1`. Evidence IDs must be unique. Each record must name a
candidate, URL, exact locator, observed claim, observation type, and ISO-8601
timestamp. The candidate may use only its own records.

### `candidate-catalog.json`

Use `candidate-catalog.v1`. Every candidate contains:

- identity and route metadata;
- learner and audit access, cost, language, license, and hours;
- evidence-backed provenance and four hard gate declarations;
- outcome, prerequisite, and required-feature support;
- all eight semantic criteria plus modality fit;
- `spine_fit`, `evidence_backbone_fit`, and `adaptation_fit`;
- risks and support roles.

Use this exact score object everywhere:

```json
{
  "score": 3,
  "confidence": 0.85,
  "evidence_refs": ["ev-1"],
  "rationale": "Observed sequence and assessment support the judgment."
}
```

Use evidence-backed boolean gates:

```json
{
  "value": true,
  "evidence_refs": ["ev-access"],
  "rationale": "Opened from the learner's region without an account."
}
```

## 3. Semantic review

After the first `recommend.py` run, create `semantic-review.json` using
`semantic-review.v1`. Bind it to `decision.json.input_digest`; inspect the
reported top candidates and record:

```json
{
  "schema_version": "semantic-review.v1",
  "request_id": "...",
  "input_digest": "sha256:...",
  "reviewed_candidate_ids": ["candidate-a", "candidate-b"],
  "checks": {
    "winner_weakest_criterion_rechecked": true,
    "must_outcome_locators_rechecked": true,
    "access_version_hours_rechecked": true,
    "top_alternative_rejections_rechecked": true,
    "no_search_snippet_evidence": true
  },
  "findings": [],
  "completed_at": "2026-01-01T00:00:00Z"
}
```

If review changes an input artifact, rerun the recommender, discard the stale
review, and review the new digest. The final run becomes
`ready_for_user_confirmation` only with an exact, complete review.

## 4. Generated decision

Never hand-edit `decision.json` or `recommendation.md`. `recommend.py` emits:

- exact input filenames and `input_digest`;
- policy version and weights;
- scorecards, gates, coverage, penalties, and downstream scores;
- main candidate and `qualified`, `conditional`, or `none` status;
- supplement IDs, covered needs, hours, and remaining gaps;
- search and semantic-review readiness; a reviewed but unqualified result uses
  `needs_search_or_scope_change` and cannot be approved;
- a reproducible explanation in Markdown.

`validate_run.py` recomputes the decision in memory and compares it with the
stored file. A mismatch fails.

## 5. Approval

Create `approval.json` only after the user explicitly confirms the exact main
candidate and route. Use:

```json
{
  "schema_version": "approval.v1",
  "request_id": "...",
  "decision_digest": "sha256:<hash of exact decision.json bytes>",
  "candidate_id": "...",
  "route_summary": "...",
  "approval_actor": "user",
  "approval_text": "<original user text>",
  "approved_at": "<ISO-8601>"
}
```

The candidate ID must equal the decision's main candidate. Approval is invalid
when the decision is not ready, qualification is `none`, the digest differs,
or the actor is not `user`.

## 6. Revision and integrity

Treat approved runs as immutable. When needs, source versions, access, scores,
evidence, or the selected route change, create a new run/revision and request
new approval. Keep retrieval timestamps so stale access and currency can be
detected later.

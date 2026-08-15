---
name: 01-learning
description: Turn a learner's goal, current knowledge, available time, constraints, and learning preferences into a traceable learning-resource recommendation. Use when Codex must discover and compare books, PDFs, slides, course sites, videos, documentation, exercises, or other learning materials; choose one evidence-backed main resource; select only gap-filling supplements; explain the decision; or produce a source bundle usable by either a resource-led textbook workflow or a model-led knowledge-DAG workflow.
---

# 01-Learning source discovery and recommendation

Build a recommendation that is useful on its own and safe to hand to a later
textbook pipeline. Optimize for the learner's demonstrated outcome, not for
resource popularity or preference matching alone.

## Non-negotiable boundary

Split responsibility deliberately:

- Let the Agent interpret the request, draft measurable outcomes and a
  prerequisite DAG, browse, inspect sources, and make evidence-backed semantic
  judgments.
- Let `scripts/recommend.py` validate exact references, apply gates, reproduce
  scores, select the main candidate, and greedily select minimal supplements.
- Never let a keyword rule invent learning needs or source quality.
- Never let an Agent's prose score bypass the deterministic harness.
- Never recommend from search snippets alone. Inspect the canonical resource,
  a publisher/author page, a table of contents/syllabus, and representative
  teaching or assessment material when available.
- Never force a qualified main resource. Surface the best inspected candidate,
  but label it `conditional` or reject it when evidence or fit is insufficient.

## Route the workflow

1. Read [learning-contract.md](references/learning-contract.md) and translate
   the user's ordinary-language request into `learning-contract.json`. Preserve
   statements, assumptions, and unknowns separately. Ask at most three blocking
   questions; use explicit, conservative defaults for non-blocking unknowns.
2. Draft `knowledge-map.json`: outcome nodes, prerequisite/concept nodes, and
   `requires` edges. Keep it small enough to evaluate. Validate that it is
   acyclic and that every outcome appears in the map.
3. Read [source-evidence-policy.md](references/source-evidence-policy.md), then
   search independently across at least three query families and at least two
   resource ecosystems. Log every material query in `query-log.json`.
4. Normalize plausible results into `candidate-catalog.json`; deduplicate
   mirrors, excerpts, editions, and playlists that represent the same learning
   path. Record observations in `evidence-ledger.json` with canonical URL,
   locator, observed claim, and retrieval time.
5. Read [recommendation-algorithm.md](references/recommendation-algorithm.md).
   Apply hard eligibility gates before scoring. Score only against the anchored
   0--4 rubrics and attach evidence to every non-derived judgment. Treat format
   preferences as soft unless the user made them constraints.
6. Ensure the search closure conditions are met: inspect at least three viable
   spine candidates when the web/source landscape permits; include at least one
   credible alternative to the apparent winner; cover every must outcome with
   evidence from at least one candidate; and run one targeted search for each
   unresolved critical gap. Otherwise report `search_incomplete`.
7. Run the first deterministic pass:

   ```bash
   python3 scripts/recommend.py RUN_DIR
   ```

8. Inspect the top three scorecards semantically. Recheck the winner's weakest
   criterion, every rejected top alternative's decisive disadvantage, current
   access, edition/version, route hours, and every must-outcome locator. Correct
   the input evidence or scores. Write `semantic-review.json` bound to the exact
   `input_digest`; never edit `decision.json` by hand.
9. Rerun and require a ready decision:

   ```bash
   python3 scripts/recommend.py RUN_DIR
   python3 scripts/validate_run.py RUN_DIR --require-ready
   ```

10. Present `recommendation.md` to the user. Ask the user to confirm the exact
   main candidate and route. A recommendation is not approval.
11. On approval, persist `approval.json` containing the exact decision hash,
    candidate ID, route summary, user's original approval text, and timestamp.
    A changed decision requires new approval.

## Required run layout

Use one directory per immutable recommendation attempt:

```text
RUN_DIR/
├── learning-contract.json
├── knowledge-map.json
├── query-log.json
├── evidence-ledger.json
├── candidate-catalog.json
├── semantic-review.json       # after the first deterministic pass
├── decision.json              # generated
├── recommendation.md          # generated
├── validation.json            # generated
└── approval.json              # only after explicit user approval
```

Read [artifact-contracts.md](references/artifact-contracts.md) before creating
these files. Treat a changed input as a new run or revision; do not silently
overwrite an approved decision.

## Search strategy

Generate query families from the contract and DAG, not one broad topic query:

- outcome + required performance/depth;
- prerequisite + learner level;
- full course/textbook/syllabus + exercises/assessment;
- authoritative organization, original author, publisher, or official docs;
- format/language/region/access constraints;
- missing coverage, known errata, update status, and alternatives.

Prefer the canonical creator/publisher/institution record for identity and
scope. Use reviews only as secondary evidence. For fast-moving or high-stakes
domains, verify currency and claims against current primary/official sources.

## Main and supplement semantics

- Call a source `qualified` only when it passes every hard gate, supports all
  must outcomes to required depth, reaches weighted coverage >= 0.85, fits
  within 110% of the total time, and clears authority/coherence confidence
  floors.
- Call the highest robust scorer `conditional` when it is inspectable and
  credible but misses a remediable gate. State the blockers; do not claim that
  the learner can meet the goal from it alone.
- Use at most three supplements. Assign each one a single explicit job such as
  prerequisite bridge, practice/feedback, omitted outcome, lab, visual, or
  reference authority. Stop adding sources when marginal coverage is zero or
  the route exceeds the learner's time.
- Keep the main source responsible for the learning path. Supplements must not
  conceal a fundamentally unsuitable main source.

## Support both downstream architectures

Always report three independent downstream scores:

- `spine_fit`: suitability as the actual teaching sequence;
- `evidence_backbone_fit`: suitability for auditing a model-drafted knowledge
  DAG and supplying precise evidence;
- `adaptation_fit`: granularity, license, and extractability for lawful reuse.

Choose the main source primarily by learner outcome. Use downstream fit only as
a tie-breaker within three robust-score points. A closed or non-adaptable book
may still be an excellent learning recommendation while being a poor source for
derivative textbook production; say so explicitly.

## Fail closed

Stop qualification and report the exact blocker when:

- a must outcome, critical prerequisite, source identity, access condition, or
  hard constraint is unknown;
- a score lacks an exact evidence reference;
- the knowledge map is cyclic or references unknown nodes;
- the main route duration is absent or implausible;
- a critical error or unresolved high-severity risk exists;
- the candidate is only a search snippet, mirror, promotional page, or
  uninspected recommendation list;
- high-stakes claims lack current authoritative evidence;
- search closure or exact-digest top-three semantic review is incomplete.

Report uncertainty and the next search needed. Absence of a qualified main is
valid output; fabricated confidence is not.

## Output to the user

Lead with the main candidate, qualification, route hours, and why it best fits
the learner. Then show:

1. outcome coverage and prerequisite fit;
2. the minimal supplement map and exact purpose of each source;
3. the top alternatives and decisive trade-offs;
4. access, cost, language, edition/version, license/reuse limits, and freshness;
5. evidence confidence, unresolved risks, and what was directly inspected;
6. a concise confirmation question naming the exact main source and route.

Do not expose decimal-heavy pseudo-precision. Round displayed scores to one
decimal and explain the few criteria that actually changed the decision.

## Bundled resources

- [learning-contract.md](references/learning-contract.md): intake fields,
  defaults, and blocking-question policy.
- [source-evidence-policy.md](references/source-evidence-policy.md): discovery,
  provenance, inspection, rights, and search-closure rules.
- [recommendation-algorithm.md](references/recommendation-algorithm.md): gates,
  anchored rubrics, robust scoring, tie-breaking, and supplement selection.
- [artifact-contracts.md](references/artifact-contracts.md): exact artifact and
  evidence-reference requirements.
- [research-basis.md](references/research-basis.md): authoritative design basis
  and intentionally limited inferences.
- `scripts/schemas/`: strict JSON Schemas for the core inputs and decision.
- `scripts/recommend.py`: deterministic ranker and report renderer.
- `scripts/validate_run.py`: cross-artifact and decision integrity validator.

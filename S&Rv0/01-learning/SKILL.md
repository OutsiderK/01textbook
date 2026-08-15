---
name: 01-learning
description: Research, inspect, compare, and recommend trustworthy learning resources from a learner's goal, baseline, available time, constraints, and preferences. Use when Codex must recommend one main book, PDF, course, documentation site, video series, slide set, or other coherent learning path; select minimal gap-specific supplements; explain why the choice fits this learner; or prepare a traceable source handoff for either a resource-led textbook or a model-drafted knowledge-DAG textbook workflow.
---

# 01-Learning

Produce a recommendation that is useful by itself and safe to hand to a later
textbook workflow. Optimize for demonstrable learning outcomes within the
learner's constraints. Do not optimize for fame, ratings, or format preference
alone.

## Keep this responsibility split

- Let the Agent translate the request into measurable outcomes, draft a small
  prerequisite DAG, browse, inspect heterogeneous sources, and make anchored
  semantic judgments.
- Let `scripts/recommend.py` validate cross-artifact references, recompute
  search closure, enforce gates, score candidates, select one main resource,
  select minimal supplements, and render the report and downstream handoff.
- Treat model memory as a discovery prior only. Never use it as current access,
  edition, coverage, quality, or reputation evidence.
- Treat forum and learner discussions as useful evidence of friction, pacing,
  missing explanations, and learner experience. Never let popularity or
  testimonials establish correctness or outcome coverage.

## Run the workflow

1. Read [learning-brief.md](references/learning-brief.md). Convert the request
   into `learning-brief.json`. Separate user statements, accepted assumptions,
   and unknowns. Ask at most three blocking questions; use labeled conservative
   defaults for non-blocking unknowns.
2. Create `target-map.json` before ranking candidates. Include 5--15 observable
   outcomes and only the prerequisite/concept nodes needed to judge entry and
   progression. Mark its status `provisional` during discovery and `frozen`
   before candidate scoring. A frozen map prevents changing the goal to favor a
   familiar candidate.
3. Read [discovery-evidence.md](references/discovery-evidence.md). Search the
   query matrix: main-path, outcome, prerequisite, assessment/practice,
   alternatives, community experience, and disconfirmation. Use at least three
   ecosystems when the landscape permits.
4. Build a longlist, then inspect a shortlist rather than scoring search
   results. Normalize all findings into `research-catalog.json`. For each main
   candidate inspect its canonical identity, syllabus/TOC, at least two
   representative instructional locations, one assessment/practice location,
   access/version, and material limitations when available.
5. Read [recommendation-policy.md](references/recommendation-policy.md). Apply
   the anchored 0--4 rubrics. Attach exact evidence records to every coverage,
   gate, duration, criterion, risk, and downstream-fit judgment. Use confidence
   bands `high`, `medium`, or `low`; the harness caps them when the cited
   evidence is too weak.
6. Freeze the target map and close discovery. At minimum, inspect three viable
   spine candidates, one credible cross-ecosystem alternative, evidence for
   every must outcome and critical prerequisite, and one disconfirming search
   for the apparent winner. If the real landscape is smaller, record the
   exception. The script recomputes these conditions from the log.
7. Run the deterministic draft:

   ```bash
   python3 scripts/recommend.py RUN_DIR
   ```

8. Review the reported top three. Recheck the tentative winner's weakest
   component, every must-outcome locator, route hours, access and version, the
   decisive difference from the runner-up, and the negative/disconfirming
   evidence. Create `semantic-review.json` bound to the emitted `input_digest`.
   If any input changes, discard the stale review and review the new digest.
9. Rerun and validate:

   ```bash
   python3 scripts/recommend.py RUN_DIR
   python3 scripts/validate_run.py RUN_DIR --require-ready
   ```

10. Present `recommendation.md`. Ask the user to confirm the exact main
    candidate and route. Do not infer approval from the original request.
11. After explicit confirmation, write `approval.json` with the exact decision
    digest and original approval text, then rerun validation. Only an approved
    `handoff.json` may enter a downstream textbook workflow.

## Required run layout

```text
RUN_DIR/
├── learning-brief.json       # user contract; Agent-authored
├── target-map.json           # frozen outcome/prerequisite DAG; Agent-authored
├── research-catalog.json     # queries, evidence, candidates; Agent-authored
├── semantic-review.json      # Agent-authored after first pass
├── decision.json             # generated; never edit
├── recommendation.md         # generated; never edit
├── handoff.json              # generated; approval-aware
├── validation.json           # generated
└── approval.json             # only after explicit user approval
```

Initialize a run with:

```bash
python3 scripts/init_run.py RUN_DIR --request-id ID --topic TOPIC --total-hours HOURS
```

Read [artifact-contracts.md](references/artifact-contracts.md) before editing
the JSON artifacts.

## Main-resource semantics

- `qualified`: passes every hard constraint and evidence gate; covers every
  must outcome at required depth; covers all critical learner gaps; has
  confidence-adjusted coverage at least 0.85; and fits within 110% of the time
  budget. Learning from the proposed route alone should basically achieve the
  contracted goal.
- `conditional`: inspectable and credible but fails one or more remediable
  qualification gates. Report it as the best lead, not as a sufficient path.
- `none`: no candidate passes basic identity, access, inspection, constraints,
  or critical-risk gates.

Supplements never repair a main candidate's missing must outcome or critical
entry prerequisite. Select at most three supplements, each with one named
primary job and positive marginal coverage within the remaining time.

## Support both textbook architectures

Always keep these downstream dimensions separate from learner quality:

- `spine_fit`: can the resource's sequence serve as the teaching path?
- `audit_fit`: can it audit a model-drafted knowledge map using precise,
  authoritative locators?
- `adaptation_fit`: is it granular, extractable, and lawfully adaptable?

Use downstream fit only to break a near tie within three robust-score points.
`handoff.json` contains both a resource-led route and a model-led coverage and
evidence map, regardless of the selected production mode.

## Fail closed

Do not qualify or approve when any of these holds:

- the learning contract lacks a measurable must outcome or usable time bound;
- the target map is not frozen, has a cycle, or omits an outcome;
- a hard constraint, critical prerequisite, main route duration, access state,
  version-sensitive claim, or must-outcome locator is unknown;
- a decision judgment has no exact evidence reference, uses another
  candidate's evidence, or relies only on search snippets/promotional claims;
- a high/critical risk is unresolved, or a high-stakes source lacks current
  primary authority and independent corroboration;
- computed search closure or exact-digest semantic review is incomplete.

An honest `conditional`, `none`, or `search_incomplete` result is successful
operation of the product.

## Present the result

Lead with the exact main candidate, qualification, learner-specific route
hours, and two or three decisive reasons. Then show must-outcome coverage,
critical prerequisite fit, the minimal supplement jobs, runner-up trade-offs,
access/cost/version/rights, directly inspected evidence, uncertainty, and one
honest weakness. Round display scores to one decimal and avoid claiming that a
small numeric gap is educationally meaningful.

## References

- [learning-brief.md](references/learning-brief.md): intake and target-map rules.
- [discovery-evidence.md](references/discovery-evidence.md): search matrix,
  reputation handling, inspection packets, and closure.
- [recommendation-policy.md](references/recommendation-policy.md): hard gates,
  scoring, confidence, tie-breaking, supplements, and explanations.
- [artifact-contracts.md](references/artifact-contracts.md): exact JSON layouts
  and approval integrity.
- [research-basis.md](references/research-basis.md): authoritative design basis
  and explicit limits.

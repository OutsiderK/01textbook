# Explainable recommendation algorithm

## Contents

1. Design goal
2. Stage A: hard gates
3. Stage B: anchored scores
4. Confidence, risk, and robust score
5. Main selection
6. Supplement selection
7. Stability and calibration
8. Explanation contract

## 1. Design goal

Rank resources by their expected ability to help this learner demonstrate the
contracted outcomes within constraints. Use a lexicographic pipeline:

```text
hard eligibility
  -> verified outcome coverage
  -> learner/pedagogy/authority/time score
  -> uncertainty and risk penalty
  -> downstream-fit tie-break
  -> minimal gap-filling supplements
```

Do not collapse a hard constraint into a weighted average. A beautiful course
that the learner cannot access, afford, understand, or finish is ineligible.

## 2. Stage A: hard gates

Require all candidates used as a qualified main to satisfy:

1. canonical identity and provenance verified;
2. learner access and audit access verified now;
3. language, region, budget, device, offline, accessibility, and blocked-format
   constraints satisfied;
4. no known critical error or unresolved high/critical risk;
5. source body and representative instruction/assessment inspected;
6. every must outcome reaches required depth with confidence >= 0.70;
7. weighted confidence-adjusted outcome coverage >= 0.85;
8. every critical prerequisite gap/unknown is covered with confidence >= 0.70;
9. every must resource feature is fully supported with confidence >= 0.70;
10. learner-specific route hours <= 1.10 x total available hours;
11. sequence coherence score >= 3 with confidence >= 0.65;
12. authority/accuracy score >= 3 with confidence >= 0.75;
13. for fast-moving domains, currency/maintenance score >= 3 with confidence
    >= 0.75;
14. for high-risk use, authority/accuracy and currency/maintenance scores = 4
    with confidence >= 0.85, the source is primary/official, and an independent
    authoritative corroboration was inspected;
15. search closure and bound semantic review complete.

The script derives simple constraint checks from normalized metadata and also
requires evidence-backed gate declarations. Unknown does not pass.

## 3. Stage B: anchored scores

Use integer scores only. Attach evidence and confidence to every non-derived
criterion.

| Score | Anchor |
|---:|---|
| 0 | contradicted, absent, unusable, or not inspectable |
| 1 | major mismatch; substantial remediation needed |
| 2 | usable with meaningful gaps or friction |
| 3 | good fit; minor, bounded gaps |
| 4 | unusually strong fit for this exact contract |

Apply the following fixed v1 weights:

| Criterion | Weight | Meaning |
|---|---:|---|
| verified outcome coverage | 28 | required depth across contracted outcomes |
| learner fit | 12 | entry level, assumed knowledge, examples, cognitive load |
| sequence coherence | 12 | explicit progression and valid prerequisite order |
| practice and feedback | 11 | outcome-aligned examples, exercises, answers, feedback |
| authority and accuracy | 12 | responsible creator, correctness checks, citations/errata |
| time fit | 8 | feasible learner-specific route |
| accessibility and usability | 7 | access friction and actual learner needs |
| currency and maintenance | 4 | freshness appropriate to domain |
| evidence traceability | 4 | stable locators and inspectable claims |
| modality preference fit | 2 | preference/adherence tie-break, not “learning style” |

### Derived outcome coverage

For outcome `i`:

```text
raw_ratio_i = min(candidate_depth_i / required_depth_i, 1)
effective_ratio_i = raw_ratio_i * confidence_i
priority_factor = must:3, should:2, could:1
outcome_weight_i = contract_weight_i * priority_factor
coverage = sum(outcome_weight_i * effective_ratio_i) / sum(outcome_weight_i)
```

Missing evidence makes depth and confidence ineffective; it is never imputed.

### Derived time score

Let `r = required_route_hours / total_available_hours`:

| Ratio | Score |
|---|---:|
| `r <= 1.00` | 4 |
| `1.00 < r <= 1.10` | 3 |
| `1.10 < r <= 1.25` | 2 |
| `1.25 < r <= 1.50` | 1 |
| `r > 1.50` or hours unknown | 0 |

Coverage and sample inspection must catch implausibly short route estimates;
short duration alone is not rewarded beyond 4.

## 4. Confidence, risk, and robust score

For each semantic score:

```text
effective_score = raw_score * confidence
```

This deliberately shrinks uncertain positive judgments toward zero rather than
toward an unearned average.

Compute:

```text
base_score = sum(weight_j * normalized_effective_j)       # 0..100
risk_penalty = 8*unresolved_high + 3*unresolved_medium
             + 1*unresolved_low
robust_score = max(0, base_score - min(risk_penalty, 20))
```

An unresolved critical risk is a hard failure. An unresolved high risk blocks
qualified-main status even though its penalty remains visible for comparison.

## 5. Main selection

Compute all scorecards, then:

1. form the qualified pool from candidates that pass every Stage A gate;
2. if nonempty, find its highest robust score;
3. form a tie pool within 3.0 robust-score points of that maximum;
4. choose the tie-pool candidate with highest mode-specific downstream fit,
   then higher coverage, then fewer route hours, then lexical candidate ID;
5. label it `qualified`;
6. if no candidate qualifies, repeat over candidates that pass the basic
   identity/access/hard-constraint/critical-error gates and label the winner
   `conditional` with every failed gate;
7. if the basic pool is empty, label the result `none` and report the best
   inspected candidate only as rejected evidence, not as a route.

Compute downstream fit on confidence-adjusted 0--4 scores:

| Mode | spine | evidence backbone | adaptation |
|---|---:|---:|---:|
| `resource_led` | 0.65 | 0.25 | 0.10 |
| `model_led` | 0.15 | 0.55 | 0.30 |
| `both` | 0.45 | 0.35 | 0.20 |

Use this only inside the three-point tie pool. Learner outcome remains primary.

## 6. Supplement selection

Build residual needs after the selected main:

- under-covered outcome depth;
- uncovered critical prerequisite gaps;
- unmet must/should resource features.

Weight needs by outcome priority/weight, prerequisite criticality, and feature
priority/weight. Consider only supplements that pass basic gates, have
authority >= 2 with confidence >= 0.60, cite evidence for their marginal
coverage, and fit the remaining time.

Select at most three with a deterministic greedy weighted-set-cover rule:

```text
marginal_gain = sum(need_weight * newly_covered_fraction)
quality = 0.6*authority_effective + 0.4*role_relevant_effective
utility = marginal_gain * (0.7 + 0.3*quality_normalized)
          / (1 + supplement_hours/8)
```

After each selection, remove covered fractions before scoring the next source;
this is the redundancy penalty. Limit supplement hours to both the route's
remaining 110%-time allowance and 35% of the original budget. Stop when no
positive marginal gain remains.

Assign each selected supplement its covered need IDs. If must residuals remain,
the main cannot become `qualified` merely because supplements exist.

## 7. Stability and calibration

The v1 weights and thresholds are policy, not universal truths. Keep them fixed
inside a decision revision so the same inputs reproduce the same output.

Reduce instability by:

- anchored integer scoring and mandatory evidence;
- explicit confidence shrinkage;
- exact schemas and cross-file references;
- deterministic tie-breaking;
- a three-point indifference band instead of reacting to tiny score changes;
- top-three semantic reinspection bound to the exact input digest;
- sensitivity output showing the main candidate's margin and decisive gates;
- no hidden personalization or popularity signals.

Later, calibrate weights only from observed learner outcomes, completion,
diagnostic gains, and error analyses. Version any changed policy.

## 8. Explanation contract

For the main and each top alternative, report:

- qualification and failed gates;
- robust score and confidence-adjusted coverage;
- only the decisive criterion differences;
- must-outcome and critical-prerequisite evidence locators;
- learner route and hours;
- access, cost, version, freshness, and rights;
- one honest weakness and its consequence;
- supplement purpose and marginal need coverage;
- downstream spine/evidence/adaptation fit separately.

Never say “best” without the contract-relative reason and inspected evidence.

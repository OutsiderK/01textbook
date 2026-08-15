# Explainable recommendation policy v2

## Contents

1. Decision order
2. Hard gates
3. Anchored scoring
4. Confidence and evidence caps
5. Coverage and time
6. Main selection and stability
7. Supplements
8. Explanation contract

## 1. Decision order

Use this lexicographic order:

```text
contract + frozen target map
  -> basic eligibility gates
  -> must-outcome / critical-prerequisite qualification
  -> confidence-adjusted learner-effect score
  -> unresolved-risk penalty
  -> three-point near-tie band
  -> downstream-fit tie-break
  -> minimal gap-specific supplements
```

Never average away a hard failure. Scoring compares eligible routes; it does
not decide whether an inaccessible or incomplete route is acceptable.

## 2. Hard gates

### Basic eligibility

A candidate must satisfy all basic gates to be selected even conditionally:

1. canonical identity and edition/version are verified;
2. learner access and enough audit access are verified now;
3. all language, region, cost, device/offline, accessibility, tooling, and
   blocked-format constraints pass;
4. route duration has an evidence-backed learner-specific estimate;
5. no unresolved critical risk or known critical error;
6. the body is inspected beyond a search result, cover, or promotion.

### Qualified-main gates

A `qualified` main must additionally satisfy:

1. target map is frozen and computed search closure is complete;
2. every must outcome reaches required depth with confidence coefficient at
   least 0.80;
3. weighted confidence-adjusted total outcome coverage is at least 0.85;
4. every critical prerequisite gap/unknown is fully supported with coefficient
   at least 0.80;
5. every must resource requirement is fully supported with coefficient at
   least 0.80;
6. route hours are no more than 110% of total available hours;
7. instructional coherence raw score is at least 3 with medium confidence;
8. authority/correctness raw score is at least 3 with high confidence;
9. fast-moving material has currency raw score at least 3 with high confidence;
10. high-risk use has authority and currency raw scores 4 with high confidence,
    an official/primary source, and independent authoritative corroboration;
11. exact-input semantic review is complete with no unresolved high/critical
    finding.

Supplements cannot make a failed must or critical-prerequisite gate pass.

## 3. Anchored scoring

Use integer raw scores only:

| Score | Anchor |
|---:|---|
| 0 | absent, contradicted, unusable, or not inspectable |
| 1 | major mismatch; extensive remediation required |
| 2 | usable with material gaps or friction |
| 3 | strong fit; only minor, bounded gaps |
| 4 | unusually strong fit for this exact contract |

The fixed v2 weights sum to 100:

| Criterion | Weight | What to inspect |
|---|---:|---|
| outcome coverage | 30 | required depth for contracted outcomes |
| prerequisite and learner fit | 12 | entry assumptions, scaffolding, examples, cognitive load |
| instructional coherence | 12 | explicit progression and valid dependency order |
| practice and feedback | 12 | worked examples, independent practice, answers/feedback aligned to outcomes |
| authority and correctness | 12 | responsible creator, references, sample correctness, errata/corroboration |
| time feasibility | 8 | learner-specific route within budget |
| usability and access | 5 | actual friction, accessibility, navigation, legal learner access |
| currency and maintenance | 4 | freshness appropriate to the domain |
| community fit and friction | 3 | specific experiences of comparable learners; not popularity |
| modality preference fit | 2 | adherence preference, never a learning-style claim |

Evidence traceability is a gate/confidence input rather than extra points; this
avoids rewarding the same evidence twice.

### Semantic rubric anchors

- `learner_fit`: 0 assumes inaccessible prerequisites; 2 needs a substantial
  bridge; 3 matches baseline with bounded remediation; 4 supplies diagnostics
  and adaptive entry points for the learner's exact baseline.
- `instructional_coherence`: 0 is fragments/no order; 2 has a route but notable
  jumps; 3 has explicit progressive sequencing; 4 aligns sequence, outcomes,
  instruction, practice, and assessment with no material dependency inversion.
- `practice_feedback`: 0 has none; 2 has practice but limited alignment or
  feedback; 3 has representative independent practice and useful answers;
  4 has repeated worked-example-to-independent-practice cycles and actionable
  feedback for the target performance.
- `authority_accuracy`: 0 has material errors or no responsible creator; 2 is
  plausible with limited checking; 3 has accountable expertise and clean
  representative checks; 4 also has transparent references, errata/review, and
  corroboration appropriate to the stakes.
- `usability_access`: 0 is unusable; 2 has material friction; 3 is reliably
  usable under the stated context; 4 is unusually accessible and navigable.
- `currency_maintenance`: score against domain half-life, not publication date
  alone. Stable mathematics can score 4 when old and correct; stale API or
  safety material can score 0.
- `community_fit`: 0 has credible severe mismatch; 2 is sparse/mixed; 3 has
  repeated specific favorable experience plus bounded weaknesses; 4 requires
  strong independent outcome evidence, not merely enthusiasm.
- `modality_fit`: 0 violates a strong preference, 2 is neutral/mixed, 3 fits,
  and 4 fits unusually well without compromising outcome alignment.

## 4. Confidence and evidence caps

Convert bands to coefficients:

```text
high = 0.95
medium = 0.80
low = 0.60
```

The Agent assigns a band, then the harness caps it from the cited evidence:

- `high` requires at least one direct candidate inspection
  (`direct_instruction`, `assessment_sample`, `access_check`,
  `maintenance_errata`, `license`, `duration_basis`, or `outcome_data`) and a
  second distinct locator or independent corroboration;
- `medium` requires one direct inspection, or two independent non-promotional
  records from distinct URLs;
- otherwise the maximum is `low`;
- `community_fit` is capped at medium unless `outcome_data` is cited;
- a judgment citing only creator metadata, syllabus/TOC, or community discussion
  cannot have high confidence in full-depth outcome mastery.

The effective semantic value is:

```text
effective = (raw_score / 4) * confidence_coefficient
```

Missing evidence is invalid; it is not imputed as average.

## 5. Coverage and time

For outcome `i`:

```text
depth_ratio_i = min(candidate_depth_i / required_depth_i, 1)
effective_ratio_i = depth_ratio_i * confidence_coefficient_i
priority_factor = must:3, should:2, could:1
outcome_weight_i = contract_weight_i * priority_factor
coverage = sum(outcome_weight_i * effective_ratio_i) / sum(outcome_weight_i)
```

Coverage score contributes `30 * coverage` points. Missing outcome evidence
gives zero.

Estimate route hours from units. Each route unit records content time and
practice time plus `duration_basis` evidence. Include learner adjustments such
as playback speed only when explicitly supported by the contract. The candidate
`route_hours` must equal the sum of proposed route units within rounding error.
Count outcome/prerequisite/feature support only when its `route_unit_ids` are in
the actual main route; coverage elsewhere in the full resource earns no main
route credit.

Let `r = route_hours / total_hours`:

| Ratio | Raw time score |
|---|---:|
| `r <= 1.00` | 4 |
| `1.00 < r <= 1.10` | 3 |
| `1.10 < r <= 1.25` | 2 |
| `1.25 < r <= 1.50` | 1 |
| `r > 1.50` | 0 |

Unknown or unevidenced hours fail basic eligibility. Implausibly short routes
are challenged in semantic review; shorter is not rewarded above 4.

## 6. Main selection and stability

Compute:

```text
base_score = sum(weight_j * effective_j)
risk_penalty = min(20, 8*high + 3*medium + 1*low unresolved risks)
robust_score = max(0, base_score - risk_penalty)
```

Critical risk fails the basic pool. High risk blocks qualification.

Selection:

1. choose from fully qualified candidates when any exist;
2. otherwise choose the highest robust basic-eligible candidate and label it
   `conditional` with every failed gate;
3. if no basic candidate exists, output `none`;
4. form a near-tie pool within three robust points of the highest score;
5. inside that pool, use mode-specific downstream fit, then coverage, fewer
   route hours, and lexical candidate ID as deterministic tie-breakers.

Downstream tie weights:

| Mode | spine fit | audit fit | adaptation fit |
|---|---:|---:|---:|
| `resource_led` | 0.65 | 0.25 | 0.10 |
| `model_led` | 0.15 | 0.55 | 0.30 |
| `both` | 0.45 | 0.35 | 0.20 |

Report selection stability as:

- `clear`: score gap above 6 and no gate uncertainty;
- `moderate`: gap above 3;
- `near_tie`: within the three-point band;
- `fragile`: winner is conditional or depends on low-confidence decisive
  evidence.

List the component-point differences that most changed the decision instead of
claiming that the whole 100-point score is objectively precise.

## 7. Supplements

After selecting a main, build residual needs from:

- under-covered should/could outcomes;
- noncritical prerequisite gaps;
- unmet should/could resource requirements;
- a bounded optional strengthening need such as more practice or a lab.

Eligible supplements pass basic gates, have authority raw score at least 2 with
medium confidence, cite marginal coverage, and fit the time budget. Reserve at
most 35% of total hours and never exceed the overall 110% allowance.

Use deterministic greedy weighted set cover:

```text
marginal_gain = sum(need_weight * newly_covered_fraction)
quality = 0.6*authority_effective + 0.4*role_relevant_effective
utility = marginal_gain * (0.7 + 0.3*quality) / (1 + hours/8)
```

Choose at most three. After each selection, remove already covered fractions.
Stop at zero gain. Give each source one `primary_job` such as prerequisite
bridge, omitted outcome, practice/feedback, lab/project, visual explanation,
or authoritative reference.

## 8. Explanation contract

For the main and top alternatives report:

- qualification, failed gates, route and hours;
- must-outcome and critical-prerequisite evidence locators;
- decisive score components and confidence;
- exact supplement job and marginal need IDs;
- access, cost, language, edition/version, freshness, and rights;
- directly inspected material and independent/community evidence;
- one material weakness, unresolved uncertainty, and next verification step;
- spine, audit, and adaptation fit separately.

Never say “best” without completing “for this learner, because …”.

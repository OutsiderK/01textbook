# Learning brief and target map

## Contents

1. Product objective
2. Intake fields
3. Outcome contract
4. Baseline diagnosis
5. Constraints and preferences
6. Target-map construction
7. Defaults and questions

## 1. Product objective

Convert an ordinary-language request into a stable, auditable definition of
success. Recommend against what the learner must be able to do, not against a
topic label such as “learn Python” or “understand economics.”

Keep these fields distinct:

- `user_statements`: faithful statements from the learner;
- structured decisions that follow directly from those statements;
- `assumptions`: defaults proposed by the Agent, with a reason and acceptance
  state;
- `unknowns`: unresolved facts, marked blocking or non-blocking.

Do not silently infer ability, budget, language proficiency, or intended use.

## 2. Intake fields

Capture these areas. A field may be unknown during intake, but blocking
unknowns must be resolved before qualification.

| Area | Information | Recommendation impact |
|---|---|---|
| Goal | topic, use case, intended performance, priority, target depth, success evidence | defines coverage and assessment fit |
| Baseline | known skills, gaps, recent work/tests/projects, self-rating and confidence | determines entry point and prerequisite bridges |
| Time | total hours, hours/week, deadline, session length, desired pace | determines a feasible learner-specific route |
| Stakes | hobby, course/exam, job/project, or consequential application | changes authority and freshness thresholds |
| Access | languages, region, budget, devices, network/offline, accessibility | creates hard eligibility constraints |
| Pedagogy | theory/practice balance, feedback need, desired examples, self-paced/cohort | changes adherence and practice fit |
| Format | preferred and blocked formats | is soft unless explicitly required/blocked |
| Production | `resource_led`, `model_led`, or `both` | affects downstream tie-breaking only |

Ask whether examples, exercises, worked solutions, labs, projects, captions,
transcripts, downloadable files, or instructor feedback are required. Model
these as `resource_requirements` with `must`, `should`, or `could` priority.

## 3. Outcome contract

Write each outcome as:

> Given **conditions**, the learner can **observable action + object** to
> **mastery evidence**.

Avoid `understand`, `learn`, `know`, and `be familiar with` unless followed by
an observable test. Use 5--15 outcomes: enough to distinguish sources without
writing the textbook syllabus in advance.

Use depth 1--4:

| Depth | Expected performance | Typical evidence |
|---:|---|---|
| 1 | identify, recall, describe | recognition or concise explanation |
| 2 | explain relations or execute a guided routine | annotated example or routine exercise |
| 3 | apply/analyze independently in representative cases | unseen problems, implementation, case analysis |
| 4 | evaluate, design, prove, or transfer to novel cases | project, proof, critique, open task |

Every outcome has:

- stable `id`;
- one observable `statement`;
- `priority`: `must`, `should`, or `could`;
- relative `weight` 1--5 inside its priority band;
- `required_depth` 1--4;
- `mastery_evidence` describing how success could be checked.

Weights never compensate for a missing must outcome.

## 4. Baseline diagnosis

Prefer demonstrated evidence over labels such as beginner/intermediate. Record
what the learner has built, solved, passed, used, or read and how recently. If
only a self-rating exists, record baseline confidence as low or medium.

For each prerequisite/concept in the target map record learner state:

- `mastered`: recent evidence suggests no remediation;
- `partial`: usable but fragile;
- `gap`: not yet learned;
- `unknown`: insufficient information.

Mark a node `critical` only if lacking it blocks entry or makes later learning
unreliable. Critical gap/unknown nodes must be taught inside a qualified main
route; an optional supplement cannot hide an inaccessible spine.

## 5. Constraints and preferences

Use hard constraints only when violation makes a route unusable or the user
explicitly says must/cannot. Typical hard fields are maximum cost, allowed
language, region availability, offline requirement, accessibility need, fixed
deadline, blocked format, or required tooling.

Treat video/book preference, presenter style, lesson length, example domain,
and theory/practice balance as soft by default. Preferences affect adherence
and tie-breaking but cannot outrank a major coverage or correctness gap.

Do not implement “learning-style matching.” A request for visual or audio
materials may reflect accessibility, context, or adherence and is honored as
such, not as a claim that one modality causes better learning for that person.

Set `risk_level`:

- `low`: hobby or low-consequence background knowledge;
- `medium`: academic/professional performance with meaningful error cost;
- `high`: medical, legal, safety, financial, security, or similarly
  consequential application.

## 6. Target-map construction

Create one node for every outcome plus the smallest useful set of prerequisite
and concept nodes, usually 8--30 total. Edges point from a dependent node to
the prerequisite it `requires`.

Each non-outcome node includes `importance`: `critical`, `supporting`, or
`enrichment`. Each edge includes:

- `confidence`: `high`, `medium`, or `low`;
- `basis`: `user_evidence`, `source_consensus`, `domain_standard`, or
  `model_hypothesis`;
- optional `evidence_refs` after discovery.

Start with `map_status: provisional`. Search specifically for low-confidence
critical edges and revise the map from authoritative curricula, standards,
textbooks, or multiple independent sources. Before scoring, set
`map_status: frozen`, add `frozen_at`, and record material changes in
`revision_notes`.

The freeze is a harness boundary: candidate evidence may clarify a map, but the
Agent must not lower required depth, remove a must outcome, or rewire a
dependency merely to make a preferred candidate qualify. A material contract
change requires user disclosure and a new decision revision.

## 7. Defaults and questions

Ask at most three questions in one round. Usually block only when:

1. no observable target performance can be derived;
2. no usable total-time or deadline bound exists;
3. language, budget, access, or high-stakes context could change eligibility.

Use labeled conservative defaults for non-blocking fields:

- prefer free legal learner access, but do not exclude paid sources without a
  stated budget limit;
- prefer the user's language, allowing labeled secondary-language material
  only if the learner can use it;
- assume self-paced and balanced theory/practice;
- assume no permission to adapt copyrighted content;
- allow at most three supplements and reserve at most 35% of total time for
  them;
- do not assume baseline mastery, target depth, or downstream reuse rights.

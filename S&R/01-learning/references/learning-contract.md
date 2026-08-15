# Learning-contract intake

## Contents

1. Intake objective
2. Required fields
3. Outcome normalization
4. Baseline and prerequisite diagnosis
5. Constraints versus preferences
6. Defaults and blocking questions
7. Example

## 1. Intake objective

Turn an ordinary request into an auditable decision basis. Do not infer learning
success from topics covered. Express success as actions that the learner can
demonstrate under stated conditions and at a stated depth.

Keep four categories separate:

- `user_statements`: faithful paraphrases or quotations from the user;
- structured fields: values supported directly by those statements;
- `assumptions`: proposed defaults with reasons and whether they block ranking;
- `unknowns`: unresolved information that may affect the recommendation.

## 2. Required fields

Capture the following even when the value is `unknown`:

| Area | Required information | Why it changes recommendation |
|---|---|---|
| Goal | topic, use case, measurable outcomes, priority, required depth, success evidence | determines coverage and assessment fit |
| Baseline | current level, known topics, gaps, prior artifacts/tests/projects | detects inaccessible prerequisites |
| Time | total hours, hours/week, deadline, session length | determines feasible route, not just source quality |
| Context | domain, target exam/job/project, risk level | changes authority, recency, and practice requirements |
| Access | languages, region, budget, devices, network/offline, accessibility needs | forms hard eligibility gates |
| Preferences | format order, theory/practice balance, interaction, example context | breaks ties after learning fit |
| Production | `resource_led`, `model_led`, or `both` | changes downstream usefulness, not core learning quality |

Add `resource_requirements` for features the route must or should contain, such
as worked examples, exercises, answers, projects, labs, diagrams, captions, or
downloadability. Use stable IDs like `exercises_with_answers`.

## 3. Outcome normalization

Write each outcome as:

> Given **conditions**, the learner can **observable action + object** to
> **mastery criterion**.

Use one outcome per assessable performance. Avoid `understand`, `be familiar
with`, or a bare topic. Split composite goals when their prerequisites or
assessment modes differ.

Use `required_depth` from 1 to 4:

| Depth | Observable expectation | Typical evidence |
|---:|---|---|
| 1 | identify, recall, describe | short explanation or recognition check |
| 2 | explain relationships, execute a guided procedure | annotated example or routine exercise |
| 3 | apply or analyze independently in representative cases | unseen problems, implementation, analysis |
| 4 | evaluate, design, prove, or transfer to novel cases | project, proof, critique, open task |

Set `priority` to `must`, `should`, or `could`. Give weights from 1 to 5 only
to express relative importance inside a priority band; never use weight to make
a missing must outcome disappear.

## 4. Baseline and prerequisite diagnosis

Prefer evidence over self-labels. Record what the learner has built, solved,
read, passed, or used and when. If diagnostic evidence is unavailable, mark the
baseline confidence and avoid treating “beginner” or “intermediate” as precise.

Build `knowledge-map.json` with:

- one `outcome` node for every contract outcome;
- the smallest set of `prerequisite` and `concept` nodes needed to judge source
  accessibility and progression;
- `requires` edges from a dependent node to its prerequisite;
- `learner_status`: `mastered`, `partial`, `gap`, or `unknown`;
- `critical: true` where a gap would prevent entry into the main source.

Do not create a textbook-scale ontology. A recommendation map normally needs
10--40 nodes. Merge synonyms and validate acyclicity.

## 5. Constraints versus preferences

Treat a field as hard only when violating it makes the route unusable or the
user explicitly says “must”, “cannot”, or an equivalent. Examples include
maximum cost, region access, required language, screen-reader compatibility,
offline use, fixed deadline, or forbidden tooling.

Treat format, presenter style, video length, and theory/practice balance as
soft by default. A resource with stronger outcome coverage may beat a favored
format. Record the trade-off instead of hiding it.

Set `risk_level`:

- `low`: ordinary hobby or low-consequence knowledge;
- `medium`: academic/professional performance with meaningful cost of error;
- `high`: medical, legal, safety, security, financial, or other consequential
  application. High risk requires current authoritative evidence and tighter
  authority gates.

## 6. Defaults and blocking questions

Ask at most three questions in one round. A question is blocking only when its
answers would materially change hard eligibility or the definition of success.
Usually block on:

1. no demonstrable target outcome;
2. no usable total-time/deadline bound;
3. an unknown access, language, budget, or high-risk application constraint.

Use conservative defaults for non-blocking unknowns and label them:

- prefer free legal access but do not exclude paid sources unless budget says
  so;
- prefer the user's language, while allowing clearly labeled secondary-language
  supplements if the learner can use them;
- assume balanced theory/practice;
- assume self-paced study;
- do not assume permission to adapt copyrighted content;
- do not infer baseline, target depth, or intended use from a candidate source.

## 7. Compact example

```json
{
  "schema_version": "learning-contract.v1",
  "request_id": "sql-analyst-001",
  "topic": "SQL for product analytics",
  "goal_summary": "Independently answer routine product questions from a relational database.",
  "outcomes": [
    {
      "id": "g1",
      "statement": "Given a small product schema, write and debug joins and grouped queries that return the requested metric.",
      "priority": "must",
      "weight": 5,
      "required_depth": 3,
      "assessment": "Complete five unseen analytics queries with correct results."
    }
  ],
  "learner": {
    "current_level": "beginner",
    "known_topics": ["spreadsheets"],
    "gaps": ["relational data model"],
    "baseline_evidence": [],
    "languages": ["zh-CN", "en"],
    "domain_context": "product analytics"
  },
  "time": {
    "total_hours": 30,
    "hours_per_week": 5,
    "deadline": null,
    "session_minutes": 45
  },
  "constraints": {
    "max_cost": 100,
    "currency": "CNY",
    "offline_required": false,
    "allowed_languages": ["zh-CN", "en"],
    "blocked_formats": [],
    "accessibility_needs": [],
    "device_limits": [],
    "region": "CN",
    "freshness": "fast_moving"
  },
  "preferences": {
    "format_rank": ["interactive_course", "book", "video"],
    "theory_practice": "practice_first",
    "interaction": "self_paced",
    "example_context": "consumer apps"
  },
  "resource_requirements": [
    {"id": "exercises_with_feedback", "priority": "must", "weight": 4}
  ],
  "risk_level": "medium",
  "downstream_mode": "both",
  "user_statements": ["I can use spreadsheets but have not learned SQL."],
  "assumptions": [],
  "unknowns": ["Exact database dialect"]
}
```

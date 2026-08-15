# Discovery and evidence policy

## Contents

1. Candidate funnel
2. Query matrix
3. Source ecosystems
4. Inspection packet
5. Evidence records
6. Community and reputation evidence
7. Search closure
8. Prohibited shortcuts

## 1. Candidate funnel

Separate recall from judgment:

1. generate a diverse longlist, normally 8--20 paths;
2. screen obvious hard-constraint, scope, level, and access mismatches;
3. shortlist 3--8 plausible main paths;
4. inspect and score only the shortlist plus any targeted supplement sources.

One candidate represents one coherent learning route. Deduplicate mirrors,
playlists, translated copies, excerpts, and editions that are materially the
same route. Keep separate editions only when version, coverage, access, or
route changes the decision.

## 2. Query matrix

Log exact queries with a `family` value. Complete search normally includes:

- `main_path`: topic + level + course/textbook/tutorial + syllabus/TOC;
- `outcome`: one or more must performance outcomes + examples/projects/exam;
- `prerequisite`: critical gap + learner level + introduction/bridge;
- `assessment`: exercises, worked solutions, labs, projects, quizzes, feedback;
- `alternative`: credible alternatives in a different format/ecosystem;
- `community`: learner discussion, completion experience, pacing, difficulty,
  omissions, outdated sections;
- `disconfirmation`: winner title + limitations/errata/outdated/missing topics,
  plus current alternatives;
- `authority`: official creator, publisher, institution, standard, docs,
  version, errata, and maintenance history;
- `constraint`: language, region, price, account, offline, accessibility, or
  license checks.

Do not issue one giant query and call the search complete. Run a targeted query
for every unresolved must outcome or critical prerequisite.

## 3. Source ecosystems

Search at least three genuinely different ecosystems when available, for
example:

- official documentation, standards, or professional bodies;
- university/open-courseware courses and lecture sets;
- books, publishers, library catalogs, or OER repositories;
- interactive course platforms or exercise systems;
- expert-created video/course series;
- learner communities and independent reviews.

Ten mirrors or affiliate lists do not count as diversity. Search results and
recommendation lists are discovery aids, not candidates until the canonical
resource is identified.

## 4. Inspection packet

For every plausible main candidate, inspect and record:

1. canonical identity, author/creator, institution/publisher, edition/version;
2. syllabus/TOC/module structure and declared prerequisites;
3. at least two representative instructional locations from different parts
   of the proposed route;
4. at least one representative exercise, assessment, lab, project, solution,
   or feedback location appropriate to the outcomes;
5. learner access now: price, account, language, region, device/offline and
   stated accessibility needs;
6. route duration source and a learner-specific duration estimate;
7. update/errata history for fast-moving material;
8. exact license and adaptation terms when a textbook handoff matters;
9. one material weakness or limitation search.

Bind every coverage claim to the exact proposed route units. If the full source
covers a topic only in a skipped chapter or optional module, it does not cover
that topic for this learner's route.

For a book whose full body cannot be lawfully inspected, a TOC and publisher
sample can support a conditional recommendation, but normally cannot establish
high-confidence full-depth must coverage. Audit access and learner access are
separate.

## 5. Evidence records

Every evidence record contains:

- stable `id` and `candidate_id`;
- canonical or authoritative `url`;
- exact `locator`: page, chapter/section, heading, module/lesson, timestamp,
  metadata field, issue number, or discussion post;
- `observed_claim`: concise fact observed at the locator;
- `evidence_type`;
- `independence`: `creator`, `independent`, or `community`;
- `observed_at` in ISO-8601;
- optional `excerpt` kept short and only when legally appropriate.

Allowed decision evidence types are:

- `canonical_identity`, `creator_metadata`, `syllabus_toc`,
  `direct_instruction`, `assessment_sample`, `access_check`,
  `duration_basis`, `maintenance_errata`, `license`,
  `independent_expert`, `community_discussion`, and `outcome_data`.

`search_snippet` and `model_memory` may appear only in query notes, never as
evidence records. Keep facts in the ledger and inference in the scored
judgment's rationale.

## 6. Community and reputation evidence

Community evidence is valuable for questions the resource itself cannot answer
well: actual pacing, prerequisite surprises, confusing modules, exercise
quality, abandonment friction, version drift, and fit for learners with a
similar baseline.

Use it with these controls:

- inspect the original discussion, not a search snippet or scraped summary;
- prefer specific first-hand accounts over a bare rating;
- record date, platform, claimed learner context, and disclosed affiliation;
- sample positive and negative discussions and more than one community/domain
  before assigning a strong signal;
- discount affiliate pages, creator-controlled testimonials, repeated wording,
  engagement counts, or suspicious rating bursts;
- use community evidence to find risks and adherence friction; corroborate
  correctness claims through content or authoritative sources.

The `community_fit` score has low weight and confidence is capped at `medium`
unless independent outcome data exists. It can decide a close call; it cannot
make an inaccurate or incomplete resource qualified.

## 7. Search closure

The harness recomputes closure from queries, evidence, candidate roles, and
target coverage. `search_status: complete` requires:

- at least three inspected candidates carrying the `spine` role and three query
  ecosystems, or a nonempty `landscape_exception` explaining the genuinely
  narrower candidate/ecosystem landscape;
- queries from at least three ecosystems;
- at least one candidate from an ecosystem different from the top candidate;
- query families `main_path`, `outcome`, `assessment`, `alternative`,
  `community`, `disconfirmation`, and `authority`;
- at least one search target for every must outcome and critical gap;
- decision evidence supporting every must outcome for at least one candidate;
- the apparent winner's access, version, duration, and material weakness
  rechecked;
- no unresolved `blocking_gaps` in the research catalog.

If web/source access or the real landscape prevents closure, mark the status
`incomplete`, state the unsearched space, and return a draft/conditional result.

## 8. Prohibited shortcuts

Do not:

- recommend from memory, title familiarity, search rank, stars, enrollment, or
  view counts;
- copy a publisher's coverage claim into a depth score without inspecting
  representative teaching and assessment;
- infer all chapters from a TOC or all videos from a playlist title;
- count mirrors, reposts, or repeated affiliate lists as corroboration;
- treat “free to view” as permission to quote, translate, adapt, or redistribute;
- use supplements to conceal a main resource's missing must outcome;
- silently substitute a different edition, language, playlist, or route after
  scoring or approval.

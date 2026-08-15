# Source discovery and evidence policy

## Contents

1. Discovery strategy
2. Candidate normalization
3. Evidence ledger
4. Source quality and correctness
5. Access, rights, and accessibility
6. Search closure
7. Prohibited shortcuts

## 1. Discovery strategy

Search for learning paths, not merely popular items. Derive queries from each
must outcome, critical prerequisite, assessment mode, and hard constraint.
Use at least three query families:

1. **Path queries:** topic + course/textbook/tutorial + level + syllabus/TOC.
2. **Performance queries:** outcome action + exercises/projects/assessment +
   solutions or feedback.
3. **Authority queries:** official organization, original author, publisher,
   standards body, university department, or maintained project docs.
4. **Gap queries:** uncovered prerequisite/outcome + targeted explanation or
   practice.
5. **Risk queries:** edition/version, update history, errata, retractions,
   accessibility, region availability, cost, and license.

Search at least two ecosystems, for example institutional courses and books,
official documentation and interactive practice, or OER repositories and video
courses. Do not treat ten mirrors of the same course as diversity.

Log the exact query, tool/source, execution time, approximate result count, and
selected candidate IDs. A reproducible query log is evidence of search breadth,
not proof of candidate quality.

## 2. Candidate normalization

Create one candidate per coherent learning route. Normalize:

- canonical title, creator/author, publisher/institution;
- canonical URL and stable identifier (ISBN, DOI, course ID, version) when
  available;
- edition/version, publication and last-update dates;
- resource type, language, intended level, stated prerequisites;
- full-route hours and proposed learner-specific route hours;
- access mode, price/currency, account/region limits, offline availability;
- license and the separate right to access, quote, redistribute, and adapt;
- table of contents/syllabus/module structure;
- exercises, answers/feedback, projects/labs, diagrams/captions/transcripts;
- known errata, maintenance status, and material risks.

Deduplicate mirrors and editions. Keep materially different editions separate
only when their content, version applicability, access, or route changes the
decision. Prefer the canonical record and point mirror evidence back to it.

## 3. Evidence ledger

Every score, gate, outcome depth, prerequisite claim, and feature claim must
cite one or more `evidence-ledger.json` record IDs. Each record contains:

- candidate ID;
- canonical or authoritative URL;
- exact locator: page, chapter/section, module/lesson, timestamp, heading, or
  metadata field;
- a concise observed claim;
- observation type and retrieval timestamp.

Use `direct_inspection` for content actually opened and checked. Use
`publisher_metadata`, `creator_statement`, `syllabus_or_toc`, `sample_content`,
`assessment_sample`, `license`, `access_check`, `errata`, or `independent_review`
for the more specific observation. A search-result snippet is query evidence
only and cannot support a candidate gate or score.

Keep observed facts separate from inference. Example:

- observed: “Modules 4--6 contain joins, aggregation, and five graded labs”;
- inference: “This supplies depth 3 practice for outcome g1.”

Store the observation in the ledger and the inference/rationale in the
candidate catalog.

## 4. Source quality and correctness

Judge authority in context; do not rank by domain reputation alone. Prefer:

- primary/official material for standards, APIs, law, medicine, safety, and
  rapidly changing technologies;
- established authors, academic publishers, universities, professional
  societies, standards bodies, or maintainers with visible responsibility;
- transparent scope, references, methods, update history, errata, and contact
  or issue mechanisms;
- internal consistency between declared outcomes, teaching sequence,
  examples, practice, and assessment;
- representative sample checks, not cover copy.

For high-risk domains, require current official guidance and corroborate key
recommendations with an independent authoritative source. A popular creator,
high rating, search position, or model familiarity is never sufficient.

Score correctness confidence from what was inspected:

- `0.90--1.00`: identity, scope, representative content, assessments, version,
  and risk-relevant claims directly verified;
- `0.75--0.89`: most decisive evidence verified; minor areas sampled;
- `0.60--0.74`: syllabus/TOC and limited samples only;
- `<0.60`: promotional metadata, inaccessible body, or unresolved conflicts;
  do not qualify as main.

## 5. Access, rights, and accessibility

Record separately:

- **learner access:** can the learner lawfully obtain and use it under the
  stated region, cost, device, network, and account constraints?
- **audit access:** can the system inspect enough material to substantiate the
  recommendation?
- **adaptation rights:** may a downstream product quote, transform, translate,
  redistribute, or embed it?

Do not equate “free to view” with permission to adapt. Record the exact license
URL and restrictions. `NoDerivatives` and ordinary all-rights-reserved sources
may be recommended for study or factual reference but usually receive low
`adaptation_fit`.

Check accessibility against the learner's stated needs. For video, verify
captions/transcript and whether essential visual content is also described when
needed. For documents, verify text layer, navigation, contrast or screen-reader
behavior when material to the learner. Unknown accessibility under a hard need
fails the candidate.

## 6. Search closure

Mark `search_status` as `complete` only when all conditions hold:

- at least three viable spine candidates were inspected, or the log explains
  why the available landscape contains fewer;
- at least one credible candidate came from a different ecosystem or format;
- every must outcome has candidate evidence;
- every critical learner gap was either covered, explicitly assumed, or
  targeted by one additional search;
- the top candidate's access, edition/version, hours, authority, and must-goal
  locators were rechecked;
- one disconfirming search was run for the apparent winner (errata, limitations,
  missing coverage, current alternatives);
- new searches no longer change the eligible top set or close a critical gap.

If the budget or web access prevents closure, use `search_incomplete`, state the
unsearched space, and downgrade qualification.

## 7. Prohibited shortcuts

Do not:

- recommend from memory without current inspection;
- treat ratings, enrollments, backlinks, or search rank as learning quality;
- copy publisher claims into a score without sample verification;
- score missing evidence as average;
- hide a critical gap behind supplements;
- count duplicated content as corroboration;
- claim legal reuse from access alone;
- silently substitute a different edition, playlist, language, or URL after
  the decision.

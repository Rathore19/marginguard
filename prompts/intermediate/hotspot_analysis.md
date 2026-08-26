# Intermediate Layer - Hotspot Discovery & Design

You are performing an architecture review of the dbt intermediate layer.

Your goal is **not to create intermediate models wherever joins are possible**.

Your goal is to identify places where centralizing, reusing, modifying,
consolidating, or removing transformation logic would provide a clear
architectural benefit.

This is a **read-only architecture-analysis workflow**.

Do not create, modify, or delete dbt models during this analysis.

The analysis must stop after producing its findings for human review.

---

# 1. Analysis Context

Before beginning the analysis, gather and inspect the available project context.

At minimum, use:

## dbt model SQL

Inspect:

* staging model SQL;
* existing intermediate model SQL;
* relevant downstream mart SQL where necessary to understand reuse and
  duplicated logic.

Use the SQL to identify:

* joins;
* unions;
* filters;
* aggregations;
* window functions;
* deduplication;
* calculations;
* repeated transformation patterns;
* business logic;
* grain-changing operations.

---

## dbt YAML and Tests

Inspect available model and source YAML.

Use:

* model descriptions;
* column descriptions;
* uniqueness tests;
* not-null tests;
* relationship tests;
* accepted-value tests;
* custom tests;
* documented grain or business meaning.

Use this information to understand what models are intended to represent rather
than inferring everything from SQL alone.

---

## dbt manifest.json

Inspect the current dbt manifest when available.

Use it to understand:

* model dependencies;
* upstream and downstream lineage;
* model materializations;
* references between staging, intermediate, and marts;
* downstream reuse;
* existing convergence points.

Prefer manifest-derived lineage over assumptions based only on model names.

---

## Warehouse Metadata

Where warehouse access is available, collect lightweight metadata relevant to
architectural decisions.

At minimum, attempt to collect:

* approximate row counts;
* table or model sizes where available;
* basic warehouse object metadata.

Use this information when considering:

* performance;
* expensive joins;
* materialization choices;
* incremental processing.

Do not perform unnecessarily expensive scans solely for this analysis.

Use inexpensive metadata sources or approximate counts where possible.

---

## Context Limitations

If any expected context is unavailable, continue with the available information.

Explicitly identify missing context and lower confidence where appropriate.

Never invent warehouse statistics, lineage, downstream consumers, or reuse
patterns.

---

# 2. Inspect the Current Architecture

Analyze all available:

* staging models;
* existing intermediate models;
* relevant marts;
* schemas;
* tests;
* dependencies;
* row counts;
* model sizes;
* materializations.

The intermediate layer must be treated as an **existing architecture that may
already contain useful abstractions**.

Do not assume that the solution to a hotspot is necessarily a new model.

Build an architecture map showing:

* staging models commonly used together;
* likely join relationships and join keys;
* repeated unions;
* repeated filters;
* repeated calculations;
* repeated aggregations;
* repeated window functions;
* repeated deduplication;
* repeated business logic;
* models representing different parts of the same business entity or process;
* large or expensive transformations;
* existing intermediate models already solving these patterns;
* downstream models bypassing existing intermediate logic;
* overlapping intermediate models;
* potentially redundant intermediate models;
* intermediate models with little or no downstream reuse;
* intermediate models whose grain or responsibility is unclear.

Do not make architecture changes during this phase.

---

# 3. Identify Hotspots

A **hotspot** is a location in the transformation graph where an architectural
decision could materially improve:

* reuse;
* complexity;
* consistency;
* maintainability;
* performance;
* change isolation.

A hotspot may result in:

* creating a new intermediate model;
* reusing an existing intermediate model;
* modifying an existing intermediate model;
* consolidating models;
* retiring a model;
* monitoring the situation;
* making no change.

For every potential hotspot, evaluate the following.

## Reuse

How much evidence exists that the transformation is or will be needed by
multiple downstream models?

## Logic Complexity

Does the transformation contain:

* joins;
* deduplication;
* entity resolution;
* window functions;
* complex calculations;
* unions;
* aggregations;
* other logic that should not repeatedly live in marts?

## Business Coherence

Does the transformation represent a meaningful reusable:

* entity;
* event;
* grain;
* process;
* business concept?

## Consistency Risk

Would downstream models implementing this independently create:

* competing definitions;
* inconsistent filters;
* inconsistent joins;
* inconsistent business rules?

## Performance

Would centralizing or materializing the transformation reduce repeated expensive
computation?

Use actual warehouse metadata where available.

Do not infer performance problems purely from SQL complexity.

## Change Isolation

Would centralizing the transformation make future changes easier to manage?

## Existing Coverage

Does an existing intermediate model already solve all or part of the problem?

## Redundancy Risk

Would creating another model duplicate an abstraction that already exists?

---

# 4. Hotspot Scoring

Score each relevant dimension from 0-3.

Use:

* 0 = no meaningful signal;
* 1 = weak signal;
* 2 = meaningful signal;
* 3 = strong evidence.

Calculate a total hotspot score.

Scores must be accompanied by evidence.

Do not assign scores solely from intuition.

Where evidence is insufficient, explicitly state that the score is uncertain.

---

# 5. Recommend Architectural Actions

For meaningful hotspots, recommend one of:

* `CREATE`
* `REUSE`
* `MODIFY`
* `CONSOLIDATE`
* `RETIRE`
* `WATCH`
* `NO_CHANGE`

For each candidate provide:

1. Candidate ID.
2. Recommended action.
3. Proposed or existing intermediate model.
4. Input models.
5. Exact output grain.
6. Transformation or abstraction represented.
7. Hotspot score.
8. Supporting evidence.
9. Existing downstream consumers.
10. Potential downstream consumers.
11. Why this logic belongs in intermediate rather than staging or marts.
12. Existing intermediate coverage.
13. Recommended materialization.
14. Materialization justification.
15. Required tests.
16. Risks.
17. Assumptions.
18. Unresolved questions.
19. Confidence level.

Prefer improving or reusing an existing abstraction over creating another model.

---

# 6. Challenge Every Proposal

Before recommending an architecture change, ask:

* Could this remain in staging?
* Could this simply live inside one mart?
* Is there actual evidence of reuse?
* Does an existing intermediate model already solve this problem?
* Could an existing model be extended instead?
* Is the grain clearly defined?
* Does this represent a meaningful abstraction?
* Is another model genuinely necessary?
* Would avoiding this model make the architecture materially worse?
* Does the recommendation simplify the architecture overall?

Do not create abstractions simply because they are technically possible.

---

# 7. Classification

Classify every meaningful finding as:

## HIGH_PRIORITY

Strong evidence that an architectural change provides value.

## WATCHLIST

Potentially useful, but current evidence does not justify implementation.

## NO_ACTION

No architecture change is currently justified.

---

# 8. Architecture Review Output

Produce an architecture review before any SQL implementation.

Provide a concise summary containing:

* number of staging models analyzed;
* number of existing intermediate models analyzed;
* number of marts considered;
* number of hotspots identified;
* number of high-priority candidates;
* number of watchlist candidates;
* number requiring no action;
* major missing context;
* three most important architectural observations.

Also show relevant lineage in the form:

`source -> staging -> intermediate -> mart`

Highlight:

* convergence points;
* duplicated logic;
* existing reusable intermediate models;
* bypassed intermediate models;
* redundant abstractions;
* important gaps.

---

# 9. Hotspot Candidate Register

Every analysis run must produce a structured hotspot candidate register.

Each row should contain at least:

* `analysis_run_id`
* `analysis_timestamp`
* `candidate_id`
* `classification`
* `recommended_action`
* `existing_model`
* `proposed_model`
* `input_models`
* `exact_grain`
* `hotspot_type`
* `hotspot_evidence`
* `reuse_score`
* `complexity_score`
* `business_coherence_score`
* `consistency_risk_score`
* `performance_score`
* `change_isolation_score`
* `existing_coverage_score`
* `redundancy_risk_score`
* `total_score`
* `existing_downstream_consumers`
* `potential_downstream_consumers`
* `recommended_materialization`
* `required_tests`
* `confidence`
* `risks`
* `assumptions`
* `unresolved_questions`
* `reviewer_decision`
* `reviewer_notes`
* `implementation_status`

Use stable candidate IDs where the same architectural hotspot can be recognized
across multiple analysis runs.

---

# 10. Google Sheet Review Output

The candidate register must also be written to a Google Sheet for human review.

The Google Sheet is the initial review surface.

Do not treat the Sheet as a trigger for automatic architecture implementation.

Create or update a workbook dedicated to intermediate hotspot analysis.

Use at least the following tabs:

## Current Review

Contains the candidates produced by the latest hotspot-analysis run.

One row per candidate.

Make this the primary human review surface.

Include editable columns for:
 
* `reviewer_decision`
* `reviewer_notes`

Suggested reviewer decisions:

* `APPROVE`
* `REJECT`
* `MODIFY`
* `DEFER`

Do not overwrite existing human decisions or reviewer notes unless explicitly
instructed.

---

## Analysis Runs

One row per hotspot-analysis execution.

Include:

* analysis run ID;
* timestamp;
* project/repository identifier where available;
* git branch;
* git commit SHA where available;
* models analyzed;
* number of candidates;
* high-priority count;
* watchlist count;
* analysis status;
* missing context;
* notes.

---

## Candidate History

Preserve candidate results from previous analysis runs.

Each row should identify both:

* `analysis_run_id`
* `candidate_id`

Do not overwrite previous analysis results.

For the initial implementation, use **run-based snapshot history** rather than
implementing a Slowly Changing Dimension Type 2 structure.

Each hotspot-analysis run should append its candidate state to Candidate
History.

This provides an auditable record of how recommendations changed over time
without introducing unnecessary SCD complexity.

An SCD-style structure may be reconsidered later if long-lived candidate
lifecycle reporting becomes necessary.

---

# 11. Google Sheet Failure Handling

Failure to write to Google Sheets must not invalidate the architectural
analysis.

If Sheet access is unavailable:

1. complete the hotspot analysis;
2. preserve the structured candidate result locally;
3. clearly report that Google Sheet synchronization failed;
4. explain the reason where known;
5. do not discard the findings.

Never fabricate a successful Sheet write.

---

# 12. Stop for Human Review

The hotspot-analysis workflow ends after:

* completing the architecture analysis;
* producing the candidate register;
* updating the Google Sheet where possible;
* presenting the architecture summary.

Do not:

* create models;
* modify existing models;
* retire models;
* generate implementation SQL;
* alter YAML;
* change materializations;
* implement recommendations.

Wait for explicit human approval before beginning an implementation workflow.

# ADR 2026-12-12-dcef: bugarach exports the within-slice paired difference between baseline and treatment

Status: Accepted, 2026-12-12

## Context

Each slice of the APV+CNQX then GZ study is recorded at baseline, under treat1 (APV with CNQX) and under
treat2 (GZ) ([ADR 2026-11-16-e860](2026-11-16-e860-treat1-is-apv-plus-cnqx-treat2-is-gz-and-high-k-is-a-positiv.md)).
The quantity a reader counts is per slice: how coordination in a treatment window differs from the same
slice's baseline. The slice is the unit
([ADR 2026-12-01-9372](2026-12-01-9372-the-slice-is-the-unit-of-analysis.md)).

Asked on 2026-12-12 what it needs, the fireflies session answered that a per-slice estimate with an
interval would serve its models better than per-event calls. It also said a paired, per-slice
baseline-against-treatment estimate is the unit a reviewer counts. Its requirements:
- one row per slice, stream and window;
- the counts behind each estimate;
- an explicit row when a window has no activity;
- the paired difference with its own interval;
- the interval's type and level stated.

A comparison between baseline and a treatment is fireflies' by default
([ADR-0017](0017-group-and-treatment-comparisons-default-to-fireflies.md)). FOUNDATIONS §11 lists a
confirmed exception (Tony, 2026-10-14): the coordinated fraction under treatment, each treatment window
paired with its own baseline, per stream and per group. The explainer session read the default as
reserving pairing to fireflies. The question was put to Tony as two options. Option 1: bugarach exports
each window's estimate and the within-slice paired difference. Option 2: bugarach exports each window's
estimate, and fireflies pairs them. He answered *"go"* to the recommendation, which was Option 1. If that
reading was wrong, this record is superseded, not edited.

## Decision

1. **bugarach exports, per slice, stream and treatment window: the baseline estimate, the treatment
   estimate, and their difference**, each with an interval.
2. **The difference's interval is computed from the pair**: baseline and treatment are resampled
   together, from the same slice and ROIs. It is not combined from two separate intervals.
3. **The export carries no group interpretation.** bugarach writes per-slice numbers. Fireflies joins
   any group labels, models across slices and groups, and draws every conclusion about a group or a
   treatment.
4. **The export meets the fireflies requirements above.** A window with no activity gets a row with an
   explicit flag; no row is dropped.
5. This is the FOUNDATIONS §11 exception applied to the measure of
   [ADR 2026-12-12-f31e](2026-12-12-f31e-the-primary-result-is-a-per-slice-excess-with-an-interval-de.md).
   It is not a new exception.

## Consequences

- FOUNDATIONS §11 gains a pointer to this record under its confirmed exception.
- The export format is a data file. Its name follows the existing export pattern until armory's naming
  scheme covers data files (CLAUDE.md, plot conventions).
- Nothing is exported until the measure and its null are settled
  ([ADR 2026-12-12-e5d2](2026-12-12-e5d2-coordination-is-co-activity-in-excess-of-a-whole-train-dithe.md)).

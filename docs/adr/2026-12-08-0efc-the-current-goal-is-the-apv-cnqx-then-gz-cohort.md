# ADR 2026-12-08-0efc: The current goal is the APV+CNQX-then-GZ cohort

Status: Accepted, 2026-12-06, by Tony: *"for now the goal is to analyze the apv cnqx then gz
cohort"* (his words as [`goals/README.md`](../goals/README.md) and
[`goals/apv-cnqx-then-gz-cohort.md`](../goals/apv-cnqx-then-gz-cohort.md) record them).
Backfilled 2026-12-08, when the history review of that day found the ruling in two goal pages and
in no ADR. Amends [ADR-0020](0020-one-route-from-a-folder-to-calls-per-stream.md): it replaces
that record's decision 3 and leaves decisions 1, 2 and 4 as they are. Nothing here is new; where
this record and the two goal pages disagree, they are the source and this is the error.

## Context

**ADR-0020 decision 3 ranked all work against a folder that has not arrived.** On 2026-11-11
Tony set the frame as readiness for the revised senktide/TTX export, and the record wrote it as a
rule: a thread that does not shorten the distance between that folder arriving and calls on it
waits.

**The data changed under that frame.** On 2026-11-12 the tracked DI and MALE cohorts, treated
with APV and CNQX and then gabazine (GZ), became the default. On 2026-11-13 the September
senktide/TTX folder was ruled stale and never to be read again
([ADR 2026-11-13-43ba](2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md)).
On 2026-11-16 the learned models came off hold on the tracked cohorts, with senktide and TTX
kept out until their retracked export has had the same review
([ADR 2026-11-16-4feb](2026-11-16-4feb-the-learned-models-are-off-hold-on-the-reviewed-tracked-coho.md)).
From 2026-11-30 the cohort arrived as a series of exports, the current one r5
(`apv-cnqx-then-gz_4x_20261207_v2`), which [FOUNDATIONS](../FOUNDATIONS.md) §0 names as the
one valid dataset.

**Tony moved the goal on 2026-12-06**, in the words above. The goal pages were updated that
week; ADR-0020 was not, so its decision 3 still read as the ranking rule.

## Decision

1. **The current goal is to analyse the APV+CNQX-then-GZ cohort**, on its current export.
2. **Work is ranked against that goal.** This replaces ADR-0020 decision 3, readiness for the
   revised senktide/TTX export.
3. **The route is unchanged**: one route per stream (ADR-0020 decision 1, as revised by
   [ADR 2026-11-17-b16b](2026-11-17-b16b-the-route-to-calls-has-three-human-reviews-and-a-treatment-l.md)),
   walked on this cohort stage by stage. Integration before new results (decision 2) and
   rulings recorded as ADRs (decision 4) stand.

## Consequences

The points below are the session's reading, not Tony's words.

- [`goals/README.md`](../goals/README.md) already leads with this goal, and its senktide/TTX
  section is the history of how the route was built. Its goal table gains a row for the cohort
  page.
- ADR-0020 gets a dated pointer note to this record, and its index row says decision 3 is
  replaced.
- Records that say what to do when the senktide/TTX export arrives, such as
  [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)
  decision 5, still say it. They are not withdrawn; they stop being the reason to do work now.
- ⚠ **Open, Tony's:** *"for now"* sets no end. What happens to the senktide/TTX study when its
  retracked export arrives (whether it becomes the next goal, runs beside this one, or waits) is
  not ruled. A change of goal is a new ADR that amends this one.
- Group and treatment comparisons on this cohort stay fireflies' by default
  ([ADR-0017](0017-group-and-treatment-comparisons-default-to-fireflies.md)). "Analyse" here
  means what bugarach does: detect and measure coordination per window, and export the
  measures.

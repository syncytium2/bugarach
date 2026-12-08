# Coverage on r5: every recording placed on every bench feature, 4x and 3x

**Use this page when** you need where each r5 recording sits on a feature the bench plants, the
7 sweep levels each feature gets, or how far the shipped bench sits from the recordings.

**Dataset.** r5: `apv-cnqx-then-gz_4x_20261207_v2` (the default) and its 3x sibling
`apv-cnqx-then-gz_3x_20261207_v2`. 14 recordings each, 7 DI and 7 MALE, baseline analysis
windows only (FOUNDATIONS §9), spliced at gaps. Run 2026-12-08 on WSMIP065, 12 workers.
**Why:** [ADR 2026-11-24-1063](../../../adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md),
decision 5, accepted that morning. Tony: *"go on the coverage report"*.

> Working material, not murderboarded. Groups appear only as a colour, to show where each
> recording sits; nothing here compares them (ADR-0017), and every span is taken over all 14
> recordings together. The 5x threshold Tony ruled in waits for a 5x export, requested from the
> producer the same day.

## Figures 1 to 3. Every recording on every feature, 4x: fast, slow, combined

![Figure 1, fast, 4x](4x/swarm_roi_fast_baseline_di-male_win20min_thr4x_20261208.png)

![Figure 2, slow, 4x](4x/swarm_roi_slow_baseline_di-male_win20min_thr4x_20261208.png)

![Figure 3, combined, 4x](4x/swarm_roi_combined_baseline_di-male_win20min_thr4x_20261208.png)

One figure per stream, one row per feature. Dots are recordings (red DI, blue MALE). Grey lines
are the 7 sweep levels: 5 from the lowest to the highest recording, and one beyond each end,
log-spaced where the highest is more than ten times the lowest. A level beyond an end that would
leave the feature's domain (a share over 1, a rate at or under 0) is dropped. Black down
triangles are the shipped bench's values; participation shows the bench's three planted levels.

## Figures 4 to 6. The same at 3x

![Figure 4, fast, 3x](3x/swarm_roi_fast_baseline_di-male_win20min_thr3x_20261208.png)

![Figure 5, slow, 3x](3x/swarm_roi_slow_baseline_di-male_win20min_thr3x_20261208.png)

![Figure 6, combined, 3x](3x/swarm_roi_combined_baseline_di-male_win20min_thr3x_20261208.png)

## Files

| file | what |
|---|---|
| `4x/coverage.csv`, `3x/coverage.csv` | one row per recording and stream: every feature, the excess readout |
| `4x/coverage.json`, `3x/coverage.json` | the 7 levels per stream and feature, which recordings set each end, which take a pooled value, the shipped bench's values |
| `4x.log`, `3x.log` | `tools/measure_coverage.py` output |
| [`../2026-12-08-stage1-r5-3x/`](../2026-12-08-stage1-r5-3x/) | stage 1 on the 3x folder, which this needed: rates, intervals, jitter |

4x reads the stage 1 records of [`2026-12-07-stage1-r5`](../2026-12-07-stage1-r5/README.md).
The tool refuses a stage 1 record measured on a different folder.

## What it shows

**1. The shipped bench sits outside the recordings on background spread across ROIs, in every
stream and at both thresholds.** Its `bg_rate_shape` (fast 0.29, slow 0.47, combined 0.36) is
below every recording's own fit (4x: fast 0.39 to 8.9, combined 0.79 to 34). A lower shape is a
more uneven field, so the bench plants more ROI-to-ROI spread than any one recording shows. The
bench's single shape is fitted across recordings that each keep their own mean, which is not the
same quantity as one recording's fit; twins take their own recording's fit, so the difference no
longer matters for them.

**2. Other places the shipped bench falls outside:**
- the slow quiet background, 0.14 onsets per minute per ROI (the recordings start at 0.25 at 4x
  and 0.30 at 3x);
- at 3x, also the combined quiet background, 0.43 (the recordings start at 0.57);
- the lowest planted participation level in fast and combined, and at 3x the middle one too.

Everything else the bench plants lies inside the recordings' range (`bench_outside_range` in
each `coverage.json`).

**3. Single-recording shape fits are the weak column, as the ADR expected.** At 4x the fast
300 s burst shape spans 0.54 to 80, set by one recording, and with windows of at most 20 minutes
that fit sees four bins. On slow, the 60 s burst shape is at the fit's upper bound (no spread
over time found) for 5 of 14 recordings, and the rate shape for 1. Those are listed as flat in
`coverage.json` and kept out of the span. Whether a twin takes such a fit, or the pooled shape
scaled to its own mean (ADR, Consequences), is decided when twins are built.

**4. The two participation measurements disagree by up to twofold on the same recording.** Both
are placed. Stage 3 decides which one recovers a planted participation (decision 3).

**5. Recordings that take a pooled value.** 20261020_439 has no coordinated fast event at 4x, so
it has no gap or peak participation there: the near-silent recording a detector must stay quiet
on. 20260917_411 has no measurable fast correlogram peak, so no jitter. Every other recording
measures every feature.

**Not here yet.** Shared slow change in background rate becomes a fifth twin feature (Tony,
2026-12-08, relayed by the explainer session, which is writing its ADR and its measurement). Its
column is added once Tony approves the method and its round-trip check passes.

## Reproduce

```
python tools/measure_coverage.py --stage1 docs/learned/runs/2026-12-07-stage1-r5 --out docs/learned/runs/2026-12-08-coverage-r5/4x --figure 1
python tools/measure_coverage.py --role apv-cnqx-then-gz_3x_20261207_v2 --stage1 docs/learned/runs/2026-12-08-stage1-r5-3x --out docs/learned/runs/2026-12-08-coverage-r5/3x --figure 4
```

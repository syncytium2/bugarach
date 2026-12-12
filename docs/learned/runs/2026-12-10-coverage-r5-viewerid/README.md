# Coverage on r5 labelled by viewer id: every recording placed on every bench feature, 4x, 3x and 5x

**Use this page when** you need where each r5 recording sits on a feature the bench plants, the
7 sweep levels each feature gets, or how far the shipped bench sits from the recordings.

**Dataset.** r5 labelled by viewer id: `apv-cnqx-then-gz_4x_20261209_v2` (the default) and its
siblings `apv-cnqx-then-gz_3x_20261209_v2` and `apv-cnqx-then-gz_5x_20261209_v2`. 14 recordings
each, 7 DI and 7 MALE, baseline analysis windows only (FOUNDATIONS §9), spliced at gaps. Run
2026-12-10 on WSMIP064, 12 workers.
**Why:** [ADR 2026-11-24-1063](../../../adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md),
decision 5. This is the [2026-12-08 run](../2026-12-08-coverage-r5/README.md) repeated on the
re-export that replaced its folders: in 20261023_452 the 20261207 folders had shipped viewer
ROI 31 (a duplicate of cell 18) in place of viewer 32. Tony, 2026-12-10: *"Rerun on the revised
data"*.

## What changed from the 2026-12-08 run

Only 452's cells changed in the data, so 452's rows move, and every recording's background rate
moves by at most 0.1 %: the coordinated share it subtracts is calibrated over all 14 recordings
together. No other value of any other recording changed. Three spans moved because 452 now sets
or no longer sets an end:

- **4x fast rate shape** reaches 9.3, not 8.9; 452 now sets the top (was 20261117_475).
- **3x slow rate shape** reaches 1,432, not 242; 452 now sets the top (was 475), so the top
  sweep level is 8,586. That fit is below the optimizer's bound, so it counts, but it is a
  single-recording shape fit, the weak column of point 3.
- **5x slow 300 s burst shape** reaches 14.0, not 16.1; 20260924_423 now sets the top (was 452).

The lowest recording jitter also moved at 3x and 5x fast (0.090 to 0.093 s, 0.077 to 0.073 s).
The shipped bench's position relative to the recordings (points 1 and 2) is unchanged, and so
are the recordings that take a pooled value (point 5) and the flat fits (point 3).

> Working material, not murderboarded. Groups appear only as a colour, to show where each
> recording sits; nothing here compares them (ADR-0017), and every span is taken over all 14
> recordings together.

## Figures 1 to 3. Every recording on every feature, 4x: fast, slow, combined

![Figure 1, fast, 4x](4x/swarm_roi_fast_baseline_di-male_win20min_thr4x_20261210.png)

![Figure 2, slow, 4x](4x/swarm_roi_slow_baseline_di-male_win20min_thr4x_20261210.png)

![Figure 3, combined, 4x](4x/swarm_roi_combined_baseline_di-male_win20min_thr4x_20261210.png)

One figure per stream, one row per feature. Dots are recordings (red DI, blue MALE). Grey lines
are the 7 sweep levels: 5 from the lowest to the highest recording, and one beyond each end,
log-spaced where the highest is more than ten times the lowest. A level beyond an end that would
leave the feature's domain (a share over 1, a rate at or under 0) is dropped. Black down
triangles are the shipped bench's values; participation shows the bench's three planted levels.

## Figures 4 to 6. The same at 3x

![Figure 4, fast, 3x](3x/swarm_roi_fast_baseline_di-male_win20min_thr3x_20261210.png)

![Figure 5, slow, 3x](3x/swarm_roi_slow_baseline_di-male_win20min_thr3x_20261210.png)

![Figure 6, combined, 3x](3x/swarm_roi_combined_baseline_di-male_win20min_thr3x_20261210.png)

## Figures 7 to 9. The same at 5x

![Figure 7, fast, 5x](5x/swarm_roi_fast_baseline_di-male_win20min_thr5x_20261210.png)

![Figure 8, slow, 5x](5x/swarm_roi_slow_baseline_di-male_win20min_thr5x_20261210.png)

![Figure 9, combined, 5x](5x/swarm_roi_combined_baseline_di-male_win20min_thr5x_20261210.png)

## Files

| file | what |
|---|---|
| `4x/`, `3x/`, `5x/` `coverage.csv` | one row per recording and stream: every feature, the excess readout |
| `4x/`, `3x/`, `5x/` `coverage.json` | the 7 levels per stream and feature, which recordings set each end, which take a pooled value, the shipped bench's values |
| `4x.log`, `3x.log`, `5x.log` | `tools/measure_coverage.py` output |
| [`../2026-12-10-stage1-r5-viewerid-3x/`](../2026-12-10-stage1-r5-viewerid-3x/README.md), [`../2026-12-10-stage1-r5-viewerid-5x/`](../2026-12-10-stage1-r5-viewerid-5x/README.md) | stage 1 on the 3x and 5x folders, which this needed: rates, intervals, jitter |

4x reads the stage 1 records of [`2026-12-10-stage1-r5-viewerid-4x`](../2026-12-10-stage1-r5-viewerid-4x/README.md).
The tool refuses a stage 1 record measured on a different folder.

## What it shows

**1. The shipped bench sits outside the recordings on background spread across ROIs, in every
stream at 3x and 4x, and on slow and combined at 5x.** Its `bg_rate_shape` (fast 0.29, slow 0.47, combined 0.36) is
below every recording's own fit (4x: fast 0.39 to 9.3, combined 0.79 to 34). A lower shape is a
more uneven field, so the bench plants more ROI-to-ROI spread than any one recording shows. The
bench's single shape is fitted across recordings that each keep their own mean, which is not the
same quantity as one recording's fit; twins take their own recording's fit, so the difference no
longer matters for them. At 5x one fast recording's fit (0.25) falls below the bench's 0.29, so on
fast at 5x the bench is just inside.

**2. Other places the shipped bench falls outside:**
- the slow quiet background, 0.14 onsets per minute per ROI (the recordings start at 0.25 at 4x
  and 0.30 at 3x);
- at 3x, also the combined quiet background, 0.43 (the recordings start at 0.57);
- the lowest planted participation level in fast and combined, and at 3x the middle one too;
- at 5x, the slow quiet background again (the recordings start at 0.23), and on fast the highest
  planted participation level, 0.30, which is above every recording's clustering estimate (top
  0.28): fewer ROIs take part in a fast event at 5x.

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
measures every feature. At 5x the list grows. 439 has no coordinated combined event either (0 per
hour, though it has 6 per hour on slow), and no fast participation by either measure. 411 has 3
coordinated fast events per hour, too few for a gap, and 25 ROIs against 29 at 4x: the
producer's dead-ROI verdict is per folder, and four more of its ROIs have no call at 5x, its
patched cell among them. On slow the 60 s burst shape is flat for 6 recordings rather than 5.

**Not here yet.** Shared slow change in background rate becomes a fifth twin feature (Tony,
2026-12-08, relayed by the explainer session, which is writing its ADR and its measurement). Its
column is added once Tony approves the method and its round-trip check passes.

## Reproduce

```
python tools/measure_coverage.py --stage1 docs/learned/runs/2026-12-10-stage1-r5-viewerid-4x --out docs/learned/runs/2026-12-10-coverage-r5-viewerid/4x --figure 1
python tools/measure_coverage.py --role apv-cnqx-then-gz_3x_20261209_v2 --stage1 docs/learned/runs/2026-12-10-stage1-r5-viewerid-3x --out docs/learned/runs/2026-12-10-coverage-r5-viewerid/3x --figure 4
python tools/measure_coverage.py --role apv-cnqx-then-gz_5x_20261209_v2 --stage1 docs/learned/runs/2026-12-10-stage1-r5-viewerid-5x --out docs/learned/runs/2026-12-10-coverage-r5-viewerid/5x --figure 7
```

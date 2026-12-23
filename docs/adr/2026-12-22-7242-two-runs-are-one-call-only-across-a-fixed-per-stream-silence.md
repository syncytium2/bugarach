# ADR 2026-12-22-7242: Two runs are one call only across a fixed per-stream silence measured on baseline

Status: Accepted, 2026-12-22 (Tony)

## Context

Reviewing the raster pages of the 2026-12-21 full route (designs A and B on both final
datasets), Tony found on the first row of the TTX DI fast page (20240930_65, 1502.8 s) two
columns of onsets 1.4 s apart, four ROIs in both, drawn as one call by both designs: *"if it
took me 5 seconds to see a problem in the detection, it needs to be rerun"*.

The cause was the merge. Both detectors joined two called runs when the gap between them was at
most `merge_gap_sec` (1 s), measured from where the count fell below threshold, which is one count
window (1 s) after the last event. Two events up to about 2 s apart were therefore one call. The
same error sits upstream: stage 1's characterization (`measure_real_intervals.events_of`) merges
events whose peaks are under 2 s apart, the twins are built to what it measures, the replicant
search scored every candidate with the window merge and searched the merge gap itself, and the
twin calibrations (design B's percentile, design A's chance rate) scored calls the same way. Tony:
*"if the merge error is in the synthetic data, the whole pipeline must rerun"*.

So the gap was measured, not chosen. For every two onsets in different ROIs, the lag between
them, against the same lags when every ROI's train is shifted by its own whole-frame offset in
±20 s (the null `detect_floor_designs` uses). Lags more common than chance are onsets of one
event; the lag where that excess ends (within 2 sd of chance) is how far one event spreads.
Evidence, preserved: [`docs/learned/merge-window/`](../learned/merge-window/README.md).

| stream | baseline, senktide/TTX | baseline, APV+CNQX then GZ |
|---|---|---|
| fast | 0.7 s | 0.7 s |
| slow | 1.2 s | 1.2 s |
| combined | 1.3 s | 1.5 s |

In treatment windows the spread moves with the condition, most on the fast stream (0.5 s under
senktide, 1.4 s under TTX, pooled over groups), and under senktide the fast stream's
coordination barely rises above chance in OVX and ORX (Figure 3 of the evidence).

Tony asked whether the gap should be context dependent or one fixed number.

## Decision

1. **Two called runs are one call only when the silence between them, from the last event of
   the first to the first event of the next, is at most the stream's gap.** The gap is measured
   as silence between events, never from a count window's edge
   (`sliding.merge_runs_by_events`, `merge_from="events"`).
2. **The gap is one fixed number per stream, the same in every window, both cohorts and every
   stage: fast 0.7 s, slow 1.2 s, combined 1.5 s**, read from baseline. Combined takes the
   larger of the two cohorts' values.
3. **It is not context dependent.** A gap that moves with the condition would make event counts
   and widths differ between baseline and treatment partly by construction; the instrument stays
   fixed across the conditions it compares. Where the spread is most needed it is least
   measurable (senktide fast, gabazine: too few onsets or too little excess per window), and a
   per-window gap would be one more estimated quantity inside the detector with no validation
   behind it.
4. **The gap is no longer a searched setting.** The replicant search holds it fixed.
5. **The whole route reruns under it**: stage 1, the twins, the replicants, the search, both
   calibrations, detection, the closing check and the raster pages, for both cohorts. Nothing
   from the 2026-12-21 run is used to decide between designs A and B.

## Consequences

- Events farther apart than their stream's gap split. The pair Tony found (1.4 s of fast-stream
  silence) is two calls.
- Known limit, accepted: on the fast stream, ORX under TTX spreads to about 2.5 s (Figure 3), so
  some of those events will split.
- Under senktide the fast stream's coordination is close to chance; the merge rule does not
  create or remove it, and the rerun's chance measurement per window says how many calls there
  are chance.
- The 2026-12-21 full route (darkroom `2026-12-21-full-route-a-b/`) is superseded, including its
  closing check and comparison. The choice between designs A and B (ADR 2026-12-18-56bd, PR
  #1023) waits for the rerun.

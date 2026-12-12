# ADR 2026-12-12-e5d2: Coordination is co-activity in excess of a whole-train dither null of width W

Status: Proposed, 2026-12-12. W is Tony's to set, from the comparison in decision 3.

## Context

No reference independent of the instruments is available
([ADR 2026-12-12-1551](2026-12-12-1551-human-marked-events-are-not-collected.md)). So coordination has
to be defined by a null. The target is near-simultaneous coordination, and shared rate change is
background ([ADR 2026-12-12-aa06](2026-12-12-aa06-shared-rate-change-is-background-the-target-is-near-simultan.md)).

The null the repository uses for floors and surrogates shifts each ROI's whole train circularly by an
offset anywhere in the window. That destroys timing between ROIs at every timescale, including shared
rate change, so a shared rate change on its own reads as coordination.

On 2026-12-12 a check on the Replicants measured this. It used all 2,880 in the estimator and peaks
pipelines, 8 recordings x 3 streams x 10 seeds. The measure was the top eigenvalue of the 1 s binned
ROI-by-ROI correlation matrix; 100 null draws each; results at
`<darkroom>/bugarach/2026-12-12-replicants/pages/pca/`.

Share of nothing-planted Replicants called coordinated, p ≤ 0.05 (nominal 5%):

| nothing planted | circular shift | whole-train dither ±10 s | per-onset dither ±10 s |
|---|---|---|---|
| flat background | 4-5% | 5% | 5% |
| 5-minute shared rate profile | 38-42% | 4% | 5% |
| shared change, 300 s period | 41% | 6% | 6% |
| shared change, 60 s period | 34% | 20% | 23% |
| shared change, 20 s period | 40% | 41% | 42% |

Against the ±10 s whole-train dither, 96-98% of Replicants with planted events are called coordinated.
The misses are where the planted events are small, or where none are planted.

A per-onset dither breaks each ROI's bursts, and inflated the excess by a few percent against the
whole-train form. A whole-train dither keeps each ROI's bursts, so bursts raise the excess only where
they line up across ROIs.

## Decision

1. **Coordination is co-activity in excess of a whole-train dither null.** Each ROI's whole train is
   moved by one offset drawn uniformly within ±W, with no wrap. Onsets pushed off the ends are dropped.
   This is the bounded rigid shift of [ADR-0006](0006-a-false-alarm-is-coincidence-the-event-rates-explain.md). It keeps each ROI's rate, bursts and silences, and shared
   change slower than about W. It destroys timing between ROIs finer than about W.
2. **W is small enough that shared change at a period of 20 s or longer is background**, as
   [ADR 2026-12-12-aa06](2026-12-12-aa06-shared-rate-change-is-background-the-target-is-near-simultan.md) requires. ±10 s does not meet that: it calls 41% of 20 s shared changes
   coordinated.
3. **W is chosen by Tony from a comparison at ±2 s and ±5 s.** For each W the comparison shows:
   - the share of 20 s, 60 s and 300 s shared changes still called coordinated;
   - the share of planted Replicants detected, and the size of their excess;
   - whether the real baselines stay above the null.

   A W too close to the spread of a real event keeps part of the coordination in the null and loses
   sensitivity. The comparison shows where that begins.
4. **The same W sets the shift used to build real backgrounds** for the detector check of
   [ADR 2026-12-12-3e42](2026-12-12-3e42-detector-settings-meet-real-backgrounds-before-adoption-at-r.md),
   so that the null and that background agree.
5. **Calibration is by empirical rank**, (draws ≥ observed + 1) / (draws + 1), not by a z score. The
   null distribution of these statistics is skewed.

## Consequences

- When Tony sets W, this record is accepted with the value written into decision 2. Until then it
  stays Proposed.
- Every measure that reports an excess over a null uses this one, so the measures agree on what they
  subtract:
  - the top-eigenvalue excess;
  - the signed pair and triple excesses;
  - any detector's chance floor that is re-derived.
- The floor of [ADR-0008](0008-the-event-floor-is-set-per-window-from-its-own-null.md) uses a rigid-shift null. Whether it moves to this form is a separate decision. It is
  not made here.
- Shared change faster than about 2W still counts as coordination. That is the convention this record
  sets, not a defect.

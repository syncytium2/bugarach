# The review of the bench range ADR, and the audit that led to it

> ⚠ **Stale, 2026-12-02: built on a superseded export.** Everything here was computed from the
> 20261130 export (`apv-cnqx-then-gz_4x_20261130` and `apv-cnqx-then-gz_3x_20261130`), which
> interface2 decision 2026-12-02-a8d8 supersedes: dF/F0 was computed with F0 taken over the human-reviewed artifact windows instead of bridging them before F0 was estimated. The numbers and figures are rebuilt from the superseding
> export when it arrives, and none is quoted until then. The shift is not yet measured on every
> slice; the producer reports it concentrated on two of the 14.

> Session review, 2026-12-01, for Tony. Working material, not murderboarded. **Nothing here is
> ruled.** Record under review:
> [ADR 2026-11-24-1063](../../../adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)
> (#947, Proposed). Dataset: `apv-cnqx-then-gz_4x_20261130` and `apv-cnqx-then-gz_3x_20261130`,
> 14 recordings, 7 DI and 7 MALE, baseline. Event rate and participation come from the stage 1
> event counts and carry that method's definition of an event.

![The 14 revised baselines beside the stale bench](coverage_revised.png)

Figure 1. The 14 revised baselines beside the stale bench, 4x. Made by `coverage.py`; values in
`coverage_revised.csv`. Groups are shown only to see what a bench must cover. Ranges over the
14 recordings:

| stream | ROIs | background (onsets/min/ROI) | coordinated events/h | participation |
|---|---|---|---|---|
| fast | 18–77 | 0.15–4.5 | 0–102 | 0.17–0.58 |
| slow | 18–77 | 0.25–1.6 | 6–192 | 0.21–0.86 |
| combined | 18–77 | 0.39–6.2 | 15–216 | 0.21–0.91 |

**Verdict:** the idea is right and the revised data support it, but it should not be accepted as
written. Its evidence comes from an archived folder, it cannot pass its own gate, and it would test
settings on the recordings used to tune them.

## Eight proposed changes

1. **The participation gate cannot be passed today.** Neither candidate measure recovers the planted
   value within 10 % everywhere. Build twins both ways; adopt only settings that hold on both.
2. **Nothing is held out.** Leave one slice out at a time and score on its twin, for all 14. The
   senktide/TTX export is the later independent test.
3. **Sweeps do not vote in tuning.** They hold combinations no recording has. Tune on twins; sweeps
   show where a setting breaks.
4. **A silent recording has no F1.** One fast recording has 0 events. Score those by false calls/h.
5. **Borrowed gaps are reported separately.** At 4x fast, 7 of 14 recordings have fewer than 10 gaps.
6. **Round simulated onsets to the imaging grid.** 23,841 of 25,025 real fast onsets (about 95 %)
   lie on a 0.1 s grid.
7. **Jitter weighs each slice once**, following ADR 2026-12-01-9372. It is now pooled by pair count.
8. **Planted truth cannot show what the floor missed.** Say so, and keep Tony's review of real
   rasters as the final check.

## Recommendations on the open points

| point | recommendation |
|---|---|
| sweep range | the observed range plus one level beyond, 5 levels, kept within what is possible |
| settings per group | no: one setting per detector, stream and threshold |
| adoption margin | none until the spread between slices and seeds is measured; until then, show the worst slice |
| combined stream | from the fast and slow twins, with their coordinated events placed together |
| how many twins | all 14; decide for 66 after timing the first run |
| thresholds | 4x and 3x tuned separately (ADR 2026-12-01-5b0e) |

## Waiting on Tony

1. Accept the eight changes and six recommendations? A yes means the ADR is rewritten on the revised
   numbers and brought back for acceptance. It builds and tunes nothing.
2. Is change 1 acceptable? It may leave some detectors with no adoptable setting. The alternative is
   to wait until one measure passes, which has no date.
3. Who builds it? Recommended: `064 bugarach coordination`, which wrote the twin simulator.

## Still open from the same day's audit

A survey, not a proof that nothing else is wrong.

- LoCo cannot call within about 7.5 s of a drug's arrival.
- rate+context, CoactDetect and SPIKE-synch stop their context at window edges.
- rate+context returns no calls at merge gap 0, where it should return the most.
- Simulated onsets are off the 0.1 s grid, which matters most for SPIKE-synch.
- locust paints 2 % to 33 % of Cossart events one frame early in the synthetic test.
- 16 result files carry no dataset stamp, and two more came from the closed `.mat` store.
- About 214 todos are marked open; how many are still true is unchecked.
- The surrogate screen for the label-free models keeps a short-spacing floor. The todo behind it says
  real intervals never go below 0.40 s and 3.20 s; same-ROI peak gaps in the new export reach 0.30 s
  (fast) and 2.3 s (slow), so that claim and the screen's conclusions need a check.
- A cleanup of the unstamped files and the todos was offered and has not been approved.
- For interface2: the manifest says ROI 25 of `20260917_411` became 24. Renumbered or re-segmented?

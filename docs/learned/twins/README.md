# Twins — one simulated recording per real baseline recording

What [ADR 2026-11-24-1063](../../adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md) calls a **twin**: a simulated recording built from
one real baseline recording's own measured features, so that a detector setting is tuned on
recordings that look like the ones it will be run on, one for one. When a recording's own
value cannot be measured, the twin takes the **pooled** value of its stream and the record
says which value and why. No twin, record or file name carries a group (ADR 1063 decision 4),
and the combined stream's twins are built from combined rows only, blind to source stream
(decision 9).

Built by [`tools/build_twins.py`](../../../tools/build_twins.py) on the library in
[`src/bugarach/twins.py`](../../../src/bugarach/twins.py); tests in
[`tests/test_twins.py`](../../../tests/test_twins.py). These replace nothing yet: the older
[`tools/simulate_twins.py`](../../../tools/simulate_twins.py) (2026-12-01) draws a real baseline
beside simulations for display, with no detector and no record a search can read; these records
are the input the sweeps and searches of ADR 1063 will read.

## Layout

One folder per threshold, named by its export role; one file per stream and participation
instrument:

```
<role>/<stream>_<instrument>.json     stream: fast, slow, combined
                                      instrument: peaks, clustering
```

The three thresholds are 3×, 4× and 5× on r5. Each record names the export it was measured
on (`dataset`), the stage 1 and coverage folders it read (`sources`), and the commit and
tool that built it. The builder refuses inputs from two different exports.

## What a twin takes from its recording

| parameter | own value | pooled fallback, and when |
|---|---|---|
| duration, ROI count | the recording's | never pooled; ROI count must match coverage.csv |
| background rate and its shape | per-minute rate; gamma shape fitted to the recording's counts | stream's pooled shape, when the fit is not usable |
| burstiness, per burst bin | gamma shape at the bin | stream's pooled shape, when the fit is not usable |
| participation | the recording's coverage value, under the named instrument | the stream's median, when the recording has none |
| jitter | the recording's stage 1 jitter | stream's primary statistic, when the recording has none |
| inter-event gaps | the recording's own, real gaps (`gap_mix=0`) | all gaps of the stream, under 3 own gaps |
| event widths (104 quantiles) | the recording's | all widths of the stream, when it has none |

Every pooled value is listed under the twin's `pooled`, with its reason. A pooled shape at
the fit bound for a bin the stream uses is an error, not a fallback.

**Inherited from the stream bench, not measured per recording:** the burst bins (fast 300 s
and 60 s; slow and combined 300 s), and the participation levels: three, at the bench's
ratios with the twin's own value as the middle one, clipped at 0.95. No decoys (ADR-0019), no
elevated-rate stretch (ADR-0009).

A recording with no coordinated events gets a twin with none: a silent twin is a test of
false calls, not a recording to skip.

## Open choices every record states

- **Participation instrument** — peaks or clustering. Both are built; stage 3 decides
  (ADR 1063 decision 3).
- **Per-group or whole-range setting** for the calls a comparison is built on — Tony's
  (decision 4).
- **The 0.10 F1 adoption margin** is provisional (decision 7).

## The round trip: which instruments recover what a twin plants

![Figure 1](recovery_roi_fast-slow-combined_baseline_di-male_win20min_thr4x_20261208.png)

**Figure 1, the round trip at 4×.** One row per stream and participation instrument (the
instrument whose real measurement set the twin's participation), one column per feature. Each
cell is the median, over 14 twins × 3 seeds, of the value the coverage report's own instrument
recovers on the twin divided by the value the twin planted. Pale and grey: within 10 %, which
passes ADR 1063 decision 3. Bold and coloured: outside it, orange for over-reading, purple for
under-reading. "none": slow and combined have no 60 s burst bin. Figures 2 and 3 are the same
at [3×](recovery_roi_fast-slow-combined_baseline_di-male_win20min_thr3x_20261208.png) and
[5×](recovery_roi_fast-slow-combined_baseline_di-male_win20min_thr5x_20261208.png); the three agree.

Run by [`tools/round_trip_twins.py`](../../../tools/round_trip_twins.py) on the twins in this
folder; per twin, seed and feature in each threshold's `round_trip/round_trip.csv`, the gate in
`round_trip/round_trip.json`. What it shows, over all 18 records (3 thresholds × 3 streams × 2
instruments):

- **Jitter and median event width are recovered everywhere** (0.95 to 1.01, and 1.00). Those
  two may set a twin's value as built.
- **Participation: clustering recovers its plant in 15 of the 18 records; peaks in 6.** Peaks
  recovers on slow and combined when the plant came from peaks (1.02 to 1.06) and over-reads
  everywhere else (1.11 to 1.45), most where the plant is small. Clustering misses on combined
  planted from peaks at 3× and 4× (0.60, 0.80) and on fast at 5× (1.11). This is the evidence
  stage 3 decides on (decision 3); it is not the decision.
- **Events per hour are under-read in 14 of 18** (0.67 to 0.90); slow planted from peaks
  recovers at every threshold (1.00), and combined planted from peaks at 5× (0.95). A ratio near 0.67 is what one of three
  participation levels falling under the ADR-0008 floor would give, and the lowest level is
  the bench's ratio (about half the twin's own value, which is the middle level), inherited
  rather than measured. **Checked per level at 4×, and that is it** (3 seeds, a planted event
  counted found when the instrument calls an event within 2 s of it):

  | record | top level | middle (the twin's own) | lowest |
  |---|---|---|---|
  | fast, plant from peaks | 174 of 174 found | 180 of 180 | 48 of 159; 146 under the floor |
  | fast, plant from clustering | 174 of 174 | 155 of 180; 77 under the floor | 4 of 159; all under it |
  | slow, plant from peaks | 330 of 330 | 336 of 336 | 261 of 315; 121 under the floor |
  | combined, plant from clustering | 356 of 357 | 316 of 363; 130 under the floor | 28 of 342; all under it |

  So the miss is a planting question, not an instrument fault: the lowest level is planted
  below the ADR-0008 floor that defines an event. And where the plant came from clustering, the
  twin's **own** participation sits under the floor for many events (77 of 180 on fast, 130 of
  363 on combined): the clustering instrument reports participation lower than the smallest
  event the floor admits. Stage 3 should weigh that beside clustering's better recovery.
- **Background rate is recovered on fast** (0.93 to 1.01) and over-read on slow (1.21 to 1.27);
  combined passes at 3× and 4× and reads 1.11 to 1.12 at 5×.
- **The 300 s burst shape is over-read in all 18** (1.39 to 3.06), and the rate shape in 15
  (1.11 to 2.60; it passes only on fast planted from clustering): the fit on one twin finds less
  spread than was planted. The 60 s burst shape on fast passes in 4 of 6 (0.83 to 1.01). ADR 1063's Consequences warned that a shape fitted to one small recording can
  be unstable; this is that, measured.
- **Median gap is recovered in 7 of 18**, all planted from peaks, and over-read in the rest
  (1.11 to 1.52), most on the rows planted from clustering, where the most events are missed.

**So, under decision 3, these twins cannot yet set** participation (until stage 3 chooses an
instrument), events per hour, slow background rate, or the per-recording shapes. Each needs a
ruling: a different instrument, a correction calibrated on this check, a pooled value, or a
change to what is planted (the lowest participation level). Those are Tony's.

## What is not done yet

Nothing has been tuned on these twins, and nothing should be until the failures above are ruled
on. After that: Tony's raster review, Review A per twin, then the sweeps.

## Cost

One twin takes about 1.5 s to make (median on WSMIP064; the slowest about 3.3 s), so a
whole stream is well under a minute per seed.

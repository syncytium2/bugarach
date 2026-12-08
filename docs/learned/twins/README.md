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
ratios around the twin's own value, clipped at 0.95. No decoys (ADR-0019), no
elevated-rate stretch (ADR-0009).

A recording with no coordinated events gets a twin with none: a silent twin is a test of
false calls, not a recording to skip.

## Open choices every record states

- **Participation instrument** — peaks or clustering. Both are built; stage 3 decides
  (ADR 1063 decision 3).
- **Per-group or whole-range setting** for the calls a comparison is built on — Tony's
  (decision 4).
- **The 0.10 F1 adoption margin** is provisional (decision 7).

## What is not done yet

Nothing has been tuned on these twins. Before any search runs on them: the **round trip**
(plant at a twin's own features, recover them with the measuring code, within 10 % at the
median), Tony's raster review, then Review A per twin, then the sweeps.

## Cost

One twin takes about 1.5 s to make (median on WSMIP064; the slowest about 3.3 s), so a
whole stream is well under a minute per seed.

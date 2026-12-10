# Stage 1 on r5: the baseline characterized, per stream
> **Superseded 2026-12-10 by [`2026-12-10-stage1-r5-viewerid-4x`](../2026-12-10-stage1-r5-viewerid-4x/README.md)**, the same run on the re-export that labels 20261023_452's ROIs by viewer id. This page measured the `_20261207_v2` folders, which shipped a duplicate cell in 452; it stays as the record.

**Dataset:** `apv-cnqx-then-gz_4x_20261207_v2` (r5, the default from 2026-12-07). 14 recordings,
7 DI and 7 MALE, baseline only (FOUNDATIONS §9), gaps spliced (`imaging.for_measurement`).
**Run:** 2026-12-07, 5:17 to 5:29 PM EST, on WSMIP064 with 12 workers. Asked by Tony the same
evening: *"do 1 and we'll settle the rest in the morning"*.
**Route:** stage 1 of [`docs/pipelines/stream-readiness.md`](../../../pipelines/stream-readiness.md).

The bench tools ran with `--no-write`. **No bench file changed.** Whether and how the bench moves
is Tony's to settle, together with ADR 2026-11-24-1063.

## Records

| file | tool |
|---|---|
| `jitter/jitter_correlogram.json` | `tools/measure_jitter_correlogram.py --streams fast slow combined` |
| `rates/coordination_rates.json` | `tools/measure_coordination_rates.py` |
| `intervals/` | `tools/measure_real_intervals.py --workers 12` |
| `bench_fast.log` | `tools/remeasure_bench.py --no-write --jobs 12`, reading the two records above |
| `bench_slow.log`, `bench_combined.log` | `tools/measure_slow_bench.py --no-write --jobs 12 --stream slow` or `combined` |

Each log keeps the tool's full output. Every tool exited 0 except `remeasure_bench.py`, which
exits 1 when a bench constant disagrees with the folder. That exit is its verdict, not a failure.

## What it measured

**Fast: the shipped bench disagrees with r5 on four of eight constants.** The bench has a
constant for each, and each is compared with r5's value and its 95 % bootstrap interval:

| constant | in the bench | measured on r5 | 95 % interval | verdict |
|---|---|---|---|---|
| rate_shape | 0.291 | 1.562 | 0.973–2.726 | outside |
| burst_shape_300s | 1.770 | 2.963 | 2.284–3.662 | outside |
| burst_shape_60s | 1.439 | 2.168 | 1.634–2.744 | outside |
| jitter_sec | 0.105 s | 0.122 s | 0.106–0.149 s | outside |
| regime_quiet_hz | 0.0049 Hz | 0.0073 Hz | 0.0043–0.0128 Hz | inside |
| regime_busy_hz | 0.0169 Hz | 0.0221 Hz | 0.0098–0.0710 Hz | inside |
| n_roi | 32 ROIs | 36 ROIs | 26–59 ROIs | inside |
| participation | 0.203 | 0.194 | 0.136–0.269 | inside |

This agrees with FOUNDATIONS §0 and ADR 2026-12-01-c7e4: the shipped bench is stale.

**Slow and combined:** the tools measure but do not compare, so there is no verdict. Main
values follow. The full tables, including the values at each clustering window from 0.5 to 5 s,
are in the logs.

| | slow | combined |
|---|---|---|
| jitter_sec (hwhm) | 0.134 s (0.114–0.166) | 0.153 s (0.135–0.177) |
| participation | 0.354 (0.259–0.457) | 0.306 (0.203–0.423) |
| regime quiet / busy | 0.0105 / 0.0144 Hz | 0.0171 / 0.0363 Hz |
| rate_shape | 3.87 (2.15–7.43) | 2.64 (1.65–4.83) |
| event widths, median (IQR) | 2.1 s (1.7–2.6 s), 16,688 events | 1.6 s (0.9–2.2 s), 33,376 events |

**Coordination rates:** the calibration on planted recordings passed for all three streams.

## Caveats in the records themselves

- **The width-based jitter estimate failed on fast.** Its calibration curve is not monotone, and
  all 200 bootstrap draws fall off the curve. The half-width-at-half-maximum estimate is the one
  the bench uses, and it is clean on every stream (0 of 200 draws off the curve).
- **The slow stream's `burst_shape_60s` is unstable.** It measures 16.06, and the upper end of
  its interval is 9999.9, which looks like the fit's upper bound rather than a measurement.
  Over 60 s the slow events seem too sparse to pin that shape down.
- **Group and treatment comparisons are not made here** (ADR-0017). This is a baseline record
  pooled over the 14 recordings.

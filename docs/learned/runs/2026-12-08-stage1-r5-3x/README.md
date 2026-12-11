# Stage 1 on the r5 3x folder, 2026-12-08
> **Superseded 2026-12-10 by [`2026-12-10-stage1-r5-viewerid-3x`](../2026-12-10-stage1-r5-viewerid-3x/README.md)**, the same run on the re-export that labels 20261023_452's ROIs by viewer id. This page measured the `_20261207_v2` folders, which shipped a duplicate cell in 452; it stays as the record.

**Dataset:** `apv-cnqx-then-gz_3x_20261207_v2` (eval; 14 recordings, 7 DI and 7 MALE), baseline
only, gaps spliced.
**Why:** the coverage report of ADR 2026-11-24-1063 decision 5 needs stage 1 at every threshold,
and stage 1 on r5 ([2026-12-07](../2026-12-07-stage1-r5/README.md)) ran at 4x only.
**Run:** 2026-12-08 on WSMIP064, 12 workers, with the `--role` option these tools gained the
same day.

| folder | tool |
|---|---|
| `rates/` | `tools/measure_coordination_rates.py --role apv-cnqx-then-gz_3x_20261207_v2 --jobs 12` |
| `intervals/` | `tools/measure_real_intervals.py --role apv-cnqx-then-gz_3x_20261207_v2 --workers 12` |
| `jitter/` | `tools/measure_jitter_correlogram.py --role apv-cnqx-then-gz_3x_20261207_v2 --streams fast slow combined` |

All three exited 0; each log keeps the tool's output. The coordination-rate calibration passed
on all three streams. Jitter, from the half-width calibration, with its 95 % interval:

| stream | jitter |
|---|---|
| fast | 0.124 s (0.108 to 0.158 s) |
| slow | 0.142 s (0.119 to 0.174 s) |
| combined | 0.162 s (0.141 to 0.190 s) |

The RMS-width estimate is not monotone on fast, as at 4x, and is not used. No bench tool ran and
no bench file changed. Read by [`../2026-12-08-coverage-r5/`](../2026-12-08-coverage-r5/README.md).

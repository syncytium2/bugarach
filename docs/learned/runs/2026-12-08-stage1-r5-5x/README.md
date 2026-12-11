# Stage 1 on the r5 5x folder, 2026-12-08
> **Superseded 2026-12-10 by [`2026-12-10-stage1-r5-viewerid-5x`](../2026-12-10-stage1-r5-viewerid-5x/README.md)**, the same run on the re-export that labels 20261023_452's ROIs by viewer id. This page measured the `_20261207_v2` folders, which shipped a duplicate cell in 452; it stays as the record.

**Dataset:** `apv-cnqx-then-gz_5x_20261207_v2` (eval; 14 recordings, 7 DI and 7 MALE), baseline
only, gaps spliced. Built by the producer the same day for ADR 2026-11-24-1063 (benches run 3x,
4x and 5x); what differs from 4x is in its table in `current_export.toml`.
**Why:** the coverage report of ADR 2026-11-24-1063 decision 5 needs stage 1 at every threshold.
**Run:** 2026-12-08 on WSMIP064, 12 workers.

| folder | tool |
|---|---|
| `rates/` | `tools/measure_coordination_rates.py --role apv-cnqx-then-gz_5x_20261207_v2 --jobs 12` |
| `intervals/` | `tools/measure_real_intervals.py --role apv-cnqx-then-gz_5x_20261207_v2 --workers 12` |
| `jitter/` | `tools/measure_jitter_correlogram.py --role apv-cnqx-then-gz_5x_20261207_v2 --streams fast slow combined` |

All three exited 0; each log keeps the tool's output. The coordination-rate calibration passed
on all three streams. Jitter, from the half-width calibration, with its 95 % interval (200
draws each, none off the calibration curve):

| stream | jitter |
|---|---|
| fast | 0.123 s (0.106 to 0.153 s) |
| slow | 0.129 s (0.111 to 0.160 s) |
| combined | 0.149 s (0.131 to 0.173 s) |

The RMS-width estimate is not monotone on fast, as at 3x and 4x, and is not used. No bench tool
ran and no bench file changed. Read by [`../2026-12-08-coverage-r5/`](../2026-12-08-coverage-r5/README.md).

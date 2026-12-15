# Stage 1 on the 5x folder of r5 labelled by viewer id, 2026-12-10

**Dataset:** `apv-cnqx-then-gz_5x_20261209_v2` (eval; 14 recordings, 7 DI and 7 MALE), baseline
only, gaps spliced.
**Why:** the [2026-12-08 run](../2026-12-08-stage1-r5-5x/README.md) repeated on the re-export
that replaced its folder, in which only 20261023_452's cells changed (Tony, 2026-12-10: *"Rerun
on the revised data"*). The values below are unchanged from that run at the precision shown.
**Run:** 2026-12-10 on WSMIP064, 12 workers.

| folder | tool |
|---|---|
| `rates/` | `tools/measure_coordination_rates.py --role apv-cnqx-then-gz_5x_20261209_v2 --jobs 12` |
| `intervals/` | `tools/measure_real_intervals.py --role apv-cnqx-then-gz_5x_20261209_v2 --workers 12` |
| `jitter/` | `tools/measure_jitter_correlogram.py --role apv-cnqx-then-gz_5x_20261209_v2 --streams fast slow combined` |

All three exited 0; each log keeps the tool's output. The coordination-rate calibration passed
on all three streams. Jitter, from the half-width calibration, with its 95 % interval (200
draws each, none off the calibration curve):

| stream | jitter |
|---|---|
| fast | 0.123 s (0.106 to 0.153 s) |
| slow | 0.129 s (0.111 to 0.160 s) |
| combined | 0.149 s (0.131 to 0.173 s) |

The RMS-width estimate is not monotone on fast, as at 3x and 4x, and is not used. No bench tool
ran and no bench file changed. Read by [`../2026-12-10-coverage-r5-viewerid/`](../2026-12-10-coverage-r5-viewerid/README.md).

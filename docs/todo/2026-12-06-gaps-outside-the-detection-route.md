---
status: open
filed: 2026-12-06
---

# Tools that read events outside the detection route still treat a gap as recording time

Since ADR 2026-12-06-da74, every export from this lab declares its blanked windows as gaps in
`imaging.csv`: 44 windows over the 14 DI and MALE recordings of the 20261205 export, 239 s in
all. The route from a folder to calls (`detect_folder.detect_slice`) now splices them. Every
tool that reads the folder's events without going through that route still counts a gap as
time in which the cell was imaged and quiet. Each one needs fixing before it runs on a gapped
folder, or it must refuse one:

- ✅ **2026-12-06, the stage-1 route's measuring tools.** `measure_jitter_correlogram.py`,
  `measure_coordination_rates.py`, `measure_real_intervals.py`, `remeasure_bench.py` and
  `measure_slow_bench.py` read a gapped recording through `imaging.for_measurement`. Each is
  padded at the widest window it counts in. Rates and hours are divided by imaged time
  (`imaging.imaged_seconds`), and no interval spanning a gap is counted (`imaging.crosses_seam`).
  `tests/test_stage1_on_imaged_stretches.py`.
- **Other event rates per window**: run-folder scripts (`docs/learned/runs/*/characterize.py`)
  and anything else that divides a count by a window's length. They need the same denominator.
  Every recording loses at least one blanked window, and 20261023_452 loses ten.
- ✅ **2026-12-06, the group raster pages** (`tools/make_group_raster_summary.py`). Each gap
  is a cyan hatched bar with a dashed edge (solid black until 2026-12-07, when Tony noted it read as the scored window) across the period lane above its raster (`region_lane_panel(gaps=)`,
  `diagnostic.GAP_INK`), and the key names it with a count. Nothing is drawn on the raster.
  They have no rate panel. A preview from a scratch copy of the 20261205 export, gaps built
  from its blank windows, is in the darkroom. The Panel viewer and `make_diagnostic.py` do not
  draw gaps yet.
- **Shared rate change and other shuffle-based figures** that build their own nulls
  (`tools/make_shared_rate_change_figure.py`, and any tool with its own circular shift). Either
  splice through `bugarach.imaging`, or refuse a recording with `imaging.csv`.

A shared helper that gives the imaged seconds inside a span (stretches clipped to the span)
would serve the first two. `bugarach.imaging` is where it belongs.

Done when every tool that reads a folder's events either handles `imaging.csv` or refuses a
folder that has one, with a test on a synthetic gapped recording for each.

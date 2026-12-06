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

- **Event rates per window** (stage-1 characterization, `docs/learned/runs/*/characterize.py`,
  and anything else dividing a count by a window's length). The denominator must be the imaged
  time inside the window. Every recording loses at least one blanked window, and 20261023_452
  loses ten.
- **Raster pages** (`tools/make_group_raster_summary.py`, `bugarach.ui.diagnostic`). They draw
  on the real clock, which is right. They should show a gap as a gap, in a lane above the raster
  and never on it, and any rate panel needs the imaged-time denominator above.
- **Co-modulation and other shuffle-based figures** that build their own nulls
  (`tools/make_slow_comodulation_figure.py`, and any tool with its own circular shift). Either
  splice through `bugarach.imaging`, or refuse a recording with `imaging.csv`.

A shared helper that gives the imaged seconds inside a span (stretches clipped to the span)
would serve the first two. `bugarach.imaging` is where it belongs.

Done when every tool that reads a folder's events either handles `imaging.csv` or refuses a
folder that has one, with a test on a synthetic gapped recording for each.

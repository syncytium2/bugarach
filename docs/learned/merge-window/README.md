# The merge window, measured (2026-12-22)

The evidence behind [ADR 2026-12-22-7242](../../adr/2026-12-22-7242-two-runs-are-one-call-only-across-a-fixed-per-stream-silence.md):
how far apart the onsets of one coordinated event are, per stream, so the merge gap can be read
from the data instead of chosen.

**Data:** the two final export folders, `senk-ttx_final_20261215` (66 recordings) and
`apv-cnqx-then-gz_4x_final_20261219` (14 recordings); every file below carries the dataset
stamp it was measured on. **Method:** for every two onsets in different ROIs within one analysis
window, the lag between them (0 to 8 s, one bin per 0.1 s frame), against 20 copies of the
window with every ROI's train shifted by its own whole-frame offset in ±20 s and wrapped. Lags
more common than chance are onsets of the same event; the "end of excess" is the first lag
where the real count is within 2 sd (Poisson) of chance.

| file | what it holds |
|---|---|
| `merge_window.csv`, `.json` | baseline windows, per cohort and stream, groups pooled: the decision's numbers (fast 0.7 s, slow 1.2 s, combined 1.3 and 1.5 s) |
| `merge_window_by_label.csv`, `.json` | the same in every kind of window: baseline, senktide, TTX, APV+CNQX, gabazine |
| `merge_window_grid.npz`, `_grid.json`, `_grid_ends.json` | per recording, per window label and stream: real and chance lag histograms (the raw material of Figure 3), and each panel's end of excess |
| `report_roi_fast-slow-combined_senktide+ttx+apv+cnqx_..._20261222.png` | **Figure 3**: rows TTX, senktide, APV+CNQX then GZ; columns DI, OVX, MALE, ORX, each fast, slow, combined; baseline and treatments superimposed as real ÷ chance pairs on one scale |
| `tools/merge_window.py`, `merge_window_by_label.py`, `merge_window_grid.py` | the scripts, as run (they import bugarach from the `design-a-vs-b` worktree and `closing_check.py` from its `tools/`) |

Figures 1 and 2 (baseline only, and by window label) were drawn with a separate y scale per
panel and replaced by Figure 3; their data are the first two rows of the table. A first version
of the measurement histogrammed the silence between consecutive pooled onsets; a background
onset breaks that silence, so it only saw coincidences under 0.2 s, and it was dropped
(described in `tools/merge_window.py`'s docstring).

This is a check of the detector's merge setting. Groups and treatments appear because the
grid shows where one fixed number holds; no group or treatment is compared.

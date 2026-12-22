---
title: "Methods draft: joining called runs into one coordinated event"
subtitle: "Draft for the manuscript, 2026-12-22. Not reviewed (murderboard pending)."
---

<!-- Source: ADR 2026-12-22-7242 and docs/learned/merge-window/. Numbers are from the two final
export folders (senk-ttx_final_20261215, apv-cnqx-then-gz_4x_final_20261219). -->

**Joining runs into events.** A detector calls a coordinated event wherever the number of
distinct ROIs with an onset in the preceding 1 s reaches its threshold. One event can dip below
threshold and recover, so called runs separated by a short silence were joined into one event.
The silence was measured from the last onset of one run to the first onset of the next, and runs
were joined when it was at most 0.7 s (fast stream), 1.2 s (slow stream) or 1.5 s (combined
stream). These values were fixed before detection and were the same for every recording,
window and condition.

**How the values were chosen.** The values were measured from the baseline windows of all
recordings, not tuned. For every pair of onsets in different ROIs within a window, we took the
lag between them, and compared the distribution of lags with that of 20 surrogate copies of the
window in which each ROI's onsets were shifted by its own random offset of up to ±20 s, in whole
frames (0.1 s), wrapping at the window's ends. The shift keeps each ROI's number of events and
its rate over periods longer than about 20 s, and removes the timing between ROIs. Lags more
common in the recorded data than in the surrogates come from onsets of the same coordinated
event. The joining value for each stream is the lag at which this excess ended, defined as the
first lag at which the recorded count was within 2 standard deviations (Poisson) of the
surrogate mean: 0.7 s for the fast stream and 1.2 s for the slow stream in both datasets, and
1.3 s and 1.5 s for the combined stream (the larger was used).

**Why one value per stream.** The spread of a coordinated event's onsets differed between
conditions, most on the fast stream (Supplementary Figure S?). A value that varied with
condition would make event counts and widths differ between baseline and treatment partly
because the rule differed, so a single value per stream, measured on baseline, was used for all
conditions.

<!-- Open for the manuscript: the supplementary figure is
docs/learned/merge-window/report_roi_..._20261222.png (Figure 3 there), drawn here as a
diagnostic; the paper version is Fritz's. -->

---
status: open
filed: 2026-12-08
---

# Shared rate change was measured on an export that is now archived; delivering it means re-measuring on r5

The shared rate change measurement (is shared change in event rate over a minute or more real, and how
much of it survives surrogates that remove CoactDetect's episodes) was finished in September and
never delivered: the root handoff that carried it said *"the measurement is done and the page is
not"* from 2026-09-17 until it was moved to
[`docs/handoffs/2026-09-17-slow-comodulation-on-the-de-pinned-export.md`](../handoffs/2026-09-17-slow-comodulation-on-the-de-pinned-export.md)
on 2026-12-08.

**Its premise is gone.** Every run was made on September exports that are now archived (the
de-pinned `2026-09-17_revised_2v_long_STEPS_AND_PINS_EXCLUDED` folder, and the declared default of
2026-09-23 for the three-stream run). FOUNDATIONS §0 and ADR 2026-12-01-c7e4 make every September run
development material, not a result. So the numbers in that handoff are not to be written onto the
page now; they would describe data the lab no longer treats as valid.

**Where the outputs are**, for the method and for comparison once a new run exists:

- the de-pinned run: `<darkroom>/bugarach/archive/2026-09/2026-09-17-slow-comodulation-pins-excluded/`
  (`results.json`, `summary.json`, six figures, `one_recording.png`);
- the contaminated run it superseded, and the held round-3 role report:
  `<darkroom>/bugarach/archive/2026-09/2026-09-17-slow-comodulation/`;
- the three-stream run (fast, slow, combined):
  [`docs/learned/runs/2026-09-23-comodulation-three-streams/`](../learned/runs/2026-09-23-comodulation-three-streams/);
- the page, still on the contaminated run with its stop banner:
  [`docs/learned/shared_rate_change/README.md`](../learned/shared_rate_change/README.md), and its
  murderboard record `docs/reviews/slow-comodulation-2026-09-17.md`;
- the tools: `tools/measure_shared_rate_change.py` and `tools/make_shared_rate_change_figure.py`.

**To deliver it now:** re-measure shared rate change on r5, `apv-cnqx-then-gz_4x_20261207_v2` (the
default), through `dataset.default()`, **after**
[`2026-12-06-gaps-outside-the-detection-route`](2026-12-06-gaps-outside-the-detection-route.md) has
made the measuring tool splice or refuse gaps: a count over a minute is exactly where a blanked
window read as quiet recording time would show up as shared change. This is item 3 of the r5
re-measure order in the 2026-12-08 history review. Then rewrite the page from the r5 run alone. The
STOP banner on the page comes off on Tony's word, as the handoff recorded (2026-09-23), not a
session's.

Two lessons from the September work carry over as method, whatever the r5 numbers are: a by-group
ordering that survives de-pinning can still be one recording deep (leave-one-recording-out moved
slow ORX from 5.82 to 2.35), and any group reading is fireflies' by default (ADR-0017).

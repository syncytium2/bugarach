# The y axis of background against excess pairs: waiting on Tony, 2026-12-02

Written 2026-12-01 by the WSMIP064 lag-explainer session, before an expected reboot that night.
Branch `explainer/lag-and-background`, draft PR #963. Goal: `docs/goals/synthetic-validation.md`.

**The decision.** People read "top right" as good. On the axis in use (observed / chance − 1),
strong coordination on a high background lands bottom right. Tony, 2026-12-01: *"strongly
coordinated despite a high background should look strongest"*. The session recommended the
difference axis; Tony's answer was that it is hard to explain, options stay open, and he decides
on 2026-12-02. **Change no axis before he answers.**

## The three candidates

Figure 1 of `explainer_coordination-axis-candidates_20261201.png`, from
`tools/make_lag_axis_candidates.py` (its docstring has the formulas). Dataset
`export_roi_apv+cnqx-then-gz-then-hik_di+male_thr4x_rigid_blanked_20261130`: 14 slices, 3 streams,
42 points, baseline only, no comparison between groups.

| y axis | background 0.1 | background 10 | explainer rows 1, 2, 3, 4 | rank correlation with background, 42 points |
|---|---|---|---|---|
| ratio (in use) | 69.1 | 0.28 | 0.05, 75.9, 24.2, 3.56 | −0.63 |
| difference, per ROI pair per min | 0.262 | 0.254 | 0.026, 0.240, 0.273, 7.34 | +0.47 |
| per onset, share of other ROIs | 0.390 | 0.024 | 0.003, 0.385, 0.233, 0.466 | 0.00 |

The two background columns are simulations with identical planted coordination (1 event per min, 23
of 40 ROIs, jitter 0.131 s, 20 min, 40 simulations); background is in onsets per min per ROI. One
participation, one jitter and one event rate were tested, all on a steady background.

## What any choice has to say

- The difference measures amount: event rate times roughly participation squared. A high background
  earns no bonus, it only stops being a penalty.
- Its noise grows with background, and slow shared rate changes count as excess (the 5 to 10 s
  shoulder is not subtracted). Low recordings need a chance band.
- An upward trend over recordings on the difference axis is not by itself a background effect.
- Per onset is the easiest to say in words and puts row 4 on top, but falls 16-fold with background.
- The ratio has a ceiling, 30 / background per min. That grey curve on the explainer page belongs to
  the ratio and goes if the axis changes.

## When he answers

1. If the axis changes: the third column of `tools/make_lag_explainer.py` (drop the ceiling curve),
   and a new version of the 14-slice background figure at 4x and 3x with a chance band. That figure
   is the revised-first-pass session's
   (`2026-12-01-revised-study-baseline/background_vs_excess.py`): make a new one, leave theirs.
   If it does not: the page stands as rendered.
2. Mark #963 ready, merge on green, release the darkroom claim in `docs/SESSIONS.md`, mark the local
   board block done, and delete this file or move it to `docs/handoffs/`.

## State

- Both PNGs are in the darkroom, `bugarach/2026-12-01-lag-explainer/`, and confirmed on Dropbox's
  server. Nothing exists only on this machine; no process is running.
- Run the tools from the worktree with `../tune-bench-comparison/.venv` (read only) and
  `PYTHONPATH=src`.
- CI on #963 was red on three tests. One was this branch's (the candidates tool named its dataset by
  role) and is fixed. The other two are the raster viewer's version date (2026-11-30 against a commit
  dated 2026-12-01), which this branch does not touch; `main` was red too after #950. PR #961 fixes them:
  merge `main` here once it lands.
- Not a murderboard deliverable (Tony: no murderboard). The explainer has no text but axis labels,
  and no figure number, at his request.

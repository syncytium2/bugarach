# Coordination measures and simulated ground truth: where the lag-explainer session stands

Written 2026-12-01 by the WSMIP064 lag-explainer session; the section below is current as of
2026-12-04. Branch `explainer/lag-and-background`, draft PR #963. Goal:
`docs/goals/synthetic-validation.md`.

## NOW, 2026-12-04: three phases staged for today (Tony)

Tony: *"the next step is three phases: step back and explain how the four measures are extracted
from the data (figure 0); ADR with figure explaining the limitations of the basic approach; then
we can discuss propagation and tails."* Decision record: **ADR 2026-12-04-fe4f** (Proposed),
`docs/adr/2026-12-04-fe4f-a-twin-is-fitted-until-it-measures-like-its-recording-four-m.md`. It
builds on ADR 2026-11-24-1063 (twins; Proposed) and its decision 4 specifies both figures.

| phase | deliverable | state |
|---|---|---|
| 0 | **Figure 0**: how the four measures come out of a raster. `tools/make_measures_explainer.py` -> darkroom `explainer_how-the-measures-are-made_20261204.png`; worked account of D -> E -> F beside it, `explainer_from-counts-to-pairs_20261204.md`. Panels A-J (Tony: letters, standard figure): A whole 20 min raster, B minute + count, C its shuffle + count, D count histogram, E counts -> pairs (cumulative), F excess pairs/triples, G *k* from 3 x triples / pairs, H background, I correlogram half-width, J planted vs measured. Tony is going panel by panel: done through E (his asks: letters, A full width, D units, a "shuffled" arrow, E added). **Resume at F.** Not yet: repo copy, murderboard, ADR wording (its table says *k* = *T*/*P* + 2 on raw moments; the figure uses 3 x pairs/triples). | in progress |
| 1 | **Figure 1** for the ADR, simulation only: (a) planted against measured for each measure over the recordings' range, the ~16% participation under-read and the region where it fails (small frequent events); (b) two simulations with the same four measures, one with ordered sweeps and heavy-tailed timing, one without. Then fill the ADR's figure references and ask Tony to accept. | after 0 |
| 2 | Discussion: propagation order and heavy tails, how to measure them, whether the generator learns them. A separate decision record. | after 1 |

**Shared (2026-12-06, Tony's request):** Figure 0, its counts-to-pairs account and the simulated
participation grid, copied to `docs/learned/runs/2026-12-04-measures-explainer/` (simulation only,
centre checked free of real recordings) and sent as commit-pinned GitHub links to the cloud
"Fritz" session and then to "mini fritz" (plus the darkroom path). The embargoed real grid and twins
were NOT shared; mini fritz was told not to copy them. No reply received from either.

**Rules for all three:** the real data (export `apv-cnqx-then-gz_4x_20261202`) are EMBARGOED and
stopped: real figures go to the darkroom only, no real-data number goes into this public repo,
reading needs `BUGARACH_ACK_CONTAMINATION='<Tony's reason>'`. "Events", never "onsets", on
figures (Tony). Capital letters A-H for examples. No text on figures but axis labels; nothing
drawn on a raster (ground truth goes in a lane above, down-pointing triangles).

**What exists (all pushed):**
- `tools/make_participation_grid.py`: simulated grid, participation and events per min in the
  centre, raster plus correlogram in each place. Darkroom
  `explainer_participation-position-grid_20261204.png`.
- `tools/make_participation_grid_real.py`: the same from real recordings, chosen by rule
  (embargoed). Darkroom `explainer_participation-grid-real_20261204.png`. Its `nudges()` pushes
  overlapping lettered circles apart.
- `tools/make_ground_truth_twins.py`: fits a simulated twin (via `bugarach.simulate`) until it
  measures like its recording; default examples C and E. Darkroom
  `explainer_ground-truth-twins_20261204.png`. H could not be twinned (participation estimator
  fails for small frequent events); twins match four measures but miss sweeps and heavy tails.
- Darkroom `step-candidates-for-review_20261204.md`: RESOLVED, Tony ruled all five candidate
  all-ROI events real (verdicts `step_review_064_20261204.csv`).
- Methods paragraph draft 4: `docs/learned/runs/2026-12-02-coordination-axis-literature/participation_methods_draft.md`
  (still says "onsets"; rewrite to "events").

**Session advice given to Tony:** one session for phases 0 and 1 (they share the tools, the
vocabulary and the ADR); run Figure 1's simulation sweep in the background while Figure 0 is drawn.
Phase 2 is a conversation and can continue here or in a fresh session started from this file.

**The decision.** People read "top right" as good. On the axis in use (observed / chance − 1),
strong coordination on a high background lands bottom right. Tony, 2026-12-01: *"strongly
coordinated despite a high background should look strongest"*. The session recommended the
difference axis; Tony's answer was that it is hard to explain, options stay open, and he decides
on 2026-12-02. **Change no axis before he answers.**

## Update 2026-12-02 (same session, before compaction)

- **New figure, done:** `tools/make_lag_position_grid.py` → darkroom
  `bugarach/2026-12-01-lag-explainer/explainer_lag-position-grid_20261202.png`. The original
  background-against-excess graph (4x recordings in grey, ceiling 30/background dashed) in the
  middle of a 3 x 3 grid; eight simulated 60 s rasters around it, numbered 1–8 in reading order,
  the same number in a hollow circle at each raster's point (Tony: no connector lines, number both).
- **Kreuz check, done:** no grid-like figure in Kreuz 2007 (doi 10.1016/j.jneumeth.2007.05.031),
  2013 (10.1152/jn.00873.2012) or 2017 (10.1088/1367-2630/aa68c3); nearest are 2017 Figs 9–10
  (same Synfire Indicator, opposite significance). All three journal PDFs now on the lab shelf
  (`01-lit/bugarach/synchrony/`, `.../synthetic_validation/`), README rows added.
- **Literature review, done:** `docs/learned/runs/2026-12-02-coordination-axis-literature/`
  (record, `sim_axes.py`, its output). Published "rate-independent" measures (STTC, Γ,
  SPIKE-synch...) dilute when background onsets are added; the axis in use is the Wong 1993
  correlation index. **Participation** from factorial cumulants (`measure_coordination_rates.solve`)
  stayed flat (0.48 against true 0.575, background 0.1–10), with coordinated events per minute
  (also flat) as its partner.
- **Where Tony is:** his last word was *"that sounds like 'participation'"*: yes, it is the
  repo's own participation, estimated without a detector. **Not yet asked/answered:** whether to
  redraw the position grid with participation on y and events per minute in a second panel, and
  whether "flat" meets his "should look strongest". Do neither before he says.

## Update 2026-12-02, later: Tony chose participation

*"redraw the grid with participation"*. Done: `tools/make_participation_grid.py` → darkroom
`explainer_participation-position-grid_20261202.png`: participation on y, coordinated events per
min in a panel below, same eight-raster layout (top row 40 of 40 ROIs, middle 14 of 40 at 3 per
min, bottom none). Raster 8 (no coordination, background 5) reads a false 0.08 and 3.7 per min,
and raster 5 reads 5.3 per min against 3: estimator noise on 60 s at a high background. All 42
recordings returned a number. Still open: whether the explainer's third column changes too.

**End of 2026-12-02: a methods paragraph is in progress with Tony.** Draft 4 and where we stopped:
`docs/learned/runs/2026-12-02-coordination-axis-literature/participation_methods_draft.md`.
Resume there on 2026-12-03 (his next ask: unpack the "two quantities" sentence).

## Update 2026-12-04: correlograms, and real examples (embargoed)

- The simulated participation grid now has each raster's correlogram under it (intervals between
  events in two ROIs, counts against chance) and says "events", never "onsets" (Tony).
- `tools/make_participation_grid_real.py`: the same grid from real recordings, chosen by rule. The
  data are embargoed while blanking and detection are revised (Tony): the figure and the list of
  step candidates live in the darkroom only, never in this public repo. Running it needs
  `BUGARACH_ACK_CONTAMINATION`; redraw it after the re-export.
- Step candidates in its examples were sent for Tony's review in the trace viewer (darkroom
  `step-candidates-for-review_20261204.md`). **Tony's ruling, 2026-12-04: the event at 724 s in
  20260925_427 is real**, not a step; interface2's October step scan is wrong there. Later the
  same day he ruled **all five candidates real** (verdicts: darkroom
  `step_review_064_20261204.csv`); the grid's real examples stand as drawn.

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

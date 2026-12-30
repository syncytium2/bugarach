# HANDOFF: run floor designs A and B on the treatment bench (2026-12-18)

Tony, 2026-12-18: *"i suspect we can't decide until we see performance. let's run a and b."*
This file is on `wip/design-a-vs-b` (worktree `../bugarach-worktrees/design-a-vs-b`, off
`origin/feat/local-rate-threshold` a65f2131, which is 18 commits behind main). Nothing is running and no
code has changed yet. Board block: `WSMIP064/design-a-vs-b` on the local board.

## Status, 2026-12-22 10:20 am EST — STOPPED by Tony; the 12-21 results are superseded

- Tony, reviewing the raster pages: two events 1.4 s apart on the first TTX DI fast row
  (20240930_65, 1502.8 s) were one call in both lanes. Cause: the detectors' merge measured its
  1 s gap from where the 1 s count window closes, so it joined events up to 2 s apart.
  `merge_from="events"` (d6bd7912) measures silence instead; `detect_floor_designs` uses it.
- A detect-only rerun was started and stopped on Tony's word (*"stop everything"*). APV's
  `detect_merge_events/` and `closing_check_merge_events/` exist and were never reviewed; senk
  wrote nothing. Raster pages and every 12-21 output are untouched.
- Tony: *"if the merge error is in the synthetic data, the whole pipeline must rerun"*. It is,
  in three places: stage 1 (`measure_real_intervals.events_of` merges peaks under 2 s apart,
  and the twins are built from what it measures), the replicant search (`merge_gap_sec` is a
  searched parameter, window merge), and the twin calibrations (`rate_window_sweep`,
  `calibrate_local_rate`, window merge). Waiting on Tony for the merge rule at each stage before
  anything reruns.

## Status, 2026-12-21 8:30 pm EST — full route DONE for both cohorts, waiting on Tony (A or B)

- **Read first:** `<darkroom>/bugarach/2026-12-21-full-route-a-b/README.md`.
- Both cohorts detected on the final data with A's settings searched per cohort; closing check
  (`tools/closing_check.py`, dac85d80) run on both: the loop does not close for either design (both
  find more, smaller, looser events than stage 1); A is nearer stage 1 than B on all but jitter.
- senktide/TTX: the re-search reproduced A's settings exactly; calls identical to 12-20.
  APV+CNQX then GZ: own settings now, combined count window pinned to 1 s (README says why).
- Still running at handoff: senktide/TTX A's twin score (`cohort.sh` step 4, a check on twins only),
  after which cohort.sh rewrites the same seeded calls to `detect/`. Nothing waits on it.
- Board: mark `WSMIP064/full-route-a-b` DONE when that score ends.

## Status, 2026-12-21 1:40 pm EST — both designs all the way through on the final data (superseded above)

- Tony, 2026-12-21: *"run both all the way through then we decide"*. Running in the background:
  `<darkroom>/bugarach/2026-12-21-full-route-a-b/tools/launch.sh` → `run.log`, `senk.log`, `apv.log`.
- Per cohort (side by side): replicants from the FINAL twins, CoactDetect searched on them
  (064-xroute-search at ab4cf455 + local fallback), candidates file, A's floor recalibrated and scored
  with those settings (`run_design_a_vs_b.sh`, now per-cohort settings), then A and B on every real
  window (`detect_floor_designs.py`). B's percentile is the 12-19 final-twin calibration, unchanged.
- If it stops: rerun `tools/cohort.sh <role> <jobs>` for the cohort that failed; step 0 (own5min twins)
  is done for both.
- Owed after it: the closing check (stage-1 quantities re-measured from calls on real baseline; no tool
  exists yet), raster pages from the new calls, the report.
- Explainers: design A is Figure 5 (`explainer_design-a_20261221`), design B Figure 1, both in
  `2026-12-20-design-b-final/`. Neither is murderboarded.

## Status, 2026-12-20 8:13 am EST — both designs run on the real final recordings, waiting on Tony

- **Read first:** the README in `<darkroom>/bugarach/2026-12-20-design-b-final/`: the design B
  explainer figure, A against B in every real window, and 30 raster pages with both designs' calls.
- **Result:** B makes nearly all of A's calls and more, most of all under senktide. Chance is low
  for both, and B's extra calls are as tightly timed as A's.
- **Waiting on Tony:** A or B. ADR 56bd (PR #1023) is updated and stays Proposed. He said he will
  not decide until he has seen this output.
- **If B:** land this branch's detector on main, then run the explainer route with it on the final
  data. The explainer figure has not been murderboarded.
- Nothing is running.

## Status, 2026-12-20 1:15 am EST — re-run on the FINAL data, done, waiting on Tony

- **Read first:** the README in `<darkroom>/bugarach/2026-12-19-design-a-vs-b-final/`. It replaces
  the 2026-12-18 folder, which read twins built before the exports were final (`STALE.md` there).
- **Data:** every record carries the stamp of its final folder (66 and 14 recordings, none left out,
  0 failed runs). The twins are in `2026-12-19-final-twins/`, with a sha256 of each export folder.
- **Result:** unchanged. B with the two-pass guard recalls more than calibrated A, with fewer false
  calls. A makes a burst of false calls after a sharp fall; B makes a smaller one after a sharp rise.
- **Still to come from the final data:** the 12-16 explainer route, and with it design A's tuned
  CoactDetect settings.

## Status, 2026-12-19 3:20 am EST — superseded by the status above

- **Runs:** both finished, with nothing running now.
  - The first A-vs-B run, plus a second run of design A with a calibrated floor (`--af`, commit
    0eb8485d). Tony said yes to the second run on 2026-12-18.
  - Results are the README and Figures 1–12 in `<darkroom>/bugarach/2026-12-18-design-a-vs-b/`.
    Read that README first.
- **Result:** B (±20–30 s with the two-pass guard) beats A at the same budget. A's single floor per
  window makes 75–105 false calls per hour in the first 10 s of a falling window (the down02
  course, rate × 0.2).
- **Waiting on Tony:** the decision on ADR 56bd (PR #1023).
- **Open finding:** `tools/detect_with_floors.py` (the 12-16 explainer route) computes floors at
  ADR-0008's 2 s window and gives them to detectors that count over their own window (coact over
  1 s). Those floors are stricter than the budget they were meant to hit.
- **Next on the board:** `explainer-route-peaktest`. Its darkroom folder does not exist yet and it
  has no launch script.

## Status, 2026-12-18 2:35 pm EST

- **Built:** design A is in `tools/rate_window_sweep.py` (`--coact-settings`, configurations `A_{own,base}_{rigid20,rigid5,jitter5}` and `*_tuned`).
  - α is calibrated to 1 chance call per hour on the same half as B, from `ALPHAS`, 1 down to 1e-12; A is also scored at the tuned α.
  - `--exclude` leaves out named twins.
  - `down02` (0.2×) is on the bench.
  - `tests/test_rate_window_sweep_design_a.py` pins A against `coact_detect`, call for call.
- **Running:** `tools/run_design_a_vs_b.sh`, 32 workers, writing to `<darkroom>/bugarach/2026-12-18-design-a-vs-b/{senk-ttx_final,apv-cnqx-then-gz_r5}/`, with progress in `run.log`.
  - Streams fast, slow, combined.
  - Conditions none, base, part05.
  - 3 score seeds and 20 calibration seeds.
  - If it stops, rerun the score step with `--resume`.
- **Excluded:** 20250731_151, 20250806_174 and 20260629_314 are left out. Their twins predate interface2's 2026-12-18 drop of 3 F0-displaced ROIs from the senk/TTX final export.
  - The 2026-12-16 explainer-route detection and the treat1 check built on it also predate that drop. Both are flagged to Tony for rebuild.
- **Figures:** `<darkroom>/bugarach/2026-12-18-design-a-vs-b/a_vs_b_figures.py <run folder> tools/naming/artifact_name.py` writes one figure per dataset and stream, plus `a_vs_b_table.csv`.
- **Smoke finding, not a result:** at the tuned α the local test seldom binds above the floor. On flat-rate calibration twins, α = 1 (the floor alone) already meets the budget.

## What A and B are

[ADR 2026-12-18-56bd](https://github.com/syncytium2/bugarach/pull/1023) is Proposed, in PR #1023
(branch `adr/detector-set-and-floor`, no auto-merge). It keeps **one detector**: distinct ROIs counted
in a sliding window and tested against an exact local null (`bugarach.detectors.sliding`, a
Poisson-binomial of each ROI's catch probability in a context). It has two floor designs:

- **A, CoactDetect with the event floor inside it.** The Gaussian-tail z-test at α over a local
  context, with `min_rois` set to the window's ADR-0008 floor. That floor is computed under each of
  the three nulls of ADR c4e1 (rigid ±20 s, rigid ±5 s, jitter in 5 s blocks), as the own floor and
  as the baseline floor.
  - The tuned settings are in
    `<darkroom>/bugarach/2026-12-16-explainer-route/candidates_existing_final_senk.json` under
    `benches[stream].detectors.coact.proposal.params`.
  - fast: int_win 1 s, context 60 s, α 1e-6, merge 1 s, sliding.
  - combined: context 120 s, α 1e-5, guard 8 s.
  - slow: read it from the file.
- **B, count_sliding's local-rate threshold.** The quantile of the same null with context ±W, never
  below 3; `local_keep_floor` optionally puts the event floor under it. It lives on this branch
  (`count.local_thresholds`), with W still open.

Everything else (LoCo, SCE, SPIKE-synch, rate+context, locust) is out of the pipeline under that ADR.

## The run to build

**The bench exists on this branch, and A is not in it.**
- `tools/treatment_bench.py` (ADR-0013) has a 40-min twin:
  - 0–20 min baseline;
  - 20–22 min wash-in;
  - 22–40 min treatment, on the rate course flat / mid (peak 4×, steady 2×) / high (15×/4×) /
    burst (40×/6×) / down (0.5×);
  - planted conditions none / base / int05 / part05 / part15.
- `tools/rate_window_sweep.py` covers B:
  - W = ±5, 10, 15, 20, 30, 60 s and whole, × guard none / g2 / twopass;
  - it calibrates to 1 chance call per hour on half the recordings;
  - it scores on the rate courses plus shared steps of 1.5 / 2.5 / 4× up and down;
  - it also has a dither phase.
- Both score only **count_sliding** thresholds. Their `own` and `baseline` thresholds are a fixed
  floor on count_sliding, which is **not** design A.

**To do:**
1. **Add design A as configurations in the sweep's score phase:** CoactDetect at the tuned settings,
   with `min_rois` = own floor (rigid20, rigid5, jitter5) and baseline floor.
   - Decide, and write down, whether A's α is the tuned one or calibrated to 1 per hour on the same
     calibration half as B. The fair comparison calibrates both; also report the tuned α.
2. **Add an APV-sized fall.** The observed APV+CNQX event rate fell to 0.16–0.20× of baseline
   (median, 14 slices); the bench's `down` is only 0.5×. Add a level around 0.2×.
   - Senktide rose a median 2.4–2.9× (29 slices, IQR wide, up to about 8× on fast). The `mid` level
     and the 2.5× and 4× steps cover it.
3. **Twins:**
   - senktide/TTX final:
     `<darkroom>/bugarach/2026-12-15-senk-ttx-final-stage2/twins/Cfloor/{fast,slow,combined}_peaks.json`;
   - APV r5: find the r5 Cfloor twins; B's earlier sweep used
     `<darkroom>/bugarach/2026-12-11-participation-options/Cfloor_by_thr/4x`.
   - Twins are built from **baseline only**: step 1, the replicants and the searched settings never
     saw a treatment.
4. **Run** calibrate, then score, for every stream (fast, slow, combined), A and B side by side.
   - Output goes to `<darkroom>/bugarach/2026-12-18-design-a-vs-b/` (claim it on the board first).
   - Smoke test first with `--limit`.
5. **Show the picture.** One figure per stream:
   - false calls per hour on `none`, by time bin since the change, for A (each null × own/baseline)
     and B (each W);
   - recall on `base` and `part05`;
   - the floor or threshold reached.

   Then the table. Number the figures, give every number a unit, and never draw on a raster.

## What this session established (2026-12-18), so it need not be re-derived

- **Dataset facts.**
  - The default is `apv-cnqx-then-gz_4x_20261209_v2` (14 slices).
  - senktide/TTX final is `senk-ttx_final_20261215` (66 slices, eval).
  - Windows are 20 min.
  - First treatment window: senktide in 29 slices, TTX in 37, APV+CNQX in 14.
- **The real-data check is in `<darkroom>/bugarach/2026-12-18-senk-coact-check/treat1_explainer-route/`:**
  three figures, a CSV and a README. It read the 2026-12-16 explainer-route detection (fd15e6a, both
  routes, rigid20).
  - At the own floor, senktide fast: coact and loco 0 → 0 calls/h, while the floor rose 6 → 20 ROIs.
  - At the baseline floor they rose in 25 of 29 slices (Spearman 0.85–0.88 with the rate).
  - Slow at the own floor 3 → 18. SCE 3 → 42 slow and 9 → 45 combined.
  - APV+CNQX: calls fall with the rate at both floors.
  - The parent folder's first pass read `2026-12-16-senk-ttx-final-detect`, which does not
    reproduce, and is marked superseded.
- **CoactDetect ≡ LoCo at the floor:** 98–100 % of baseline calls coincide within 1 s.
- **The floor is per analysis window per slice per stream**, from that window's onsets only.
  - CoactDetect, LoCo, SCE and SPIKE-synch take it as their minimum participation. SPIKE-synch's
    `min_n` counts onsets, not ROIs.
  - rate+context and locust run unfloored, and their calls are counted against the floor with a
    ±1 s participant pad.
- **Step 1's participation (k = f3/f2 + 2) is not the floor.** It is baseline-only, it is solved per
  recording, and it fails on 23 of 66 senk/TTX fast recordings.
- **The floor is explained in no explainer document.** It appears only as step 3.1 of the pipeline
  page, `<darkroom>/bugarach/2026-12-14-pipeline/explainer_pipeline_20261214.html`. That page is
  stale on step 3.2: the senk searches did run.
- **Uncommitted local patch, not ours:** `064-xroute-search` widened a twin fallback
  (`tools/local_fallback_widening.patch` in the explainer-route folder). A slow twin of
  20241002_72 is too short for J = 20 s, and the run may hit it.

## When done

Report A against B to Tony with the figures, naming the dataset. Update PR #1023 only if Tony rules.
Move this file out of the root (delete it, or move it to `docs/handoffs/`) when the work lands.

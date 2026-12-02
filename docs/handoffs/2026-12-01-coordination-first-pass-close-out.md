# Close-out: the first coordination pass on the revised APV+CNQX then gabazine set

> ⚠ **Stale, 2026-12-02: cites a superseded export.** Numbers and figures cited here come from the
> 20261130 export (`apv-cnqx-then-gz_4x_20261130` and `apv-cnqx-then-gz_3x_20261130`), which
> interface2 decision 2026-12-02-a8d8 supersedes: dF/F0 was computed with F0 taken over the human-reviewed artifact windows instead of bridging them before F0 was estimated. The numbers and figures are rebuilt from the superseding
> export when it arrives, and none is quoted until then. The shift is not yet measured on every
> slice; the producer reports it concentrated on two of the 14.

2026-12-01, session "064 bugarach coordination" on WSMIP064. Nothing is running and nothing is
half-done. Tony expected the machine to reboot that night.

**Dataset:** `apv-cnqx-then-gz_4x_20261130` and `apv-cnqx-then-gz_3x_20261130` (until that day
`revised_study` and `revised_study_3x`): 14 slices, 7 DI and 7 MALE.

## Where the work is

- Baseline characterization, stage 1 and paired simulations:
  `docs/learned/runs/2026-12-01-revised-study-{baseline,stage1,twins}/`, with the pages in the
  darkroom folder `2026-12-01-revised-study-baseline/`.
- The raw run, logs and scripts, the session's scratch files, this machine's local board, and a git
  bundle of the local branch commits GitHub does not have: darkroom
  `runs/2026-12-01-revised-study-first-pass/`. The bundle is there and not pushed because one branch
  says it is never to be pushed. Nearly all the rest are branches whose PRs were squash-merged.
- The senktide and TTX export contract:
  [draft, **HELD, do not send**](../exports/2026-12-01-senktide-and-ttx-export-contract.md). Tony
  posts it when the data are ready.

## Waiting on Tony

1. **The excess measure.** Use the older one everywhere (0 = chance, lags 0 to 0.2 s, three bins)?
   That changes the per-slice figures, the correlogram axis and the paired simulations, which today
   use four bins, and recolours the pages to the males-blue, females-red rule. The session
   recommends yes. The redrawn background-against-excess figure already has both.
2. **The darkroom top level (65 items).** Release the stale claims after checking each for a live
   session (recommended); archive the nine `synth_*_20261114*` files to `archive/2026-11`
   (recommended); replace the darkroom `README.md` with a short "where to look" (recommended); let
   tools find archived folders by name (later). The item-by-item plan is `tidy/plan.tsv` in the
   session scratch above.
3. **The next analysis.** `418` and `431` fast first (recommended, 2 to 3 h): 12 and 10 ROI events
   cannot yet be told apart from shared modulation over about 1 s. The alternative is resampling
   over slices in `measure_jitter_correlogram.py` and `measure_coordination_rates.py`, owed by
   [the slice ADR](../adr/2026-12-01-9372-the-slice-is-the-unit-of-analysis.md).
4. **Combined simulations:** fast plus slow with their events aligned?
5. **The slice ADR's points 3 to 5** are the session's reading, not yet confirmed.

## Known and not fixed

- `tools/make_review_a_pages.py` still names `tracked_cohorts`, which is archived, so it refuses.
- The simulations' bench participation is the likely cause of their weak coordination (0.29 fast and
  0.39 slow of the real pair excess at 4x). Participation is chosen, not measured.
- `main` went red on 2026-12-01 when #950's squash merge re-dated the viewer page. The stamp is
  fixed in the PR that carries this file (#962); #961 and #963 need `main` merged in afterwards.
- `python tools/archive_run.py --pending` lists ten September runs in `~/runs` on this machine with
  no archive record.
  Some were put in Dropbox by hand then. Nobody has checked which.

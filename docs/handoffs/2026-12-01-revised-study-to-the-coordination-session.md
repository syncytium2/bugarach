# 2026-12-01: the revised APV+CNQX then gabazine set, handed to the coordination session

> ⚠ **Stale, 2026-12-02: cites a superseded export.** Numbers and figures cited here come from the
> 20261130 export (`apv-cnqx-then-gz_4x_20261130` and `apv-cnqx-then-gz_3x_20261130`), which
> interface2 decision 2026-12-02-a8d8 supersedes: dF/F0 was computed with F0 taken over the human-reviewed artifact windows instead of bridging them before F0 was estimated. The numbers and figures are rebuilt from the superseding
> export when it arrives, and none is quoted until then. The shift is not yet measured on every
> slice; the producer reports it concentrated on two of the 14.

> From the raster session on WSMIP064 to `064 bugarach coordination`, which Tony started on
> 2026-12-01 to do the initial processing of the revised set. Working material, not murderboarded.
> Nothing is in flight on the raster side: #951, #952, #953 and #954 are merged.

## The data

- Two tables in `current_export.toml`: `apv-cnqx-then-gz_4x_20261130` (threshold 4 x sigma_est) and
  `apv-cnqx-then-gz_3x_20261130`. Both name interface2's 20261130 folders: 14 recordings, 7 DI and 7 MALE.
  They supersede `full_study` and `full_study_3x` (20261123).
- **`apv-cnqx-then-gz_4x_20261130` is the default** (Tony, 2026-12-01, later the same day). `apv-cnqx-then-gz_3x_20261130` is
  read by name. The older lab folders are `archive`, and opening one needs `BUGARACH_REPRODUCE`.
- `20261020_434` ends at 3434.9 s, inside gabazine. `20261020_439` ends at 2399.9 s, with no gabazine.
- Human review blanked 1,496 events; `review_blanked_excluded.tsv` in the folder lists them. The
  exclusions are the producer's and are already applied, so nothing here filters further.

## Windows: two regimes, both right

- **Coordination** uses `analysis_start_sec` and `analysis_end_sec` from `regions.csv`: 2-minute
  solution delay, 15 to 20 minutes long.
- **PAIRS5** is fireflies' set of 5-minute windows (`base_last5`, `t1_first5`, `t1_last5`,
  `t2_first5`). interface2 exports it directly to fireflies; nothing from bugarach is in that path.
- They disagreed about `455` because they cover different times. A recording can have no events in a
  PAIRS5 window at the APV+CNQX to gabazine switch and have events in the scored window.
- Tony ruled that a review raster marks both regimes. `make_group_raster_summary.py --pairs5` does.

## Rasters

`darkroom/bugarach/2026-12-01-di-male-apv-cnqx-then-gz-rasters/{4x,3x}/`: 12 HTML pages and 12
vector PDFs, every page 7 of 7 recordings. No detector calls are drawn on them. The header carries
no count of removed events, at Tony's request; do not put one back.

## Not decided

- **Slow events cut off by the end of a recording.** One is in this set (`20261020_434`, ROI 2,
  3433.9 s). Ruled 2026-12-01, it stays in this set:
  [todo](../todo/2026-11-30-slow-events-cut-off-by-the-end-of-the-recording.md).
- **Contract revision 12**, #950: merged 2026-12-01.
- **The bench range ADR**, #947: merged as Proposed. The review, its three questions for Tony and the
  audit's open items: [record](../learned/runs/2026-12-01-bench-adr-review/README.md).

## State at session close, 2026-12-01 (the machine may reboot that night)

- The dataset tables above are renamed by #962: `revised_study` becomes
  `apv-cnqx-then-gz_4x_20261130` and `revised_study_3x` becomes `apv-cnqx-then-gz_3x_20261130`.
- #961 makes detection refuse the stale shipped settings. It also corrects the viewer page's version
  date, which #950 left a day old and which turned CI red on `main` and every open PR.
- `coverage.py` in the review record uses the new names, so it runs once #962 is on `main`.
- The raster session has no run, scheduled job or unpushed work. Local branch `pilot/prb-plus-pra`
  (2026-09-24, "never pushed") stays on WSMIP064 only.

## Rulings that bear on the first pass

- [Fast events beside a slow one](../adr/2026-11-30-4493-a-slow-event-removes-one-custard-event-and-any-fast-event-le.md).
- [The route to calls](../adr/2026-11-17-b16b-the-route-to-calls-has-three-human-reviews-and-a-treatment-l.md).
- [Treatment names](../adr/2026-11-16-e860-treat1-is-apv-plus-cnqx-treat2-is-gz-and-high-k-is-a-positiv.md).
- [Group comparisons are fireflies'](../adr/0017-group-and-treatment-comparisons-default-to-fireflies.md).

# Goal: analyse the APV+CNQX-then-gabazine cohort

**Set by Tony, 2026-12-06:** *"for now the goal is to analyze the apv cnqx then gz cohort"*.
It is the only valid dataset (FOUNDATIONS §0), and the work on it has reached stage 1 only.

## The cohort

14 recordings from tracked cohorts, 7 DI and 7 MALE. The periods are baseline, APV+CNQX,
gabazine and high K+ (some recordings stop earlier). The producer exports it at 4 × and 3 ×
each ROI's noise estimate. 4 × is the default and 3 × the sibling, and each threshold keeps its
own live ROIs (ADR 2026-12-01-5b0e). The streams are fast, slow and combined.

## Settled

| what | where |
|---|---|
| Nothing is validated. Every bench, setting and model is development material, and the shipped bench is stale, so detection at its settings is refused | FOUNDATIONS §0, ADR 2026-12-01-c7e4 |
| The 20261130 and 20261202 exports are stopped. The 20261202 stop is for artifacts that persist, per Tony on 2026-12-03 | `current_export.toml` |
| Blanked time is a gap, declared in `imaging.csv`. Events running into a BLANK window end at its start. An ONSET ONLY window is a gap from the latest end of the events it keeps | ADR 2026-12-06-da74, contract revision 13 |
| Detection runs gapped recordings on the spliced clock and reports calls on the real clock | #972, `detect_folder.on_imaged_stretches` |
| Events Tony ruled real (427, 434, 472, and 431's regular fast events) must survive every re-export | `docs/todo/2026-12-04-events-ruled-real-must-survive-the-re-export.md` |
| Group and treatment comparisons are fireflies' by default. bugarach detects and measures coordination per window. Figures for a paper or a comparison are drawn in Fritz | ADR-0017, ADR 2026-12-07-3f7e |

## Waiting on

- **The gapped export (r4 with `imaging.csv`).** On 2026-12-06 Tony said to build it now from
  r4's windows and to rebuild it if his rulings move any. When it lands it is registered as the
  default, the ruled-real check runs, and the raster pages are rebuilt for his review.
- **Tony's waterfall-review rulings** (interface2): the bursts at the start of 475 and 465, the
  7 fast events lost before 902 s in 431, and the new onset-only window in 423.
- **Tony's review of the rebuilt rasters.** It comes before the deliverables copy and before
  the bench, stage-1 and twin re-runs.

## In progress

- **Tools that read events outside the detection route** still count a gap as imaged time:
  rates per window, the raster pages, co-modulation. Each is fixed or made to refuse a gapped
  folder before stage 1 is rerun
  ([todo](../todo/2026-12-06-gaps-outside-the-detection-route.md)).

## Dropped

- Every result built on the 20261130 export, or on the 20261112 tracked-cohorts export, is
  marked stale in its run folder and is not quoted.

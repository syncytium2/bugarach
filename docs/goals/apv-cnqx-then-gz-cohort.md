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

- ✅ **The gapped export arrived, 2026-12-07.** `apv-cnqx-then-gz_4x_20261205_v2` is the
  default and the 3x is eval. It was checked on arrival, and the ruled-real events are present.
  It was built from r4's windows as Tony asked, so his later rulings come in the next version.
- **The next version**, carrying Tony's 2026-12-06 ruling that 431's window is 901.6–905.71 s
  BLANK. It should bring back the 7 fast events lost just before 902 s. Still pending from his
  waterfall review: the bursts at the start of 475 and 465, and 423's window at 229.8–233.7 s.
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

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

- ✅ **The gapped r4 export arrived, 2026-12-07,** as `apv-cnqx-then-gz_4x_20261205_v2`.
- ✅ **r5 is the default, 2026-12-07 evening:** `apv-cnqx-then-gz_4x_20261207_v2`, with the 3x
  as eval. Its one change is Tony's ruling that 431's window is 901.6–905.71 s BLANK. The
  tracking stays the 11-25 final ("Keep 11-25 final"). It was checked on arrival, and the
  ruled-real events are present with unchanged counts.
  The producer re-detected 431 with its new window, so its events differ from r4's across the
  recording. The producer documents why. No other recording changed.
  An earlier line here expected r5 to "bring back 7 fast events lost just before 902 s". That
  count had no source and is withdrawn.
- ✅ **r5 labelled by viewer id is the default, 2026-12-10:** `apv-cnqx-then-gz_4x_20261209_v2`,
  3x and 5x as eval. The 20261207 folders labelled ROIs by store position, and in 20261023_452
  that put labels 26–35 one below the viewer id and shipped a duplicate of cell 18 in place of
  viewer 32. Only 452 changed: it now ships the same cells as kernel and jsMLspike. Checked on
  arrival, 14 of 14 CONFORMING at each threshold. Stage 1, the coverage report and the twins
  were measured on the 20261207 folders and were rerun on the new ones the same day: no stage 1
  verdict moved, three coverage spans moved, and 6 of 168 round-trip verdicts flipped near the
  10 % edge with no conclusion changed (`docs/learned/twins/README.md`).
- ✅ **A new folder's labels are now checked, 2026-12-10** (Tony: *"build both checks"*).
  `bugarach check` fails a recording the producer's `roi_identity.tsv` does not PASS, and
  `--against` fails a label that moved since the folder it replaces with no `roi_map.csv` row.
  The three 20261209_v2 folders pass both against their 20261207_v2 predecessors. The
  comparison would not have caught 452's fault, which the export before it already had; a fault
  of that kind is the producer's record's to catch
  ([ADR 2026-12-10-aa08](../adr/2026-12-10-aa08-a-new-export-is-checked-for-roi-identity-and-against-the-one.md)).
- ✅ **The L0.7 folders keep L0.5's labels, 2026-12-10.** The producer's
  `..._rigid_l70_blanked_20261210{,_v2}` folders (the 70 % mask contour, same 14 recordings and
  viewer ids) conform at 3x, 4x and 5x, and `check --against <the 20261209_v2 folder>
  --tolerance 0.2` finds no label moved. The cell sets differ: at 4x 20260917_411 drops ROIs 3,
  16, 17 and 23; at 5x 411 gains ROI 1 and drops 4, 6, 16 and 23, 20260925_431 drops 2 and
  20261020_439 drops 33; 3x is identical
  ([ADR 2026-12-10-9d16](../adr/2026-12-10-9d16-a-re-segmented-export-is-checked-against-its-predecessor-by.md)).
  L0.5 stays the default; nothing has been run on L0.7 yet, and L0.7 is not final (see below).
- ✅ **The FINAL folders are the default, 2026-12-19:** `apv-cnqx-then-gz_4x_final_20261219`, with
  3x and 5x siblings (Tony: *"Get the final apv cnqx then gz data"*). The 20261209_v2 folders failed
  `bugarach check` because their manifests did not record the dead-ROI mode (ADR 2026-12-13-5d0a).
  interface2 found from the shipped files that the rule had run full-trace, and re-released the
  folders as FINAL with the mode recorded. Every other file is byte-identical, and `--against`
  finds every ROI with the same events under the same label, so nothing measured on 20261209_v2
  changes. interface2's records of the finality (Tony, 2026-12-19; its PR #82):
  `decisions/2026-12-19-7e32-apv-cnqx-then-gz-di-male-r5-l0-5-the-data-are-final.md`, which names
  the three 20261219 folders as the final bugarach data, and
  `decisions/2026-12-19-f1af-senk-ttx-2026-12-15-release-the-data-are-final.md` for senktide/TTX.
  Under both, nothing in either cohort is pending unless a newer ruling from Tony reopens it. The
  L0.7 folders are not final; Tony reserved them for later analysis.
- ✅ **The three waterfall items once listed here as pending were ruled before r5, and r5 has
  them.** This line wrongly carried them as open until 2026-12-19. The bursts in the first 5 s of
  475 and 465 are real events (interface2 `docs/rulings/r3_to_r4_review_20261206.md`, W001 and
  W002, Tony, 2026-12-06), so they need no blank window. 423's 229.8–263 s was settled by
  option C (Tony, 2026-12-04, interface2 ADR 2026-12-03-1889, Decision 7): 229.8–233.7 s is
  onset-only and 233.7–263 s is blanked. Both registers were signed on 2026-12-07.
- **Tony's review of the rebuilt rasters.** The 2026-12-07 pages were built from
  `20261205_v2`, so 431's page needs a rebuild from r5. The review comes before the
  deliverables copy and before the bench, stage-1 and twin re-runs.

## In progress

- **Tools that read events outside the detection route** still count a gap as imaged time:
  rates per window, the raster pages, co-modulation. Each is fixed or made to refuse a gapped
  folder before stage 1 is rerun
  ([todo](../todo/2026-12-06-gaps-outside-the-detection-route.md)).

## Dropped

- Every result built on the 20261130 export, or on the 20261112 tracked-cohorts export, is
  marked stale in its run folder and is not quoted.

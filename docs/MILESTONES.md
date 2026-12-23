# Milestones — what has been established, and how strongly

**This answers *"where are we?"*.** [`INDEX.md`](INDEX.md) answers *"where is X?"*,
[`RESET.md`](RESET.md) answers *"what may we claim?"*, [`FOUNDATIONS.md`](FOUNDATIONS.md) is
canonical truth, [`adr/`](adr/) holds the decisions themselves, and
[`handoffs/README.md`](handoffs/README.md) says what happened in each handoff.

⚠ **This file is a pointer, never an authority.** Where a row cites an ADR or a doc, that
document owns the claim and the row is the index entry. If they disagree, the document wins.

**Why it carries no counts.** [`RESET.md`](RESET.md) declines to hold open-PR, worktree or
claim counts because *"those were wrong within the hour it took to draft this"* — and it is
right. Every row here is pinned to an **immutable commit** instead, so a row can go
incomplete but cannot silently change its mind.

**How to read it.** Read the two right-hand columns before the claim. `strength` says how hard
the evidence is; `status` says whether it still stands. A row is not a license to quote until
both say so.

| strength | means |
|---|---|
| `built` | the capability exists and is tested |
| `measured` | a number produced by running something, reproducible from the doc |
| `decided` | a human made the call, and it is recorded |
| ⚠ `evidence` | the measurement exists; **the decision it informs has not been made** |

| status | means |
|---|---|
| `current` | stands today |
| `held` | real, and deliberately not to be quoted or promoted yet |
| `inert` | built, and cannot fire |
| `open` | not settled; blocks something the row names |
| `superseded by <row>` | a better result lives in the row it names |

**How to add to it.** A milestone row lands in the **same change as the work it describes**.
[`tools/check_milestones.py`](../tools/check_milestones.py) refuses a row whose commit is not
an ancestor of the base ref, whose path does not exist, whose `strength` or `status` is outside
the legends above, whose `superseded` does not name a successor, or **whose ⚠ `evidence` row
asserts its own subject is settled**. `--selftest` proves each rule can still fire, in both
directions where it has two. It runs under `pytest` via
[`tests/test_milestones_resolve.py`](../tests/test_milestones_resolve.py).

**Why the strength column exists.** On 2026-08-29 the commit that measured K across another
lab's export folder said in its own message *"CHOOSING K IS STILL NOT DONE… this file is the
evidence for that decision, not the decision"*, and noted **two defensible peaks** (K=12 and
K=16). Within forty-two hours, four documents and a pull-request title called K=12 *"the
decided K"* — one of them an incident report about decisions being ignored. A row marked
⚠ `evidence` cannot make that trip without failing a check.

---

## Read first: the work on valid data has only begun (Tony, 2026-12-02)

**Every row below predates the first valid dataset, or was made at stage 1 of it.** The
tracked APV+CNQX then gabazine study (7 DI and 7 MALE slices, first received 2026-11-30) is the
only valid data. Its current export is r5 labelled by viewer id, `apv-cnqx-then-gz_4x_20261209_v2`, the
default since 2026-12-10, with 3x and 5x siblings. It differs from r5's first folders
(`_20261207_v2`, on which the r5 rows below were first measured) only in 20261023_452's ROI
labels and cell set. Stage 1, coverage, the twins and the round trip were rerun on it on
2026-12-10 with no conclusion changed; the r5 twin rows are pinned to that rerun; the 2026-11-30 and 2026-12-02 exports were stopped, and r4 was replaced the
day after it arrived ([`FOUNDATIONS.md`](FOUNDATIONS.md) §0). r5 has been through stage 1 of the
pipeline, baseline characterization, at all three thresholds, and the coverage report of
[ADR 2026-11-24-1063](adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md),
and the twins of the same ADR with their round trip (2026-12-08), and nothing more. No bench,
detector setting or learned model has been built or tuned on it. Rows marked `current` in sections B and C describe the development
history: the instrument as it was built and how it behaved on archived data. **They are not
findings about this preparation and are not to be quoted as current.** Tony: *"our work has not
yet begun. there are no "shipped" settings or bench or detectors. everything is in dev and we
don't know anything yet"*. Canonical text: [`FOUNDATIONS.md`](FOUNDATIONS.md) §0.

| milestone | what it established | strength | commit | doc | status |
|---|---|---|---|---|---|
| Nothing is validated yet | the first valid tracked dataset arrived on 2026-11-30; its current export, r5, has passed stage 1 and the coverage report only; every bench, setting and model in the tree is development material, a possible starting point and nothing more. There are no shipped or current settings | decided | `bdc02a8` | `docs/adr/2026-12-01-c7e4-the-shipped-bench-and-its-settings-are-stale.md` | current |

## Open — nothing here is a milestone yet

First, because it is what a session starting now most needs. **Ten items; five stop forward
motion, five block promotion** — the `blocks` column is what says which, so count it there rather
than trusting this line. **Since 2026-12-08, three of the ten are history and block nothing**:
the two about the September default folder, which is archived and never read again
([ADR 2026-11-13-43ba](adr/2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md)),
and the 24-seed bake-off, whose input data were replaced. They stay as the record. (Corrected 2026-09-16: the line said six while the table held five.
Corrected again 2026-09-21: it said seven while the table held nine, and the contamination row had
moved from stopping the work to blocking promotion once the producer answered.)

| what | owner | blocks |
|---|---|---|
| **History, moot since 2026-11-13: the folder this row stops is no longer the default and is never read again** ([ADR 2026-11-13-43ba](adr/2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md)). The stop still stands on the archived `senktide_ttx` table in `current_export.toml`; the default is r5. As written: ⚠ **The default folder is STOPPED: the pinning census undercounts** (2026-10-05). Tony's per-ROI review of `20260629_312` called nine pinned ROIs where the census flagged four, so ROIs 2, 3, 4, 17 and 18 keep pinned events in the default folder. `20260629_309` ROI 16 is over-cut, and `_309`, `_316` and `_235` have not been reviewed ROI by ROI. Tony ruled it a known contamination the same day, and `dataset.default()` refuses until the producer's corrected export is the default. A request stating the outcome is drafted for Tony to post ([todo](todo/2026-10-05-the-pinning-census-undercounts-on-the-default-folder.md)). This reopens the row below | the producer (per-ROI review, then re-export); **Tony** signs off the review | nothing current; it blocked every analysis of the September default folder |
| **History, moot since 2026-11-13, for the same reason as the row above**: the four recordings are in the archived September folder. As written: **The producer answered about the four contaminated recordings; what is left is the census tail.** Non-rigid motion correction pinned 12 ROIs to the frame floor in `20260629_312`, `20260629_309`, `20260630_316` and `20250926_235` — flagged in no column, all four DI. Filed 2026-09-10, cited by reviews on 2026-09-14 and twice on 2026-09-17, and asked of nobody while a label-free training set and two explainer pages ran over them; Tony ruled on 2026-09-17 that a known contamination stops the work rather than becoming a caveat, and `dataset.current()` refuses the folder. **Answered that evening**: the producer shipped `steps_and_pins_excluded`, removing every event inside a pinned window over the whole recording — 83 events listed in `moco_pinned_excluded.tsv`, joinable, the windows human-confirmed and taken as an envelope — so all three questions have answers, and the rigid-shift chain reran on it with every conclusion intact (`ba6f90c`). ⚠ **Not closed, and narrower than this row said until 2026-09-22**: the census cut at `n_exceed >= 100` leaves `20260702_338` (13 exceeding frames) and `20260630_325` (10) with their events. The claim that `20260629_314` "was never censused at all" was **false and the producer withdrew it the day they wrote it** — all 85 archive slices went through the per-ROI detector, `20260630_325` came back marginal and is in the census, `20250926_237` and `20260629_314` came back with no ROI flagged. The sensitivity question that remained — the census tests manually selected hROIs only — was settled the same day by the geometric test, pinned pixels against ROI masks, run on all three at bugarach's request (syncytium2/interface2#1, 2026-09-22): **the frames pin and the ROIs do not**, so none of the three can be carrying pinned events in this repository's tables, and the group-level scenario does not hold. Their caveat holds too: that test undercounts (2 of 4 census ROIs on the known-pinned control), so what carries the conclusion is two tests sharing no code agreeing rather than either alone. `steps_excluded` still declares the contamination and still stops an analysis by itself ([todo](todo/2026-09-10-four-recordings-carry-an-unflagged-contaminant.md)) | **Tony**, then the producer | nothing current; it blocked promoting any by-group reading on that folder, and the slow-co-modulation page, which is still on the superseded run |
| **The rigid-shift report ships unreviewed since its repairs.** Its fourth blind round (2026-09-17, [record](reviews/tube-self-supervised-2026-09-17-round4.md)) found a scoring defect in the real-recordings stage and about 190 finding rows; Tony ruled fix, rerun and deliver with **no fifth round**. The stage was rerun and the page rewritten, and it was then **rewritten again** on the producer's de-pinned export; both are now on `main` (`ba6f90c`, [#690](https://github.com/syncytium2/bugarach/pull/690)) and section C's row is re-pinned to it. So the delivered text has had **no blind pass over either rewrite**, and each earlier round found a measurement defect the round before it could not see ([the todo](todo/2026-09-16-land-pr-588-and-finish-the-rigid-shift-report.md)) | **Tony** — whether an unreviewed page is enough | quoting or promoting any number from `docs/learned/tube_self_supervised/`, and moving the `held` rows in section C that cite it |
| **Four decisions from the rigid-shift report**, in the order the page raises them: does any learned counting build stay, and which; does shared modulation over tens of seconds count as coordination (which sets *J*); is the label-free objective worth another attempt as built, given that a zero-parameter count scorer outscores every model trained under it at every rate; which event rate the label-free threshold targets | **Tony** | the next label-free training run |
| **Two bake-off folds train the same model** — `fold_maker` validates on the last training fold, so on a four-fold split two held-out folds fit on the same recordings: three distinct fits per seed, not four, and the Nadeau–Bengio correction used in this project's bake-offs assumes otherwise ([todo](todo/2026-09-17-two-bake-off-folds-train-the-same-model.md)). **Ruled 2026-09-18 and fixed in the tuning tool only** (Tony: fix it before any launch; [`goals/learned-model-family.md`](goals/learned-model-family.md), ruling 5): `tools/tune_learned_vs_coact.py` deals training seeds round-robin and refuses a run whose outer folds share a fit. ⚠ That tool is on branch `tune-bench-comparison`, not on `main`, and `fold_maker` and every other harness still have the defect | **Tony** — the harness change retrains every learned model | every fold-level bake-off statistic in section C |
| **How does the promiscuity probe enter the score?** Two rules are live and pick opposite winners for the rate detector | **Tony** — waiting since 2026-08-25 | the re-fit, RESET §7 step 5 |
| **Run a MAHICE review on the approved folder** — nobody has annotated a sample, so no K is set and no events are confirmed. Expert attention, not compute | **Tony** | quoting any transfer figure |
| **Run-record naming** | **Tony** | the run store |
| **What the twins may set, after the round trip** ([record](learned/twins/README.md)): which participation instrument (stage 3), and for events per hour, slow background rate and the per-recording shapes, which do not recover their plant, a different instrument, a calibrated correction, a pooled value or a change to what is planted | **Tony** | any search on the twins (ADR 1063 decision 3) |
| **Plant the promiscuity probe in the browser's generator** so the gate can fire | next session | the app's campaign inherits the ungated defect |
| **History, moot**: the 24-seed bake-off was held because its input data might be revised, and they were replaced ([ADR 2026-11-13-43ba](adr/2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md)); learned results from before 2026-10-22 are history ([ADR 2026-11-16-4feb](adr/2026-11-16-4feb-the-learned-models-are-off-hold-on-the-reviewed-tracked-coho.md)) | — | nothing current |

---

## A. The ports

| milestone | what it established | strength | commit | doc | status |
|---|---|---|---|---|---|
| Six MATLAB implementations reimplemented in Python | rate+context, CoactDetect, LoCo, binned SCE, locust, SPIKE-synch — each with parity fixtures against MATLAB output. ⚠ **Only `locust` is a port of another lab's published method**; three are Tony's own designs and binned SCE is not a port. The README and `CITATION.cff` are wrong the other way, and it is filed | measured | `c93c42b` | `docs/detector_history.md` | current — authorship correction open |
| Clean-room method | `find_peaks_halfprom` implemented from a spec alone, adversarially validated; the MathWorks-derived port removed | built | `af34d9c` | `docs/clean_room/WORKFLOW.md` | current — one spec accepted |
| Parity is not a standing contract | parity was how the ports were inherited; it does not bind them forever | decided | `128709b` | `docs/adr/0003-parity-was-the-inheritance-not-the-contract.md` | current |

## B. The instrument — generator, bench, scoring

| milestone | what it established | strength | commit | doc | status |
|---|---|---|---|---|---|
| Simulator with planted ground truth | coordinated events at known times with known participants — the only truth anywhere in this project | built | `6ad1438` | `src/bugarach/simulate.py` | current |
| Generator set by real recordings | 85 recordings measured; the generator stops being an opinion | measured | `fff2fb0` | `docs/learned/generator_spec.json` | superseded by the difficulty-axis row — RESET §5 records that it holds the store-derived axis the export-folder rule closed |
| Calibrate from baseline only | treatments are what the instruments are pointed at; taking coordination properties from them assumes the answer (Tony's call) | decided | `c3fa58a` | `docs/FOUNDATIONS.md` | current |
| Difficulty axis from the approved export folder | re-derived from the folder, not the `.mat` store; exposed locust's FAST percentile as a notch too loose | measured | `114cf29` | `docs/FOUNDATIONS.md` | current — supersedes the store-derived 0.0038–0.0175 mHz/ROI |
| Background is an axis, not a point | **five of six detectors are not flat across it** — their scores move 0.081 to 0.178 F1 with the background alone, so a bare F1 is refused for those five. ⚠ **It said *nothing* is flat, and that stopped being true on 2026-09-22**, when the bench adopted the measured jitter (0.36 → 0.106 s): SPIKE-synch, the one detector keying on coincidence timing, went flat at F1 0.657 with a spread of 0.026 against a 0.05 tolerance. The axis still discriminates for the other five and the tolerance was not loosened | measured | `c7786f2` | `tests/test_background_curve.py` | current — **the axis stays, ruled 2026-09-22.** Tony, on the flattening: *"why change something because SPIKE-synch fails to improve? It's middle of the pack."* The axis is measured from baseline recordings, so a detector that stops responding to it is a fact about that detector, not a fault in the axis. The row's claim was corrected rather than its subject changed. The second half of this row, *"and the ranking does not survive it"*, was measured on the flat field and is superseded by the row below |
| The bench background is fitted, not flat | `BENCH_RECORDING` carries the measured rate and burst shapes; the scoring tolerance moves 1.5 → 2.5 s to where the detectors' F1 plateaus on that field. Tony, 2026-08-28: *"cut the gordian knot"*; 2026-09-06, asked what happens to the branch: land it | decided | `d5f4b5a` | `src/bugarach/bench.py` | current |
| On the fitted field one winner holds across the axis | at 12 seeds, one detector leads at every grid point and the largest rank change is two places; the same seeds on the flat field give three winners and a change of three. The reordering the flat field showed lived in a low-F1 tail it manufactured. The axis still discriminates: mean own-range 0.132 against 0.170 | measured | `d5f4b5a` | `tests/test_background_curve.py` | current |
| Twins on r5 | one simulated recording per real baseline recording, every stream, threshold and participation instrument, from the recording's own values with each pooled fallback recorded; no group anywhere | built | `a7f5bbfc` | `docs/learned/twins/README.md` | current |
| ⚠ The twin round trip | jitter and width are recovered at every threshold; participation by clustering in 14 of 18 records and by peaks in 6; events per hour, slow background rate and the per-recording shapes are not recovered, and the missed events are the lowest participation level, planted under the event floor. Which instrument sets participation, and what replaces the failures, is open | evidence | `a7f5bbfc` | `docs/learned/twins/README.md` | open |
| The promiscuity probe | a dense block with nothing planted; a detector firing into it is counting rate, not coordination | built | `230f7e4` | `src/bugarach/bench.py` | current |
| What a false alarm is | a call on coincidence the ROIs' event rates explain, including rates that change together; shared change at a minute or more is background **for scoring and tuning, by choice, not as a finding**. Same on fast, slow and combined. It makes the bench's decoys (planted coordination labelled negative) something that cannot be a negative; their fate is the objective's ADR. **Retired by ADR-0019 (2026-10-23)** | decided | `64ad42b` | `docs/adr/0006-a-false-alarm-is-coincidence-the-event-rates-explain.md` | current — link 3 of the scoring design; links 1, 4, 5 and 6 still open |
| The merge gap is measured, fixed per stream, and silence between events | two called runs are one call only across at most fast 0.7 s, slow 1.2 s, combined 1.5 s of silence, read from baseline as the lag where onsets in different ROIs stop being more common than a ±20 s shift makes them; the same number in every window, both cohorts and every stage (not context dependent: a gap that moved with the condition would make counts differ by construction). Replaces a merge measured from the count window's edge, which joined events up to 2 s apart, in stage 1, the search, the calibrations and detection; the whole route reruns under it, and the 2026-12-21 run decides nothing | decided | `0e90f93` | `docs/adr/2026-12-22-7242-two-runs-are-one-call-only-across-a-fixed-per-stream-silence.md` | current — rerun in progress |
| The chance floor is neither a count nor a fraction | under an independent-cell null at one chance frame per hour, the smallest co-active count that is not chance grows **sub-linearly** with the field: 5 cells at 32, 17 at 566, 25 at 1,050 on this lab's rate. A count set at 32 cells misses by ~19,800× at 566; a fraction misses the other way. ⚠ **The rate must be the MEAN per-ROI rate** — 128 of 340 windows here have a median of zero and the median-of-medians lands six times below FOUNDATIONS §9's own range, which is the trap `src/bugarach/adapt.py` already documents. ⚠ **Closed-form, not a run**: independent cells at one homogeneous rate, so it is an ordering and an order of magnitude, never an operating point | measured | `7e66fdb` | `docs/learned/field_size.json` | current — the floor stands. ⚠ **The clause this row carried about the three architectures it motivated is already out of date**: it was written on 2026-09-16 saying all three were held unregistered, and by 2026-09-22 `chorus` and `gauge` were on main with four `chorus` variants beside them, while `quorum` was never landed. `chorus` is registered and **measured not to train** — its own `@register` note says so. `docs/todo/2026-09-16-the-field-size-proposal-must-be-rewritten-around-line.md` is stale on the same point and its other four items still stand |

## C. The learned models

| milestone | what it established | strength | commit | doc | status |
|---|---|---|---|---|---|
| Learned-detector framework | models train off the page and ship as objects, not as a change to what serves | built | `fb6091e` | `docs/model_track.md` | current |
| Twelve detectors, one bake-off | six hand-written and six learned, scored on the same folds with the same seeds | measured | `20432a9` | `docs/learned/bakeoff.json` | held — eight seeds, and computed before the difficulty-axis correction (RESET §5) |
| Detectors and models are objects in a folder | and every run records the code that produced it | decided | `ced0da4` | `docs/adr/0005-detectors-and-models-are-objects-in-a-folder.md` | current |
| No ranking; a table of performance | a scoreboard implies an ordering the spreads do not support | decided | `41b1aff` | `docs/performance_table.md` | current |
| The 24-seed run | top-four spread collapses 0.043 → 0.011 ΔF1; **locust crosses its promiscuity ceiling**, 30.62/min against 25 | measured | `1684dd9` | `docs/learned/bakeoff_24seed.md` | held — do not promote; the input data were replaced (ADR 2026-11-13-43ba), so this is history |
| Rigid shift at 10–20 s as the negative class | shifting every ROI of a recording by one shared offset reads at chance (0.49–0.53) on lab fast, lab slow and Cossart, so the rise under rigid shift is removed cross-ROI structure; and at 10–20 s rigid shift also removes shared modulation slower than an event, present on lab slow and Cossart and absent on lab fast | ⚠ evidence | `8efda4a` | `docs/learned/rigid_shift_look/controls` | open — whether slow shared modulation counts as coordination is Tony's to rule, and the shared-offset control has not been shown able to fail on lab fast; blocks choosing *J* for the next label-free run |
| Training against rigid shift alone | five architectures × three seeds × four folds, trained with rigid shift as the only negative on simulated and on real lab fast-stream recordings, **beat the untrained architectures at strict label-free rates** (0.126–0.322 F1 at ≤ 1 event per 10 min against at most 0.093) and **lose at every rate to a zero-parameter count scorer** (`count_excess`, 0.400–0.404), with supervised at 0.519–0.685. On real recordings 60–73 % of their events span no onset in any ROI while 0.67–0.78 sit within 3 s of a frame with three or more ROIs lit, against 0.44–0.49 by chance | measured | `ba6f90c` | `docs/learned/tube_self_supervised/README.md` | held, and **no longer for the contamination** — the producer answered on 2026-09-17 by shipping the de-pinned export, every stage that reads the folder reran on it overnight, and the numbers moved within about a point (supervised 0.519–0.685 against 0.519–0.674 before), so the real-recording half is re-measured rather than caveated. Still held: the page has had **no blind pass over its repairs and none over the de-pinned rewrite**; condition means with no interval; two of four bake-off folds share one fitted model; and the bake-off and plant-probe stages are carried over from the earlier run, which read the simulator and never the folder |
| `line`, a counting architecture | counts how many ROIs are lit and judges that count against its own background; takes the top mean F1 in the supervised bake-off (0.698 ± 0.064 over four folds at three seeds) but **not separably from CoactDetect** (+0.047, corrected 95 % interval −0.168 to +0.262), with one fold carrying every learned margin; its concentration channels add +0.015 F1 (−0.080 to +0.110). Its "one ROI, one vote" cap bounds the vote's height, not its time integral | measured | `59262d5` | `src/bugarach/learn/nets/line.py` | held — bake-off promotion is Tony's; two of the four folds are one fitted model, so the corrected interval assumes independence the split does not provide; `line` and `line_bound` have not been reviewed as code |

## D. The data contract

| milestone | what it established | strength | commit | doc | status |
|---|---|---|---|---|---|
| The export folder is the input | the store is closed; a withdrawn recording is simply absent | decided | `954a489` | `docs/export_folder_spec.md` | current — revision 9 |
| The dead-ROI verdict is the exporter's | it needs every treatment of an ROI at once, which baseline-only puts out of reach here | decided | `2d536f4` | `docs/todo/2026-08-15-zero-event-rois-are-not-dead-rois.md` | current |
| One file declares which folder is current | `dataset.current()` reads it; prose had been the only thing stopping a session going to the store, and prose did not hold | built | `4297033` | `current_export.toml` | current |
| **Analysis runs only on field-step-excluded data** | Tony, 2026-09-12. Whole-field brightness steps generate the signature a coordination detector exists to find — 74% (fast) and 82% (slow) of ROIs firing at once, at 8.5× and 22.7× each slice's own rate — so the producer removed every event within ±2 s of a confirmed step (381 events, 9 slices) and analysis reads that folder, role `steps_excluded`. A detector or surrogate result computed on a steps-flagged folder is not admissible | decided | `f33bb0e` | `current_export.toml` | current |

## E. Cross-lab — the Cossart export folder

| milestone | what it established | strength | commit | doc | status |
|---|---|---|---|---|---|
| bugarach reads another lab's data | DANDI:000219 (Dard, Picardo & Cossart; CC-BY-4.0) becomes a conforming export folder, **59/59 passing `check`** — the first non-lab producer, and the first test of the contract's optional-field promise. ⚠ the raster is **binarised**: `time_sec` is a rising edge, not a t50rise, and there is no peak or amplitude, so cross-lab coincidence is unavailable and transfer must run through a simulated field | measured | `25ca1a6` | `tools/import_dandi.py` | current |
| Their folder assessed | 59/59 recordings, 1000 surrogates, K scanned 3–24; median 566 ROIs against our 32; coactivity excess (dimensionless) 93.28 at K=3, rising to 150.26 at K=8, dipping, peaking 154.04 at K=16 by pooled median | measured | `80b8db6` | `docs/learned/assessment_cossart.json` | current |
| **Which K for their folder** | **The question changed shape, and the old form is answered.** It asked which absolute K to pick off that scan — 12 as the commit reports it, 16 by pooled median. K is now **a percentage of each recording's ROI population, set by a person during MAHICE** (`assess.k_from_fraction`, `annotate.MahiceSession`), so there is no integer to choose and none to transplant. That mechanism answers the ⚠ this row used to carry: an absolute K cannot survive *median 566 ROIs against our 32*, which is exactly why a fraction can. **What is open is that nobody has run a review**, so no percentage is set and no events are confirmed for the approved folder | decided | `a1850d0` | `docs/GLOSSARY.md` | superseded by the row above — the scan numbers stand as measurement |
| Fit on one corpus, score on another | `--score-spec`; the seam is mutation-tested both ways. **The only cross-lab transfer path in the project** — the app has no equivalent | built | `f3c22bf` | `tools/fair_bakeoff.py` | current, and on the retired-tool side of Tony's 2026-08-28 ruling |
| Transfer run at K=12 | CoactDetect carries across for free (ΔF1 0.001); the learned models score best on that field and are the only ones that cannot travel; rate+context fails with perfect recall. Figures are in the doc | measured | `cc2489d` | `docs/learned/cossart_transfer/README.md` | held — **and one of its four reasons has changed rather than cleared**: K=12 is not a choice awaiting a ruling, it is an absolute count from before K became a percentage, so this run was scored at a floor that does not correspond to any percentage until a review sets one. The other three stand: the spec is `--unreviewed`, the background is inherited from this lab, and the doc's own header says a data revision supersedes K=12 |
| Transfer run at k=3 and k=8 | the same ordering at a lower level — the sensitivity evidence | measured | `31b2a2e` | `docs/learned/cossart_transfer/README.md` | superseded by the K=12 row |

## F. Attribution

| milestone | what it established | strength | commit | doc | status |
|---|---|---|---|---|---|
| The sixth detector is called locust | it is a *modified* port of a living lab's named software, and the name was on a public page | decided | `fe3f7d0` | `docs/adr/0002-the-sixth-detector-is-called-locust.md` | current |
| locust is not CICADA | the derivation chain is validated **only at its last link**; it came from their code, and the citation is correct | decided | `90f1b1d` | `docs/handoffs/2026-08-28-locust-is-not-cicada-and-four-things-i-got-wrong.md` | current |
| locust is held out of the public build | the public build ships without it, name and all, in both viewers | decided | `7287db1` | `docs/RESET.md` | current |
| Kreuz endorsed the PySpike patch | he reproduced the bug himself and asked for the PR | decided | `2293d5b` | `docs/todo/2026-08-11-file-pyspike-max-tau-issue.md` | open — the PR was filed on 2026-09-01 as [PySpike #89](https://github.com/mariomulansky/PySpike/pull/89) and is not merged (checked 2026-12-08); this row said it had not been filed |

## G. The public artifact

| milestone | what it established | strength | commit | doc | status |
|---|---|---|---|---|---|
| The site is live | a stranger can open a URL and run these detectors without installing anything | built | `c06c5fa` | `docs/site/` | current |
| The page runs the pipeline | assess, detect, sweep and score, in the browser | built | `765fce6` | `docs/site/raster_viewer.html` | current |
| One front end | the webapp was for comparing methods; one viewer does it | decided | `ff971bc` | `docs/RESET.md` | current |
| The app's sweep gained the third refusal | a promiscuous winner is refused rather than silently accepted | built | `c769420` | `docs/handoffs/2026-08-28-the-gate-is-in-the-app-and-inert.md` | inert — no recording the page generates carries the probe it gates on |

## H. The machinery that keeps it honest

| milestone | what it established | strength | commit | doc | status |
|---|---|---|---|---|---|
| Sapper | incidents become checks that fire by themselves — **12 rules**, each proven fireable by `--selftest`. SAP011 is a reserved id, not a rule; counting the ids by grep gives 13 and is wrong | built | `065f6f6` | `tools/sapper.py` | current |
| The murderboard | document deliverables get an eleven-role adversarial review before they are handed over | built | `f284bd0` | `docs/doc_review_process.md` | current |
| The briefing reaches the session | it had been spilling at 17,568B with most of it reaching nobody; a size canary is now its first line | built | `8810566` | `docs/handoffs/2026-08-25-the-session-hooks.md` | current |
| CI installs torch | it had been declared for ten days and never installed | decided | `77f286d` | `docs/adr/0004-ci-installs-torch-from-the-cpu-wheel-index.md` | current |
| An index of where things are | every finding has an address, keyed on the words you would grep for | built | `81cc134` | `docs/INDEX.md` | current — ⚠ an index inherits the errors of what it indexes; its line 41 carried a wrong claim inside a read-this-first flag |
| An index of established routes to a result | `docs/pipelines.md` lists the named, repeatable routes, starting with the one that evaluated `line`; `tools/check_pipelines.py` refuses a route missing from the index or a row pointing at nothing, runs in the pre-commit hook and the suite, and the session briefing names the index. Armory owned no convention for this anywhere in the estate | built | `d0453de` | `docs/pipelines.md` | current — two routes since 2026-11-11 (stream readiness, ADR-0020); its required fields are deliberately few until a second route shows which ones generalise |

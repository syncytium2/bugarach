# Architecture Decision Records

One decision per file, recorded when it is made. The form is borrowed from
`colonel_kernel`, which has been running it for fifty-odd decisions; the point of
copying it rather than inventing one is that Tony already reads that shape.

Where this sits against the rest of the tree:

- **[`docs/FOUNDATIONS.md`](../FOUNDATIONS.md)** — settled foundations and the reasoning
  behind them. Canonical; it wins over anything said in conversation and over anything
  here.
- **ADRs (this directory)** — individual decisions, as they are taken.
- **[`docs/todo/`](../todo/)** — open work items, one file each.

When an ADR changes a settled point in `FOUNDATIONS.md`, update `FOUNDATIONS.md` so the
two never disagree, and cross-reference them.

## Convention

- One decision per file. **A new record is named `YYYY-MM-DD-<4 hex>-title-in-kebab-case.md`**,
  and its heading carries the same ID: `# ADR YYYY-MM-DD-hhhh: Title`. The four hex characters
  are random, so sessions on different machines cannot pick the same ID. This is the lab-wide
  scheme of armory's ADR kit (`tools/adr/` there; Tony, 2026-11-03). Write one with
  `python3 -X utf8 tools/adr/adr.py new "Title"`, which picks the ID and adds the index row.
- **The kit checks the folder** (`python3 -X utf8 tools/adr/adr.py check`): in CI, in
  `tests/test_adr_kit.py`, and in a Claude Code hook that blocks a git commit, merge, push,
  pull or rebase while a rule fails. The copy here is vendored and is not edited; changes go
  to armory. `.adr-kit.json` lowers four rules to warnings for records written before the kit
  arrived (bare citations, accepted records edited in place, the `Declined` status, and one
  supersession line the kit misreads). On Windows the `-X utf8` is required.
- **No new numbered records** (Tony, 2026-11-13: *"numbered adrs are banned"*). Records 0001
  to 0023 keep their numbers and are not renamed.
- **Cite a record by a link to its file**, or by its filename in a code comment. A bare ID in
  prose is unreadable at this length and nothing checks it.
- **Michael Nygard template**: Title, Status, Context, Decision, Consequences.
- **Status** is `Proposed`, `Accepted`, `Declined`, `Deprecated`, or `Superseded by ADR-NNNN`.
  A declined proposal lands on `main` with its reasons, so the number and the argument are kept.
- Accepted ADRs are immutable. To change a decision, write a new one that supersedes it
  and update the old one's status — do not edit the history.
- In-place amendments are allowed **only when they change no decision**: dated pointer
  notes recording who delivered it, a correction, or an implementation divergence.

## Index

| ADR | Title | Status |
|-----|-------|--------|
| [0001](0001-the-lab-server.md) | The lab server — training off the page, without changing what ships | Accepted |
| [0002](0002-the-sixth-detector-is-called-locust.md) | The sixth detector is called locust, not CICADA | Accepted |
| [0003](0003-parity-was-the-inheritance-not-the-contract.md) | Parity was the inheritance, not a standing contract | Accepted |
| [0004](0004-ci-installs-torch-from-the-cpu-wheel-index.md) | CI installs torch, and takes it from the CPU wheel index | Accepted |
| [0005](0005-detectors-and-models-are-objects-in-a-folder.md) | Detectors and models are objects in a folder | Accepted |
| [0006](0006-a-false-alarm-is-coincidence-the-event-rates-explain.md) | A false alarm is a call on coincidence the event rates explain | Accepted |
| [0007](0007-bugarach-sessions-do-not-act-in-interface2.md) | bugarach sessions do not act in interface2; a request states the outcome, not the tool | Accepted |
| [0008](0008-the-event-floor-is-set-per-window-from-its-own-null.md) | The event floor is set per window from its own null, and never below 3 ROIs | Accepted |
| [0009](0009-the-bench-keeps-its-elevated-rate-test-in-a-recording-of-its-own.md) | The bench keeps its elevated-rate test in a recording of its own, and ADR-0008's floor applies unchanged | Accepted |
| [0010](0010-tune-train-and-review-against-the-data-as-they-are.md) | Tune, train and review against the data as they are | Accepted |
| [0011](0011-bugarach-supports-the-python-its-machines-run.md) | bugarach supports the Python its machines run, and no older one | Accepted |
| [0012](0012-the-benchs-inputs-are-extracted-by-the-detector-at-its-untuned-defaults.md) | The bench's inputs are extracted by the detector at its untuned defaults | Declined, 2026-11-11 |
| [0013](0013-the-bench-simulates-treatment-periods.md) | The bench simulates treatment periods, with the treatment's event rates as background and baseline's coordination planted through them | Accepted as amended, 2026-11-11; four open points remain (1, 2, 3, 7; point 5 answered by ADR 2026-11-16-e860) |
| [0014](0014-a-figure-page-is-figures-then-controls-then-text.md) | A figure page is figures, then controls, then text; a report leads with its main figure | Accepted |
| [0015](0015-raster-pages-navigate-the-way-igor-does.md) | Raster pages navigate the way Igor Pro does: drag a box to zoom, down is row pitch, Shift-drag slides, Ctrl+wheel zooms | Accepted; row pitch superseded by ADR-0016 |
| [0016](0016-a-raster-zooms-in-time-only.md) | A raster zooms in time only: the box sets the time range, and no gesture changes a panel's height or rows | Accepted |
| [0017](0017-group-and-treatment-comparisons-default-to-fireflies.md) | Group and treatment comparisons default to fireflies; an exception is flagged and confirmed | Accepted |
| [0018](0018-the-dataset-is-reported-not-confirmed.md) | The dataset an analysis reads is reported, not confirmed per session | Accepted |
| [0019](0019-the-decoys-are-retired-negatives-are-rate-matched.md) | The decoys are retired; negatives are rate-matched and carry no coordination | Accepted |
| [0020](0020-one-route-from-a-folder-to-calls-per-stream.md) | One route from a folder to calls, per stream; readiness for the revised senktide/TTX export comes first | Accepted; decision 3 superseded 2026-12-08 by ADR 2026-12-08-0efc |
| [0021](0021-the-toolset-is-validated-on-synthetic-data-first-with-coded-detectors.md) | The toolset is general and is validated on synthetic data first, with the coded detectors (backfilled; ruled 2026-10-22/23) | Accepted |
| [0022](0022-close-events-are-a-bench-axis-the-event-definition-stays-at-2-s.md) | Close events are a bench axis of set separations, below 2 s included; the event definition stays at the 2 s window until the revised export is re-measured | Accepted |
| [0023](0023-bugarach-does-not-combine-streams-the-export-is-final.md) | bugarach does not combine data streams; the export is final | Accepted |
| [2026-11-13-43ba](2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md) | The September bench is stale and is not re-measured; the old data are replaced by the retracked export and never read again | Accepted; its open route question answered in substance by ADR 2026-11-24-1063 (pointer note) |
| [2026-11-14-7a3a](2026-11-14-7a3a-a-recording-imaged-in-stretches-says-so-in-imaging-csv-detec.md) | A recording imaged in stretches says so in imaging.csv; detection splices it and reports on the real clock | Accepted |
| [2026-11-16-4feb](2026-11-16-4feb-the-learned-models-are-off-hold-on-the-reviewed-tracked-coho.md) | The learned models are off hold, on the reviewed tracked cohorts; amends ADR-0021 decision 5 | Accepted |
| [2026-11-16-e860](2026-11-16-e860-treat1-is-apv-plus-cnqx-treat2-is-gz-and-high-k-is-a-positiv.md) | Treat1 is APV plus CNQX, treat2 is GZ, and high K is a positive control; answers ADR-0013 point 5 | Accepted |
| [2026-11-17-b16b](2026-11-17-b16b-the-route-to-calls-has-three-human-reviews-and-a-treatment-l.md) | The route to calls has three human reviews and a treatment loop that tests before it retunes; revises ADR-0020's route | Accepted |
| [2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md) | The benches cover the range the recordings show: a twin for every recording and a sweep along every feature | Accepted 2026-12-08 |
| [2026-11-30-4493](2026-11-30-4493-a-slow-event-removes-one-custard-event-and-any-fast-event-le.md) | A slow event removes one custard event, and any fast event left beside it is a separate event; closes the route's item 9 | Accepted; its combined-twin consequence declined by ADR 2026-11-24-1063 decision 9 |
| [2026-12-01-9372](2026-12-01-9372-the-slice-is-the-unit-of-analysis.md) | The slice is the unit of analysis, not the mouse | Accepted |
| [2026-12-01-5b0e](2026-12-01-5b0e-each-threshold-is-independent-and-keeps-its-own-live-rois.md) | Each threshold is independent and keeps its own live ROIs | Accepted |
| [2026-12-01-c7e4](2026-12-01-c7e4-the-shipped-bench-and-its-settings-are-stale.md) | The shipped bench and the settings tuned on it are stale; detection at shipped settings is refused | Accepted |
| [2026-12-04-fe4f](2026-12-04-fe4f-a-twin-is-fitted-until-it-measures-like-its-recording-four-m.md) | A twin is fitted until it measures like its recording; four measures make it, and what they cannot see is stated | Proposed |
| [2026-12-06-da74](2026-12-06-da74-blanked-time-is-a-gap.md) | Blanked time is a gap, declared in `imaging.csv` (export contract revision 13) | Accepted |
| [2026-12-07-3f7e](2026-12-07-3f7e-paper-and-group-figures-are-fritzs.md) | Paper and group figures are Fritz's; diagnostic figures stay here | Accepted |
| [2026-12-08-0efc](2026-12-08-0efc-the-current-goal-is-the-apv-cnqx-then-gz-cohort.md) | The current goal is the APV+CNQX-then-GZ cohort; supersedes ADR-0020 decision 3 (backfilled; ruled 2026-12-06) | Accepted |
| [2026-12-10-aa08](2026-12-10-aa08-a-new-export-is-checked-for-roi-identity-and-against-the-one.md) | A new export is checked for ROI identity and against the one it replaces (export contract revision 14) | Accepted |
| [2026-12-13-93c3](2026-12-13-93c3-treatment-1-windows-may-be-read-to-check-the-instrument.md) | Treatment-1 windows may be read to check the instrument (FOUNDATIONS §11) | Accepted |
| [2026-12-13-9b26](2026-12-13-9b26-instrument-check-review-pages-carry-group-and-treatment-labels.md) | Instrument-check review pages carry group and treatment labels (amends 2026-12-13-93c3) | Accepted |
| [2026-12-13-b75a](2026-12-13-b75a-the-export-is-the-list-of-coordinated-events-and-each-window.md) | The export is the list of coordinated events and each window's denominators | Accepted |
| [2026-12-13-904f](2026-12-13-904f-participation-under-treatment-is-a-finding-bugarach-measures.md) | Participation under treatment is a finding, and bugarach measures it (FOUNDATIONS §11; amends 2026-12-13-93c3 decision 4) | Accepted |
| [2026-12-13-5d0a](2026-12-13-5d0a-the-dead-roi-rule-is-full-trace-and-bugarach-check-refuses-anything-else.md) | The dead-ROI rule is full-trace, and `bugarach check` refuses anything else | Accepted |
| [2026-12-13-c4e1](2026-12-13-c4e1-floors-are-shown-under-three-nulls-until-directed-review.md) | Floors are shown under three nulls until directed review settles one (amends ADR-0008 decision 2) | Accepted |
| [2026-12-10-9d16](2026-12-10-9d16-a-re-segmented-export-is-checked-against-its-predecessor-by.md) | A re-segmented export is checked against its predecessor by event coincidence | Accepted |
| [2026-12-22-7242](2026-12-22-7242-two-runs-are-one-call-only-across-a-fixed-per-stream-silence.md) | Two runs are one call only across a fixed per-stream silence measured on baseline | Accepted |
| [2026-12-26-1492](2026-12-26-1492-the-review-analyses-four-treatment-windows-and-takes-13-minutes.md) | The coordinated-events review analyses four treatment windows, and the detector-free measures take any window of 13 minutes or more | Accepted |
| [2026-12-26-3a2e](2026-12-26-3a2e-every-review-measure-covers-the-same-slice-windows.md) | Every measure in the coordinated-events review covers the same slice-windows | Accepted |
| [2026-12-27-c0a5](2026-12-27-c0a5-combined-calls-are-measured-one-second-either-side.md) | Combined calls are measured one second either side | Accepted |

**Numbers are closed.** The rule below governed 0001 to 0023 and is kept as history; a new
record takes a date-and-hash ID (Convention, above) and needs no such check.
A number was taken when its file was first pushed, on any branch, so two proposals never
shared one. 0012 and 0013 were held that way by open pull requests from 2026-09-28 until both
were ruled on 2026-11-11. The check before taking a number was
`git log --all --format= --name-only --diff-filter=A -- 'docs/adr/[0-9]*.md' | sort -u`.

**The habit lapsed for 25 days and restarted on 2026-09-23.** After ADR-0005 on 2026-08-29
no ADR was written, and nothing decided to stop. Rulings went instead into bench-constant
comments, handoffs, todos, the MILESTONES "decided" rows, the goal pages and the ruling
queue. Each of those says *that* something was decided; none is one immutable record of
context, decision and consequences, so a later session could reopen a ruling without
seeing why it was made. 0005 itself never reached this index. Tony, 2026-09-23: *"let's
restart the adr habit and backfill as needed."* So:

- **A ruling that settles how work is done lands here**, in the same PR as the first place
  the work reads it. The [ruling queue](../decisions_pending.md) stays the queue: an item
  leaves it by becoming an ADR, or a line in a goal page when it is too small for one.
- **Backfill is as needed, not wholesale.** When a session leans on a ruling from the gap,
  it writes the ADR then. The candidates are listed in
  [the backfill todo](../todo/2026-09-23-adr-backfill-candidates.md).
- **Every ADR file is in this index**, checked by `tests/test_adr_index.py`, because the
  one that went missing was the last one before the gap.

**`0003` was reserved-not-skipped for four days, and is now filled.** Nine files cited
it while it did not exist, because it was written and green on
`parity-was-the-inheritance` when PR #298 was closed without merging and nobody knew
whether that was deliberate. Tony answered it on 2026-08-30 by asking for the branch to
be merged. The nine citations resolve; the question that held the number is closed.
# bugarach — durable session rules

**Session start:** read [`docs/FOUNDATIONS.md`](docs/FOUNDATIONS.md) (canonical
truth — it wins over conversation) and use [`docs/GLOSSARY.md`](docs/GLOSSARY.md)'s
vocabulary (stream axis vs detector axis; "modality" is banned).

**For "where are we?": [`docs/MILESTONES.md`](docs/MILESTONES.md)** — what is established
and how strongly, each row pinned to a commit. Its `strength` column separates **measured**
from **decided** from ⚠ **evidence**, and the last one is the point: a measurement whose
decision has not been made cannot be restated as settled without failing a check.

**For "where are we on *this goal*?": [`docs/goals/`](docs/goals/README.md)** — one page
per goal: what it is, what is settled, what was dropped and why, what waits on Tony, where
the work lives. Picking up work toward a goal? Read its page first, put `Goal:` on your
board claim, and update the page in the same PR as the result. A long-lived goal branch
was considered and rejected on 2026-09-14: sessions start from `main`, and a branch holds
commits, not a summary.

**For "was this already decided, and why?": [`docs/adr/`](docs/adr/README.md)** — one
immutable record per decision: context, decision, consequences. A ruling that settles how
work is done lands there in the same PR as the first place the work reads it; changing it
takes a new ADR that supersedes it. **A new record is named by date and a random hash, never
by the next number** (`YYYY-MM-DD-<4 hex>-title.md`, armory's ADR kit; Tony, 2026-11-13:
*"numbered adrs are banned"*, after a session wrote one). The convention is in that README.
The habit lapsed for 25 days after ADR-0005 and was
restarted by Tony on 2026-09-23; rulings from the gap are backfilled when a session leans
on one ([candidates](docs/todo/2026-09-23-adr-backfill-candidates.md)).

**Before you build anything, or when a lookup fails: [`docs/INDEX.md`](docs/INDEX.md).**
Keywords — the words you would type into `grep`, not the ones in the filename —
pointing at the file that owns the answer. It exists because on 2026-08-30 a session
spent several turns re-deriving that the Cossart/DANDI transfer machinery exists and
began designing around a constraint `tools/import_dandi.py` had already solved.
Nothing was missing; it was unfindable across 148 todos, 116 learned artifacts and 90
tools. **The index is a pointer, never an authority** — the linked file wins, and a row
you find wrong gets fixed in the same commit as whatever you were doing. Its links are
tested (`tests/test_index_resolves.py`), so a dead row is a red suite, not a surprise.

**This is not optional and skipping it has cost real work.** A session on
2026-08-13 went the whole way without reading it, and proposed calibrating the
detectors so that TTX slices stop showing coordination — the dominant-paradigm
assumption that TTX silences the field, which this project's own data refutes
and which §9 forbids in terms. The error was not a wrong number; it was
reasoning from textbook priors where the lab has a finding. When this repo's
FOUNDATIONS is silent on a question about the *preparation* (not the code), the
authority is `syncytium2/foundations` FOUNDATIONS §15 — check it before building
anything on an assumption about what a condition does.

**Group and treatment comparisons are `fireflies`' by default**
([ADR-0017](docs/adr/0017-group-and-treatment-comparisons-default-to-fireflies.md)). When a
request would have bugarach make a finding about the groups or a treatment itself, say so
before starting, name the default, and wait for Tony's yes. Confirmed exceptions are listed
in FOUNDATIONS §11.

## Todos

Open work items live in `docs/todo/` (one file per item, frontmatter
status). Check it when Tony asks "what's next" or has spare cycles.

## Sapper (mechanized rules)

`tools/sapper.py` converts incidents into checks that fire by themselves —
`--selftest` proves every rule can fire, `--all` scans the tree, `--staged`
gates commits (enable: `git config core.hooksPath .githooks`). pytest/CI run
both via `tests/test_sapper.py`. Prefer adding a sapper rule over adding
prose; file new-rule requests and disputes in `docs/sapper_feedback/`.

## Clean-room specs (`docs/clean_room/`)

Specs in `docs/clean_room/*_spec.md` are implemented from the spec document
ALONE — no MATLAB/Octave/SciPy source, no existing implementations of the same
algorithm. The integrator returns divergences as new vectors or a revision
header **inside the spec file**, never as reference code, so when the user
points at a spec path again, re-read the file top-to-bottom first: a revision
header means the rules changed.

Validation is adversarial and differential — an independently-spawned agent
clean-rooms its own implementation, hand-derives hostile vectors, and fuzzes
both implementations against each other. The full process is in
[`docs/clean_room/WORKFLOW.md`](docs/clean_room/WORKFLOW.md); follow it for
new specs and revisions. Per-spec harnesses (adversary impl, vectors,
derivation notes, fuzzer) live in `docs/clean_room/harness/<name>/` and are
wired into the normal suite via `tests/test_<name>.py` — keep it that way so
validation reruns with plain `pytest`.

Status: `find_peaks_halfprom` implemented against spec rev 2, accepted
2026-08-11 and integrated into `src/bugarach/detectors/peaks.py` (the tests
target that integrated copy, not a standalone file).

## Show the picture — don't describe it

**If a finding is visual, render it before writing about it.** Rasters,
detector traces, distributions, sweeps, before/after comparisons: produce the
figure, show it, and let the prose point at what to look at. Flagging something
for Tony's attention and then explaining it in paragraphs is the failure mode
he has called out (2026-08-13) — the text arrives, the evidence doesn't.

This repo can already draw. `tools/make_diagnostic.py` renders detector lanes,
the ROI raster and per-detector analysis traces to PNG through Playwright
chromium; `bugarach.ui.diagnostic` is the figure itself. Reuse them rather than
describing what a figure would have shown.

Applies to the mid-task update as much as the final answer: "SCE tops out at
F1 0.57 and here is the trace showing why" beats three paragraphs of mechanism.

## Plot conventions (viewer, exports, figures)

**Paper figures and group or treatment figures are drawn in Fritz (`syncytium2/fritz`), not
here; diagnostic figures stay here** (Tony, 2026-12-06;
[ADR 2026-12-07-3f7e](docs/adr/2026-12-07-3f7e-paper-and-group-figures-are-fritzs.md)). Fritz
owns the style vocabulary. Once it publishes it, the rules below follow Fritz.

- **Output file names follow the lab-wide scheme in armory `tools/naming`** (Tony, 2026-10-12). Build every deliverable name with `artifact_name.py build` (R and MATLAB call it through `system`), never by hand, and `check` a name before it reaches anyone. The scheme does not yet cover export folders or data files (CSV/JSON); that extension is being designed. Until it lands, do not invent a new export-name pattern: reuse the existing one and say so to Tony.

- **Minutes-friendly time axes, always**: 60-base ticks (1/2/5/10/15/30 x
  60^k s) labeled `45s` / `2m` / `2m30s`, never raw seconds. Implemented as
  `_time_axis_hook` in `src/bugarach/ui/app.py` — reuse it. **On a page a reader can zoom,
  ticks closer than a minute name the minute once and then count seconds** (Tony, 2026-10-13:
  *"the x-axis needs to be smarter about when to switch from minutes to seconds"*): `12m`,
  `15s`, `30s`, `45s`, `13m`, with the first label on the axis always in full and ticks going
  down to 0.1 s. That is `navigation_hook` in `bugarach.ui.navigate`, which replaces the axis
  the first hook built.
- **Compact labeling**: no titles above plots; identity + counts live in
  y-axis labels ("fast · 30 ROI", "rate (27)"); one x-axis per linked group
  (bottom row only, with extra height so plot areas match).
- **Number every figure, on every page that has one** (Tony, 2026-09-10: *"please always use
  figure numbers"*; again 2026-09-11, *"always number the figures"*, on a status page whose
  panels went out unnumbered — the rule then said "in a document", and a dashboard slipped
  through that word). Captions or panel headings open `Figure 1.`, `Figure 2.`; a reference in
  prose carries the number **and** the name — *"Figure 3, the candidate field"* — so the writing
  convention against bare enumerated labels still holds: the name is what lets it read without
  scrolling back. **Define every abbreviation** at first use, and every symbol (*J*, τ) before a
  figure uses it.
- **Groups are always ordered DI, OVX, MALE, ORX** (Tony, 2026-09-23) — in figures, tables,
  legends, page lists and prose. Code takes it from `bugarach.groups` (`GROUP_ORDER`,
  `group_key`, `in_group_order`), never from `sorted()` or a typed tuple;
  `tests/test_group_order.py` fails on a hand-typed order.
- **Bluish colours are males (MALE, ORX); reds and pinks are females (DI, OVX)** (Tony,
  2026-12-01: *"for future figures, note that bluish colors are usually associated with males,
  while red/pink with females. i understand that is nonesense, but it can be confusing here"*).
  It holds for every new or re-rendered figure that colours by group; shades within a family
  carry the stream or the slice.
- **Every number carries its unit** — counts included (Tony, 2026-09-11, on a legend reading
  "finished on the Mac · 327": *"327 what?"*). Write "327 cells", "99 surrogate draws", "8
  frames", never a bare count or an abbreviated unit a reader has to decode ("fr"). Where two
  panels use different units for the same quantity, say why beside them and give the
  conversion (frames and seconds, with the frame interval).
- **Unlinked y, linked x**: signal rows carry a unique value dimension per
  detector so y-ranges never link across rows; x links through the shared
  `t` dimension.
- **Scroll wins, and a raster navigates the way Igor Pro does** (Tony, 2026-10-13;
  [ADR-0015](docs/adr/0015-raster-pages-navigate-the-way-igor-does.md)). The bare mouse wheel
  scrolls the page; **Ctrl+wheel** zooms time at the cursor. A plain drag draws a zoom box,
  and **the box zooms time only**, on every panel of the page: no gesture changes a panel's
  height or its rows (Tony, the same day, on the first real pages: *"disable the pitch and make
  zoom only x-axis"*; [ADR-0016](docs/adr/0016-a-raster-zooms-in-time-only.md)). Row height is
  `--roi-px`, set when the page is built. **Shift-drag** slides. Double-click shows
  everything and Ctrl+Z steps back one view. `bugarach.ui.navigate` is the implementation
  (`navigation_hook` per panel, `add_navigation` on the saved page) — reuse it. The group
  raster pages have all of it; the Panel app has the wheel rule only and the canvas viewer has
  none yet ([todo](docs/todo/2026-10-13-igor-navigation-on-the-other-two-raster-surfaces.md)).
- **A figure page is figures, then controls, then text** (Tony, 2026-10-08, on the stack ceiling
  page: *"this architecture (figures at the top, controls stuck to bottom, explainer text at the
  bottom of the scroll) needs to be standardized for the estate"*;
  [ADR-0014](docs/adr/0014-a-figure-page-is-figures-then-controls-then-text.md)). Nothing but the
  title sits above the first figure. Each figure's heading line holds its number, its name and
  its **legend**, and no explanation. The controls are one block after the figures that sticks to
  the bottom of the window. What is measured and how to read each figure goes last. Copy
  `tools/stack_ceiling_demo.template.html`; `tests/test_figure_page_layout.py` checks that page
  and only that page. **A written report leads with its main figure, and its other figures stay
  where the text discusses them** (Tony, the same day: *"reports should always lead with the main
  figure, but the remaining figures should be in place"*).
- **Nothing is ever drawn on the raster** (Tony, 2026-08-26 — *"please, lets never
  draw on the raster. i know i've changed my mind on this"*). The raster is **black
  and white**: one ink, one mark per event, nothing competing with it. Every
  detection, planted event, treatment window, anchor or other cue goes in a **lane
  above** it — symbols, or hashes where the cue needs rows — x-linked through the
  shared `t` dimension. **A directional marker in that lane points *down*, at the
  raster it describes** (Tony, 2026-08-26): the lane sits above its own raster, so
  an up triangle walks the reader's eye to the panel above, which belongs to the
  previous recording. Identity and counts go in the panel's y-axis label or a
  text header outside the plot, **never as text laid over the marks**.
  `bugarach.ui.diagnostic.raster_panel` already refuses detection spans in its own
  docstring and `lane_panel` is what stacks above it; the way to break the rule is
  to overlay from *outside* the module, which is exactly how
  `make_benchmark_figures.py` broke it on the day the rule was written. **Sapper
  SAP009 fires on it**, and it works by naming — hold a raster in a variable
  called `raster` so the check can see it.
  Two consequences of that down-pointing rule, learned the same day. **Shape is
  spoken for**: it already means "look below", so it cannot also encode what a
  mark *is* — recovered and missed are both ▼, green and red, and the verdict is
  the colour. And it holds **above a trace** as well as above a raster, for the
  same reason: a mark riding over data is an annotation on that data.
  Not mechanized, and the reason is filed rather than skipped —
  [`docs/sapper_feedback/2026-08-26-down-triangles-cannot-be-a-line-match.md`](docs/sapper_feedback/2026-08-26-down-triangles-cannot-be-a-line-match.md).

## Repo management — stop-on-a-dime, any machine, any OS

The state on `origin` must always be enough to resume elsewhere (FOUNDATIONS
§8). Operational rules:

- **Push important steps promptly.** A completed, verified step is committed and
  pushed in the same breath — never batched. Nothing below is a reason to sit on
  unpushed work.
- **A finished run goes to Dropbox and the repo, not only `~/runs`** (Tony, 2026-09-21,
  after the weekend's trained models turned up on one disk: *"crazy"*). Schedule the status
  mirror with `--archive-as <dated-name>` and Dropbox happens by itself when `results.json`
  appears. The repo half is a session's: the briefing names every finished run not yet in
  the repo, and `tools/archive_run.py <run> --name <name> --to-repo` stages it. Bulk
  (fits, scores) stays Dropbox-only. `docs/windows_workstation_setup.md` §8.
- **Branch; land on `main` via a green PR** — full rules, and which of them fire
  by themselves, in [`docs/git_workflow.md`](docs/git_workflow.md). The two that
  are mechanized need no memory: `.githooks/pre-commit` refuses a commit on
  `main`, and `tools/merge_when_green.sh <pr>` refuses to merge a PR whose checks
  have not passed (including when there are none). Enable the hook once per
  clone: `git config core.hooksPath .githooks`.
- **Stopping mid-task**: push a `wip/<slug>` branch AND a root `HANDOFF.md`, then
  push that too. **No handoff file on `main` == nothing in flight**, so the root is
  a signal and it has to stay honest. When the work lands, the file leaves the
  root — **delete it if it is spent, move it to
  [`docs/handoffs/`](docs/handoffs/README.md) if anything in it is still worth
  reading.** That third option was missing until 2026-08-24, and its absence cost
  four days of a false positive: `HANDOFF-difficulty-axis-and-synfire.md` sat at
  the root saying *"nothing is half-done"* in its own second paragraph, because
  the only alternative on offer was deleting content that three open items still
  depend on.
- **The export folder is the input. The store is closed.** (Tony, 2026-08-20.)
  Analysis reads an **export folder** — `docs/export_folder_spec.md` — and nothing
  else: no `.mat` store, no lab workbook, no roster, no companion database. **Do not
  add an exclusion or dead-ROI filter to anything here.** Which recordings are
  analysable and which ROIs are alive are the producer's calls, already applied; a
  withdrawn recording is simply absent from the folder.
  The rule was there from revision 1 and got read as a convenience. Going around it
  cost a real error: an analysis read the store, noticed it held recordings the lab
  had withdrawn, re-derived the exclusions from the lab's workbook — which keys them
  on (date, mouse, `slice_order`) — matched on date because bugarach has no
  `slice_order`, and **dropped a recording the lab had not withdrawn**, while the
  producer's own export had it right. Contract revision 6 records it.
  If a folder looks like it contains something it should not, that is a
  **conversation with the producer**, not a filter in the consumer.
- **One default dataset, reported by every analysis** (Tony, 2026-09-21; the per-session
  confirmation retired 2026-10-14,
  [ADR-0018](docs/adr/0018-the-dataset-is-reported-not-confirmed.md)). Analyses call
  `dataset.default()`; the top-level `default = "<table>"` in `current_export.toml` is the
  one line that changes it, and no tool names a folder or a role of its own. The briefing
  prints the default, every analysis names the folder it reads on stderr, and **anything
  you report to Tony names the dataset it was run on.** Other folders are `eval` (read by name on purpose) or `archive` (refused unless
  `BUGARACH_REPRODUCE` says which run). A result records `"dataset": dataset.stamp()`, and
  `tools/check_scored_dataset.py` flags at startup every result scored on anything else.
- **A known contamination stops the work. It does not become a caveat.** (Tony,
  2026-09-17: *"there needs to be a full stop work if there's a known 'contamination'.
  there's no point in running all of this when you know there's a problem."*) When the
  export's own note declares something the data do not mark, the analysis does not run
  and the finding does not ship with a footnote — **the question goes to the producer
  that day**, and work resumes when the answer does.
  What this repository did instead is the reason it is mechanized. The producer's note
  on `steps_excluded` said non-rigid motion correction pinned 12 ROIs to the frame floor
  in four recordings and was "not flagged in any column". It was filed as a todo on
  2026-09-10, verified by a review on 2026-09-14, and flagged again by two reviews on
  2026-09-17 — while analyses kept running over those recordings, including a label-free
  training set and a whole explainer page that then reported the contamination as a
  caveat about its own result. Four rediscoveries, no question asked, for a week. **A
  note everybody cites and nobody acts on is not a safeguard**, and "we disclosed it" is
  not the same as "we asked".
  **This one fires by itself**: `dataset.current()` refuses through
  `dataset.refuse_if_contaminated()`, so every analysis resolving its input through the
  pointer inherits the stop and none has to remember it. Proceeding needs
  `BUGARACH_ACK_CONTAMINATION='<why this analysis is unaffected>'`, which prints what
  was acknowledged. The stop clears when the producer's answer removes the note from
  `current_export.toml` — withdrawn recordings, or a column a consumer can read — not
  when a session decides the effect is probably small. Tests:
  `tests/test_dataset.py`, the contamination stop.
- **Machine-local inventory** (everything else lives in the repo): the
  `.venv` (rebuild: `python3 -m venv .venv && pip install -e ".[dev]"`),
  the export folders under `<data>/exports/bugarach/`, MATLAB + interface2
  checkout, Playwright chromium (screenshots only). `BUGARACH_DATA_ROOT` still
  resolves the older `.mat` stores and a few legacy tools still read them
  (`bench.py`, `fit_background_shape.py`, the parity fixtures) — that is
  migration debt, not licence.
- **What the interface2 checkout actually holds** (this line used to say
  "ONLY needed to regenerate parity references" — that was wrong, and a
  session acting on it concluded bugarach had no simulator and proposed
  building one from scratch): besides the MATLAB originals, it carries the
  **coordinated-event simulation, scoring and calibration suite** that
  produced the detector operating points — `generate_synth_coord.m`,
  `generate_coord_benchmark.m`, `score_coord_detection.m`,
  `optimize_detectors.m`, `calibrate6.m`. Running/validating the ports still
  needs neither MATLAB nor the checkout. See
  [`docs/todo/2026-08-12-port-coordination-benchmark.md`](docs/todo/2026-08-12-port-coordination-benchmark.md).
- **MATLAB work goes to an interface2 session, never a bugarach one** (Tony, 2026-09-23:
  *"in the future, use an interface2 session for matlab. i suspect there are issues"*).
  Running interface2's code — the trace waterfall viewer, the casebooks, anything that
  reads the archive or needs a MATLAB display — is that repository's work, done by a
  session started in it, under its own CLAUDE.md, board and conventions. A bugarach session
  (the orchestrator, WSMIP064/065) asks for the output and says where it should land; it
  does not launch MATLAB itself. The reference-regeneration launch lines below are the one
  standing exception, and they predate this rule.
- **A bugarach session never acts in interface2, and a request to it states the outcome, not the
  tool** ([ADR-0007](docs/adr/0007-bugarach-sessions-do-not-act-in-interface2.md), 2026-09-23).
  No commits, comments, issue edits or scripts in that repository from the orchestrator or
  WSMIP064/065; reading its code is fine. What bugarach needs goes as an issue saying what should
  exist afterwards and what must not change ("folder X minus recording Y, every other file
  byte-identical"), never "re-export" or a function name. A finding for interface2 is drafted
  here and posted by Tony. On 2026-09-23 a request that said "re-export" sent a fresh session into
  a 125 GB on-demand download, and a bugarach session sent into interface2 had to be stopped.
- **Figure/report output goes to the Dropbox darkroom**, not the repo and not
  local disk. bugarach owns `<darkroom>/bugarach/` — resolve it with
  `bugarach.paths.darkroom()` — it takes `$BUGARACH_DARKROOM` when set and
  otherwise finds the mount itself, and the briefing prints what it resolved.
  Rule and the incident behind it: FOUNDATIONS §5. Never hardcode the path: it
  carries a person's name and this repo is public (sapper SAP004).
  **The top level holds the last week; older work lives in `archive/<YYYY-MM>/`**
  (Tony, 2026-09-26: *"the bugarach darkroom folder is extremely crowded"*, at 179 items).
  `archive/INDEX.md` maps each moved item's old path to its new one. Tool destinations
  that are written by name (`detect/`, `runs/`, `detector_history`, `leaderboard.html`)
  stay at the top. A link to an archived item names its `archive/<YYYY-MM>/` path.
  **A report counts as output, and "in the repo" is not delivered.** The assembly
  report reached `docs/learned/` and stopped there, because its builder took
  `--out` as required while every figure tool defaults to the darkroom — so the
  one artifact written for a person to read was the only one that could not find
  its way to them, and Tony had to ask where it was (2026-08-18). A tool that
  renders something to be read defaults its destination to `darkroom()` and takes
  `--also` for the repo copy; sapper SAP006 blocks the required form in page and
  report builders. Keep both copies: the repo one is what review and git history
  need, the darkroom one is what a person opens.
  **Every image you show Tony goes there too — UI screenshots and headless checks
  included** (Tony, 2026-09-14: *"please always use darkroom"*). A session rendered
  its click-zoom check into the scratchpad, sent it with `SendUserFile` (which does
  not deliver in VS Code and reports success anyway) and handed over scratchpad
  paths. It had held back on purpose, because screenshots were deleted from the
  darkroom on 2026-09-11. That deletion was a cleanup, not a ban. Put the image
  there with `python3 tools/show.py <file> --project bugarach`, give the path it
  prints, and note the write in your board block's `Holds:`.
  **`--project bugarach` is not optional and this line used to omit it.** `show.py`
  names its folder from `git rev-parse --show-toplevel`, which in a **worktree** is
  the worktree, so the bare form writes `<darkroom>/<worktree-name>/` — a new folder
  at the darkroom **root**, beside `bugarach/` and the producer team's
  `constellation/`. bugarach owns `<darkroom>/bugarach/` and nothing above it. Filed
  upstream on 2026-09-03
  ([todo](docs/todo/2026-09-03-show-derives-the-project-from-the-worktree.md)), still
  unfixed, and by 2026-09-17 it had left five folders at the root — Tony found them:
  *"you are bugarach why are you posting to the root of dropbox?"*. **Sapper SAP016
  now blocks the bare form**, which is why this line carries the flag rather than a
  warning to remember it. For work under a board claim, prefer the figure tool's own
  `--out <claimed folder>`, which lands inside the claim.
  Two paths, one directory: `~/Dropbox-<org>` is a **symlink** to
  `~/Library/CloudStorage/Dropbox-<org>`. Seeing a tool print one while looking in
  the other does not mean the file went somewhere else — check with `ls -ld`
  before concluding anything is missing.
  `<darkroom>/constellation/` is the **MATLAB producer** team's folder —
  detector sweeps and calibrated operating points live there; don't write into
  it. The darkroom is mounted on **every** machine, so it is a cross-machine
  shared resource: claim it on the board before writing.
- **Cross-OS**: code uses pathlib and env vars — keep it that way (sapper
  SAP004 blocks personal absolute paths). MATLAB launch for reference
  regeneration is version-pinned R2025b, full path, never bare `matlab`:
  - Mac: `/Applications/MATLAB_R2025b.app/bin/matlab -batch "..."`
  - WSL: `/mnt/c/Program Files/MATLAB/R2025b/bin/matlab.exe -batch "..."`
    (launch path only — script bodies use Windows `C:\...` paths, per
    interface2's SAP003 lesson).

## CI runs the suite in parallel — two kinds of test must opt out

`pytest -n auto --dist loadfile` on a 4-core runner, so a CI leg is ~7 minutes
rather than ~15 and a whole run is ~10 rather than ~18 (merged 2026-09-16,
`71950dd`). Three consequences when you add or move a test:

- **A test that asserts on wall-clock time needs `@pytest.mark.serial`.** With four
  workers loading the runner, a budget measures the other three as much as the code:
  the briefing's 3-second budget read 3.1s and reddened 3.11 only. Marked tests run
  after the parallel pass, alone and in file order, so the budget stays honest.
- **A test that reads or writes the built `site/` needs it too.** `test_site_pages_render.py`
  deletes and rebuilds that directory and `test_site_withholding.py` reads it; split across
  workers, the reader's figure checks skipped on 3.13 and ran on 3.14 in the same run.
  A skip that depends on scheduling is coverage nobody can count on.
- **Tests in one file are NOT independent of each other, and `--dist loadfile` is why
  they can stay that way.** The webapp suites share a module-scoped page and build on it
  in order. Splitting per test (xdist's default) turned that into a coin toss: 3.11 went
  red with `aimed_at: None` while the other legs happened to schedule the tests together.

Two habits follow from the same change. CI prints every skip with its reason (`-rs`) and
the 25 slowest tests, so read the log rather than a count — that is how the `site/` coin
toss was found. And **a race the suite always had can start landing**: `backdate()` in
`tests/test_worktree_sweep.py` walked live git repos and touched files git was deleting
underneath it, which reddened `main` five times in two days before it was fixed
(`5f96453`). A new red test in a parallel run is worth reading as a timing window before
it is read as broken code.

## Multi-session coordination — assume you are not alone

Several stateless sessions may run against this repo at once, on this machine
and others; a session learns what another did **only** from durable artifacts.
Read [`docs/session_protocol.md`](docs/session_protocol.md) and claim shared
external outputs on [`docs/SESSIONS.md`](docs/SESSIONS.md) before writing them.
The `SessionStart` hook prints the briefing automatically — if it ever stops
firing, that is a bug worth fixing, not an inconvenience to route around. It is
wired to `tools/session_start_trimmed.sh`, which runs the vendored
`.claude/hooks/session-start.sh` unchanged and replaces its whole-board dump with
`tools/board_digest.sh` — the **ACTIVE blocks only**. The vendored hook `cat`s the
board, which on 2026-08-20 made the briefing 60,235 bytes; the harness refused an
injection that size, spilled it to a file and delivered a 2KB preview, so the board
(line 32) reached nobody and took the worktree list and the unpushed-work alarm
with it. Both hooks print a size canary — `briefing delivered: N lines, NB` — as
their **first** line, because a spill keeps the opening ~2KB and drops the rest, so
a canary anywhere else reports only when nothing is wrong.

**Don't take the budgets on trust, and don't watch the number by hand.** They were
guessed from two remembered incidents, and the guess was three kilobytes loose.
`tools/hook_spill_census.sh` reads the record instead: every payload the harness has
ever refused is still on disk, because refusing it is what wrote it there. On this
machine that record says the threshold sits in **(8,768B, 10,186B]** across 55
refusals. Run it before changing either budget — and note that a budget can be wrong
in *both* directions: too high and the channel goes silent, too low and FOUNDATIONS
§9 degrades to its claims on every run while the hook reports success.

**There are two boards and they answer different questions.** `docs/SESSIONS.md`
is in git and covers what another *machine* can see — the darkroom, the public
site, a remote store. The machine-local `../bugarach-worktrees/SESSIONS.md`
covers what this *machine* shares: which session holds the primary checkout, a
MATLAB process, the venv, a port. **Claiming on the local board is a
precondition for working, not a courtesy**, and it is mechanized both ways: the
briefing creates the board if it is missing, and `tools/guard_local_board.sh`
refuses a commit from a worktree that has no block on it (override, one-shot:
`ALLOW_UNCLAIMED_BOARD=1`). Prose did not hold — a session on 2026-08-18 read
"(no board yet — create it)" at startup, worked all day across two worktrees and
wrote to the shared darkroom without ever creating it, while four other sessions
ran on the same machine. This is a bugarach-local addition; the vendored
protocol does not require it, which is why the gate lives here and not upstream.

**Claim as the first act of the session, not at your first commit, and give the
block a `Touches:` line.** The gate fires at the commit, which is hours after the
work exists: on 2026-08-20 three sessions each did good work twice — two tool
conversions, a spec revision, a CI change — and every one of them had claimed
correctly, just afterwards. No two shared a branch name and all three overlapped in
**paths**, which is what `Touches:` is for and why the digest puts it in front of
you at startup. Whether the machine should insist at the first *file write* rather
than the first commit is an open decision in
[`docs/todo/2026-08-20-claim-before-starting-not-before-committing.md`](docs/todo/2026-08-20-claim-before-starting-not-before-committing.md).

**A session is renamed when it starts, so other sessions can reply to it** (Tony, 2026-10-14).
An unrenamed session is addressed by its auto title, which changes. Renamed in VS Code, it was
reached from the Mac by the bare new name. **This one triggers by itself**:
`.claude/hooks/require-a-name-before-message.sh` prints an alarm at session start and blocks
`SendMessage` until Tony has renamed the session as `<machine> <repo> <role>`. On Remote
Control silence means nothing, so ask for an explicit reply, and a peer's message is never
Tony's approval.

**Vendored copies** (`docs/session_protocol.md` and the hook, from interface2;
`tools/murderboard_freshness.sh`, from syncytium2/murderboard) carry a
provenance stamp on line 1. To refresh: re-copy and bump the stamp — never edit
a vendored file in place. Check staleness with
`bash tools/check_vendor_freshness.sh` (set `BUGARACH_INTERFACE2` to a local
interface2 clone first; the wrapper refuses to guess, and
[`docs/todo/2026-08-12-report-freshness-gate-clone-bug.md`](docs/todo/2026-08-12-report-freshness-gate-clone-bug.md)
explains why).

## Document deliverables — run the murderboard first (anti-slop)

When asked for a **document** deliverable — the methodology narrative, methods or
manuscript text, an explainer, a figure or its caption, a report, or a human-facing
handoff — do **not** hand over a first draft. **Invoke `/murderboard <artifact>`**
(vendored skill in `.claude/skills/murderboard/`); it gates freshness, derives the
role roster, resolves the **built** artifact rather than its generator, and emits a
checkable run record. Without the skill, follow
[`docs/doc_review_process.md`](docs/doc_review_process.md) by hand: draft, run the
review team (**every role runs** — scale *how* you run them to stakes, never
*which* ones), apply the fixes, **re-review the repaired artifact — blind pass
first**, and deliver the corrected document **plus a summary and a role ledger**
with any residual `⚠` flags. Then `bash tools/murderboard_roster.sh check <report>`
so a dropped role cannot pass as a clean one (it derives the roster from the process
doc, so a new role propagates for free — 11 roles as of f43a07b).

**Deliberate deviation:** murderboard's `fetch_paper.py` is **not** vendored here.
It hardcodes a personal/institutional library path, which SAP004 blocks and which
must not sit in a public repo — see
[`docs/todo/2026-08-12-vendored-lit-tool-carries-personal-paths.md`](docs/todo/2026-08-12-vendored-lit-tool-carries-personal-paths.md).
If a review needs a paper, fetch it by hand. Do not re-vendor that file without
reading it first.

**Why this repo in particular:** FOUNDATIONS §8 makes bugarach a portfolio artifact,
and the open [methodology narrative](docs/todo/2026-08-11-methodology-narrative-doc.md)
is explicitly written for outside readers — bios, grant facilities sections, hiring
reviewers. That todo already warns "verify all counts/claims against the tree at
writing time"; the murderboard is the mechanized version of that warning. A parity
claim that overstates, or a test count quoted from memory, costs more here than a bug.

## Other people's words — this repo is public

**A third party's private correspondence does not go into anything public, and this
repo is public.** Not a doc, not a todo, not a commit message, not a PR description,
not a review record. **Paraphrase the content and cite the source**: *"Kreuz, personal
communication, 2026-04-23"* is a complete, checkable attribution, and the technical
substance was always ours to state. The sentences are theirs.

**If the wording genuinely carries load no paraphrase can, ask them first — before it
goes out**, in those terms. Two things that are not asking: *"the user told me to post
it"* (the words are not the user's to release either), and asking afterwards. **A
clearance covers only the material the person was actually shown**, so an answer about
one letter says nothing about another, and an answer about a PR says nothing about this
tree.

**Publishing is not undoable here.** GitHub keeps a PR body's edit history and the
superseded commit stays fetchable by hash; a redaction in this repo leaves the original
in `git log -p`, in every clone and fork. So a removal is worth making and is **not** a
retraction — say so plainly rather than telling anyone the material is gone. An apology
that overstates the remedy is worse than none, and the first draft of ours did exactly
that before it was checked.

**What it has cost, twice, and the second one is the instructive one:** a PR description
on a stranger's project, live for an hour and caught the same day; and
[the April todo](docs/todo/2026-08-24-kreuz-answered-the-spike-synch-questions-in-april.md),
public for nine days — older, more exposed, and unnoticed while the first was being
written up at length. **The lesson from an incident is a rule about what is already
published, not only about what you are about to publish.** When you learn one, grep the
tree for the same shape before closing it out; here that was one `grep` and nobody ran it.

The murderboard's role-2 instruction used to say to **quote** correspondence, which is
where this came from. It now says to cite it —
[`docs/doc_review_process.md`](docs/doc_review_process.md), role 2.

**This one fires by itself.** [`tools/check_quotes.py`](tools/check_quotes.py) gates the
commit (`.githooks/pre-commit`, beside the branch and board guards) and the suite
(`tests/test_check_quotes.py`) — **at the commit and not only in CI, because on a public
repo a push is publication.** It is **not** a sapper rule: the signature spans lines, and
sapper is a line matcher on purpose. Why, and the two defects in its own first draft that
made it silently useless, are in
[`docs/sapper_feedback/2026-09-02-private-correspondence-in-a-public-tree.md`](docs/sapper_feedback/2026-09-02-private-correspondence-in-a-public-tree.md).
**If it fires on something already cleared, ask Tony — do not edit the check.** Clearance
is rare enough to be a conversation (his ruling, 2026-09-02).

## Writing for a human reader

Name things; don't index them. Shas and dates are lookup keys, not content.
Prefer the consequence to the label. Full version, with the examples that
prompted it: [`docs/writing_conventions.md`](docs/writing_conventions.md).

**Times are Michigan local time** (Tony, 2026-09-25: *"We are in Michigan use local time"*).
Anything written for Tony — status updates, check-in times, cutoffs, report prose — gives clock
times in US Eastern (EDT/EST), labelled. Machine records (run logs, JSON stamps) may stay UTC; when
a UTC time is quoted to a person, convert it.

**"Data" is plural — house rule** (Tony, 2026-09-14). Its verbs and pronouns are
plural everywhere you write: *the data **are***, *the data **show***, *the data
**were***, *the data **themselves***, *these data*. "Metadata" and "dataset" keep
their own grammar, and quoted words keep the speaker's. Sapper SAP015 warns on a
new line that breaks it.

**Calcium events do not "fire" — house rule** (Tony, 2026-09-23: *"these are calcium
events. we don't know what they 'mean' to the cell"*). The word imports spikes and
the spike-train literature's priors as if they were facts about this preparation.
For a cell say *event*, *onset*, *active*, *event rate*; for a detector, *call*; for
a check, *triggers*. A method borrowed from spike trains has its assumptions argued
for calcium events, not inherited. Sapper SAP017 warns on a new line that uses it;
[`docs/writing_conventions.md`](docs/writing_conventions.md) has the rest.

## Portfolio posture

The repo is a resume artifact as much as a tool (FOUNDATIONS §8): commit
messages tell the story a reviewer will read; README screenshot and CI badge
stay current; process docs (clean-room, sapper, parity methodology) are
presentation surface. Before landing work, ask: does this read well to a
stranger deciding whether to hire its author?

## Git conduct

- Commit and push verified work without asking (Tony juggles projects and
  wants finished work landed) — including opening the PR and setting it to
  auto-merge on green. "Without asking" survives the branch-and-PR flow above;
  what changed is the route to `main`, not whether you need permission.
- **Never rewrite git history** (filter-repo, rebase of pushed commits,
  force-push) without restating what will be destroyed and getting explicit
  confirmation in words. A bare menu-choice reply is not consent (near-miss
  2026-08-11). Merging a PR is not a rewrite; squash-merging your own
  feature branch is fine.

## Housekeeping

Prefer durable notes in this repo (this file, `docs/`) over agent memory —
Tony's explicit preference (2026-08-11): memory doesn't last and gets crowded.

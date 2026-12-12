# The whole history, read on 2026-12-08: what was built, what was reversed, what is at risk of being lost

**Use this page when** you are about to start work toward a goal and want to know whether it was
tried before, what happened to it, and what keeps going wrong. **Read on** `main` at `b2df8467`
(PRs #1 to #983, 955 first-parent commits), all 98 remote branches, all 30 open PRs, 291 todos, 58
run folders, 36 ADRs and every goal page. Tony, 2026-12-08: *"make sure our previous efforts aren't
lost … anticipate the issues that derailed us in previous dev rounds"*.

> Working material, not murderboarded. Read-only: nothing was moved, closed or deleted. Where a
> line says "inferred", nobody checked it file by file. [`history.md`](../history.md) records
> the moments that changed how the project works. This page sits beside it, and history.md
> itself was last edited on 2026-08-28.

## 1. The shape: three starts, and the third is the first one on valid data

| # | dates | what the work tried to establish | how it ended |
|---|---|---|---|
| 1 | Aug 10 to 24 | port the MATLAB detectors with parity; build a synthetic coordination bench; first learned detector | **RESET**, 08-24: no autonomous assessor, no ground truth on real recordings ([`RESET.md`](../RESET.md)); parity is the inheritance, not the product (ADR-0003) |
| 2 | Aug 25 to Oct 28 | bake-offs, a measured background, learned against coded detectors tuned head to head, slow and combined streams, per-window floors (ADR-0008 to 0010), realistic spacing, stack, raster pages, then "synthetic validation first" (ADR-0019, 0021) | the default folder **stopped** on 10-05 (pinning census); then no merges from 10-28 to 11-11 |
| 3 | Nov 11 to now | re-ground on the tracked DI/MALE cohorts: one route (ADR-0020), producer ships combined (ADR-0023), gaps, then the revised study | the September bench ruled **stale** (ADR 43ba, 11-13); the shipped bench and settings **refused** (ADR c7e4, 12-01); **"nothing is validated"** (FOUNDATIONS §0, 12-02); the export re-issued five times in 8 days (r1 to r5) |

About 90 % of the commits landed before October. The present round is, in effect, phase 2 run
again (stage 1, bench, then search) on the first export Tony treats as valid. That is the
right reading of the reversal, and it has a consequence: **almost every result in the repo
was produced on data or a bench that is now history**. Of the 58 run folders, three use r5
(`2026-12-07-stage1-r5`, `2026-12-08-stage1-r5-3x`, `2026-12-08-coverage-r5`), plus the 5x
stage 1 in PR #984.

No commit was ever reverted with `git revert`. Every reversal went forward, through a new
ADR, a withdrawal note or an archive mark. That keeps the record whole. The drawback is that
the old position stays on every page nobody went back to (section 3).

## 2. What survives the reversal, and what is history

**Survives, and is the asset:** the toolchain and the rules.
- The export contract (revision 13) and `bugarach check`.
- `dataset.current()`, `stamp()` and the contamination stop.
- The detector ports and the clean-room `find_peaks`.
- The generator, the bench-set machinery and the scorers.
- Stage-1 tools: rates, intervals, jitter correlogram, `remeasure_bench`.
- The per-window event floor code (`event_floor.py`) and the gap splicing on the real clock.
- The raster pages with Igor navigation.
- Sapper, the board guards, `check_milestones`, `check_quotes`, the murderboard.
- The ADR series, so far as later ADRs have not superseded it.

The preparation facts in FOUNDATIONS §9 (what TTX and senktide do) are lab findings and still
hold.

**History (development material, FOUNDATIONS §0 and ADR c7e4):**
- every bench constant;
- every operating point and search;
- every bake-off and every learned-model score;
- every September and November run.

None of it may be quoted as a result. It still matters as **method**: which question each run
asked, and how it failed.

**Needs re-measuring on r5, in this order** (after the gap todo
[`2026-12-06-gaps-outside-the-detection-route`](../todo/2026-12-06-gaps-outside-the-detection-route.md)
and Tony's raster review):
1. the bench values, written in the way ADR 1063 sets out (twins and sweeps);
2. the event-floor calibration (ADR-0008, measured only on the 66 recordings of September);
3. co-modulation and the cross-stream comparisons (`2026-09-23-comodulation-three-streams`,
   `2026-09-24-cross-stream-3x3`), which have no r5 counterpart;
4. then the detector searches, which replace `2026-09-25-final-parameters`. That page is cited
   by 40 files.

The September jitter and rates split by group are fireflies' to redo, not ours (ADR-0017).

## 3. At risk of being lost

**Work that exists only on a branch** (its files are absent from `main`). Nothing protects
these from a branch cleanup.

| branch | PR | what only it holds |
|---|---|---|
| `tune-bench-comparison` (+ `replicate-run`, `tune-learned-vs-coact`, `tune-wider-reference-grid`) | #642 closed | the run records of the tuned learned against coded comparison, about 360 files (`tuned_vs_coact/gate1`, `shakedown_home_spec`); the tooling landed (#828, #829), the runs did not |
| `eval-field-size-candidates` | #596 open | the field-size candidate runs and the chorus diagnosis tools |
| `one-function-bench`, `calib/calibrated-inputs` | #848, #851 open | ADR-0012 (declined) and its Tables 1 and 2: bench inputs extracted by count-sliding from 66 recordings |
| `precursors-of-coordinated-events` | #922 open | the precursors run (21 files); nothing on `main` mentions it |
| `synth/dissertation-chapter-aim0` | #919 open | the Chapter 1 draft and its three-round murderboard |
| `synth/chapter-2-design` | #934 open | `objective.py`, `negatives.py`, the scoring-objective spec, ten proposed rulings, nine prior-art reports; nothing on `main` links it |
| `detector-review-doc` | #587 open | three rounds of the detector review and a clean-room harness |
| `coordination-share-explainer` | #894 open | the explainer and its three reviews |
| `claude/hebbian-learning-detector-no4cmw` | none | a Hebbian coupling detector review |
| `claude/determined-fermi-55zibt` | none | `docs/methods/gap_handling.md`, the estate's gap-handling method: recent (12-06), on the current work, no PR |

Count calibration and floor sensitivity (#853, #854, #856) and the draft of ADR-0013 (#855) are
open too.

**Work on `main` that nothing points to.** 28 run folders have no link from INDEX, MILESTONES, a
goal page or the route. They include both r5 stage-1 runs, the December 1 runs, and the September
full searches and learned runs. `2026-09-18-quick-replicate1` has no README at all. About 90 of the
top-level `docs/learned/` pages have no INDEX row; all but one are reached from a todo or a handoff.

**A finished measurement never delivered.**
[`HANDOFF-slow-comodulation-on-the-de-pinned-export.md`](../../HANDOFF-slow-comodulation-on-the-de-pinned-export.md)
says *"the measurement is done and the page is not"*.

## 4. Where the record has drifted from what was decided

The reversal was recorded in ADRs and not carried back into the pages a session reads first.
ADR 43ba (September bench stale) is cited **nowhere** in FOUNDATIONS, MILESTONES, the route
page or any goal page. These pages say something no longer true:

- **FOUNDATIONS §0** and the **MILESTONES** header name `apv-cnqx-then-gz_4x_20261130` as the
  one valid dataset. That export was stopped on 12-02; the default is r5. §9 gives the difficulty
  ranges of the archived 66-recording folder. §1 still frames the ports as stand-ins for MATLAB
  (against ADR-0003 and 0021), and §8 says "a MacBook Pro".
- **MILESTONES "Open"** opens with "the default folder is STOPPED". That was the pinning census
  of October, about a folder that is no longer the default. The PySpike row says "the PR has not
  been filed"; it was filed on 2026-09-01 (PySpike #89).
- **The route page**
  ([`stream-readiness.md`](../pipelines/stream-readiness.md)):
  - Stage 0 says the default has been stopped since 10-05.
  - Stage 1 still has `remeasure_bench` transcribe into `bench.py`, which ADR 43ba forbids.
- **The coded-detector goal page** carries every September number with no stale banner, and
  lists as "not on main" two things that are.
- **The combined-stream page** says in one place that bugarach builds combined, and lists as
  open questions it answers at the top. The detector-review page also says bugarach builds
  combined.
- **ADR 4493's consequence** (a combined twin is the fast twin plus the slow twin) was declined
  by ADR 1063 decision 9, and 4493 has no pointer note saying so.
- **ADR-0013**'s status line says five open points. Four remain: point 5 was answered by ADR e860.
- **ADR-0020 decision 3** ranks work by readiness for the senktide/TTX export. Tony moved the goal
  to the APV+CNQX-then-GZ cohort on 12-06, and no ADR records it.
- **Four root `HANDOFF-*.md` files** (2026-09-26 to 10-08) signal work in flight under CLAUDE.md's
  own rule, 2 months after their premise was overtaken.
- **The ruling queue** (`decisions_pending.md`) and the unsupervised goal page were last touched
  on 2026-09-26.
- **Todos:** 226 are still live; 214 have not been touched in 30 days, and 61 name an archived
  dataset. Some are done and still open: the per-window event floor landed on 09-23, and PR #642
  was closed.

## 5. What derailed us, as classes, and what each predicts now

| class | times | the guard, and has it held | still unguarded | what it predicts for twins and sweeps | the check |
|---|---|---|---|---|---|
| **A. The data change under finished work** | 12 defaults, 4 stops (09-17, 10-05, 12-02, 12-03) | the contamination stop has held every time since 09-17; results carry `dataset.stamp()` | stale marking is by hand; the September run folders carry no stale mark; whether the events Tony ruled real survive a re-export is checked by nobody | a sixth generation: 5x arrived today as a new build, and r5's 431 moved 212 to 248 rows | the twin builder refuses inputs whose stamps differ across 3x, 4x and 5x; a tool for [`events ruled real must survive`](../todo/2026-12-04-events-ruled-real-must-survive-the-re-export.md) |
| **B. A measurement restated as a decision** | K=12, the September setting proposals, "shipped" read as validated (#964) | `check_milestones` for MILESTONES rows | ADR consequences, run READMEs, handoffs | the open choices settled quietly while building: which participation instrument, the pooled shape for flat-fit twins, the single or per-group setting, the 0.10 margin | a twin record lists every pooled or fallback choice; a ⚠ evidence row in MILESTONES for each open choice |
| **C. A bench that does not match the data, or checks itself** | flat background (08-28), jitter 3.4x loose (09-22), circular bench (10-07), stale benches (11-13, 12-01) | stage 1 re-measures, and `remeasure_bench` exits 1 on a disagreement | realism is judged after a search, not before; the gap in coordination excess between simulation and recording is not traced (ADR 1063, Context 2) | twins fitted to shapes the instrument cannot see: 5 or 6 of 14 slow recordings flat at 60 s; one recording sets the fast 300 s span from four bins; the two participation instruments disagree twofold | stage 3's round trip on every feature at every sweep level, and Review A per twin, before any search |
| **D. Textbook priors over the lab's findings** | TTX "silences the field" (08-13, reversed 08-14) | prose, SAP017 | not mechanized | low on a baseline-only round | none needed now |
| **E. Numbers from probes or memory** | invented citation IDs (09-10), probe for production (09-12), the cost claim (09-22), the chorus determinism (09-19) | the murderboard, when it runs | working material is not murderboarded | a cost claim for twin searches (now twins × seeds × 7 levels × whole and per-group) | time one twin search and record it before any cost is quoted |
| **F. Scope found after the build** | combined merge (ADR-0023), exclusion filter, acting in interface2 (ADR-0007), group comparisons (ADR-0017), paper figures (ADR 3f7e) | each became a rule after its incident | the next boundary | the per-group searches and their cross-scores produce DI and MALE numbers side by side; combined must stay blind to the stream an onset came from (decision 9), while the loader keeps `source_stream` | a test that generator, search and scorer take no group and that twin specs hold none; a test that the combined twin path never reads the stream label |
| **G. Rulings live where the next session does not look** | RESET unlanded 4 days with 27 citations; ADR habit lapsed twice; 30 open PRs, several holding proposed rulings | INDEX, goal pages, ADRs | the pages in section 4 | the twin ADR is accepted, and the route page still describes the stage-1 transcription it forbids | update FOUNDATIONS §0, MILESTONES and the route page in the same PR as the twin builder |
| **H. Parallel sessions** | three sessions on one path set (08-20), stale handoffs | board gate at the commit | claiming at the start is still an open decision | the explainer session's fifth feature (shared slow change) and the twin builder both touch `measure_coverage.py` and stage 1 | a `Touches:` line before either starts; the fifth feature lands as its own column and ADR |

Classes A and C together cost the most: every score built before December is history, and the
cause each time was a result that stayed tied to an input after the input changed.

## 6. Proposed actions, in order

Nothing here has been done. Items 1 and 2 are cheap and reversible; the rest touch canonical
pages and want Tony's yes.

1. **Preserve the branch-only work**: a `preserve/<branch>` tag on each branch in section 3's
   table, pushed, so a branch cleanup cannot lose it. Open a PR for `claude/determined-fermi-55zibt`
   (gap handling), since it bears on the current gap todo.
2. **Mark the September runs stale**: one `STALE.md` per September run folder, matching the
   November and December ones, and an INDEX row pointing at the r5 runs and at this page.
3. **Bring the canonical pages up to the decisions**: FOUNDATIONS §0, §1, §8, §9 pointer;
   MILESTONES header and Open table; the route page's stage 0 and 1; a stale banner on the coded
   and learned pages; the pointer notes on ADR 4493 and 0013; an ADR recording that the 12-06
   cohort goal replaces ADR-0020 decision 3.
4. **Clear the false in-flight signals**: move the four root handoffs to `docs/handoffs/`, after
   the slow co-modulation page is either finished on r5 or filed as a todo.
5. **Triage the todos**: close the ones overtaken (section 4), mark the 61 on archived data as
   history, and keep the five recent ones that block the cohort.
6. **Build the checks in section 5** into the twin builder as it is written, not after.

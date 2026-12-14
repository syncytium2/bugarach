# FOUNDATIONS

> **Canonical source of truth for this project.**
> Read this file at the start of every session — human, Claude (chat), and
> Claude Code alike. If anything in a conversation contradicts this file, this
> file wins until it is deliberately edited.
> (Repo-local for now; align with the `syncytium2/foundations` global/local
> factoring when that pass lands.)

---

## 0. Where the work stands: nothing is validated yet

**Read this before any number, setting or detector name elsewhere in the repository.**
(Tony, 2026-12-02: *"our work has not yet begun. there are no "shipped" settings or bench or
detectors. everything is in dev and we don't know anything yet"*.)

- **One valid dataset exists**: the tracked APV+CNQX then gabazine study, 7 DI and 7 MALE
  slices. Its current export is **r5 labelled by viewer id**: `apv-cnqx-then-gz_4x_20261209_v2`,
  the default since 2026-12-10, with its siblings at the other two thresholds,
  `apv-cnqx-then-gz_3x_20261209_v2` and `apv-cnqx-then-gz_5x_20261209_v2`, read by name. It
  differs from r5's first folders (`_20261207_v2`) only in 20261023_452, whose ROIs had been
  labelled by store position and now carry the viewer's ids and cell set
  ([`current_export.toml`](../current_export.toml)). It is the study's fourth export in a week:
  the 2026-11-30 export was withdrawn on 2026-12-02 when the producer corrected its dF/F0 (#965),
  the 2026-12-02 re-export was stopped on 2026-12-03 for artifacts that persisted (#967), and the
  gapped r4 export (`_20261205_v2`) was the default for one day before r5 replaced it on
  2026-12-07. Every earlier lab folder is archived, the September senktide/TTX folder among them
  ([ADR 2026-11-13-43ba](adr/2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md):
  the old data are replaced and never read again).
- **It has been through stage 1 of the pipeline, and the coverage report, and nothing more**:
  baseline characterization per stream
  ([`docs/pipelines/stream-readiness.md`](pipelines/stream-readiness.md)) at 4x on 2026-12-07
  and at 3x and 5x on 2026-12-08 (`docs/learned/runs/2026-12-07-stage1-r5/`,
  `2026-12-08-stage1-r5-3x/`, `2026-12-08-stage1-r5-5x/`); then the coverage report of
  [ADR 2026-11-24-1063](adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)
  decision 5, which places every recording on every feature a bench plants, at all three
  thresholds (`docs/learned/runs/2026-12-08-coverage-r5/`). No detector has been tuned on it, no
  bench (twins or sweeps) has been built from it, and no call on it is a result.
- **Every bench, detector setting and learned model in the tree predates it.** They are
  development material and may serve as a starting point. None of them is released,
  adopted or validated, and none is *shipped*: where a doc, ADR or tool says "shipped
  bench" or "shipped settings", read "the old, unvalidated defaults"
  ([ADR 2026-12-01-c7e4](adr/2026-12-01-c7e4-the-shipped-bench-and-its-settings-are-stale.md):
  *"there are no settings because we just received the first valid tracked data set"*). The
  September bench they were tuned on is stale and is not re-measured
  ([ADR 2026-11-13-43ba](adr/2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md)),
  and detection at those settings is refused (ADR 2026-12-01-c7e4).
- **So a question of the form "keep or replace the current settings" does not arise yet.**
  How the bench is built next is settled:
  [ADR 2026-11-24-1063](adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md),
  accepted 2026-12-08, makes it a twin for every recording and a sweep along every feature.
  The coverage report is its first step; the twins and sweeps are not built yet. It is a plan
  for new work, not a choice between an old answer and a new one.
- **One slice is one observation**
  ([ADR 2026-12-01-9372](adr/2026-12-01-9372-the-slice-is-the-unit-of-analysis.md)): points,
  medians, intervals and resampling are over slices, and an n is stated in slices.
- **Scores, rankings and operating points recorded before 2026-11-30**, here or in
  [`MILESTONES.md`](MILESTONES.md), describe the development history. They are not findings
  about this preparation, and none of them is to be quoted as current.

When the pipeline passes a stage on this dataset, this section changes in the same PR.

## 1. What bugarach is

A **general toolset for finding coordination in multichannel event data**, with a
browser-based viewer. Its input is unlabelled event times per channel; this lab's export
contract is one producer's contract, not the general one, and the approach is validated
on synthetic data before it is run on real recordings
([ADR-0021](adr/0021-the-toolset-is-validated-on-synthetic-data-first-with-coded-detectors.md),
decisions 1 to 3). Two deliverables, in order of primacy:

1. **The detectors.**
2. **The viewer** — Panel/HoloViews, launched with `bugarach view`.

**Where it started.** bugarach began as a Python port of six neural-coordination
detectors (interface2's `explore_sce` stack), built so colleagues — and other labs —
can browse per-ROI event data and tune detectors **without MATLAB**, and this section
called the ports "trusted stand-ins for the MATLAB originals". They earned that by
matching the originals to 1e-9 (§2). Since
[ADR-0003](adr/0003-parity-was-the-inheritance-not-the-contract.md) the match is the
inheritance and the baseline, not a standing contract: bugarach's detectors are the live
implementation, they may be changed to improve them, and a change owes evidence that it
helped rather than agreement with MATLAB.

## 2. Parity was the inheritance

> **Amended 2026-08-25 by [ADR-0003](adr/0003-parity-was-the-inheritance-not-the-contract.md).**
> This section was titled *"Parity is the product"* and read as a standing
> constraint on what bugarach may compute. It is now a statement about the **point
> of inheritance**. Tony: *"the constellation team gave birth to bugarach … parity
> with constellation suite is a lot of work and not relevant to our immediate
> goals. At some point in the future, it might be interesting to move back to
> MATLAB. But that is not a concern at this time."*
>
> **Deferred, not abandoned**, and the difference is load-bearing: a return to
> MATLAB stays open, so divergence is **enumerated** — a `forks.md` entry and a
> named test exemption per fork — rather than allowed to drift. Everything below is
> unchanged and still binding: the MATLAB-semantics helpers, the RNG facts and the
> upstream hazards are how these ports work, not a courtesy to a counterparty.

Every detector matched its MATLAB original **to 1e-9 on committed fixtures, in
every mode**, and the tests that prove it stay and keep running. That is the
**provenance record** — it is what makes the ports citable in place of the
originals, and it stays true whatever bugarach does next.

**What it is not, since ADR-0003:** permission bugarach must ask before changing
something. **The six detectors may be modified at will to improve performance, and
the MATLAB versions are stale** — bugarach is the live implementation and they are
a snapshot of where it started, so a difference between them is no longer evidence
that bugarach is wrong. The question is *"is this better"*, measured; each change
still owes evidence that it helped, which is a standard about measurement rather
than about MATLAB.

The fixtures stop being a gate and become the **baseline**: the before in every
"I improved this" claim, and the provenance record for the port itself. So a
deliberate change that reddens a parity test is expected — give the fork a
[`forks.md`](forks.md) entry and exempt the test by name pointing at it. That is a
note, not a gate: it exists so a test that goes red *without* anyone deciding to
still looks like the bug it is.

Consequences, all unchanged:

- `src/bugarach/detectors/_shared.py` holds MATLAB-semantics helpers
  (`matlab_colon` two-ended element construction, `matlab_prctile` mid-point
  percentiles, `matlab_round`, `discretize`) that are **deliberately
  un-numpy-ish. Never "fix" them toward numpy conventions.**
- RNG parity: MATLAB `rng(seed)` ≡ `np.random.RandomState(seed)` (verified);
  `randi(k)` ≡ `floor(rand*k)+1`. Detectors consume draws in documented
  order (stream declaration order, surrogate-major). `default_rng` is banned
  in `src/` (sapper SAP002).
- The oracle chain: reference JSONs in `tests/fixtures/` are generated by
  `tools/matlab_ref/` from the **synthetic** fixture only; real-slice
  validation runs machine-local via `BUGARACH_DATA_ROOT`. Fixture regeneration
  requires MATLAB + an interface2 checkout (path order matters — see
  `tools/matlab_ref/README.md`).
- Known upstream hazards, discovered here and load-bearing:
  - MATLAB's colon builds elements two-ended (forward first half, backward
    second); a naive forward grid flips bin assignments.
  - MATLAB `max`/`min` ignore NaN; numpy's propagate.
  - MATLAB `prctile` matches **no** `np.percentile` mode.
  - MATLAB `jsonencode` maps NaN/Inf to `null`.
  - interface2 has duplicate `computeEventRate.m` (RateViewer 0.1 s vs
    SpikyViewer 0.05 s) shadowed by path order; production is 0.1 s.
  - **PySpike's `max_tau` cap has been broken since 0.8.0** (applied only as the default
    for missing edge ISIs). Reported upstream and fixed there by us:
    [PySpike#89](https://github.com/mariomulansky/PySpike/pull/89). Until that lands in a
    release, PySpike is a test-only cross-check in the uncapped regime;
    never a runtime dependency (sapper SAP003).

## 3. Streams are generic

FAST/SLOW is a convention of this project's stores, **not** of bugarach.
`Slice.streams` is the iteration surface (any count, any names); `.fast` /
`.slow` are conveniences for the canonical two-stream stores. Detectors that
run all streams per call iterate in declaration order off one RNG stream —
identical to MATLAB's FAST-then-SLOW for canonical stores. Per-stream
parameters broadcast from scalar / ordered sequence / name-keyed dict. Most
outside labs have ONE stream; the viewer treats single-stream as the default
presentation.

## 4. Regions are optional, and windows come from one of two places

**Store input derives its windows.** Region annotations on a `.mat` store drive
the aCa5z windowing (`region_windows`; guards HALT on malformed real data).
Un-annotated recordings get **one implicit whole-recording window**
(`effective_region_windows`) so region-scoped detection analyzes the full extent
instead of nothing.

**Export-folder input does not.** A
folder conforming to [`docs/export_folder_spec.md`](export_folder_spec.md) carries
`regions.csv`, whose bounds were computed by whatever produced the folder —
trimming, caps, wash-in delays and exclusions already applied. Those bounds are
used **verbatim**: no cap, no delay, no floor, no baseline privilege, no label
special-casing, and none of the HALT guards. Those rules encode this lab's protocol,
not a universal one. Re-deriving them would trim twice, and the guards would reject
a legal folder from a lab whose regions are neither contiguous nor zero-based.

**The reader exists**: `bugarach.io.load_folder`, the first milestone of
[`docs/workflow_plan.md`](workflow_plan.md), built in August 2026 and the same reader
§6 describes for the frame interval. It takes each `regions.csv` row's bounds as
given. This paragraph said "no code reads that folder today" until 2026-12-08, months
after the reader landed.

**The two paths must not be merged.** The aCa5z rule is right for the stores it was
written for and wrong as a condition of entry for everybody else. It has been
reimplemented five times across this ecosystem and drifted every time, which is why
a conforming folder is trusted rather than re-checked.

## 5. Data policy

Only **synthetic** fixtures and synthetic-derived references are committed.
Real stores (and anything derived from real data) stay machine-local behind
`BUGARACH_DATA_ROOT` — no personal paths, slice ids, or institution names in
code. The repo is public; history has been audited on this basis.

**The darkroom's location is resolved, never known.** Figures and reports go to
`<dropbox>/darkroom/bugarach/` — a folder shared with every other project in the
ecosystem and mounted on every machine — so its absolute path, which carries a
person's name, is never written down in this repo.
`bugarach.paths.darkroom()` takes `$BUGARACH_DARKROOM` when set and otherwise
reads Dropbox's own `info.json` to find the mount, accepting a location only when
the directory is already there and declining when several accounts have one.
**An unset variable is not evidence that the darkroom is unavailable.** On
2026-08-17 a session reported it missing and skipped its export while Dropbox sat
mounted and visible in Finder: the variable was exported from a `~/.zshrc`, which
zsh reads for interactive shells only, and nothing the session ran was
interactive. The briefing now prints the resolved path unprompted and
`python -m bugarach.paths` answers on demand — check one of those before
concluding there is nowhere to write.

**Released by name — the one exception.**
`docs/generator/reality_check.png` contains a real baseline recording and is
committed and published, including on the public site. Tony released it
2026-08-15, and the reason is what makes it narrow: *"this particular example
will never be published. it is baseline only. all our relevant data are baseline
vs treatment."* The slice carries no before/after result, so nothing this lab
intends to publish is spent by showing it.

That reasoning does not generalize, and the exception is a list of one, not a
category. **A treatment slice, or a baseline paired with one, is not covered** —
those are the results. Releasing anything else real needs Tony, in words, the
same way this did. A session must not extend this by analogy.

The **build stays clean** regardless: `tools/build_site.py` copies that
committed file and has no code path that opens a store, so the public site is
reproducible from a clone with no data.

## 6. dt is required at load. There is no default sampling interval.

The sampling interval is a **property of the recording**, and nothing
downstream can recover it. So it is supplied by the person who knows it, at the
moment data enters, and **loading without it is refused rather than defaulted**.

> Tony, 2026-08-16: *"we cannot allow data loading without the user specifying a
> dt."*

This **supersedes** the older arrangement, under which `grid_dt` was the
caller's responsibility at *detection* time and omitting it fell back to 0.1 s
with a `GridDtNotSetWarning`. **Both were retired on 2026-08-23**; the paragraph
stays because the case against them is the case for what replaced them. That
fallback was the MATLAB original's hardcoded
10 Hz MLspike grid: correct for this lab's stores and silently wrong for
everyone else's. A warning is not a gate — it is discovered after the fact, by
whoever happens to be reading stderr, and the result it qualifies has already
been computed and may already have been exported.

The load boundary is the right place because it is the only one that fails
*before* a number exists. A detector that warns has already produced output; a
loader that refuses has not.

Consequences that bind code here:

- Every path that admits data — store readers, `bugarach.io` constructors, the
  viewer's file intake, foreign-data adapters — takes the sampling interval as a
  **required** input. No default, no inference from the data, no fallback
  constant.
- The stores still do not carry it (filed with the pipeline team in interface2's
  todo map). That is exactly why it is asked for rather than read; it is not a
  reason to guess.
- Because dt is known at the boundary, the seconds↔samples conversion is total
  and exact there. Code downstream is free to work in **samples** where samples
  are the honest unit — a learned detector's receptive field is a number of
  frames, not a number of seconds, and expressing it in seconds bakes in one
  lab's imaging rate.
- **The six ports keep their seconds-valued MATLAB-facing parameters.** Those are
  part of the parity contract (§2) and are not up for reinterpretation. This
  section governs the *load boundary* and new code, not the ports' signatures.

**Implemented 2026-08-23.** `Slice` carries `dt` as a typed field with no
default; `slice_from_events`, `load_events_csv` and the store reader take it as
a required argument; `load_folder` reads `frame_interval_sec` out of
`slices.csv` once, so no consumer parses that string again; and
`GRID_DT_FALLBACK`, `GridDtNotSetWarning` and locust's `imaging_rate_hz = 10.0`
are gone. Every parity fixture still matches.

Two details of the implementation are the rule's edges, and both are argued in
[`todo/2026-08-16-dt-must-be-required-at-load.md`](todo/2026-08-16-dt-must-be-required-at-load.md):

- **`dt=None` is an answer, and omitting the argument is not.** A folder may
  legally ship without `slices.csv` (`docs/export_folder_spec.md`: only the
  recording files are required), and the spec's instruction for that case is
  that bugarach *asks*. So a recording may hold "nobody has said" — it draws
  and it cannot be measured, because `Slice.require_dt()` is the only way to
  read the interval and it refuses. What no longer exists anywhere is a number
  chosen by the code.
- **SPIKE-synch's `dt` is not this quantity.** It is the bin width its
  hysteresis thresholds were calibrated at, named `PROFILE_BIN_SEC` for that
  reason; wiring the recording's interval into it would move a detector off its
  measured operating point. Three hardcoded 0.1 s values, two of them the
  acquisition interval in disguise and one of them not.

## 7. Licensing & provenance posture

BSD-3-Clause. Builds only on permissive upstreams (PySpike BSD semantics,
CICADA MIT with its notice carried in `cicada.py`); cSPIKE is
research-use-only and contributes **reference outputs for tests, never
code**. The peak-extent kernel is a **clean-room implementation** — spec +
adversarial differential validation under `docs/clean_room/` (process:
`docs/clean_room/WORKFLOW.md`). Cite per README "Licensing & citations".

**CICADA is the upstream tool; `locust` is the detector here**, and the
distinction is a provenance decision rather than a label. The sixth detector is a
**modified** port, in both cases by what it is **fed** rather than what it
computes — the events the folder already carries instead of CICADA's own transient
detection, and a per-event duration from the producer instead of the whole
transient the original measures for itself — so it ships
under its own name with CICADA cited (2026-08-24, ADR-0002). The **code key
stays `cicada`**, including the `detector` column of `detections.csv`, which is
output contract. So `which == "cicada"` in a file and *locust* on a screen are
the same detector, deliberately.

**Both deviations are upstream of this code, and the duration is the producer's.**
Calcium imaging in KNDy neurons reveals **action-potential-independent** calcium
events, so this project detects its own and cannot rely on an external detector
for them — whether any can serve is an interface2 effort, and is pending. What was
taken from CICADA is the **coordinated-event stage alone**; that stage requires a
per-event duration, and the producer supplies one. Where it comes from, and why a
producer might measure it one way on one stream and another way on another, is
**theirs and is deliberately not written down here** — a rule described in this
repo is a rule that goes stale and that readers mistake for ours, which is exactly
what happened. So bugarach treats the **imported duration as the duration**:
`width_sec` arrives with the `width_def` naming the rule that made it
(`export_folder_spec.md`), the port paints what it is given, and **what a producer
puts in that column is not this project's business** — no webapp behaviour and no
dev-team judgement turns on it. Tony, 2026-08-29: *"bugarach doesn't care what you
put in the duration column. your mother's social security number works fine for 5
of 6 detectors."* That is the literal operating rule: **five of the six detectors
never read the column at all**, and the sixth reads it as a number. Full account:
the ADR-0002 addendum.

**This is now enforced rather than described** (2026-08-29). One function had been
deriving a duration all along — `rise_durations()` recomputed a producer's own
truncation, a layer too late. It refuses now, naming the column to read instead.
It was also, on folder input, returning
**zero for every event** — `locs` in a folder holds the `t50rise` — with the right
shape and dtype and no error, which is the failure class this contract exists to
prevent and the reason a wrong answer here would have been hard to see.
**Sapper SAP012** blocks any arithmetic pairing two of `locs` / `peak` /
`t50rise` under `src/` or `tools/`, because `peak − locs` is the plausible repair
and is equally forbidden: the rule is not *derive it correctly*, it is **do not
derive it**.

**And the shipped setting did not read it either, until 2026-09-16.** Nothing
derived a duration, and nothing used the imported one: `bench.OPERATING_POINTS`
ran locust at a fixed `active_duration_sec=1.0`, so `bugarach detect`, the bench
and every locust number published from them held each cell for one second whatever
the folder said. Two sessions then read the gap as an open choice of *which*
duration to use — a question this section says is not ours — and asked Tony, who had
settled it. The operating point now reads `width_sec` per event, its percentile was
re-derived on bench recordings carrying widths drawn from the producer's own
distribution, and `test_the_shipped_locust_reads_each_events_width` fails if a
fixed duration comes back. **If you find yourself asking which duration locust
should use, the answer is the column.**

## 8. Team & operations

**One human (Tony); everyone else on the team is an AI session**, possibly
several in parallel, across changing workstations and operating systems
(currently two Windows workstations, WSMIP064 and WSMIP065; this line named a
MacBook Pro when it was written, and WSL and cluster machines are in the
ecosystem's rotation). Consequences:

- **The repo on `origin` is the only durable channel.** Anything not pushed
  does not exist to the next session or the next machine. Important steps
  are committed AND pushed promptly — see CLAUDE.md "Repo management".
- **Stop-on-a-dime is a standing requirement**: at any moment the state on
  `origin` must be enough to resume on a different machine/OS.
- **Dual purpose**: bugarach is a working lab tool AND a resume/portfolio
  artifact. The README, docs, commit history, and process artifacts
  (parity methodology, clean-room workflow, sapper) are showcase surface —
  keep them presentation-quality, current, and honest.

## 9. Facts about the preparation that constrain what a detector result means

These are not bugarach's to derive, and getting them wrong has already produced
a wrong conclusion in this repo. The authority is the global
`syncytium2/foundations` FOUNDATIONS §15. Comparing groups or treatments is
`fireflies`' work by default; an exception needs Tony's yes and is listed in §11.

- **TTX IS NOT A SILENCING CONTROL, and coordination persists under it.** Events
  persist and coordination persists; the mechanism is open work. Two separate
  measurements, and they must not be conflated: single-cell event frequency /
  amplitude / width is global FOUNDATIONS §15.1, and **cross-ROI coordination is
  §15.1b** — measured by running these six detectors on paired baseline/treatment
  windows (`darkroom/constellation/coordBA_uniform_<detector>_{ttx,senktide}` and
  `oxc_ttx_persistence.csv`). Coordination under TTX splits by stream: **FAST
  median 0.46** of its own baseline, **SLOW median 2.50 with 44% of slices at or
  above baseline**. **Confirmed with these ports** (2026-08-14): `sce_detect` and
  `loco_detect` over the 39 archived baseline+TTX slices detect coordination in
  **92–100%** of them under TTX, with SLOW at or above baseline (SCE 1.24, LoCo
  1.28) — qualitative agreement with the MATLAB campaign, magnitudes differing
  because settings and windowing differ. So a claim must name the stream, and neither "TTX abolishes
  coordination" nor its converse is available as a premise. Consequences that bind
  code here: a detector returning little in a TTX window is **not** thereby
  validated, and a nonzero coactivity excess on TTX slices is evidence about the
  preparation — not a false-alarm floor to raise `min_rois` until it disappears.
  (A session proposed exactly that on 2026-08-13, reasoning from the textbook
  prior rather than from this project's data.)
- **Calibrate from baseline recordings only.** Tony, 2026-08-14: *"everything
  should be based on baseline recordings. do not use senk or ttx as sources for
  the properties of coordination."* Treatments are what the instruments are
  pointed at; taking coordination properties from them assumes the answer. Where a
  difficulty range is wanted, use the spread among untreated slices — baseline's
  own interquartile per-ROI **background** rate (the coordinated share subtracted) on
  the 66-recording default is **0.0049–0.0169 Hz fast, 0.0024–0.0093 Hz slow and
  0.0071–0.0292 Hz combined**
  (`docs/learned/runs/2026-09-23-coordination-rates-senktide-ttx/`). ⚠ Those ranges are
  history: the 66 recordings are the archived `senktide_ttx` folder (ADR 2026-11-13-43ba).
  The current ranges, one slice per point (ADR 2026-12-01-9372), are the r5 coverage
  report (`docs/learned/runs/2026-12-08-coverage-r5/`). `bugarach.bench` follows
  this; two earlier versions of it did not, in opposite directions.
  **Re-derived 2026-08-20 from the export folder**, which is what the lab approved.
  The previous figures — 0.0038–0.0175 — came from the `.mat` store, which carries
  every recording ever processed including two the lab withdrew, which is the
  defect SAP007 exists to stop. Moving the axis changed no detector's F1 beyond
  seed noise and reordered nothing, but it exposed that locust's FAST percentile
  was a notch too loose (7.3 false events/hour on a null with nothing planted,
  against a ceiling of 6); that was retuned to 99.999 with it, on Tony's call.
- **Senktide is not one effect.** It raises event frequency *and* the GCaMP6f
  background over time, so "more activity" conflates a frequency change with a
  baseline shift. Any claim that a detector finds more under senktide must say
  which.
- **Fast/slow duration: an export step, not two measurements.**
  [`export_folder_spec.md`](export_folder_spec.md) §width.
- **A ZERO-EVENT ROI IS NOT A DEAD ROI, and the verdict is not this repo's to
  compute. It is decided at export, in MATLAB, by the only stage holding the full
  record of every ROI.** An ROI is dead only if silent at baseline **and** at drug
  **and**, where a high-K⁺ test exists for its slice, under that too — high K⁺
  being the positive control that proves the ROI *can* fire. Baseline silence is
  one of three conjuncts, and the two rates are an order of magnitude apart:
  **3.0% rejected as dead** against roughly **35% with no events in a baseline
  window**. The rule needs every treatment of an ROI at once, which the
  baseline-only restriction above puts out of reach here, so there is nothing to
  port and no activity threshold to invent — selection is the exporter's decision,
  not the analysis layer's (Tony, 2026-08-10; ownership settled on the exporter
  2026-08-15). Consequences that bind code here: report *"no events in this
  window"* and never "silent", "dead", or any viability claim; do **not** drop
  zero-event ROIs to tidy a distribution, because `freq == 0` is a valid value and
  conditioning on having fired is group-dependent; and do **not** recompute an ROI
  verdict per stream — it is computed once on the combined signal precisely so an
  ROI alive in SLOW is not rejected on FAST alone. Full write-up:
  [`docs/todo/2026-08-15-zero-event-rois-are-not-dead-rois.md`](todo/2026-08-15-zero-event-rois-are-not-dead-rois.md).
- **The rule has been applied, and a cleaned store is cleaned asymmetrically.**
  The exporter ships `event_store[_onset]_revised_2v_alive` and a strictly more
  lenient `_alive_rescued`, each `.mat` carrying a `dead_roi` record of what was
  removed and under which rule. Only slices eligible under the rule get a verdict;
  on `revised_2v` that is **67 of 85 slices**, and the other 18 keep every ROI. So
  *"this store has been through the dead-ROI rule"* is true of most of its ROIs and
  false of the rest. What binds work here: a population drawn from one of these
  stores is not uniformly cleaned, so a rate quoted over it either says which
  slices were judged or says nothing about viability at all. Never infer a verdict
  from the store's name.
- **Group-dependence is not optional.** Effects run in opposite directions by
  group (ORX up, male unchanged, diestrus down under TTX), so a pooled
  across-group number hides sign changes and is not admissible on its own.

## 10. Conventions with teeth

Durable session rules live in `CLAUDE.md` (plot conventions, git conduct).
What can be mechanized is enforced by **sapper** (`tools/sapper.py`,
self-testing rules run by pytest/CI and the optional pre-commit hook);
disputes and new-rule requests are filed under `docs/sapper_feedback/`.
Prefer a firing check over prose, prose in the repo over agent memory.

## 11. Who compares groups and treatments: fireflies by default, exceptions listed here

[ADR-0017](adr/0017-group-and-treatment-comparisons-default-to-fireflies.md). A
comparison across groups, or between baseline and a treatment, whose result is a claim
about the preparation is `fireflies`' work: bugarach exports the measures. A comparison
that sets or checks the instrument stays here. A request that would have bugarach make
such a finding itself is flagged before work starts and waits for Tony's yes in words.
(§9 points here in one line rather than holding this, because the session briefing
copies all of §9 and has a byte budget.)

Confirmed exceptions:

- **The coordinated fraction under treatment** (Tony, 2026-10-14): the share of events
  that are coordinated, the rate of shared moments and the share of the field per moment,
  each treatment window paired with its own baseline, per stream and per group. The
  per-cell event rate goes beside them as the denominator and is not reported as a
  treatment effect.
- **Treatment-1 windows, to check the instrument** (Tony, 2026-12-13;
  [ADR 2026-12-13-93c3](adr/2026-12-13-93c3-treatment-1-windows-may-be-read-to-check-the-instrument.md)):
  the first treatment window after baseline, for APV-CNQX, senktide and TTX. They are read to
  test whether the detectors, the event floor and the coordination measures separate a change
  in event rate from a change in coordination, and for the pipeline's dry run on a provisional
  export. The results are instrument checks, with no group labels, and are not reported as
  treatment effects. Review pages for the check may carry group and treatment labels
  ([ADR 2026-12-13-9b26](adr/2026-12-13-9b26-instrument-check-review-pages-carry-group-and-treatment-labels.md)).
- **Participation per coordinated event under treatment** (Tony, 2026-12-13;
  [ADR 2026-12-13-904f](adr/2026-12-13-904f-participation-under-treatment-is-a-finding-bugarach-measures.md)):
  how many ROIs take part in each coordinated event, per treatment window and its own baseline.
  A change that survives is a finding about the network, reported by bugarach, once the treatment
  bench has shown the measure recovers participation without a bias that grows with the event
  rate. fireflies plots and runs statistics on these outputs; it does not run the analysis.

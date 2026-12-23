# Glossary — bugarach

Purpose: disambiguate terms that share words but mean different things. When
a term below is used in conversation, code, or specs, it means the referent
defined here. Inherits interface2's two-axis rule, generalized for bugarach's
generic streams.

## Vocabulary — two axes

Two independent axes. Each gets ONE word; the words do not overlap.

**AXIS 1 — STREAM (the signal):** a named per-ROI event stream on a slice.
Canonical stores carry exactly `fast` and `slow`; foreign data may carry one
stream or several under any names (`Slice.streams` is the iteration
surface). Use "stream", "per-stream". **RETIRED:** "modality"/"multimodal" —
they collide with the detector axis (inherited ban). The **combined** stream is the
fast and slow events of each ROI taken together, analyzed as a third stream (the
explainer figures, Figures 3 to 6, use all three).

**AXIS 2 — DETECTOR (the algorithm):** which coordination detection method,
always by proper name:
  - **rate+context** (RateDetect port) — population-rate excess vs a slow
    context rate.
  - **CoactDetect** — distinct-ROI coincidence vs a rolling rate-local
    circular-shift null, per-bin z/p.
  - **LoCo** — distinct-ROI coactivity vs a rolling null-pool percentile
    threshold envelope.
  - **binned SCE** — surrogate-thresholded coactivity per trimmed region
    window (generate_sce port).
  - **locust** — sliding-window coactivity with per-cell roll null. Derived
    from the Cossart lab's **CICADA** (software: Zenodo `10.5281/zenodo.10041434`;
    framework: Hamon et al. 2026) and **modified**, in
    both cases by changing what it is *fed* rather than what it computes: it gets
    the events already in the folder rather than running CICADA's own transient
    detection, and it gets each event's duration from the producer rather than
    measuring the whole transient the way the original does. **Duration is never
    derived here** — it arrives in `width_sec` under its `width_def` and the port
    paints what it is given (ADR-0002 addendum). **RENAMED 2026-08-24** — a
    modified port does not carry the original's name in a public UI (Tony's
    call, on interface2's ADR-0016: *"we can't say we used it if we turned off
    half of it"*).
  - **SPIKE-synch** — tau-capped **ISI-adaptive** SPIKE-synchronization profile
    (Kreuz lab) with hysteresis detection. The window is switchable:
    `tau_mode="isi_adaptive"` (default) or `"fixed"`. See **"adaptive" — never
    on its own** below.

A sentence must pick its axis: "all six detectors, both streams" — never
"multimodal".

## "adaptive" — never on its own

**RETIRED: bare "adaptive".** Tony, 2026-08-24: *"lots of things can be adaptive,
so include a word before or after for clarity."* In this project it has named at
least four unrelated things — a coincidence window, a time-scale floor, a rolling
detector threshold, and a plot's tick spacing — so a sentence using it alone
cannot be checked. `tau_mode="adaptive"` is **refused by the code**, with a
message naming the two candidates.

- **ISI-adaptive** — the coincidence window in SPIKE-synch. τ for a spike pair is
  the minimum of the four surrounding half-ISIs, capped at `tau_max`, so a dense
  stretch **tightens its own window** and the measure does not reward a
  higher event rate. This is core SPIKE-synchronization (Kreuz 2015), not an option on it,
  and it is what `adaptive_profile` computes by default. Its opposite here is
  `tau_mode="fixed"` — the cap for every spike, ordinary fixed-window coincidence
  detection, which makes the measure rate-dependent again.
- **MRTS — minimum relevant time scale** (Satuvuori et al. 2017). A **floor**
  under that adaptive window: time differences below it are not treated as
  resolvable, so the window cannot shrink past the scale you declare meaningful.
  It is cSPIKE's `threshold` argument to `AdaptiveSPIKESynchroProfile` — **which
  is where the word "adaptive" in that function name comes from**, and
  interface2's wrapper passed it as **0**, i.e. off. **Never on in this lineage
  and not implemented here**; `tau_mode="mrts"` says so rather than failing as a
  typo. ⚠ *Read from cSPIKE's API and interface2's wrapper, not from the
  Satuvuori paper — nobody here has read it.*
  **Why it is worth knowing rather than trivia:** with no floor, a burst of
  fast events drives τ below the frame interval, and the measure starts
  resolving differences the camera never recorded. An MRTS at the frame interval
  is the standard remedy. Nobody has checked whether our recordings do this —
  [filed](todo/2026-08-24-does-the-isi-window-go-below-the-frame-interval.md).
- **Adaptive threshold** (radar sense) — CFAR, an entirely separate axis with its
  own vocabulary further down this file. Nothing to do with either of the above.
- **`AdaptiveTicker`** — Bokeh's axis tick spacing in `ui/app.py`. Named here only
  so a grep for "adaptive" does not leave anyone wondering.

**locust versus CICADA, and it is one word apart.** *CICADA* in this repo means
the **upstream tool** — the Cossart lab's software, the thing we cite. *locust*
means **the detector here**: a **partial** port, because CICADA's per-cell
transient-detection stage is skipped entirely, and a **modified** one, because the
durations it paints come from the producer's export rather than from measuring the
transient itself. **The 1e-9 parity reaches interface2's `generate_sce_cicada`, not
the Cossart source**, so locust's numbers are never measurements of CICADA
([`detector_history.md`](detector_history.md) §6.3). The **code key is still
`cicada`** everywhere it is
an identifier: the module, `cicada_detect`, the fixtures, and the `detector`
column value in `detections.csv`, which is output contract and not this repo's
alone to change ([the identifier
todo](todo/2026-08-24-the-identifier-still-says-cicada.md)). So `which ==
"cicada"` in a file and *locust* on a screen are the same detector, deliberately.

## Parameter vocabulary — four things, four owners

Four groups of numbers in this project get called "settings" in conversation, and
they are four different things belonging to four different parts of it. Each
already has a specific name in the code; the vagueness was only ever in the prose
around it (Tony, 2026-08-22: *"settings can mean a ton of things even in this
app… let's start trying to be specific"*).

- **detector settings** — the parameter set one detector runs with. Keyed by
  **(detector, stream)**, because a detector may run differently on fast and slow
  and a record that could not say so makes one of the two unreproducible:
  `emit.detector_settings_rows`, `detector_settings.csv` in the export contract,
  `cfg` in the viewer. This is a **record of what a run used**, written as output
  so a result reproduces from the folder alone.
- **operating point** — a detector setting that was **chosen**, carrying the
  provenance of the choice: what it was fitted or benched on, at what tolerance,
  and what it scored. `bench.OPERATING_POINTS` declares the benched ones; the
  viewer's sweep fits new ones. An operating point *becomes* detector settings the
  moment a run uses it — the difference is that an operating point can say where
  it came from, and detector settings only say what was used.
- **generator spec** — the simulator's inputs: recording count, duration, ROI
  count, background rate and its shape, coordinated-event count, participation,
  jitter, windows, seed. `SIM_SPEC`, `run.json`'s `generator_spec`,
  `docs/learned/generator_spec.json`. Never "simulation settings".
- **training spec** — the trainer's inputs, on the lab server. `labSpec()`. It
  configures a fit; it is neither a detector's parameters nor a generator's.

Two more that are decisions rather than parameters, and should not be called
settings at all:

- **K** — the coactivity floor. **Defined once, in
  [the MAHICE section](#the-instrument-that-finds-coordination)**: a person sets it
  during the review, as a **percentage** of each recording's ROI population, one
  percentage per review. It is *not* re-defined here — this entry used to carry a
  second definition, and the two disagreed (see below).
  What belongs here is why K sits apart from the three settings above: those are
  chosen by fitting, and K is not. It moves the headline by an order of magnitude
  across the range the assessor scans and **no arithmetic chooses it**, which is the
  clearest case of why the instrument is MAHICE rather than the machine alone.
  `annotate.derive_k` reports what the labels alone would have put it at and **never
  overrides** — a cross-check, not a proposal.

  > ⚠ **This entry said "a scan, not a setting" until 2026-09-03**, and led with
  > `derive_k`, which is the mechanism from before a person set K by hand. The
  > MAHICE section had already been corrected; this one had not, so the file
  > answered "what is K" two ways depending on where you opened it. A session read
  > the stale half aloud to Tony as a live decision — *which K for the Cossart
  > folder, 12 or 16* — a question the percentage mechanism had already dissolved.
  > **Two entries for one term is the defect this file exists to prevent**, and it
  > had one.
- **tolerance** — the match window scoring uses to pair a detection with a planted
  event. One word; it needs no qualifier and should not acquire one.

**RETIRED: bare "settings".** It spans all four of the above and resolves to none
of them, so a sentence using it cannot be checked. Name which. The word is fine
inside a phrase that has already said which — "the detector settings above" — and
useless on its own.

**RETIRED: "corpus"** (Tony, 2026-08-22). The replacement depends on which one is
meant, and that ambiguity is half the reason it goes: a set of generated
recordings is a **simulated data set**; the real recordings the lab approved are
**the export folder**, which is what the input contract already calls them.

## The instrument that finds coordination

> **MAHICE is this project's own coinage** — Tony, 2026-08-24, and he said in the
> same breath that he had just made it up. It is **not** a term of art, not a
> published method, and not something a reader will find in the literature. It is
> written down here because the thing it names is real and had no name, and
> because an acronym loose in a public repo without this paragraph beside it reads
> like a citation. **Anything outward-facing spells it out on first use and says
> whose word it is** — the same rule the detector attributions live under.

> ⚠ **RETIRED SPELLING: `MAHDCE`** — *machine-assisted human **detection** of
> coordinated events*, which is how this section read from 2026-08-24 until
> 2026-09-03. Same instrument, same coiner, one letter.
>
> **The D was wrong by this file's own rule.** "Detection" belongs to the
> **detector axis** — *per-ROI events*, below, says in terms *"Never 'detection'
> (that's the detector axis)"* — so the old spelling spent a reserved word on the
> half of the pair that is a person. **Identification** is free, and it is the
> more accurate verb besides: the machine detects candidates; what the person adds
> is saying which of them are the thing.
>
> Two dated documents still spell it `MAHDCE` and are **left alone**, because they
> record what was written on the day —
> [`the null leaks`](todo/2026-08-24-the-null-leaks-and-the-excess-is-mostly-selection.md)
> and [`the ADR that did not land`](handoffs/2026-08-25-the-adr-that-did-not-land.md).
> Anyone grepping the old spelling lands here.

- **MAHICE** — *machine-assisted human identification of coordinated events.* The
  instrument, and it is a **person and a program together**. The machine proposes
  candidate coordinated events and the statistics behind them; a person judges
  them; **neither half is the instrument on its own.** This is the reset's §1
  reversal given a name: there is no autonomous assessor, and a coordination
  number produced without anybody having looked at the recording is not a weaker
  result of the same kind — it is not a result.
  In code: `bugarach.annotate.MAHICE`.
- **K** — the coactivity floor: how many ROIs active together make one coordinated
  event. **Set by the person during MAHICE, and expressed as a PERCENTAGE of that
  recording's ROI population** (Tony, 2026-09-03). One percentage per review, never
  a different one per slice — the absolute count then follows each field size on
  its own, which is what makes a single setting fair across recordings running 10
  to 51 ROIs. `assess.k_from_fraction` resolves it, using the generator's own
  participation rule; `annotate.MahiceSession` records what was set, by whom, and
  against which ROI counts. An **absolute** K is not comparable across recordings
  and must never be transplanted between corpora.
- **the assessor** — the **machine half** of MAHICE: `bugarach assess`,
  `assess_coactivity`, the browser's ported copy. It proposes; it does not
  conclude. Never *"the assessment says"* — an assessment is a record containing
  a judgement, and the judgement and the **view it was made in** travel with it
  (`annotations.csv`, `bugarach.annotate`).
- **the verdict** — a person's call on one candidate, carrying the recording, the
  rendering (`view_t0`/`view_t1`, ROI ordering, stream) and the observer. A row
  missing the view is **refused at write time**, because a judgement is a property
  of (recording × rendering × observer) rather than of the recording.

**The code keeps its names on purpose.** `assess.py` and `bugarach assess` are the
machine half and are correctly named for it; renaming them MAHICE would give one
half the name of the pair and undo the distinction the term exists to draw.

## Data objects

- **slice** — one recording: N named streams + optional regions
  (`bugarach.store.Slice`).
- **store** — interface2's on-disk `event_store_onset*` `.mat` format
  (v7/v7.3), always fast+slow.
- **per-ROI events / trains** — the already-detected upstream event times
  the detectors consume. Never "detection" (that's the detector axis).
- **onset field** — which per-event time anchors analysis: `t50rise`
  (transient onset; explore_sce's choice) or `locs` (peak). Foreign data has
  only one time, stored as both.
- **extent** — `[t_lo, t_hi]`, union span of regions + every stream's
  `locs`; also the circular-shift wrap length.
- **region window** — a region's RAW bounds vs its TRIMMED stats window
  (aCa5z rule: backward-capped baseline, wash-in-delayed treatments, HiK
  exempt from the floor). "in stats window" = inside the trimmed window.
- **grid_dt** — the rate-trace grid; must be the acquisition sampling
  interval (see FOUNDATIONS §6).

## Detection vocabulary

- **episode** — threshold-mode detection unit (supra-threshold bins merged
  by a gap rule). **peak mode** — half-prominence peak-gated alternative
  (shared kernel in `detectors/peaks.py`).
- **width_kind** — what `width_sec` means, self-describing per mode:
  `tightness` / `episode_span` (event-time spread) vs `half_prominence`.
- **coactivity** — distinct active ROIs per bin/window (one count per ROI),
  never a spike count.
- **saddle** — the extent bound in the peak kernel: minimum-valued run
  between a peak and its nearest equal-or-taller peak (spec rev 2).
- **hilite** — signal-contract field: time spans where the raw criterion is
  met pre-merge (rate+context).

## Adaptive-threshold vocabulary (borrowed from radar)

Introduced by [`detector_history.md`](detector_history.md), which argues that
three of the six detectors are re-derivations of this design space. Listed here
so the words mean one thing.

**That argument is no longer a reading: the mechanisms are CFAR's.** This paragraph
used to say the attributions were "flagged unverified and nothing below depends
on them". Since then four radar papers were read in full (2026-08-22), and an
interface2 audit (received 2026-08-24) matched each detector to a CFAR mechanism:
`rate_detect` is cell-averaging in structure (Finn & Johnson 1968), `loco_detect`'s
`maxlt` uses the greatest-of combination rule, and its percentile-of-pool is kin to
OS-CFAR (Rohling 1983). One attribution that audit made, Hansen 1973 as the origin
of greatest-of, is withdrawn: nobody had read that paper. Reading it on 2026-09-14
neither confirmed nor ruled it out, and where greatest-of began is not established ([`detector_history.md` §4.1](detector_history.md#41-where-greatest-of-began)).
**The words below name the mechanisms these detectors use.** The question of who got
there first is closed for this project (Tony, 2026-08-24); the reason to care is the
engineering the radar literature offers, which
[the attribution note](todo/2026-08-24-the-methods-are-not-ours-and-the-app-says-otherwise.md)
describes.

- **CFAR** — constant false alarm rate: set the threshold from an estimate of
  the local background so the false-alarm probability stays put as the
  background moves. A family name, not one algorithm.
- **cell under test** — the moment/bin whose statistic is being compared to the
  threshold. bugarach's names for it: LoCo's *anchor*, CoactDetect's *bin*,
  rate+context's *primary window*.
- **reference cells** — the neighbouring data the background estimate is built
  from. bugarach's *context window* is a reference window.
- **guard cells / guard interval** — reference cells immediately around the cell
  under test, **excluded** so the event cannot inflate the threshold it must
  clear. This entry read *"bugarach has none; that absence is the finding"* until
  2026-08-28, and was true for one day: guard cells landed on the two surrogate
  detectors the morning after it was written (`a15f5e3`). **Three of the six now
  take a `guard_sec`** — CoactDetect, LoCo and rate+context — and it defaults to
  `0.0` on all three, with no operating point in `bench.OPERATING_POINTS` setting
  it. So the capability exists and **nothing ships with it on**, which is a
  different statement from either "has none" or "has them"; say which one you
  mean. Where it lands and what it costs:
  [`docs/reviews/guard_prior_art_2026-08-26.md`](reviews/guard_prior_art_2026-08-26.md).
  **Not to be confused with a `clamp`**, which bounds a *fitted parameter* to a
  range in `learn/nets.py`. A guard excludes data from a background estimate; a
  clamp bounds a number during fitting. Different objects, different stage.
- **self-masking / mutual masking** — an event raising its own bar; a second
  event inside the reference window raising it further.
- **greatest-of (GO) / ordered-statistic (OS) selection** — combination rules for the
  reference estimate. LoCo's `maxlt` uses the greatest-of rule over percentile
  thresholds rather than means; its percentile-of-pool is
  kin to an ordered statistic.

## Validation vocabulary

- **oracle** — MATLAB reference output (generated by `tools/matlab_ref/`)
  that parity tests compare against; "MATLAB-exact" means bit-matching it.
- **parity** — agreement with the oracle to 1e-9 on committed synthetic
  fixtures (and locally on real slices).
- **clean-room primary / adversary** — the two independent implementers in
  `docs/clean_room/WORKFLOW.md`; they never see each other's code.
- **sapper** — the mechanized rule gate (`tools/sapper.py`); a rule must
  prove it can trigger (self-test fixtures) to exist.

## Tuning the learned nets

Terms from goal 2's comparison of coded detectors against learned nets. They were added on
2026-09-19, when the chorus-collapse diagnosis (`docs/learned/chorus_collapse/`) used them.

- **configuration** — one setting of a net's size and training: encoder width and depth, top m,
  learning rate, step count and, for chorus_gain_norm, the vote gain's starting value. Each has
  a hash name (`2736f584…`).
- **inner fit** — one configuration trained at one training seed on 2 of a draw's 4 folds and
  scored on the other 2. That gives 6 pairs of folds × 3 seeds per configuration. Tuning picks a
  configuration from these; an inner fit is shared by every outer fold it did not use. Also
  called a tuning fit.
- **refit** — for each fold held out in turn, the configuration tuning picked, trained afresh on
  the other 3 folds and scored on the held-out one. There is one pick per selection rule: on F1
  alone, and under the false-alarm budget. The untuned default is also refit in every fold.
- **training seed** — it sets a fit's starting weights and the order of its training crops. It
  also sets which recordings of its folds the fit trains on, so it is not only a starting point.
- **twin** (configurations) — two configurations identical except for step count. The learning
  rate is constant and training is deterministic, so the shorter twin's fit is the longer twin's
  fit stopped early: one trajectory, not two samples.
- **census** — the chorus-collapse diagnosis's run of every second-draw chorus fit on one fresh
  simulated recording that no fit trained on (quiet background, seed 9000).
- **draw** — one complete run of the comparison on its own simulated recordings. There are two
  so far.
- **collapse** (of a fit) — exactly one call on every recording the fit was scored on, at its
  own threshold. The whole recording becomes one event, and F1 is 0.125 against 15 planted
  events.
- **silent layer** — a layer none of whose units' outputs varies over a recording or training
  crop: the standard deviation over its frames is under 0.001. It is measured with 400 frames
  trimmed from each end, because zero padding makes even a constant layer wiggle there.
  - This is **not** the ReLU sense of "dead", which means a unit whose output is exactly zero.
    GELU's negative dip carries signal without ever going positive, so a test of the sign counts
    layers that still transmit.
  - It is not Sokar et al.'s "dormant" unit either, which is a threshold on the unit's mean
    absolute activation, relative to its layer's.

## Bench and simulation

Terms used by `bugarach.bench`, `bugarach.simulate` and
[`generator.md`](generator.md). Added 2026-08-14, when a review found six
load-bearing terms with no glossary entry.

- **regime** — a named background-activity level the bench runs at. Both are
  derived from untreated recordings: `baseline_quiet` (0.0052 Hz/ROI, the p25 of
  baseline slices) and `baseline_busy` (0.0190, the p75). Treatments are never
  regimes. Re-derived 2026-08-20 from the export folder — the recordings the lab
  approved — having been fitted against the `.mat` store, which carries the two
  recordings the lab withdrew.
- **operating point** — the parameter set a detector is benched at, declared with
  its provenance in `bench.OPERATING_POINTS`. Not the same as its signature
  defaults, which are not all calibrated. The general sense — a *chosen* detector
  setting that carries where the choice came from, benched or freshly fitted — is
  under **Parameter vocabulary** above, with the three terms it is confused with.
- **elevated-rate test** (formerly *promiscuity probe*, *probe*; code: `hot_window`,
  `probe_per_hour`, `MAX_PROBE_PER_MIN`) — a 5-minute stretch (20:00–25:00, easing in over
  30 s) where each cell's independent event rate is elevated to the background's 99th
  percentile, with *no* planted events. **Since ADR-0009 (2026-09-24) it lives in a recording
  of its own, the elevated-rate recording**, with nothing planted anywhere; before that it
  sat inside every bench recording (at 0.06 per second on fast, about 12× the quiet
  background). It is scored for calls inside the stretch and, against the no-coordination
  budget, outside it. It asks
  whether a detector keys on rate rather than on coordination: a call there means more
  events fooled it. Its calls are reported separately and kept out of headline precision.
  Named on 2026-09-21 (Tony): "probe" said nothing, and "surge" and "firing" were
  rejected — the first reads as a fault, the second implies spikes, which calcium events
  are not.
- **distractor** — a planted correlated burst: real cross-ROI coincidence that is
  not a coordinated event. A negative that is meant to be confusable. On the bench it
  is built exactly as an 18% planted event is built and differs only in its label, so
  whether a call on one should count against a detector is an open question
  (`score.py`); today it counts as a false alarm, for every detector alike. *Decoy* is
  an accepted alias in prose (the 2026-09-25 final-parameters report uses it).
- **merge gap** — how close two calls may be before a detector merges them into one.
  Tuned for the coded detectors (`merge_gap_sec`, `merge_gap_s`); the learned models decode
  at `pick_threshold`'s default of 20 frames, which is what the fair comparison ran, and it
  is **tuned for them too since 2026-09-19** — chosen on the inner fits after the fact and
  without retraining (`tools/tune_net_merge_gap.py`). Matched by name is not matched by
  operation, which is why the three rules below matter. On the bench, where planted events are at
  least 120 s apart, a wider gap rarely costs recall, so bench F1 rises with it for a
  detector whose calls come in short bursts; that is why the close-events test
  exists. Merging chains, so a detector that calls almost continuously can lose events
  to it even here (the fair comparison's `line_length` and `tube`, 2026-09-19). Three
  rules share the name: a net merges runs of frames above threshold; sliding
  CoactDetect and LoCo merge window positions; binned SCE merges by onset times.
- **call** — a detector's claim that a coordinated event happened, over a span of time.
  Scored one to one against planted events (`score.score_detections`).
- **width of a coordinated event** — the earliest to the last onset among the calcium events
  in it (`core_span_sec`, `bugarach.event_width_and_strength`, called `call_measure` until 2026-12-22), the same rule for every detector. Not a
  detector's own `width_sec`, which is six different rules (locust's is a window floor: every
  2026-09-09 senktide call read 0.3 s). Which events are *in* it: consecutive onsets no more
  than 0.5 s apart (fast; 2.5 s slow), the group with the most cells. Tony, 2026-09-21.
- **amplitude of a coordinated event** — cells taking part divided by its width, in cells
  per second (`amplitude`), so a reader can check it from the two columns beside it (Tony,
  2026-09-21). The width is floored at the frame interval; one cell has no amplitude. It
  measures packing, not size — the cell count is its own column. **Not** the calcium events'
  own `amp`, which travels separately as `member_amp_median`.
- **firing / fire / fires / fired** — **RETIRED** (Tony, 2026-09-23: *"these are calcium
  events. we don't know what they 'mean' to the cell"*). The word imports spikes and a
  neuron's output, and with them a way of reasoning — rate codes, refractoriness, the
  spike-train literature's priors — that the data do not license. A calcium event is an
  observed transient; what it is to the cell is open. Say instead: for a cell, **event**,
  **onset**, **active**, **has an event**, **event rate**; for a detector or model,
  **call** ("calls in the elevated-rate stretch"), **flags**; for a gate or check,
  **triggers**. Code identifiers keep their names (`fire_trigger`, `hot_rate_hz`) —
  sapper SAP017 reads prose words, not identifiers. A method borrowed from the
  spike-train literature keeps its own terms inside its description (SPIKE-synch's
  "spike pair"), and its assumptions have to be argued for calcium events, not inherited.
- **background** — the steady random event rate a bench recording is simulated at:
  *quiet* (0.0052 per second per ROI) or *busy* (0.019), the 25th and 75th percentiles
  of real baseline rates. The code's word is *regime*. Not the elevated-rate test.
  Every test below runs at one background or both; the tests are never named *quiet*
  or *busy* themselves, so that "the quiet background" always means this.
- **background** (coordination measures; the explainer figures,
  `learned/runs/2026-12-04-measures-explainer/`) — events per min per ROI **not** in a
  coordinated event: all events per min per ROI less coordinated events per min × share of
  ROIs. Measured on a recording, set on a simulation. Same idea as the bench's sense above,
  a different number and unit; say which.
- **twin** (of a recording; the explainer figures, Figure 5) — a simulated recording fitted to
  measure like one real recording on the four coordination measures, so that its planted
  coordinated events give that recording a ground truth. Not the configuration **twin** of
  the learned-net section.
- **shuffled copy** (the explainer figures; code: `circular_shift`) — a surrogate in which each
  ROI's whole event train is moved in time, circularly, by its own offset, the offsets spread
  at least 2 s apart, so they span about 2 s × the number of ROIs. Keeps each ROI's events and
  their intervals; removes alignment between ROIs. Moving whole trains in time as a chance
  control goes back to Perkel, Gerstein & Moore (1967); on calcium imaging, Mao et al. (2001)
  shifted each cell's whole train circularly to test coactivation. Cossart, Aronov & Yuste
  (2003) reshuffled each cell's intervals, a different surrogate.
- **no-coordination test** (formerly *empty recording*, *null recording*; code:
  `make_null_recording`, `null_quiet`, `quiet_per_hour`) — a whole bench recording whose
  cells produce events independently at the background rate, with nothing coordinated
  planted, one per seed at each background. Every call is a false alarm, counted per
  hour. Not "empty": the cells are active throughout (at quiet, about 10 events a minute
  across 33 cells); only coordination is absent. Named 2026-09-21 (Tony).
- **refit** — one training of a chosen net configuration on the outer training folds,
  at one training seed; five per choice in goal 2's comparison.
- **failed-training signature** — a refit that calls one long stretch per recording, so
  it finds an event or two at perfect precision and almost no recall (F1 0.125 on the
  bench). Recorded per refit as `failed_training_signature`.
- **close-events test** (formerly *crowded-recording check*, *crowded veto*; code:
  `bench.MAX_CROWDED_DROP`, `make_tail_recording`, `crowded_mean_f1`) — a 3-hour bench
  recording with 180 planted events, some as little as 6 s apart (spacing fitted to the
  most crowded real recordings). A setting may not score more than 0.02 mean F1 below the
  setting it replaces there. It catches a merge gap wide enough to fuse separate events,
  which every false-alarm count misses because merging makes a detector call *less*.
  Goal 1's fourth budget. For a net the setting it replaces is its own 2 s decoding, so a
  pass count reads 4 of 4 by construction; compare F1 on the recording instead. Named
  2026-09-21 (Tony).
- **shared false-alarm budget** — goal 2's second selection: a candidate may call at
  most a declared margin (1.6) times as often as the reference CoactDetect, in the
  elevated-rate test at each background and in the no-coordination test at the quiet
  background, on the training folds (the busy-background no-coordination recordings are
  reported, not gated). In a document for readers: *"false alarms held to CoactDetect's
  level"*.
  A result is **admissible** if it was chosen within the budget and passes the
  close-events test.
- **contaminated null** — a surrogate null estimated over a context window that
  contains real coordinated events, which inflates the threshold. Avoided by
  spacing events wider than the widest context window.
- **The three inputs a simulated recording is built from** (Tony, 2026-09-28). Use these
  names, and only these, for them; "spacing" and "timing" were used for the first two in
  conversation and are retired.
  - **intervals** (code: `real_intervals`, `gap_source`) — the times **between coordinated
    events**, from one to the next. The bench draws them, with replacement, from the intervals
    measured in real baseline windows
    (`docs/learned/runs/2026-09-25-real-intervals/`): medians of 41.3 s fast, 25.1 s slow and
    24.8 s combined. **Frequency** is the same quantity as a rate (9.7, 22.0 and 25.3
    coordinated events per hour), but the two are not interchangeable: the bench draws whole
    intervals, so quote the median interval and say where a frequency came from. Not a
    **within-ROI interval** (one ROI's onset to its next), which the surrogate vocabulary's
    dead time and provisional floor below are about; say "within-ROI" when you mean that one.
  - **jitter** (code: `jitter_sec`) — the spread of calcium event onsets across the ROIs
    **within one coordinated event**, as an SD σ of each participant's onset about the event
    time. Measured from the half-width of the cross-ROI onset correlogram's peak
    (`tools/measure_jitter_correlogram.py`) and converted to σ by the tool's simulator
    calibration: **σ = 0.105 s fast, 0.131 s slow, 0.150 s combined** (the raw half-widths are
    0.186 s fast and 0.228 s slow,
    [`learned/runs/2026-09-23-jitter-by-group-66/`](learned/runs/2026-09-23-jitter-by-group-66/README.md);
    combined from `learned/runs/2026-09-23-jitter-correlogram-combined-senktide-ttx/`).
    Quote σ, or say you are quoting a half-width. For an unrounded Gaussian a pair's lag has SD
    σ√2 and the correlogram half-width is √(2 ln 2) · σ√2 ≈ 1.67 σ; the tool calibrates instead
    of using that ratio because frames, participation and chance pairs move the width. Not
    ***J***, the surrogate's jitter radius below (± 20 s for the event floor's null), which is
    how far a surrogate moves an onset, not a property of the data.
  - **participation** — the share of a recording's ROIs that take part in one coordinated
    event (0.20 fast, 0.38 slow, 0.25 combined at the bench's middle level). The explainer
    figures call the estimate of it **share of ROIs** (k ÷ number of ROIs, from 3 × excess
    triples ÷ excess pairs = k − 2); it is not "share of ROIs lit", which counts ROIs with an
    onset in one bin.
- **participant floor** — the recruitment level below which a detector stops
  finding events. Reported as recall broken down by participation fraction.
- **event floor** (ADR-0008; code: `bugarach.event_floor`, `bench.recording_floor`) — a
  window's minimum participation: the larger of 3 ROIs and the smallest number of co-active
  ROIs the window's own rigid-shift null (*J* = 20 s, 2 s co-activity window, 1,000 draws)
  reaches at most once per hour. It sets the detectors' `min_rois` and SPIKE-synch's `min_n`.
  Pages that mean this one say "event floor" or "the floor (ADR-0008)"; it is neither the
  **participant floor** above nor the **provisional floor *f*** below.
- **don't care** (ADR-0009 decision 2) — a planted event with fewer participants than its
  recording's event floor. It leaves recall, and a call matched to it leaves precision; both
  are counted and reported with every score.
- **bracketed** — a tuned setting sits strictly inside the grid the search walked, on every
  axis it could move. An open axis is **cap** (the search's extension allowance was used up),
  **edge** (at an end for another reason) or **limit** (the value cannot go further: 0, or one
  frame). Whether a limit counts as a bracket is open (the 2026-09-25 final-parameters report).
- **fresh seeds** — bench seeds nothing chose on (6000–6023 per background; 56000–56011 for
  the no-coordination recording; 66000–66011 for the elevated-rate recording). Distinct from
  the search's held-out seeds 49–96, on which the proposal is picked among the search's final
  candidates.
- **precision swing** (code: `MAX_PRECISION_DROP`) — the absolute difference in precision
  between the quiet and busy backgrounds; a budget.

## Surrogate vocabulary

Terms from the surrogate screen,
[`proposals/2026-09-10-surrogate-evaluation-overnight.md`](proposals/2026-09-10-surrogate-evaluation-overnight.md).
Added 2026-09-10, when that plan's review found them used undefined.

- **surrogate** — a resampled copy of a recording that keeps each ROI's own timing
  and destroys cross-ROI timing: the negatives a self-supervised detector trains
  against, and the null a detector thresholds against. Distinct from a
  **contaminated null** above, which is about *where* a null is estimated.
- **leak** — a difference between real data and a surrogate that is visible
  without any cross-ROI information. A model trained against a leaking surrogate
  learns the leak instead of coordination. The known one: uniform per-onset
  dither's sub-floor intervals.
- ***J*** — jitter radius: how far a dither may move one onset, ± seconds. Other
  surrogates' parameters are matched to it by root-mean-square displacement. For
  **rigid shift** it is the radius of each ROI's whole-train offset, and for a **shared
  offset** the radius of the one offset applied to every train; some pages call it the
  displacement or shift radius.
- **dead time, τ** — the shortest within-ROI interval the producer's event
  extractor can emit; the producer's to declare. ⚠ **Not SPIKE-synch's τ**, which
  is a coincidence window (see **ISI-adaptive**).
- **floor, provisional floor *f*** — the shortest within-ROI interval *observed* in
  real data, standing in for τ until it is declared; *f* is the value swept in its
  place. A floor observed on the same windows it is tested on makes real data score
  zero by construction.
- **known-bad control** — a surrogate built to fail one statistic. A statistic
  that does not flag it has no power there, and its verdicts there do not count.
  The rigid-shift report calls the same thing a **positive control**. ⚠ A control only
  shows power against the alternative it was built for: per-onset dither breaks
  intervals, which rigid shift never does, so it cannot show power against a leak rigid
  shift could have (the third murderboard of that report, 2026-09-17).
- **small-J control** — rigid shift at a displacement too small to move
  shared modulation (1.6 s on the fast stream). A scorer that separates real from rigid
  shift at 10–20 s but not at the small *J* is reading shared modulation, not
  sub-second coordination.
- **shared-modulation twin / independent-modulation twin** — synthetic recordings with
  no events whose ROIs' rates follow one slow sinusoid (shared) or one each
  (independent). The first separates from its rigid shift for any scorer that sees
  shared modulation; the second must read chance.
- **count baselines** — zero-parameter scorers run through the same thresholds and
  checks as a trained model: `count_share` (share of ROIs with an onset within ±2
  frames), `count_excess` (that minus its 30 s moving mean) and `slow_modulation` (the
  share averaged over 10 s). `tools/tube_self_supervised.py`.
- **destruction test** — whether a surrogate removes planted cross-ROI
  coordination. A surrogate can keep everything real data has and still keep the
  coordination too; a do-nothing surrogate must fail this test.
- **generation window / analysis window** — the span a surrogate is generated over
  (the producer's baseline window, or the whole recording where a folder declares
  no regions), and a 60-second cut of it, the unit its statistics are computed on.
  "Analysis window" here is the 60-second cut, not the producer's
  `analysis_start_sec`/`analysis_end_sec` span.
- **rigid shift** — a surrogate that slides each ROI's **whole** train by its own offset
  drawn in ±*J*, keeping that ROI's rate and intervals while destroying alignment
  between ROIs. Published as whole-train shifting (Pipa, Riehle & Grün 2007; Pipa
  et al. 2008; Louis, Borgelt & Grün 2010). ⚠ The published form **wraps** the
  train; this project's does not, and drops onsets pushed past the window's end.
  ⚠ The published form also shifts each **trial** separately (Stella et al. 2022 use a
  25 ms dither); this project shifts a whole recording as one trial, by 10–20 s.
- **shared offset** — the control for rigid shift: **one** offset applied to every
  ROI of a recording. Each ROI's train moves exactly as rigid shift moves it while
  the ROIs stay aligned, so a classifier that separates real from a shared offset is
  reading a per-ROI or edge artifact rather than removed coordination.
- **label-free threshold** — an operating point set from a recording's own surrogate:
  scanning thresholds downward from the top, the last one before the model calls more
  than a stated number of events per 10 minutes on any of three rigid shifts of that
  recording. Reads no labels. Scanned downward because the event count is not monotone:
  low enough, the whole recording merges into one detection. ⚠ It caps the rate on the
  shifts, not on the recording, so a model can call well above the stated rate on the
  recording itself; and where no threshold ever exceeds the rate the scan falls to the
  grid's lowest value, which the tool records. The idea is closer to a surrogate
  threshold than to CFAR's (see **adaptive-threshold vocabulary**): Dard et al. 2022 set
  their event threshold the same way, at the 99th percentile of a per-cell circular
  shift.
- **oracle threshold** — the F1-best threshold chosen **on planted truth**: a
  comparison, never a usable rule. The rigid-shift report calls it the **truth-reading
  threshold**. ⚠ Not a ceiling: it is picked on two validation recordings, and a
  label-free threshold can score above it on held-out ones. ⚠ Distinct from the parity **oracle**
  under *validation vocabulary*, which is a MATLAB reference output.

**Shared-activity vocabulary** — added 2026-09-17 with
[`learned/shared_rate_change/`](learned/shared_rate_change/README.md).

- **shared modulation** — every ROI's onset rate rising and falling together without any
  two onsets being aligned, at any timescale. Distinct from a **coordinated event**, where
  onsets align within a fraction of a second.
- **shared rate change** (formerly *slow co-modulation*, *slow shared modulation*, and
  *co-modulation*) — shared modulation over a minute or more. **It has nothing to do with
  the slow stream**: it is measured on fast, slow and combined alike, and the old name's
  "slow" meant only the timescale. Tony renamed it on 2026-12-10 because the old name read
  as a stream to people and to sessions alike. For scoring and tuning it is background
  ([ADR-0006](adr/0006-a-false-alarm-is-coincidence-the-event-rates-explain.md) decision 2);
  what it is in the preparation is open. Dated run folders, review records and darkroom
  folders keep the old name.
  **For a lay audience: "busy spells"** (Tony, 2026-12-10, tentative): stretches of minutes
  when the whole population is busier, as against a coordinated event, everyone at once. Not
  "waves", "mood" or anything "slow".
- **drift** — avoid. Earlier pages use it for shared rate change, but to an imaging reader
  it means baseline fluorescence drift or motion drift, which are artifacts. Say
  **shared rate change**.
- **excess coincidence** — onset pairs between distinct ROIs at a given lag *ℓ* (not τ,
  which is the dead time above), pooled over
  ROI pairs and recordings, divided by the count expected if each pair's onsets fell
  independently at its observed totals, minus one. 0 means no more than chance at the
  window's average rates; summed over every lag to the window's length it is zero by
  construction. The **population cross-correlogram** is excess coincidence against lag
  (Perkel, Gerstein & Moore 1967).
- **peak / shoulder / dip** — on that correlogram: a narrow excess at sub-second lags, a
  broad low excess out to tens of seconds or minutes, and a **dip**, fewer pairs than
  chance at a given lag. Each is a shape, not a cause: what produces it is argued
  separately, and the zero-sum construction above means a peak somewhere forces a
  deficit elsewhere.
- **arm** — one treatment of the same recording measured the same way: the recording as
  it is, a surrogate of it, or the recording with something removed. Every arm is
  divided by a **null** chosen to share everything with it but the structure under test.
- **count-variance ratio** — the variance of the population onset count (onsets summed
  over ROIs in a bin) divided by its variance after a **circular shift of the same
  onsets**; 1 means no shared structure at that bin width. What a detector that counts
  lit ROIs responds to. Schluter's (1984) variance ratio; it grows with the number of
  ROIs for the same pairwise correlation.
- **circular shift** — each ROI's whole train slid by its own lag, wrapping around the
  window: removes the relations between ROIs at timescales shorter than the lags. With lags
  drawn independently over the whole window, as here, that is nearly every timescale; with
  lags spread only about 2 s × the number of ROIs, as in the coordination estimator's
  **shuffled copy**, a shared change slower than that span survives into the copy (see
  **shared rate change**). The assessor's null.
- **block control** — the circular shift done inside each fixed block (2 minutes on the
  shared rate change page) separately. Keeps every ROI's count per block, so it keeps
  shared change in block counts **from any source, events included**. In the code,
  `surrogates.window_circular_shift`, registered as a known-bad control. A variant of
  interval jitter, which re-places onsets independently inside fixed windows.
- **elevated-rate test** (formerly *promiscuity probe*; see its main entry above) — in
  this section's sense, the benchmark generator's whole-field dense block (`hot_window`
  in `generator_spec.json`, 1,200–1,500 s): every ROI's rate raised at once, so it is
  also shared drift.
- **lit** — an ROI with at least one onset in the bin being counted. "Share of ROIs lit"
  is a count of ROIs, never of onsets.
- **mask-matched null** — the null for an arm with stretches of time cut out of it.
  Deleting onsets inside detected episodes cuts gaps that are shared across ROIs, so the
  null has to carry the same gaps or they are scored as shared change. Built by shifting
  each ROI circularly **inside the surviving stretches**, which keeps its onset count and
  leaves the gaps where the arm has them.
- **effective mice** — Kish's effective sample size on the weights a pooled number
  actually uses, so a count of animals cannot stand in for how many the estimate leans
  on. Fewer than the animals counted whenever the weights are uneven.

Added 2026-09-16, with the label-free detector work:

- ***line*** (detector axis, a proper name like **CoactDetect**) — a learned detector
  that smooths each ROI on its own, bounds each ROI's vote in **height** with a sigmoid,
  averages those votes over ROIs, and judges the result against its own background with
  a difference of Gaussians. `src/bugarach/learn/nets/line.py`. ⚠ The bound is on height
  only: a bursting ROI holds its vote for longer, and the stage after it reads the time
  course, so a burst still counts as more than one onset. This entry said "votes once"
  until 2026-09-17.
- ***line_bound*** — `line` with each ROI's vote also bounded **in time** (scaled
  wherever its local mass exceeds one onset's) and its empty-field floor subtracted. Two
  changes, so a difference from `line` is not attributable to either alone.
  `src/bugarach/learn/nets/line_bound.py`.
- ***line_length*** — `line` with its orientation channels removed: the registered
  ablation that says what the second sensor is worth.
- **relative length** — the share of a field that is lit at one moment: `line`'s
  first sensor, a **mean** over ROIs rather than a tally, so it does not move with
  ROI count.
- **orientation, as temporal concentration** — `line`'s second sensor: the count at a
  narrow smear divided by the count at the next wider one, one channel per adjacent
  pair. Near 1 when the lit ROIs arrive together, well below 1 when they are gathered
  only as the smear widens. ⚠ **Not the orientation of the raster image.** These
  models are permutation-invariant over ROIs and the encoder sorts rows by rate, so a
  tilt is a fact about row order, which no order-free model reads.

## Synthetic-validation vocabulary

Added 2026-10-23 with [`goals/synthetic-validation.md`](goals/synthetic-validation.md).
- **source** — one generating process of coordinated events, with its own participation, jitter,
  intervals, membership rule and (optionally) latency template. Not a **stream**: fast and slow
  are streams, and a stream may carry several sources.
- **condition** — one grid point of a synthetic sweep (one participation, jitter, event count and
  background), simulated as several recordings. In this vocabulary never "cell", which is an ROI
  (the radar section's "cell under test" is a time bin, a third sense). The Aim 1a record's
  `cell` key and `cell()` function predate this entry and mean a condition.
- **absolute K** — the synthetic sweeps set the assessor's threshold as a count of cells (K = 3,
  4, 6 of 33). It is not the percentage K above and does not transfer across field sizes.
- **Aim 1a backgrounds** — 0.01 and 0.05 Hz per cell. They are not the bench's quiet and busy
  regimes (0.0052 and 0.0190 Hz): 0.01 Hz is close to the lab's measured 0.0096 Hz, and 0.05 Hz
  is the retired default, about 5× busier.
- **membership** — which ROIs take part in an event. **Random** draws a fresh set each event; an
  **assembly** is a fixed set reused across events. **Reuse** E/M is events per assembly.
- **latency template** — a fixed leader-to-follower offset per ROI for one source, under the
  event's jitter. What SPIKE-order and the synfire indicator look for. To a population-count tool
  a template adds to the jitter (derived, not yet simulated; on average over random membership),
  so the two cannot be told apart there.
- **population-count tool** — one that sees only how many ROIs are active in each window or bin:
  the coordination-rates tool, the assessor, the count detector. **Cell-by-cell statistics**
  (`bugarach.assembly`, an order indicator) see which ROIs are active together.
- **exchangeable limit** — ROIs interchangeable within events: no fixed membership and no order.
  Assemblies converge to it as they multiply if the total number of events is fixed (if each
  brings its own events, they do not); the order signal of M templates falls as 1/√M (simulated
  at fixed events only). The August synfire null, which permutes which ROI owns each onset
  across the baseline window, approximates it and also moves background onsets.
- **window sharing g_n** — the chance that n onsets of one event fall in the same counting window
  (`learned/synthetic_validation/theory.py`). It is why the coordination-rates tool needs a
  window wider than the jitter.
- **at-most-one-event term** — the part of the coordination-rates tool's prediction that comes
  from events being at least 20 s apart, so a window never holds two; a Poisson event train
  would not have it.
- **joint fit** — jitter, participants and event rate fitted together to the coordination-rates
  tool's pair and triple counts at its three windows.
- **order indicator F** — net agreement of pair lead signs with an order of the ROIs, as a share
  of pair co-participations (`learned/synthetic_validation/order_limit.py`); not Kreuz's
  Synfire Indicator, which is normalized by all spikes. **Score sort**: order by each ROI's net
  lead count. **Local search**: moves of single ROIs from there while F rises. **No-order
  bias** F₀: the F an order-free recording still shows, because a finite run has net signs by
  chance; F₀ ≈ c/√n̄, where **n̄** is the mean number of events a pair of ROIs shares. The
  **no-order constant** c is derived for the score sort, c = √(4(k + 1)/(3πN))
  (`learned/synthetic_validation/kendall_w/`), and fitted for the local search.

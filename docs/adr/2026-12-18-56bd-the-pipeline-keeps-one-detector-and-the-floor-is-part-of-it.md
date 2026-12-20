# ADR 2026-12-18-56bd: The pipeline keeps one detector, and the floor is part of it

Status: Proposed, 2026-12-18. Drafted at Tony's request the same day. He said *"coact and loco are
nearly identical. i think we keep one or two more. SCE we know is promiscuous and i see no reason to
continue working with it. we need to focus on finishing the project. my gut feeling is floor should
be part of the detector, not a separate step"*, then *"draft the ADR, leave W open"*. On learning
that the two detectors of the first draft share one count and one null, he said *"yes, revise the
ADR to one detector"*.

**Updated 2026-12-20 with the treatment test and design B's specification. Still Proposed, and the
choice between A and B is not made.** Tony, the same day: *"Go ahead and update the adr but I won't
make a decision until I've seen the output on final data."*

## Context

The route to calls ([ADR 2026-11-17-b16b](2026-11-17-b16b-the-route-to-calls-has-three-human-reviews-and-a-treatment-l.md))
has searched and run every coded detector: CoactDetect, LoCo, binned SCE, locust (key `cicada`),
SPIKE-synch (key `sync`), rate+context and the count family. The event floor
([ADR-0008](0008-the-event-floor-is-set-per-window-from-its-own-null.md)) is a separate step.
`tools/detect_with_floors.py` computes it for each analysis window from that window's own onsets.
It is the smallest number of co-active ROIs that a null reaches by chance at most once an hour, and
never less than 3. The tool then hands the floor to each detector from outside, as the window's own
floor and as its baseline's floor ([ADR 2026-12-13-c4e1](2026-12-13-c4e1-floors-are-shown-under-three-nulls-until-directed-review.md)).
The default null is rigid ±20 s.

The detector settings were searched on replicants built from baseline windows only (stage 1 is
baseline-only, [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)).
Nothing in the tuning has seen a change in event rate the size a treatment brings. The floor is the
only part computed for each treatment window.

### What the treatment-1 instrument check showed

The check ([ADR 2026-12-13-93c3](2026-12-13-93c3-treatment-1-windows-may-be-read-to-check-the-instrument.md))
read the 2026-12-16 detection on the final senktide/TTX export (`senk-ttx_final_20261215`) and on
the APV+CNQX r5 export (`apv-cnqx-then-gz_4x_20261209_v2`), at fd15e6a with the rigid ±20 s null.
The outputs are in the darkroom, in `2026-12-18-senk-coact-check/treat1_explainer-route/`. The
groups were pooled, and no group or treatment is compared here.

- **CoactDetect and LoCo call the same events.** At each window's own floor, 98–100 % of
  CoactDetect's baseline calls have a LoCo call within 1 s, on every stream of both exports. At
  the same floor the two make the same number of calls to within 2 %, across all windows.
- **The floor does most of the work under senktide.** Senktide raised the event rate by a median
  of 2.4–2.9×, over 29 slices. The own floor on the fast stream rose from a median of 6 to 20 ROIs.
  At that floor, CoactDetect's and LoCo's calls per hour stayed flat on fast. At the baseline floor
  the same detectors rose in 25 of 29 slices, in step with the rate rise (Spearman 0.85–0.88).
- **SCE does not hold even with the floor.** It has the same distinct-ROI count and the same floor
  as CoactDetect. Under senktide its calls at the own floor still rose 5–14× on the slow and
  combined streams (median calls per hour, 3 → 42 slow and 9 → 45 combined), against 3 → 18 and
  3 → 9 for CoactDetect. What separates them is CoactDetect's null, which is local in time. SCE's
  null spans the whole window.
- **Three detectors cannot use the floor the way it is meant.**
  - SPIKE-synch takes it as `min_n`, a count of onsets rather than of distinct ROIs, so one ROI
    with a burst of onsets can meet it alone.
  - rate+context and locust have no participation setting. They run without the floor, and a call
    counts as reaching the floor when the ROIs within ±1 s of it are enough. Under a rate surge
    more ROIs fall within any ±1 s, so more calls reach the floor without the detector doing
    anything different.
  - SPIKE-synch, rate+context and locust all rose under senktide at their own floor.
- **APV+CNQX shows the coupling in the other direction.** Its event rate fell to about a fifth,
  and every detector's calls fell with it, at either floor.

### The detector that remains, and its two floor designs

CoactDetect and count_sliding's local-rate mode are one method. Both count the distinct ROIs with
an onset in a sliding window. Both compare that count with the same exact null,
`bugarach.detectors.sliding`: a Poisson-binomial built from each ROI's chance of being caught when
its own events are shifted around a local context. They differ only in where the threshold comes
from:

| | design A: CoactDetect | design B: count_sliding, local-rate threshold |
|---|---|---|
| local context | 60 s, centred on the moment | ±W |
| test | Gaussian tail of the null's mean and SD, at α | exact quantile of the null, at a calibrated percentile |
| floor | the event floor (rigid ±20 s by default), given as `min_rois` from outside | none: the local quantile is the floor, never below 3. `local_keep_floor` adds the event floor on top |

Design B already puts the floor inside the detector. It is on the branch
`feat/local-rate-threshold`, which is not merged.

### Design B, as tested

The version of B that did best, and the one Tony is asked about, is this. The analysis window is
cut out first and analysed alone, so nothing outside it can change a threshold.

1. **Count.** At every moment, the distinct ROIs with an event onset in the last 1 s.
2. **First look.** Each ROI's onsets within ±20 s of the moment give its chance of an onset in any
   1 s. If the ROIs were independent, those chances fix how often each count would occur. The
   threshold is the smallest count reached at most 0.01 % of the time, and never below 3 ROIs.
3. **Second look, the two-pass guard.** The onsets inside first-look calls are left out of the
   rates, and the threshold is set again for every moment. A large coordinated event then no longer
   raises the threshold for itself or its neighbours.
4. **Call.** Where the count reaches the second threshold. Runs at most 1 s apart are joined.

There is no separate floor: the threshold of step 3 is the floor, and it moves with the event rate.
The 0.01 % was calibrated, not chosen: it is the loosest level on the grid tested that kept chance
calls at or under 1 per hour on simulated twins, and it came out the same on all three streams of
both cohorts. `tools/make_design_b_explainer.py` draws the steps by running the detector on
simulated onsets.

### The treatment test, on simulated twins of the final data

Run 2026-12-19 on twins built from both final exports (`senk-ttx_final_20261215`, 66 recordings;
`apv-cnqx-then-gz_4x_final_20261219`, 14 recordings). Settings were calibrated on one half of the
recordings and scored on the other (38 and 8 recordings, 3 seeds). Combined stream, treatment
window, pooled over the bench's rate courses:

| | false calls per hour | recall, twin's own participation | recall, half that participation |
|---|---|---|---|
| senktide/TTX, A with ADR-0008's floor | 0.03 | 0.80 | 0.48 |
| senktide/TTX, A with a calibrated floor | 0.75 | 0.97 | 0.74 |
| senktide/TTX, B (±20 s, two-pass) | 0.48 | 0.99 | 0.83 |
| APV+CNQX then GZ, A with ADR-0008's floor | 0.00 | 0.85 | 0.48 |
| APV+CNQX then GZ, A with a calibrated floor | 1.04 | 0.96 | 0.78 |
| APV+CNQX then GZ, B (±20 s, two-pass) | 0.54 | 0.99 | 0.85 |

The calibrated A in this table is the floor alone, without CoactDetect's local test. With the local
test at its tuned α the recalls are the same to within 0.003, and the false calls are 0.68 and 0.92
per hour.

- **B recalls more than calibrated A, with fewer false calls, in all three streams of both
  cohorts.** The gain is largest for events with few ROIs. W between ±20 and ±60 s gives nearly the
  same result.
- **The two fail in opposite places.** In the first 10 s after the rate drops to a fifth, A makes
  88 (senktide/TTX) and 105 (APV+CNQX then GZ) false calls per hour, and B makes none. In the first
  10 s after a sharp 4× rise, B makes about 6 (senktide/TTX) and A none.
- **The bench is harsher than a real window in one way.** Its rate changes inside the scored
  window. A real treatment window starts 2 minutes after the solution change.

### Both designs on the real final recordings

Run 2026-12-20 on every analysis window of both final exports, groups pooled, as a check of the
detectors and not a comparison of groups or treatments (`tools/detect_floor_designs.py`; A here is
the calibrated floor with CoactDetect's local test). No recording failed.

- **B finds most of what A finds, and more.** It has a call within 1 s of 92–99 % of A's calls in
  baseline, senktide and TTX windows. On the fast stream under APV+CNQX and under gabazine, where
  events are few, that falls to 86 % and 82 %.
- **The difference is largest under senktide.** B makes 3.4 times A's calls on fast, 2.2 times on
  combined and 1.4 times on slow. In baseline, TTX, APV+CNQX and gabazine windows the ratio is 0.9 to 1.5. A has one floor for
  the whole 20 minutes, and the busiest minutes set it (median 13 ROIs on fast under senktide). B's
  threshold comes down again when the surge passes.
- **Chance does not explain B's extra calls.** When each ROI is shifted on its own by up to 20 s,
  both designs fall to at most 1.6 calls per hour, averaged over the windows of any period.
- **The extra calls are as tightly timed as A's.** When each ROI is shifted by up to only 2 s, about
  the same share of calls survives in both designs (under senktide, 36 % for each on combined, and
  21 % for A against 17 % for B on fast). A
  shared surge lasting many seconds would survive that shift.
- **What this cannot show** is whether a call is a coordinated event a person would accept. There
  is no ground truth in a real recording; that is what the raster pages are for.

### Why no second detector

A second detector is worth keeping only if it could disagree for a different reason. None of the
candidates can:
- SCE uses the same count with a null that spans the whole window, and inflates.
- SPIKE-synch, rate+context and locust cannot take a floor counted in distinct ROIs, and inflate.
- The learned models count too. `line` counts lit ROIs against its own background, and was not
  separable from CoactDetect in the supervised bake-off. `chorus` was measured not to train.

The measures over a null that
[ADR 2026-12-13-b75a](2026-12-13-b75a-the-export-is-the-list-of-coordinated-events-and-each-window.md)
decision 4 keeps as instrument checks do reach coordination another way. The excess of pairs and
triples, observed ÷ expected co-active pairs, the top-eigenvalue excess and the correlogram peak
test describe a window, not single moments. So they cannot replace a detector, but they can check
one.

## Decision

1. **The pipeline keeps one detector: the sliding distinct-ROI count tested against its local
   null.** Stages 3 to 5 of b16b's route search, tune, run, review and export it and no other.
   - Two floor designs go into the treatment test: design A (CoactDetect with the event floor
     inside it) and design B (count_sliding's local-rate threshold). The test keeps one, and the
     other leaves the pipeline.
   - These leave the pipeline now: LoCo, which duplicates design A; binned SCE, which inflates even
     at the floor; and SPIKE-synch, rate+context and locust, which cannot take a floor counted in
     distinct ROIs.

   Their code, tests and parity record stay in the repository as history
   ([ADR-0003](0003-parity-was-the-inheritance-not-the-contract.md)). Leaving the pipeline is not a
   finding about them on other data.
2. **The floor is part of the detector, not a step before it.** The detector sets its own
   threshold from the window it is given. There is no separate floor tool feeding it.
   - In **design A**, the detector computes the event floor itself, from that window's onsets. It
     calls a moment only when the count passes both the floor and the local test. The floor's null
     is a setting of the detector.
   - In **design B**, the threshold is set from each ROI's local rate within ±W, never below 3
     ROIs. That threshold is the floor.

   [ADR-0008](0008-the-event-floor-is-set-per-window-from-its-own-null.md)'s definition of the
   floor (one chance call per hour, a minimum of 3 ROIs, a 2 s co-activity window, set per window)
   is unchanged. Only where it is computed moves.
3. **The independent check is made at the level of the window, not by a second detector.** For
   each slice and stream, the change in the detector's calls per hour from baseline to treatment 1
   is set beside the change in the instrument checks named above (b75a, decision 4):
   - the excess of pairs and triples;
   - observed ÷ expected co-active pairs;
   - the top-eigenvalue excess;
   - the correlogram peak test.

   A slice where the detector and these measures move in opposite directions is flagged for review.
   They stay instrument checks and are not exported as results.
4. **Left open, and decided by measurement, not by this record:**
   - which **floor design** is kept, A or B. The treatment test favours B. Tony decides after
     seeing both on the final recordings;
   - if B is kept, its settings. The proposal is W = ±20 s with the two-pass guard, at 99.99 %,
     without the event floor on top (`local_keep_floor` off);
   - **which null** sets design A's floor.
     [ADR 2026-12-13-c4e1](2026-12-13-c4e1-floors-are-shown-under-three-nulls-until-directed-review.md) stands: rigid ±20 s, rigid ±5 s and
     interval jitter are all computed and shown until Tony settles one in directed review;
   - **own floor or baseline floor** for a treatment window. Both stay shown, as c4e1 says. Each is
     a setting of the detector, not a pipeline variant;
   - the **learned models**, which this record does not address
     ([ADR 2026-11-16-4feb](2026-11-16-4feb-the-learned-models-are-off-hold-on-the-reviewed-tracked-coho.md)).

## Consequences

- **The treatment test of b16b step 10 is done, on both floor designs** (results above). It used
  the treatment bench of [ADR-0013](0013-the-bench-simulates-treatment-periods.md). The instrument
  check above was the evidence that treatment windows break the detectors as tuned, which is the
  condition step 10 waited on.
- **If B is kept, "CoactDetect" is no longer the pipeline's detector.** Methods text has to name and
  describe B. CoactDetect's tuned settings, and the choice of null for a separate floor, stop
  mattering to the pipeline.
- **Two branches have to land on `main` first.** `feat/local-rate-threshold` carries design B, the
  rate-window sweep and the treatment bench; it changes 16 files and about 2,900 lines. The step-3
  search tool, `tools/search_on_replicants.py`, is only on `twin-rate-change`.
- **Design A gains its floor.** It computes `bugarach.event_floor.window_floor` for its own window,
  under a named null. `tools/detect_with_floors.py` becomes a runner over one detector.
  `own_floor` and `baseline_floor` become settings of the detector.
- **The search, the review pages and the export cover one detector.**
  - `search_all_settings.py`, `search_on_replicants.py` (once it lands), the Review B pages and
    `calls.csv` drop the others.
  - A run of any detector that left needs a stated reason and is not part of the route.
- **The window-level agreement check is new work.** It reads `windows.csv` and the instrument
  checks, and covers fewer slices than detection. The pair and triple solve found no solution in
  23 of 66 senktide/TTX fast-stream baselines (step 1, 2026-12-16), so a slice it cannot solve is
  marked unchecked, not as agreeing.
- **This narrows b16b step 4's detector list** and moves the event floor into the detector. Both
  records stay in force otherwise.
  [ADR-0010](0010-tune-train-and-review-against-the-data-as-they-are.md) part 6 (no call is
  removed) needs no exception, because no detector is counted against a floor from outside.
- The pipeline page and the goal page are updated when this is accepted.

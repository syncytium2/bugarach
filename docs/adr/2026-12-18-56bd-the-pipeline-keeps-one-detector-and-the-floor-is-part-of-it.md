# ADR 2026-12-18-56bd: The pipeline keeps one detector, and the floor is part of it

Status: Proposed, 2026-12-18. Drafted at Tony's request the same day. He said *"coact and loco are
nearly identical. i think we keep one or two more. SCE we know is promiscuous and i see no reason to
continue working with it. we need to focus on finishing the project. my gut feeling is floor should
be part of the detector, not a separate step"*, then *"draft the ADR, leave W open"*. On learning
that the two detectors of the first draft share one count and one null, he said *"yes, revise the
ADR to one detector"*.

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
`feat/local-rate-threshold`, which is not merged. Its sweep over W is done and waits on Tony:
±10–30 s held false calls near 1 per hour through rate steps, and the whole-window setting gave
false calls in floods on rate courses.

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
   - which **floor design** is kept, A or B;
   - design B's **W**, its guard, the two-pass rule, and whether the event floor is kept on top
     (`local_keep_floor`);
   - **which null** sets design A's floor.
     [ADR 2026-12-13-c4e1](2026-12-13-c4e1-floors-are-shown-under-three-nulls-until-directed-review.md) stands: rigid ±20 s, rigid ±5 s and
     interval jitter are all computed and shown until Tony settles one in directed review;
   - **own floor or baseline floor** for a treatment window. Both stay shown, as c4e1 says. Each is
     a setting of the detector, not a pipeline variant;
   - the **learned models**, which this record does not address
     ([ADR 2026-11-16-4feb](2026-11-16-4feb-the-learned-models-are-off-hold-on-the-reviewed-tracked-coho.md)).

## Consequences

- **The next measurement is the treatment test of b16b step 10, on both floor designs.**
  - The replicants follow a treatment's rate course
    ([ADR-0013](0013-the-bench-simulates-treatment-periods.md)): a step up sized to senktide and a
    step down sized to APV+CNQX, with coordination planted at known participation.
  - Each design is scored for false calls per hour and for recall, under each null, at the own
    floor and the baseline floor.
  - The result picks the design, W and the null, and shows what a floor that climbs under a surge
    costs in recall.
  - The instrument check above is the evidence that treatment windows break the detectors as tuned,
    which is the condition step 10 waits on.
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

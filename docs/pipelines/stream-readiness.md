# Pipeline: stream readiness — from an export folder to calls, once per stream

**Use it when** a new or revised export folder becomes the default and each stream (fast, slow,
combined) needs detector calls on it that rest on settings chosen for that folder.
**It produces** per stream: a measured record of the baseline, a simulated bench built from it, a
check that the measuring tools recover what was planted at those values, searched detector
settings, and `detections.csv` on the folder.
**Cost:** stages 1 and 3 are minutes to an hour on 12 workers; stage 5 is one overnight per
stream on WSMIP065.

> **Working material, not murderboarded.** For sessions in this tree.
>
> ⚠ **This is not [`../pipeline.md`](../pipeline.md).** That page is the product loop Tony
> dictated on 2026-09-04 and it names the steps. This page is the commands that walk those steps
> for one stream, as they ran in September, joined to the synthetic-validation checks
> ([ADR-0020](../adr/0020-one-route-from-a-folder-to-calls-per-stream.md)).

**Where this came from.** The stages were run for all three streams between 2026-09-21 and
2026-09-25, as three sets of commands recorded in three places (`bench_combined.py`'s docstring,
[`handoffs/2026-09-21-slow-bench.md`](../handoffs/2026-09-21-slow-bench.md) and
[`handoffs/2026-09-25-overnight-final-parameters.md`](../handoffs/2026-09-25-overnight-final-parameters.md)).
Stage 3 is new: it is Aim 1 of [`goals/synthetic-validation.md`](../goals/synthetic-validation.md).
Every command below was checked against the tool's `--help` on 2026-11-11.

**The rulings it rests on:** baseline only (FOUNDATIONS §9); the folder is the input and a known
contamination stops the work (CLAUDE.md); a false alarm is coincidence the rates explain
(ADR-0006); the floor is per window (ADR-0008); the elevated-rate test has its own recording
(ADR-0009); events are planted at measured gaps (ADR-0010); treatment recordings at rate levels (ADR-0013); no decoys (ADR-0019); coded
detectors, synthetic first (ADR-0021); close events as an axis of set separations (ADR-0022).

**Revised 2026-11-17, accepted by Tony the same day**
([ADR 2026-11-17-b16b](../adr/2026-11-17-b16b-the-route-to-calls-has-three-human-reviews-and-a-treatment-l.md)):
Tony's ten-step route adds three reviews by eye (after stages 3, 5 and 8b below) and a treatment
half after stage 7. Treat1 is APV with CNQX, treat2 is GZ, high K⁺ is a positive control
([ADR 2026-11-16-e860](../adr/2026-11-16-e860-treat1-is-apv-plus-cnqx-treat2-is-gz-and-high-k-is-a-positiv.md));
learned models are trained in stage 5 beside the coded search
([ADR 2026-11-16-4feb](../adr/2026-11-16-4feb-the-learned-models-are-off-hold-on-the-reviewed-tracked-coho.md)).
Tony's step numbers are given beside each stage.

## The route, as commands

`<run>` is one dated folder under `docs/learned/runs/`. `<stream>` is `fast`, `slow` or
`combined`.

### Stage 0 — the folder

    bugarach check <folder> --against default
    python -m bugarach.dataset

**Gate: the check exits 0, and `dataset.default()` does not refuse.** The check fails on a
recording the producer's `roi_identity.tsv` does not PASS, and on an ROI label that moved since
the folder it replaces with no `roi_map.csv` row saying so; at each threshold, compare with that
threshold's previous folder (`--against <role>`). A folder segmented from different masks (L0.7
against L0.5) moves every event a little, so it is compared with `--tolerance 0.2`, which
matches labels by events within 0.2 s and fails only a label another cell clearly holds
([ADR 2026-12-10-9d16](../adr/2026-12-10-9d16-a-re-segmented-export-is-checked-against-its-predecessor-by.md)).
Both checks were added after r5's 20261023_452 shipped
labelled by store position, ten labels one below the viewer's ids and a duplicate cell in place
of one the ruling kept
([ADR 2026-12-10-aa08](../adr/2026-12-10-aa08-a-new-export-is-checked-for-roi-identity-and-against-the-one.md)).
The default is r5 labelled by viewer id,
`apv-cnqx-then-gz_4x_20261209_v2`, with its 3x and 5x siblings read by name
(`current_export.toml`, [FOUNDATIONS](../FOUNDATIONS.md) §0), and it does not refuse. Stage 1
has run on it at all three thresholds, and the coverage report after it. The stop is what a
week of analyses over four contaminated recordings earned (2026-09-10 to 2026-09-17), and it
still triggers on any folder whose note declares a contamination.

*History:* from 2026-10-05 the default, the September `senktide_ttx` folder, was stopped
([todo](../todo/2026-10-05-the-pinning-census-undercounts-on-the-default-folder.md)), and this
gate said stages 2 to 5 could only be rehearsed. That folder is archived and never read again
([ADR 2026-11-13-43ba](../adr/2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md)).
The two exports of this study before r4 were stopped in turn, on 2026-12-02 and 2026-12-03.

### Stage 1 — characterize the baseline, per stream

    python tools/measure_jitter_correlogram.py --streams fast slow combined --out <run>/jitter
    python tools/measure_coordination_rates.py --out <run>/rates
    python tools/measure_real_intervals.py --out <run>/intervals
    python tools/remeasure_bench.py --jitter-record <jitter> --rates-record <rates>            # fast
    python tools/measure_slow_bench.py --stream slow --jitter-record <jitter> --rates-record <rates>
    python tools/measure_slow_bench.py --stream combined --jitter-record <jitter> --rates-record <rates>

~~Then transcribe each record into its module (`bench.py`, `bench_slow.py`, `bench_combined.py`).~~

⚠ **The transcription step is retired.** The September benches in those three modules are
stale and are not re-measured onto any later folder
([ADR 2026-11-13-43ba](../adr/2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md),
decision 2), and the settings tuned on them are stale too
([ADR 2026-12-01-c7e4](../adr/2026-12-01-c7e4-the-shipped-bench-and-its-settings-are-stale.md)).
What replaces a bench module is a twin for every recording and a sweep along every feature,
built from the per-recording records
([ADR 2026-11-24-1063](../adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md);
*Owed*, item 11). So `remeasure_bench.py` and `measure_slow_bench.py` still run here, with
`--no-write`, for the record they print, and nothing is copied into a module. On r5 the stage 1
runs did exactly that ([4x](../learned/runs/2026-12-10-stage1-r5-viewerid-4x/README.md)). Then the coverage
report places every recording on every bench feature (1063, decision 5):
`tools/measure_coverage.py`, [record](../learned/runs/2026-12-10-coverage-r5-viewerid/README.md).
⚠ `MEASURED_ROLE` in the three modules still says `default` (`bench.py` line 253), so the
re-measure tools read r5, and without `--no-write` they would overwrite the September record
each module names with r5 values. Retiring the constant is owed, and no ruling has said how.

*As written before the retirement:* **Gate: `pytest tests/test_bench_is_measured_on_the_declared_folder.py tests/test_bench_slow.py
tests/test_combined.py`.** A constant that disagrees with its record is refused. The
transcription is by hand, and that is the route's weakest joint (*Owed*, item 5). Since ADR
43ba those tests compare each September record with the `senktide_ttx` table by name, so they
guard the stale modules against an unmeasured edit and say nothing about r5.

### Stage 2 — the stream profile

    python -m bugarach.stream_profile

Prints, for each stream, the cells, participants, jitter and backgrounds the next stages will
use, the record they came from and how many decoys the bench still plants.

**Gate: `pytest tests/test_stream_profile.py`.** The profile holds no number of its own, so a
stream cannot have two answers. Earned on 2026-11-11: the recovery scripts typed 33 cells and
0.0096 Hz where the benches hold 32 cells and a measured background per stream.

### Stage 3 — do the measuring tools recover what was planted, at this stream's values?

    python docs/learned/synthetic_validation/aim1_lab_regime.py

One planted source at each of the profile's participation levels and both backgrounds; the
coordination-rates tool and the joint fit are run blind.

**Gate: per stream and level, participants and event rate within 10 % of planted at the
median, and the jitter's interquartile range containing 1.** Where a level fails, the
characterization of that stream at that level is not trusted, and the bench value it would set
is marked as chosen, not measured. On 2026-11-11 (September's values, 20 simulated recordings
per row) the two larger levels of every stream pass on participants and rate; jitter passes at
6.7 cells and above and fails at 3 to 4 cells, where it reads about twice the planted value
([goal page](../goals/synthetic-validation.md), *Aim 1a at the lab's values*).

### Review A — synthetic beside real (Tony's step 3)

**Gate: Tony looks.** One page per stream draws simulated recordings and real ones the same way,
with the same correlograms. Where the folder exists at two thresholds (the tracked cohorts: 4×
and 3× sigma_est), the page draws each real recording at both. **Both thresholds run in
parallel** through the whole route (Tony, 2026-11-17), each as its own walk. **No tool builds this page yet** (*Owed*, item 10).

### Stage 4 — budgets

    python tools/measure_slow_budgets.py --bench slow
    python tools/measure_slow_budgets.py --bench combined

The fast stream's three limits are constants in `bench.py`.

### Stage 5 — tune

    python tools/search_all_settings.py --bench <stream> --sliding --out <run>/search-<stream>

Realistic spacing is the default (ADR-0010); `--spacing bench` reproduces older results.

**Gate: adoption is Tony's.** The search proposes; a setting is installed only on his word, and
under ADR 1063 decision 7 only if no twin and no sweep level inside the observed range falls more
than 0.10 of F1 below the setting's mean. *History:* the 2026-09-25 night produced nine rulings
that were left open ([report](../learned/runs/2026-09-25-final-parameters/README.md)). They were
asked about settings searched on the September bench, which is stale (ADR 2026-11-13-43ba, ADR
2026-12-01-c7e4), and scores on it are history; they are kept as the record, not as a queue.

The learned models are trained on the same synthetic sets in this stage (Tony's step 4); their
labels are rebuilt without decoys first (ADR-0019).

### Review B — the detectors on synthetic data (Tony's step 5)

**Gate: Tony looks, then adopts.** What is reviewed is the capability map per detector (*Owed*,
item 7): what it finds and misses across separation, participation and background. Until the
rate-matched negatives exist (*Owed*, item 1), false calls are shown against background only and
the page says so.

### Stage 6 — the settings file

    python tools/settings_from_bench.py --bench <stream> --out <run>/detector_settings_<stream>.csv

### Stage 7 — detect on the original folder

    bugarach detect <folder> --stream <stream> --settings <run>/detector_settings_<stream>.csv

Every analysis names the dataset it read, on stderr and in its record (ADR-0018).

**Then the closing check:** the stage 1 quantities are re-measured from the calls on
real baseline and compared with the stage 1 record (item 8, `tools/closing_check.py`). A disagreement means the
loop has not closed, whatever the reviews said.

## The treatment half (Tony's steps 7 to 10)

Treat1 is APV with CNQX and treat2 is GZ. High K⁺ is shown as the positive control and never
measured, compared or used to build a set. Every output here answers *do the detectors cope with
this period*, not *what does the drug do*; the second is fireflies' by default (ADR-0017).

- **Stage 8a — assess the treatment periods** (step 7): each ROI's event rate and its course over
  the period, by stream. Backgrounds only; coordination properties still come from baseline
  (FOUNDATIONS §9, ADR-0013). No tool takes a period yet (*Owed*, item 3).
- **Stage 8b — the baseline-tuned detectors through treat1 and treat2** (step 8): stage 7's calls,
  read by period. Nothing is retuned.
- **Review C** (step 9). **Gate: Tony looks** at the calls through each period, with high K⁺
  labelled.
- **Stage 9 — treatment-shaped sets test before they tune** (step 10): rebuild the
  sets with treatment backgrounds (ADR-0013), score the baseline-tuned settings on them, and
  retune only the settings that fail, scoring any retune on baseline sets too. The loop returns to
  stage 2 with stage 1's record fixed and stops when the settings pass on both. The settings are
  frozen before anything compares treatment with baseline.

## Owed, in the order the route needs it

None of these needs a ruling unless it says so.

1. **The bench without decoys, and the rate-matched negative tool** (ADR-0019;
   [todo](../todo/2026-10-23-rate-matched-negatives-and-the-bench-without-decoys.md)). Every
   bench still plants 6 decoys per recording. `StreamProfile.recording(decoys=False)` gives the
   recording without them; the scores have not been re-derived.
2. **The separation axis on all three streams**
   ([ADR-0022](../adr/0022-close-events-are-a-bench-axis-the-event-definition-stays-at-2-s.md)):
   neighbouring events planted 0.5 to 5 s apart, every detector scored at each separation.
   **First run 2026-11-11** (`tools/measure_separation_axis.py`;
   [record](../learned/runs/2026-11-11-separation-axis/README.md)): at the shipped settings no
   detector on any stream separates events 2 s apart or closer. **Searched the same day**
   (`tools/search_close_events.py`;
   [record](../learned/runs/2026-11-11-close-events-search/README.md)): count (sliding) in a
   0.5 s window with no merge gap splits 0.88 to 0.97 of pairs 1 s apart on every stream, at
   the 2 s floor's count and with no false call on recordings with nothing planted. No
   setting that keeps the 2 s window splits close pairs. Owed: whether a 0.5 s window holds a
   real event (first check on the revised export), the picks' scores on the whole bench and
   its other budgets, and a stricter per-event tolerance. Nothing is adopted.
3. **Treatment recordings**
   ([ADR-0013](../adr/0013-the-bench-simulates-treatment-periods.md)): a rate course as a
   generator input, courses at set multiples of the baseline rate, a null twin for each, and
   scores by segment. Built now with synthetic courses; the measured ones wait on the export.
   Four of its open points are still Tony's (1, 2, 3 and 7; see its pointer note of
   2026-12-08).
4. **Stage 3 for the rest of Aim 1**: the assessor and the correlogram on the same recordings, a
   fixed assembly, and two sources ([goal page](../goals/synthetic-validation.md), *The plan*).
5. **A profile built from the measured record**, so stage 1 ends in a file and not in an edit
   to three modules; then the scoring path takes the profile and the three modules become one
   ([todo](../todo/2026-09-21-one-stream-aware-bench.md)).
6. **A `--folder` route for the measuring tools and a writer for a simulated folder**, so the
   whole route can be rehearsed on a synthetic stand-in before the export arrives.
7. **An evaluation stage between 6 and 7**: the capability map per detector (Aim 2), scored per
   source on rate-matched negatives.
8. **Re-measuring the parameters from the calls** after stage 7 (Aim 3). **Tool built
   2026-12-21**: [`tools/closing_check.py`](../../tools/closing_check.py) measures events per
   hour, participation, the median gap, background and jitter from each detector's calls on real
   baseline and gates each against the stage 1 coverage record at 10 %. Background shapes and
   widths are not coordination quantities and are not re-measured.
9. ~~**The producer's own statement of what assigns an event to fast or slow**~~ **Closed 2026-11-30**
   ([`goals/combined-stream-coordination.md`](../goals/combined-stream-coordination.md)) by
   [ADR 2026-11-30-4493](../adr/2026-11-30-4493-a-slow-event-removes-one-custard-event-and-any-fast-event-le.md): the code states the rule, and a fast event left beside a slow one is a separate event.
10. **The Review A page**: simulated and real recordings drawn alike, with correlograms, and the
    real ones at each threshold the folder has. The raster stays black and white; anything else
    goes in a lane above it. **Built 2026-11-17** (`tools/make_review_a_pages.py`, #944). Its
    pooled correlogram weights recordings by their pair counts, so it is to be rebuilt per
    recording with each recording's twin (item 11, decision 6).
11. **Benches that cover the range the recordings show** (accepted 2026-12-08:
    [ADR 2026-11-24-1063](../adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md);
    evidence: [`learned/runs/2026-11-24-bench-coverage/`](../learned/runs/2026-11-24-bench-coverage/README.md)).
    Each bench set today is one median recording at two backgrounds. The record replaces it with a
    twin for every recording, sweeps of 7 levels along every feature, a coverage gate at stage 1,
    and scores reported per twin and per level, for one setting over the whole range and one per
    group. Combined is a third stream in its own right. Thresholds are 3×, 4× and 5×. Adoption margin is 0.10 of F1, provisional. It changes stages 1 to 5 and both
    reviews, so it comes before items 1 and 7 are finished on the present benches. **The coverage
    report (decision 5) ran on r5 at 4x, 3x and 5x on 2026-12-08, and again on 2026-12-10 on
    the re-export labelling 452's ROIs by viewer id**: `tools/measure_coverage.py`,
    [record](../learned/runs/2026-12-10-coverage-r5-viewerid/README.md). **The twins were built
    from it** for every stream, threshold and participation instrument, the same two days:
    `tools/build_twins.py`, [records](../learned/twins/README.md). The round trip (decision 3) ran
    with them: jitter and width are recovered everywhere; participation by clustering in 14 of 18
    records and by peaks in 6; events per hour, slow background rate and the per-recording
    shapes are not. Rebuilt on the new folders, 6 of 168 verdicts flipped, all near the 10 % edge
    or on a shape fit, so single cells near the edge are not reproducible at 3 seeds. Nothing is tuned on the twins until Tony rules on those, then his raster
    review. Next after that: sweeps; a fifth feature, shared slow change in background rate, is being added (Tony,
    2026-12-08).

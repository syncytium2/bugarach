# ADR 2026-12-10-923b: Ground truth from the recordings: observed facts and population-level estimates, and a detector's totals must agree with stage 1

Status: Proposed, 2026-12-10

Drafted at Tony's request. Tony, 2026-12-10, on whether the project assumes there is no ground
truth: *"the tools we use to characterize real data to create simulations actually provide ground
truth info from the real data"*, and then *"draft it"*. Seven points below are marked open; they
are his.

## Context

### What the repo says today

[`RESET.md`](../RESET.md) §1 (2026-08-24) rules that there is no ground truth about a real
recording, and §10 fixes the word: *ground truth* means planted events in a simulation, and
nothing else. That ruling is why there is no autonomous assessor, and nothing here reverses it.

The same section also corrects Tony's loop statement: what the app takes from the recordings is
**parameters, not ground truth**. Since then the route has built a whole stage on taking those
parameters: stage 1's tools, `tools/remeasure_bench.py`, and the twin for every recording
([ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)).
The RESET vocabulary gives them no status. They are not ground truth, and they are treated as
inputs to the simulation and nothing more. They are never used to check a detector on the
recording itself.

### What stage 1 actually measures

The values fall into two kinds. They differ in whether a convention stands between the export
and the number.

**Read directly off the export** (no K, no bin, no null):

- onset times, and the event rate per ROI (region of interest) over a baseline analysis window;
- inter-event intervals, and the fitted rate and burst shapes
  (`tools/fit_background_shape.py`);
- ROI counts, and the gap structure declared in `imaging.csv`
  ([ADR 2026-12-06-da74](2026-12-06-da74-blanked-time-is-a-gap.md)).

These are the data as exported. The producer's upstream processing is already applied and is
not in question here.

**Estimated against a null, at a convention:**

- `participation`: `assess_coactivity` at K = 4 ROIs, against circular-shift surrogates
  (`tools/remeasure_bench.py`, 1,000 surrogate draws per recording by default);
- the **coordinated share** of each recording's onset rate: factorial cumulants of the
  population count against circular-shift surrogates
  (`tools/measure_coordination_rates.py`);
- the **background** rate: the per-ROI rate minus the coordinated share, so it inherits the
  share's null;
- `jitter_sec`: the cross-ROI correlogram's calibrated half-width
  (`tools/measure_jitter_correlogram.py`), an excess over the correlogram's own baseline.

Change K, the bin or the null, and these values move. RESET makes the same point about K moving
the headline by an order of magnitude.

### What the second kind is, and what it is not

A null-dependent estimate cannot say **which** onsets are coordinated. It can say **how much**
coordination a recording holds, and with an interval, because the bootstrap in
`remeasure_bench.py` resamples recordings. That is population-level information about the
recording itself, in the way a prevalence is known without knowing which patients are ill. It is
as good as its null and no better. RESET already names the one test of the null that is not
circular: plant nothing, and the excess must read zero.

### What follows that nobody uses

A detector run on a recording implies totals of its own: calls per minute, and from them a
coordinated share and a participation. Stage 1 estimates the same totals from the same
recording. Today a detector is judged only on twins, by F1 against planted events. A detector
that scores well on a twin and implies a share far from stage 1's on the recording that twin
copies is wrong about that recording, and the route has no check that would say so.

## Decision

1. **Three terms, not one.** RESET §10's definition of *ground truth* stands: planted events
   in a simulation, known by construction. Two terms join it:
   - an **observed fact** is a value read directly off the export, with no K, bin or null
     between the folder and the number (the first list above);
   - a **population-level estimate** is a value about a whole recording or window that
     depends on a null and a convention (the second list above). It is always written with its
     null, its K or bin, its interval and its `dataset.stamp()`, and never as a bare number.

   Neither term may be called ground truth. A population-level estimate is never read as a
   label on an event.

2. **A population-level estimate is used on the real recordings only after its null passes.**
   The null is run on twins with nothing planted, at that recording's observed facts. The test
   has two parts, because the two kinds of quantity behave differently under it:
   - a **signed excess** (the excess pairs and triples, f2 and f3, against their surrogate
     mean) passes when its mean over draws is zero within its standard error;
   - a **floored measure** derived from it (the coordinated share, coordinated events per
     minute) cannot be negative, so it cannot average zero. It does not pass or fail. It
     carries its **null floor** instead: the share of nothing-planted draws in which it reports
     a find, and the mean value it reports there. Both are written beside every value on a
     real recording.

   An estimate whose null has not been run at the recording's own values is a simulation input
   and nothing more.

   **A nothing-planted twin carries the recording's rate structure over time, not only its
   rates.** Flat rates are not enough, because the recordings' background is not independent of
   their coordinated events over time. A twin with flat background and nothing planted is an
   easier null than the recording it stands for. Each nothing-planted twin therefore carries:
   - the recording's **shared change in rate at a minute or more**
     ([slow co-modulation](../learned/slow_comodulation/README.md); #768 measured it at 2.2 to
     2.5 times the independent count variance in 1-minute bins, on every stream, with the
     episodes removed);
   - the recording's **rate structure around its events, with the events removed**. In the
     precursors run (PR #922, preserved as tag `preserve/precursors-of-coordinated-events`),
     background on fast rose in the 5 to 30 s before an event, with event onsets removed
     (within-recording AUC 0.61 [0.55, 0.72]). On slow, the ROIs that join an event were more
     active both before and after it (0.75 and 0.74 of nearby onsets, against 0.66 at random
     times): a slow active state.

   Both were measured on archived exports, the precursors run past a contamination stop at
   Tony's say. Neither is a result (FOUNDATIONS §0). Each is re-measured on the default
   dataset before a twin takes it. Each is itself a population-level estimate under decision 1,
   and carries its own null.

3. **The agreement check.** For every detector at every setting a search proposes, and for every
   recording in the default dataset, compute the coordinated share and the participation the
   detector's calls imply. Compare each with stage 1's estimate for the same recording, under the
   same null, K, stream, threshold and baseline window. Report it per recording beside the twin
   score: the detector's value, stage 1's 95% interval, and whether the detector's value lies
   inside it. Whether this gates adoption is open point 2.

4. **The check states when it cannot inform.** A detector whose decision rule uses the same
   circular-shift null as stage 1 will tend to agree with stage 1 by construction. Such a detector
   is marked as sharing stage 1's null, and its agreement is reported but not counted as evidence.

5. **Baseline windows only, and no group or treatment finding.** The check runs on baseline
   analysis windows, as stage 1 does (FOUNDATIONS §9). Per-recording results may be listed by
   group because the route already runs per-group searches ([ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md), decision 4). A comparison
   between groups or treatments made from them is fireflies' work
   ([ADR-0017](0017-group-and-treatment-comparisons-default-to-fireflies.md)).

## Open points (Tony's)

1. **The names.** "Observed fact" and "population-level estimate" are the session's proposal.
2. **Does disagreement gate adoption?** Proposal: report only for the first r5 search, then
   decide once the spread is seen. The alternative is a hard gate beside the 0.10 F1 margin
   ([ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md), point 3).
3. **What counts as agreement.** Proposal: inside stage 1's bootstrap interval, the same rule
   `remeasure_bench.py` uses, not a fixed tolerance.
4. **A perturbation check.** The APV+CNQX and GZ windows are pharmacological perturbations, and a
   detector's totals could be required to move the way stage 1's do across them. That is a
   statement about a treatment, so it is fireflies' by default and is not part of this
   decision unless Tony says so.
5. **What "reads zero" means in decision 2. Partly answered; the floor's use is open.** The
   explainer session raised it and then ran the null at Tony's request (2026-12-10; script and
   output in `<darkroom>/bugarach/2026-12-01-lag-explainer/null-check/`). It used the
   explainer's estimator (1 s bins, 20 circular-shift copies, the fixed-k solve), with nothing
   planted and flat rates. There were 8 settings of 1,000 draws each: N = 15, 40 and 100 ROIs,
   T = 1,200 s, backgrounds from 0.2 to 8 events per minute per ROI, and near-equal or very
   uneven ROI rates.
   - The signed excess passes: 15 of 16 means lie within 2 standard errors of zero, and the
     one outlier (z = −2.08) is what 16 tests give by chance.
   - Its noise is small. One draw's standard deviation of excess pairs per bin is 0.005 to
     0.19. For scale, one coordinated event per minute joined by 20 ROIs gives about 6.3.
   - The estimator still reports a find in 18 % to 23 % of draws. The sign of each excess is
     close to a coin flip, and the rule calls a find when both are above zero. So this is sign
     noise, not bias, and it is the floor decision 2 now requires.

   **Open:** whether the floor is only reported, or becomes a detection threshold that a
   recording's value must clear.

   **Not covered by that check:** drift, which the explainer's own drift-only rows read as
   coordination; each real recording's own N, T and rates; and bin widths other than 1 s. Drift
   is the larger gap. A null with flat rates cannot show whether the estimate on a drifting
   recording is coordination.
6. **Which participation instrument the agreement check uses.** Stage 1 reports participation
   at K = 4 from `assess_coactivity`. The explainer's share is k = 3 × triples ÷ pairs + 2. The
   two participation instruments already disagree by about a factor of two
   ([the whole history](../learned/2026-12-08-the-whole-history.md), class C). The check needs
   one, named.
7. **Is the pre-event rise background or part of coordination?** The rise in background on
   fast 5 to 30 s before an event, and the slow stream's active state of the joining ROIs, sit
   between the events (under a second) and the shared change that
   [ADR-0006](0006-a-false-alarm-is-coincidence-the-event-rates-explain.md) decision 2 calls
   background (a minute or more). This is the 10 to 45 s band the rigid-shift work left open. A
   per-ROI shift at a J of about 20 s partly scrambles it, so the choice of J settles the
   question unless it is ruled first. Proposed: rule on it before J is chosen for the null in
   decision 2, so that J follows from the ruling and does not decide it.

## Consequences

- **Re-measure the coordinated shares before the check can run.** `remeasure_bench.py` reads
  the share from `docs/learned/runs/2026-09-23-coordination-rates-senktide-ttx/`, a September
  record on an archived folder. It has no r5 counterpart
  ([the whole history](../learned/2026-12-08-the-whole-history.md), section 2, item 3). The
  r5 share comes first. Two re-measures join it before a nothing-planted twin can be built:
  the shared minute-scale change and the precursors measurement. Neither has an r5
  counterpart (decision 2).
- **Stage 1's record must carry its null.** Every population-level estimate it writes names its
  null, K or bin, surrogate count and interval, so the check can match them exactly.
- **The null test becomes a precondition, not a note.** Decision 2 makes RESET's "plant
  nothing, the excess reads zero" a step every estimate passes before it is used on real
  recordings.
- **RESET §10 gets a pointer note** once this is accepted: the two new terms, linked here, with
  §1's ruling unchanged. RESET is not edited before acceptance.
- **What this adds, in the terms of the literature on validating coordination measures:** the
  route had recovery under a known generative model (the twins). This adds a check against the
  real recordings themselves, at the level of totals. It still has no perturbation check (open
  point 4).
- **Cost.** One pass of each detector over the default dataset at each proposed setting. The
  searches already score twins at seven levels per feature, so this adds the real recordings as
  one more scoring set. No cost is quoted until one search is timed
  ([the whole history](../learned/2026-12-08-the-whole-history.md), class E).

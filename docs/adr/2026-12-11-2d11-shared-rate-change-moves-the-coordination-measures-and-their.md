# ADR 2026-12-11-2d11: Shared rate change moves the coordination measures and their null floor

Status: Proposed, 2026-12-11

Drafted at Tony's request on 2026-12-11 (*"this is a major adr. write it up and murderboard it"*),
to be in place before the next explainer draft goes back to the lab colleague whose reading of the
first drafts prompted the test. Rewritten the same night after the first murderboard round
stopped on a structural defect: the first draft blamed the shifted copies alone, and a second
test, run that afternoon, shows two effects with different causes. Tony has not ruled on any of
it: the record lays out the evidence, the claim it corrects, and the choices it opens.

## Context

### For readers outside the project

The data are onsets of calcium events in each region of interest (ROI) of a brain-slice
recording, in three **streams** per recording: fast events, slow events, and both combined
([glossary](../GLOSSARY.md)). A **coordinated event** is a moment when several ROIs have onsets
within about a second of each other more often than chance would give. The tests below use the
default dataset, `apv-cnqx-then-gz_4x_20261209_v2`: 14 recordings from 8 mice, baseline windows
only, 3 streams each, so 42 **recording-streams**. The three streams of one recording share
their ROIs, and combined contains fast and slow, so the 42 are not 42 independent units.

### The measures and the shifted copies

The explainer figures (PR #995 and branch `explainer/lab-revision`; not on `main`) estimate four
measures of coordination for a whole recording: background (events per min per ROI outside
coordinated events), the share of ROIs joining each coordinated event, coordinated events per
min, and the half-width at half height of the correlogram's peak. The first three come from the
pairs and triples of events that share a 1 s bin, less the same counts in 20 **shifted copies**
of the recording (`tools/measure_coordination_rates.py`). The size of a coordinated event is read
as triples ÷ pairs + 2, and the rate of events from that size.

A shifted copy slides each ROI's whole train by its own offset, **wrapping around** from the end
of the recording to its start. The offsets are a random arrangement of multiples of 2 s, so they
span about 2 s × the number of ROIs: from under a minute to over two minutes on these recordings.
That is the
[glossary](../GLOSSARY.md)'s **circular shift**. It is not the **rigid shift** of
[ADR-0006](0006-a-false-alarm-is-coincidence-the-event-rates-explain.md), which does not wrap and
draws its offsets within ±*J*; the first draft of this record named the wrong one.

**Shared rate change** is how much the event rate of a recording's ROIs rises and falls together
over a minute or more ([glossary](../GLOSSARY.md); the term replaced "slow co-modulation" and
"drift" in PR #1001). In the tests below it enters as a **profile**: the recording's own event
rate over time, all ROIs together, smoothed over 1 min or over 5 min, and applied as a multiplier
on a simulated rate. "How much" is that profile's coefficient of variation (CV).

### The claim the tests check

The explainer states, in substance, in the legends of Figure 0 C, 4, 5 and 6, in the bridge deck
written for lab colleagues, and on the parameters slide:

> Shared change slower than the span of the shifts is removed with the shifted copies; faster
> change counts as coordination, wholly below a few seconds and partly up to the span. Only change
> slower than 5 min has been tested.

The reasoning is that a shift shorter than the change leaves the change aligned across ROIs, so
it is in the shifted copies too and is subtracted with them. The tool's own module docstring makes
the same claim ("shared modulation slower than the offsets' span ... does" survive into the
copies), while its `CAL_NO_PROBE` note, below, says the copies break a joint rise up; both hold, at
different timescales, and neither names the timescale. The one test behind the claim was the
explainer's Table 2 (Figure 6), with nothing planted.

### Why the claim could fail: a published mechanism

The estimator is of the family of CuBIC (Staude, Rotter & Grün 2010, *J Comput Neurosci*), which
reads coordination from the cumulants of the population count and assumes a constant rate.
Staude, Grün & Rotter 2010 (*Front Comput Neurosci* 4:16, "Higher-order correlations in
non-stationary parallel spike trains") work out what a rate shared by the whole population does
to those cumulants, by the law of total cumulance (their Eqs. 18–20). The variance of the shared
rate adds a term to the second cumulant (Eq. 19) and a cross term with the event sizes to the
third (Eq. 20). Their simulations show the stationary method reporting correlation where there is
only shared rate change: "false positive inference".

Two cautions. Their model is of spike trains, and its assumptions (single trains Poisson, the
population count compound Poisson given one shared carrier rate) are argued here only as far as the tests below go, not
inherited for calcium events. And their analysis has no shifted copies. The copies keep the part
of the shared rate that is still aligned across ROIs after each is moved by up to the span, so
they should remove a change fully only when it is much slower than the span, not merely slower.
That is reasoning; the tests below bear on it only partly.

This repository already recorded the effect once. `CAL_NO_PROBE` in
`tools/measure_coordination_rates.py` (2026-09-22) explains why the calibration plants no
stretch of raised rate: a joint rise in rate "is indistinguishable from many shared moments" to
this estimator, and per-cell circular shifts "cannot subtract it either". The explainer's claim
was written without it.

### The tests (2026-12-11)

Both were run by a separate session at Tony's instruction, on the dataset above. Neither tool's
code has been reviewed. Their outputs, with the real values they use, are in
`<darkroom>/bugarach/2026-12-11-twin-rate-change/` and `<darkroom>/bugarach/2026-12-11-rate-change-tests/`;
none of those values is copied here.

- **The twin test**, `tools/assess_twin_rate_change.py` (draft PR #1003, branch
  `twin-rate-change`, stacked on `explainer/lab-revision`). Each recording's fitted twin is
  simulated over 20 seeds at a flat rate (B), and again with the whole rate, coordinated events
  included, scaled by the 1 min profile (C) or the 5 min profile (D). A is the twin as Figure 5
  draws it, to check the generators against each other.
- **The cause and null tests**, `tools/assess_rate_change_tests.py` (same branch). Test 1 is
  the null: nothing planted, background only, following each recording's own profile, against
  the same at a flat rate. Test 2 repeats the twin test with the profile applied to the whole
  rate, to background only, or to coordinated events only. Test 3 re-tunes each twin with the
  5 min profile in place (whole rate, or background only) and compares the fitted settings with a
  flat-rate fit; each fit uses 5 seeds per step and is repeated 5 times.

The twin test and test 2 rest on one fit per recording (one seed, four rounds of tuning by ratio,
as Figure 5 fits its twins); test 3 does not. All three simulate with the prototype generator of
Figure 6 (`make_drift_explainer.simulate`): each ROI's rate is drawn from a Gamma distribution and
is otherwise constant, with no per-ROI burst shape, and every coordinated event has the same number
of ROIs. Each reading is a condition's median over 20 seeds less the flat condition's, in percent
and in pooled standard deviations (SD) of single seeds.

### What they found

**1. A slow shared change in background alone raises the null floor.** The **null floor** is the
term of draft ADR 2026-12-10-923b: how often the method reports coordination where none was
planted, and how much it reports there. With nothing planted (test 1), the share of runs that
report coordination leaves the flat condition's 95 % interval in 34 of 42 recording-streams under
the 5 min profile (33 up, 1 down), and rises in all 42 under the 1 min profile; the median is
1.5-fold at 5 min and 2.4-fold at 1 min. Coordinated events per min reported under the null rise
with it (31 of 42 at 5 min, all upward; 42 of 42 at 1 min). The 5 min result is the clean one:
the 1 min profile is built from all the recording's events, so it carries some of the recording's
own coordination back into the null. The 5 min profile
is slower than the span of the shifts in every recording here, so by the explainer's claim it
should have left the floor alone. This is the false positive the paper predicts, and the note of
2026-09-22 describes.

Test 1 reads a truncated quantity (a find is reported or not), so a floor could rise from extra
noise in an excess that is right on average as well as from a residue the copies leave. A
follow-up (`tools/assess_null_excess.py`, same generator, seeds and copies, 500 draws per profile)
reports the untruncated means. **Both happen.** Under the 5 min profile the shifted copies remove
about 91 % of the profile's rise in raw pairs and about 77 % in raw triples; the excess pairs'
mean is up a median 3.8 standard errors (above flat by more than 2 in 24 of 42, below in none),
while the excess triples' mean is up only 0.7 (11 above, 4 below) and its spread grows 1.5-fold.
Under the 1 min profile both carry residue (pairs above in all 42, triples in 33). So the copies
remove most of a 5 min shared change, not all, and the floor's rise is that residue plus noise.

**2. On twins that carry coordination, the bias comes from background and coordinated events
moving together.** Test 2, coordinated events per min at 5 min:

| profile applied to | median shift | beyond 2 SD | beyond 1 SD |
|---|---|---|---|
| whole rate | −3.1 % | 8 of 42 | 23 of 42 |
| background only | +0.4 % | 0 of 42 | 0 of 42 |
| coordinated events only | −1.0 % | 2 of 42 | 8 of 42 |

The share of ROIs moves the other way under the whole rate (+1.7 %, 2 of 42 beyond 2 SD; +2.8 %
and 5 of 42 at 1 min), and half-width does not move (0 of 42). Fewer, larger events is what an
overestimate of triples ÷ pairs gives, which is the direction of Eq. 20's cross term; "larger"
rests on direction (the share is higher in 40 of 42) more than on size. The whole-rate
shift is larger than the other two added together, so it is an interaction, not a sum.

Two reviewers derived the same expression independently, for the estimator's fixed-size model. If
the profile scales background and coordinated events alike, **and the shifted copies keep the
profile whole**, the size read is the true size plus 3μ·CV², where μ is the mean count per window
and CV is the profile's at window resolution (not the CV in 2 min bins). With separate profiles,
the cross term is zero when only background moves and small when only coordinated events move,
the pattern of the table. The copies do not keep a 5 min profile quite whole (finding 1).
So this is a derivation under a stated simplification, consistent with the table, not a
measurement and not the whole account.

At 1 min, background alone is not quite neutral: events per min +1.2 %, higher in 35 of 42, 1
beyond 2 SD. A 1 min change is faster than the slowest offsets, so the copies keep only part of it.

Background alone does not shift the estimates on these twins (+0.4 % at 5 min). Test 2 ran no null
on them, so whether their floor rose is not measured here.

**3. The twin test agrees.** Under the 5 min profile, against the flat twin:

| measure | direction | median shift | largest | beyond 2 SD |
|---|---|---|---|---|
| coordinated events per min | lower in 37 of 42 (3 higher, 2 unchanged) | −2.7 % | −10 % | 7 of 42 |
| share of ROIs | higher in 37 of 42 (3 lower, 2 unchanged) | +1.3 % | +6 % | 2 of 42 |
| background | higher in 30 of 42 | +0.8 % | +8.5 % | 2 of 42 |
| half-width | lower in 31 of 42, none by more than 1 SD | −0.6 % | −21 % | 0 of 42 |

The two unchanged recording-streams are the same two, where the flat twin finds no coordinated
events at all. The 1 min profile moves events per min by a median −3.6 % (8 of 42 beyond 2 SD); the
5 min profile by about two-thirds of that. The generators agree: A against B moves no measure beyond
2 SD in any of the 42.

**4. The shift in events per min grows with the amount of shared rate change; for the share the
two runs are inconsistent.** Across the 42, the 5 min shift correlates with the 5 min profile's CV (Spearman
−0.52 for events per min, +0.48 for share), but the 42 are not independent, so the unit is the
recording. Averaging each recording's three streams (n = 14 recordings from 8 mice):

| measure | shift in percent | shift in SD |
|---|---|---|
| coordinated events per min | ρ = −0.75, p = 0.002 | ρ = −0.57, p = 0.03 |
| share of ROIs | ρ = +0.40, p = 0.15 | ρ = +0.46, p = 0.10 |

Background and half-width are near zero. Test 2's whole-rate condition is a second simulation of
the same condition, with its own fit and seeds. Averaged the same way, it gives events per min
ρ = −0.85 (percent, p < 0.001) and share ρ = +0.72 (percent, p = 0.004). Events per min agrees
across the two runs in direction and roughly in size. The share's is not significant in the twin
test (p = 0.15) and is in test 2 (p = 0.004), so it is inconsistent across the two runs.

**5. Re-tuning moves the settings against the bias, by about as much.** When each twin is
re-tuned with the whole-rate 5 min profile in place (test 3), the fitted settings move the opposite
way from finding 2 and by about the same amount (events per min +3.2 % against −3.1 %). Whether the
re-tuned twin then measures like its recording was not checked:

| fitted setting | median shift against the flat fit | beyond 2 SD |
|---|---|---|
| coordinated events per min | +3.2 % | 12 of 42 |
| share of ROIs | −1.2 % | 3 of 42 |
| background | −0.8 % | 6 of 42 |
| half-width | +0.2 % | 0 of 42 |

With the profile on background only, no setting moves beyond 2 SD in any of the 42.

### What the tests do not cover

- **Whether the recordings' own coordinated events rise and fall with their rate.** Finding 2 says
  the bias on the measures depends on it, and nothing here measures it.
- **One form of rate change.** The profiles are each recording's own rate smoothed at two scales;
  a step, a trend or a change confined to some ROIs was not tried.
- **One instrument.** The benches of
  [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)
  take participation from a different instrument, the median share of ROIs at each event's peaks
  (`assess_coactivity`), which was not run here.
- **The background 923b specifies.** Its nothing-planted twins keep each ROI's own rate shape and
  burst shape (`bg_rate_shape`, `bg_burst_shape`); the prototype generator has neither, so test 1
  is a demonstration on a simpler background.
- **The agreement half of draft ADR 2026-12-10-923b's demonstration** (its decision 3) was not
  runnable, and the share's mean under the null was not reported.

### A larger gap the same data show

The twins of Figure 5 are tuned on one seed (test 3's multi-seed fits are not theirs). Over 20 seeds, A's median misses its own recording by
more than 10 % in 11 of 42 recording-streams for events per min (6 of 42 for share; 22 of 42 for
background). For many recordings that is larger than anything shared rate change does here.

### Why it is major

- A stated property of the method's chance control is wrong as written, in documents a lab
  colleague is reading now.
- [ADR-0006](0006-a-false-alarm-is-coincidence-the-event-rates-explain.md) decision 2 treats shared
  change at a minute or more as **background** for detector scoring, and its decision 3 builds
  negatives from the rigid shift. This record does not change it, and its surrogate differs, but it
  is the first evidence that a measure built on per-ROI shifts does not treat minute-scale shared
  change as pure background.
- Draft ADR 2026-12-10-923b (Proposed, branch `adr-observed-vs-estimated`) keeps the null's
  background simple unless a candidate moves the null floor of the coordinated share by more than
  its own interval, or changes its agreement verdict. Finding 1 meets the floor half on the find
  rate, which the share and events per min have in common; the share's mean under the null was not
  reported, and the background was simpler than 923b's (above).
- [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)
  builds every twin from its recording's own features, and shared rate change is not among them.
  The nearest, `bg_burst_shape`, is drawn **independently per ROI** (`bugarach.simulate`) and leaves
  coordinated events alone. Its decision 3, recovery of a planted value within 10 %, has so far been
  checked only at a flat rate.

## Decision (proposed; each point is Tony's)

1. **Correct the claim, before the next draft goes to the lab.** Wherever the explainer, the bridge
   deck, the parameters slide or the response to the lab colleague says slow shared change "is
   removed with the shifted copies", it says instead:
   - the shifted copies remove most, not all, of a shared change slower than their span (about
     2 s × the number of ROIs): at 5 min about 90 % of its effect on pairs, less at 1 min;
   - slower shared change in background still raises the null floor: how often, and how much, the
     method reports coordination where none was planted. At 5 min it does not shift the estimates on
     twins that carry coordination, so it is expected to matter most where a recording's value is close to
     its floor (reasoned, not measured);
   - where coordinated events rise and fall with the rate, the method reports fewer, larger events:
     a median of about 3 % fewer per min at 5 min, up to about 10 to 11 % in one
     recording-stream (the twin test and test 2);
   - this has been tested on simulations built from the default dataset's recordings, and the effect
     is published for the method's family (Staude, Grün & Rotter 2010).

2. **Done: which part does it.** The condition the first draft asked for ran (test 2). Background
   alone raises the floor; the bias on recordings with coordination needs coordinated events to
   follow the rate. What remains is whether they do in the recordings. A way to look is the set of
   pages Tony has asked for: twins under each hypothesis beside their recording, on selected
   recordings. Those pages show which hypothesis looks like the recording; they do not measure on
   their own whether the recording's events follow its rate.

3. **Open: whether, when and in what form shared rate change becomes a twin feature.** On
   2026-12-08 Tony took the shared rise and fall of the rate to be a feature of the network, not of
   focus or bleaching, and made it the twin's fifth parameter; that ruling is recorded only in the
   docstring of `tools/make_drift_explainer.py` on `explainer/lab-revision`. On 2026-12-11, before
   the tests ran, he said he had no current position until they were run, and after them that they
   seemed light to decide on. Choices:
   - **(a) now**, in the form under which the bias appears: the profile applied to background and
     coordinated events both, as test 2's whole-rate condition. Nothing yet shows the recordings'
     events follow their rate;
   - **(b) after the pages of point 2**, in whichever form they support;
   - **(c) left out of the twins**, with the bias stated as in point 1, which would reverse the
     2026-12-08 ruling and needs saying so.

   If (a) or (b): under ADR 2026-11-24-1063 a twin copies its recording's profile (proposed: the
   5 min profile, because the 1 min profile carries the recording's own coordinated events back in),
   and the sweep adds a shared-rate-change axis.

4. **Open: the null's background.** If draft ADR 923b is accepted, finding 1 already meets its floor
   criterion on the find rate for the 5 min profile applied to background, so nothing-planted twins
   would carry that profile in background once the demonstration is completed, and every floored
   measure (share, events per min) would report its floor with it. Accepting 923b adopts nothing
   by itself; the share's mean floor and a
   run on 923b's own background would complete its demonstration.

5. **Open: twins are re-tuned with the rate change in place**, if point 3 adds it. Test 3 shows what
   that does: re-tuning moves the fitted events per min up by a median 3 % and the share down by 1 %,
   offsetting finding 2's bias in the settings by about as much. Re-tuning makes a twin measure
   like its recording; not re-tuning keeps the twin's settings equal to the recording's measures.
   Either way the record states which. The other side of it: under calibration, a shared rate
   change the twin lacks is hidden in its fitted settings (events per min beyond 2 SD in 12 of 42),
   which is how calibrated twins can agree with the estimator by construction.

6. **Open: the instrument check of ADR 2026-11-24-1063 decision 3 includes shared rate change**, at
   the dataset's range of profile CV as well as at a flat rate.

7. **Open, and separate: tune twins on more than one seed.** The one-seed gap above is larger than
   this effect for many recordings. It belongs to the twins, not to shared rate change.

8. **Not proposed: correcting the measures.** The explainer's stance stays: the measures are not
   corrected for a known bias, and the bias is stated. The paper gives a correction, rate-adjusted
   cumulants under an assumed family of rate profiles; it is named here so the choice not to use it
   is a choice.

## Consequences

- **The lab draft.** Point 1 changes the wording in the legends of Figure 0 C, 4, 5 and 6, the bridge
  deck's Figure 6 and limits slides, the parameters slide, and the response to the lab colleague,
  whose open item on shared rate change becomes a result. Figure 5's twins stay as they are until
  point 3 is ruled, and the decks keep saying the twins carry no shared rate change.
- **Real values stay out of the repository.** The counts, percentages and correlations above describe
  simulations and name no recording; the per-recording tables stay in the darkroom.
- **The bench.** If point 3 or 4 is adopted, `bugarach.simulate` needs a shared (all-ROI) rate
  profile, which it does not have. ADR 2026-11-24-1063 is not edited; adopting point 3 or 6 is
  recorded by a new ADR that amends its decisions 1 and 3.
- **Not changed by this record.** The detectors, the export, the event definition and ADR-0006.
  Nothing here compares groups or treatments: the recording-streams are read one at a time and never
  sorted by group.
- **Unreviewed so far.** The three test tools on branch `twin-rate-change` (draft PR #1003: the twin test, the cause and null tests, and the null-excess follow-up) are unreviewed, and this record rests on them.

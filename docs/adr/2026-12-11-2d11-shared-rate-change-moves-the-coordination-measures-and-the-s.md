# ADR 2026-12-11-2d11: Shared rate change moves the coordination measures, and the shifted copies do not remove it

Status: Proposed, 2026-12-11

Drafted at Tony's request on 2026-12-11 (*"this is a major adr. write it up and murderboard it"*),
to be in place before the next explainer draft goes back to the lab colleague whose reading of the
first drafts prompted the test. Tony had not yet seen the data, so nothing below is decided: the record
lays out the evidence, the claim it overturns, and the choices it opens, for Tony to rule on.

## Context

### The measures and the shifted copies

The explainer figures (PR #995 and branch `explainer/lab-revision`; not on `main`) estimate four
measures of coordination for a whole recording: background (events per min per ROI outside
coordinated events), the share of ROIs joining each coordinated event, coordinated events per min,
and the half-width at half height of the correlogram's peak. The first three come from the pairs and
triples of events that share a 1 s bin in the recording, less the same counts in 20 shifted copies.
A shifted copy slides each ROI's whole train of events by its own offset, wrapping around at the
end. The offsets are at least 2 s apart, so they span about 2 s × the number of ROIs: 36 s to 154 s
on the 14 recordings below (18 to 77 ROIs). This is the **rigid shift** of the
[glossary](../GLOSSARY.md).

**Shared rate change** is how much the event rate of a recording's ROIs rises and falls together
over a minute or more ([glossary](../GLOSSARY.md); the term replaced "slow co-modulation" and
"drift" in PR #1001). It is
measured as the coefficient of variation (CV) of the recording's rate in 2 min bins.

### The claim this test was meant to check

The explainer states, in substance, in the legends of Figure 0 C, 4, 5 and 6, in the bridge deck
written for lab colleagues, and on the parameters slide:

> Shared change slower than the span of the shifts is removed with the shifted copies; faster
> change counts as coordination, wholly below a few seconds and partly up to the span. Only change
> slower than 5 min has been tested.

The reasoning is that a shift shorter than the change leaves the change aligned across ROIs, so it
is in the shifted copies too and is subtracted with them. The one test behind it is the explainer's
Table 2 (Figure 6): with **nothing planted**, a shared rate change smoothed over 5 min found some
coordination a little more often than chance did, mostly small. That tested false finds. It did not
test what shared rate change does to the measures of a recording that **has** coordination, and
none of the twins of Figure 5 carries a shared rate change at all.

### The test (2026-12-11)

Run by a separate session at Tony's instruction: `tools/assess_twin_rate_change.py`, draft PR #1003
(branch `twin-rate-change`, stacked on `explainer/lab-revision`). Output, with the real values it
uses, in `<darkroom>/bugarach/2026-12-11-twin-rate-change/r5_20261209_v2/` (a figure, the
per-recording table and the run log); none of those values is copied here.

- **Data**: the default dataset, `apv-cnqx-then-gz_4x_20261209_v2` (r5; the default since
  2026-12-10), baseline windows; 14 recordings × 3 streams (fast, slow, combined) = 42
  recording-streams. The first run read the previous default, `apv-cnqx-then-gz_4x_20261207_v2`,
  because the explainer branch's dataset pointer predates the move; the rerun on r5 gives the same
  counts beyond 2 SD and medians within about half a percentage point. The figures below are r5's.
- **Twins**: each fitted once, exactly as Figure 5 fits its twins (one seed, four rounds of tuning by
  ratio). The fitted settings are then simulated 20 times under each of four conditions, the same 20
  seeds in each:
  - **A**, the twin as Figure 5 draws it;
  - **B**, the same settings through Figure 6's prototype generator, at a flat rate;
  - **C**, as B, with the recording's own rate over time smoothed over 1 min;
  - **D**, as B, smoothed over 5 min.
- **Reading**: each condition's median over seeds, less B's, in pooled standard deviations (SD) of
  single seeds and in percent of B. B against A checks the generators; C and D against B isolate the
  rate change.

### What it found

| measure | D (5 min) against B: direction | median shift | largest | beyond 2 SD |
|---|---|---|---|---|
| coordinated events per min | lower in 37 of 42 (3 higher, 2 unchanged) | −2.7 % | −10 % | 7 of 42 |
| share of ROIs | higher in 37 of 42 (3 lower, 2 unchanged) | +1.3 % | +6 % | 2 of 42 |
| background | higher in 30 of 42 | +0.8 % | +8.5 % | 2 of 42 |
| half-width | lower in 31 of 42, none by more than 1 SD | −0.6 % | −21 % | 0 of 42 |

The two unchanged recording-streams for events per min and share are the same two, where B
finds no coordinated events at all. Half-width is the noisiest measure from seed to seed: its
largest shift is −21 % and still under 1 SD.

- **The generators agree.** A against B moves no measure beyond 2 SD in any of the 42, and its median
  shift is under 1 % for every measure. The shifts in C and D come from the rate change.
- **The shifts are systematic, not noise.** The difference between two medians of 20 seeds has a
  standard error of roughly 0.4 SD of a single seed, so a shift of 1 SD is already well outside it; events per min moves by more than 1 SD in 18 of
  42 at 5 min, share in 12, half-width in none. For events per min and share the direction is the
same in almost every recording.
- **They grow with how much shared rate change a recording has.** Across the 42, the shift at 5 min
  correlates with the profile's CV: Spearman −0.52 for events per min, +0.48 for share (both
  p ≤ 0.001); not for background (+0.13) or half-width (−0.16).
- **Smoothing over 5 min removes only part of it.** The 1 min profile moves events per min by a median
  −3.6 % (8 of 42 beyond 2 SD, largest −14 %); the 5 min profile by about two-thirds of that. A 5 min
  change is slower than the span of the shifts in every recording here, so by the explainer's claim
  it should have been removed.

### What it covers, and what it does not

All four measures here are the explainer's, estimated from pairs and triples as described above.
The benches of [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)
take participation from a different instrument, the median share of ROIs at each event's peaks
(`assess_coactivity`), and that instrument was not run in this test. Nothing below says how shared
rate change moves it; point 5 of the decision is where that would be checked.

### What the design cannot separate

In C and D the profile scales the whole rate, coordinated events included, as Figure 6's prototype
does: busy stretches carry more coordinated events as well as more background. So this shows that a
recording whose rate, coordination included, rises and falls together reads differently from one
whose rate is flat. It does not show **which** part does it:

1. **The shifted copies keep less of a slow shared change than the claim assumes.** That would move
   any measure built on the excess, with or without coordination.
2. **The estimator assumes coordinated events at a constant rate.** It takes every event to have the
   same number of ROIs and reads that number from triples ÷ pairs. A candidate mechanism, not tested:
   events crowded into busy stretches change the counts' higher moments, which would read as larger
   events, fewer of them, the direction seen.

Table 2's nothing-planted test points away from (1) mattering much on its own, but it was not built
to answer this. A condition that modulates background alone, with coordinated events at a flat rate,
would separate the two.

### A larger gap the same data show

The twins of Figure 5 are tuned on one seed. Over 20 seeds, A's median misses its own recording by
more than 10 % in 11 of 42 recording-streams for events per min (6 of 42 for share; 22 of 42 for
background). For many recordings that is larger than anything shared rate change does here. The
explainer says the twins are checked "on the run the tuning used" only; this puts a size on it.

### Why it is major

- [ADR-0006](0006-a-false-alarm-is-coincidence-the-event-rates-explain.md) decision 2 makes shared
  change at a minute or more **background**, for scoring and tuning, as a working choice; its
  decision 3 builds negatives from the per-ROI rigid shift because PR #768 measured that shift
  leaving the minute-scale part in place (a 1 min reading that drops only slightly with the
  episodes removed). Both rest on the same expectation as the explainer: that slow shared change is
  in the shifted copies and so comes out as background. Here it does not wholly: it moves the share
  and coordinated events per min, and background hardly at all. ADR-0006 governs detector scoring,
  not these four measures, and this record does not change it; but it is the first evidence that a
  measure built on the shifted copies does not treat minute-scale shared change as pure background.
- A stated property of the method's chance control is wrong as written, in documents a lab colleague
  is reading now.
- [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)
  builds a twin for every recording from that recording's own value of every feature its decision 1
  lists. Shared rate change is not on the list. The nearest feature, `bg_burst_shape`, makes each
  ROI's own background uneven in time, **independently per ROI** (`bugarach.simulate`), and does not
  touch coordinated events. So every twin and sweep built under that ADR lacks a feature that moves
  two of the measures, by an amount that tracks how much of it a recording has.
- Its decision 3 requires the instrument to recover a planted value within 10 % at the median before
  any bench is built from it. That check has so far been run without shared rate change.

## Decision (proposed; each point is Tony's)

1. **Stop claiming that slow shared rate change is removed** (proposed now, before the next draft goes
   to the lab). Wherever the explainer, the bridge deck or the parameters slide says change slower
   than the span "is removed with the shifted copies", it says instead that the shifted copies remove
   most of it, that what is left lowers coordinated events per min and raises the share, more in
   recordings with more shared rate change (up to about 10 % and 6 % here at 5 min), and that this has
   been tested on twins of the default dataset only. Background is named as barely moved, and
   half-width as moving less than its seed-to-seed spread.

2. **Find out which part does it before deciding what to build** (proposed). Add the condition the
   test lacks, background modulated by the recording's profile and coordinated events at a flat rate,
   to `tools/assess_twin_rate_change.py`, and rerun on the same 42 recording-streams and seeds.
   - If the shift stays: the shifted copies are the cause, and every excess-based measure here
     carries it.
   - If it goes: the cause is coordinated events that rise and fall with the rate, and the question
     becomes whether the recordings' coordinated events do. That can be checked on the recordings
     themselves.

3. **Open: when, and in what form, shared rate change becomes a twin feature.** Whether it does was
   ruled on 2026-12-08: Tony took the shared rise and fall of the rate to be a feature of the
   network, not of focus or bleaching, and made it the twin's fifth parameter. That ruling is
   recorded only in the docstring of `tools/make_drift_explainer.py` on `explainer/lab-revision`,
   not in an ADR, and no twin carries the parameter yet. Under ADR 2026-11-24-1063 decision 1, a twin
   would copy its recording's shared rate change (proposed: the 5 min profile, because the 1 min
   profile carries the recording's own coordinated events back in), and the sweep would add a
   shared-rate-change axis. Choices:
   - **(a) now**, before point 2 answers;
   - **(b) after point 2**, in the form point 2 supports (background only, or the whole rate).

   Leaving it out, with the bias stated as in point 1, would reverse the 2026-12-08 ruling and is not
   offered here; it would need its own record.

4. **Open: twins are re-tuned with the rate change in place**, if point 3 adds it. This test did not
   re-tune (Tony's choice for the test), and re-tuning would absorb part of the shift into the four
   settings. Re-tuning makes a twin measure like its recording; not re-tuning keeps the twin's
   settings equal to the recording's measures.

5. **Open: the instrument check of ADR 2026-11-24-1063 decision 3 includes shared rate change.** The
   planted-against-recovered check runs at the folder's range of rate CV as well as at a flat rate,
   so its 10 % margin is known to hold, or not, where the recordings are.

6. **Open, and separate: tune twins on more than one seed.** The one-seed gap above is larger than
   this effect for many recordings. It belongs to the twins, not to shared rate change, and may
   deserve its own record. It is listed so the two are not confused.

7. **Not proposed: correcting the measures.** The explainer's stance stays: the measures are not
   corrected for a known bias; a twin is tuned until it measures like its recording, and the bias is
   stated. Point 1 states it.

## Consequences

- **The lab draft.** Point 1 changes the wording in the legends of Figure 0 C, 4, 5 and 6, the bridge
  deck's Figure 6 and limits slides, the parameters slide, and the response to the lab colleague's
  comments, whose open item on shared rate change becomes a result. Figure 5's twins stay as they are
  until points 3 and 4 are ruled, and the decks say they carry no shared rate change, as they do now.
- **Real values stay out of the repository.** The counts, percentages and correlations above describe
  simulations of twins and name no recording; the per-recording table stays in the darkroom.
- **The bench.** If point 3 is adopted, `bugarach.simulate` needs a shared (all-ROI) rate profile,
  which it does not have: `bg_burst_shape` is drawn per ROI. ADR 2026-11-24-1063 is not edited;
  adopting point 3 or 5 is recorded by a new ADR that amends its decisions 1 and 3.
- **Not changed by this record.** The detectors, the export, and the event definition. Nothing here
  compares groups or treatments: the 42 recording-streams are read one at a time and never sorted by
  group.
- **Unreviewed so far.** The test tool (PR #1003) has not been murderboarded or code-reviewed, and this
  record rests on it. Its single-seed fits and its use of Figure 6's generator for B, C and D are
  stated above.

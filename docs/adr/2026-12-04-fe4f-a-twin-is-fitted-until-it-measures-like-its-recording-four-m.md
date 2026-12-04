# ADR 2026-12-04-fe4f: A twin is fitted until it measures like its recording; four measures make it, and what they cannot see is stated

Status: Proposed, 2026-12-04

Drafted at Tony's request (2026-12-04: *"document this carefully. lets start an ADR"*), after the
first simulated twins of real recordings were drawn. It builds on
[ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)
(a twin for every recording; Proposed) and answers part of its decision 3. It supersedes nothing.

**The data are embargoed.** The recordings behind this record (export
`apv-cnqx-then-gz_4x_20261202`) are stopped while their blanking and detection are revised (Tony,
2026-12-04), and this repository is public. So no number measured on a recording appears here.
Every number below is from simulation; the real-data figures are in the darkroom
(`bugarach/2026-12-01-lag-explainer/`) and are redrawn after the re-export.

## Context

### The four measures

A raster of calcium events (one onset time per event per ROI, the onset being the time the signal
reaches half its rise) is characterized by four numbers, all measured without an event detector:

| measure | what it says | how it is measured | code |
|---|---|---|---|
| **participation** | the share of ROIs joining each coordinated event | excess pairs and triples of events sharing a 1 s bin, over shuffled copies; *k* = *T*/*P* + 2, assuming every event recruits the same *k* | `measure_coordination_rates.excess_cumulants`, `solve` (fixed-*k*) |
| **coordinated events per minute** | how often coordinated events happen | the same solution's λ | the same |
| **background** | events per min per ROI outside coordinated events | the mean rate per ROI minus the coordinated share, λ*k*/*N* | `tools/make_participation_grid_real.py` |
| **correlogram width** | how tightly an event's ROIs align in time | half-width at half height of the peak in the count of intervals between events in two ROIs, over chance | `measure_jitter_correlogram.hwhm` |

Participation and events per minute do not move with background by construction: independent
events add no excess pairs or triples
([literature record](../learned/runs/2026-12-02-coordination-axis-literature/README.md)). That is
why Tony chose participation over the ratio to chance on 2026-12-02, whose ceiling falls as
30 / background.

### Each measure is a generator setting

`bugarach.simulate.simulate_coordination` takes background rate (with its spread across ROIs),
participation, a number of planted events and a jitter. A twin of a recording uses that
recording's ROI count and duration, and its ROIs' rate spread from a Gamma shape fitted by moments
to the real per-ROI counts.

### Planting the measured values gives the wrong twin

The measures are biased, so a twin planted with a recording's measured values measures
differently from the recording. In simulation the participation estimate reads about 16% below
the planted value (40 ROIs, 0.2 to 0.9 planted), and the correlogram's half-width is not the
jitter (about 1.67 jitter standard deviations for Gaussian jitter, before binning).

[ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md) decision 3 asks that each measurement recover what is planted, within 10% at
the median, before it sets anything. The participation estimate fails that by about 16%. Rather
than wait for an unbiased estimator, `tools/make_ground_truth_twins.py` **fits** the settings:
start at the measured values, simulate, measure the twin the same way, and correct each setting by
the ratio of real to twin, four times, with one seed. This is indirect inference: the twin is
judged by the same instrument as its recording, so the instrument's bias cancels where the
instrument responds to the setting.

On two recordings (one with strong coordination on a high background, one with weaker
coordination on a similar background; darkroom figure `explainer_ground-truth-twins_20261204.png`)
the fitted twins matched all four measures within a few percent to about 10%.

### Where it fails

1. **The participation estimate has a region where it means nothing.** One recording read as small,
   frequent events (a few ROIs each, several per minute) and could not be twinned. Planting exactly
   what it read gives a simulation that reads *no* coordination: the excess triples come out
   negative and the fixed-*k* solution has no answer. Planting more participation reads values
   that make no sense (a share below a tenth at about three times the planted event rate). The fitting step cannot correct an instrument that does not respond. So that
   recording's place on the participation grid is untrustworthy, as is any recording like it.
   The region has not been mapped.
2. **Two twins measured right and still looked wrong.**
   - *Propagation order.* Real events cross the ROIs as slanted lines, ROIs joining in a
     consistent order over about a second. The generator draws each participant's offset
     independently, so twin events are vertical, in random order. None of the four measures sees
     order.
   - *Heavy tails.* The real correlogram peaks taper slowly; the twins' are Gaussian. The
     half-widths match, so the width measure cannot see the difference. Either real jitter is
     not Gaussian, or event widths vary between events.
3. **One seed.** Each twin is one simulation, so a chance feature of that seed is in the figure (in
   one twin, two planted events 2.4 s apart put side bumps on its correlogram).

### Why this matters for tuning and training

A detector tuned on twins learns the twins. One tuned on vertical events with Gaussian timing has
never seen an ordered sweep or a heavy-tailed event, and those are what the recordings have. A
learned model trained on the twins inherits the same gap. [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md) decision 3 guards
the measures; nothing yet guards what the measures do not measure.

## Decision

Proposed; nothing here is adopted until Tony accepts it.

1. **A twin is fitted, not copied.** Its generator settings are corrected until the twin measures
   like its recording, on the same instrument, and the record of a twin keeps every iteration
   (settings in, measures out). This meets [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md) decision 3 by calibration where
   the instrument responds, instead of by requiring it to be unbiased.
2. **A measure is used only where it responds to its setting.** Before a twin is fitted on a
   measure, the measure's response to its setting is mapped in simulation over the range the
   recordings occupy (the limitations figure, below). Where it does not respond, as participation
   fails for small frequent events, the recording gets no twin on that measure, and the coverage
   report ([ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md) decision 5) names it.
3. **What the four measures cannot see is stated beside every twin figure.** Today that is
   propagation order and the shape of the timing distribution beyond its half-width. A twin that
   matches four measures is called matched *on those four*, never "matched".
4. **Two figures explain the method before it is used.**
   - **Figure 0: how the four measures come out of a raster.** One simulated recording, so the
     figure is not embargoed: raster, population count in 1 s bins, excess pairs and triples
     over shuffled copies, the solution for participation and events per minute, the background
     left over, and the correlogram with its half-width.
   - **Figure 1: the limitations.** In simulation: (a) planted against measured for each measure
     across the recordings' range, showing the under-read and the region where participation
     fails; (b) two simulated recordings with the same four measures, one with ordered sweeps
     and heavy-tailed timing, one without, so the reader sees what the measures miss.
5. **Propagation order and heavy tails come after Figure 1, in a separate decision.** Whether the
   generator learns them, and how they are measured, is the next discussion. This record only
   states the gap.

**Open point 1: the iteration rule.** Four ratio corrections with one seed, each capped to a factor
of 2. Whether to average several seeds per step, and when to stop, is not settled.

**Open point 2: which participation instrument.** [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md) context point 3 records two
measurements that disagree (this cumulant estimate, and the median of each event's peak ROI
count). Figure 1 maps the cumulant one only.

**What this does not change.** [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)'s other decisions (a twin for every recording,
sweeps along every feature, coverage as a gate, no group in a bench). Baseline only. The streams
as exported. Adoption is Tony's.

## Consequences

- `tools/make_ground_truth_twins.py` is the fitting tool. It reads embargoed data today and writes
  to the darkroom only. It is redrawn after the re-export.
- The real participation grid (`tools/make_participation_grid_real.py`) gets a warning: any
  recording in the region where participation fails is marked or left out once Figure 1 maps it.
- The bench's next form ([ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md)) waits on Figure 1, because a twin cannot be built
  from a measure that does not respond.
- Detectors tuned or models trained on twins before propagation and tails are settled are tuned
  on data that lack both. That is stated wherever such a result is reported.

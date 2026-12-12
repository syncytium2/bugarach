# ADR 2026-12-12-f31e: The primary result is a per-slice excess with an interval; detectors locate events

Status: Proposed, 2026-12-12

## Context

The 2026-12-12 review of every pipeline effort found that event-level F1 against planted events is
unscored against any truth outside the instruments. In three starts and about eighteen designs, the
planted truth has always inherited the instrument that set the simulation.

On the current Replicants:
- the estimator and peaks pipelines pick different detector settings for most detector-stream pairs;
- each pipeline reproduces only its own instrument's view;
- the correction sweep found that no planted value reproduces both instruments' readings of the same
  real recording, on every recording-stream tried.

On some recording-streams every event planted from one instrument's values falls below the other's
event floor. There, no detector setting can answer the event-level question.

The question the study asks is per slice: does coordination change under treatment, paired with the
slice's own baseline. Fireflies confirmed that this is the unit its models need
([ADR 2026-12-12-dcef](2026-12-12-dcef-bugarach-exports-the-within-slice-paired-difference-between.md)).
A population-level excess over a null needs no event labels, no K and no event floor.

An outside colleague suggested PCA. Checked on 2026-12-12
(`<darkroom>/bugarach/2026-12-12-replicants/pages/pca/`), the top-eigenvalue excess over a whole-train
dither null:
- recovers planted coordination on the Replicants;
- holds its nominal false-alarm rate when nothing is planted;
- on every baseline recording-stream of the default export, sits above both the dither null and a floor
  built from the recording's own shared rate change.

It is a pairwise quantity. It tracks events per minute x participation squared x ROIs, so it cannot
separate fewer, larger events from more, smaller ones.

## Decision

1. **The primary result is a per-slice, per-stream, per-window excess of co-activity over the dither
   null** of [ADR 2026-12-12-e5d2](2026-12-12-e5d2-coordination-is-co-activity-in-excess-of-a-whole-train-dithe.md).
   It comes with a block-bootstrap interval, and with the paired difference of [ADR 2026-12-12-dcef](2026-12-12-dcef-bugarach-exports-the-within-slice-paired-difference-between.md).
2. **Three statistics are reported together**: the top-eigenvalue excess per ROI, and the signed excess
   of co-active pairs and of triples. The pairs and triples together separate event size from event
   count, which the eigenvalue cannot.
3. **The bootstrap uses blocks at least as long as the slowest shared change left in the data.** 120 s
   was used on 20-minute windows; 300 s would leave too few blocks.
4. **Detectors locate events.** They mark where coordination occurs, for figures and for the viewer.
   Their calls are not the primary measure. Their settings are checked as
   [ADR 2026-12-12-3e42](2026-12-12-3e42-detector-settings-meet-real-backgrounds-before-adoption-at-r.md)
   says.
5. **A recording-stream whose excess is barely resolved says so in words.** Its interval's lower bound
   appears beside the estimate, so a ratio over the floor does not read as comfortable.

## Consequences

- The route of [ADR 2026-11-17-b16b](2026-11-17-b16b-the-route-to-calls-has-three-human-reviews-and-a-treatment-l.md)
  keeps its reviews. What it produces as the result changes, from calls to the per-slice excess; calls
  become a display product.
- The 923b proposal's population-level estimates become the primary result. Its observed facts stay as
  they are.
- Tuning detectors is no longer on the critical path to a result.
- The excess depends on the number of ROIs. Comparisons within a slice, baseline against treatment, use
  the same ROIs, and the per-ROI form is reported for anything else.

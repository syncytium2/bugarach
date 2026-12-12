# ADR 2026-12-12-3e42: Detector settings meet real backgrounds before adoption at Review B

Status: Proposed, 2026-12-12. Whether this runs before Review B, after it, or not at all is Tony's
call.

## Context

Review B ([ADR 2026-11-17-b16b](2026-11-17-b16b-the-route-to-calls-has-three-human-reviews-and-a-treatment-l.md))
is where Tony decides whether to adopt the detector settings searched on the Replicants. Those settings
were tuned on backgrounds the generator made:
- On 2026-12-12, almost every searched threshold stopped at the strictest value its grid allowed, and
  held-out F1 was near 1. The Replicants have no hard cases.
- The correction sweep found that the generator cannot reproduce two instruments' readings of the same
  real recording at once. It is missing structure the real recordings have.

The review of that day proposed hybrid truth, as used in gravitational-wave and spike-sorting
validation. Known events are planted into a real recording whose own coordination has been removed. The
repository's cross-field survey recommended it in October
([`learned/synthetic_validation/prior_art/cross_field_survey.md`](../learned/synthetic_validation/prior_art/cross_field_survey.md),
§§11 and 13). It was never built. The session that built the planted Replicants estimates about a day of
work, because the planting code takes any background onset list.

## Decision

1. **A real background is made from each real baseline recording** by the whole-train dither of
   [ADR 2026-12-12-e5d2](2026-12-12-e5d2-coordination-is-co-activity-in-excess-of-a-whole-train-dithe.md),
   at the same W, within each period. This removes coordination finer than W, and keeps each ROI's rate,
   bursts and silences and the recording's shared rate change.
2. **Known events are planted into it** over a grid of sizes and rates spanning both the estimator and
   peaks pipelines' values, not at one instrument's point. Planted onsets that land within a frame of a
   real onset of the same ROI are marked, under one rule stated in the builder.
3. **The searched settings are scored on it**: recovery of the planted events, and calls on the
   background with nothing planted. That second figure is the false-alarm rate on a real background, and
   it includes real shared rate change.
4. **A and the Replicants are both scored.** A tests recovery and false alarms against real
   backgrounds. The Replicants keep the controlled sweeps, the held-out seeds and a background with known
   zero coordination. Where the two prefer different settings, that is reported as the place where the
   generator falls short.
5. **Settings are not tuned on A alone.** With few real events per recording, planting enough to tune
   on would change the background the detectors see.

## Consequences

- If this runs first, Review B adopts or declines with evidence from real backgrounds.
- The hybrid background still contains each ROI's share of the real coordinated onsets, scattered by
  the dither. So its rate is high by that share, and the test is somewhat harder than the true
  background between events.
- Scoring the per-slice excess on A is close to circular: A's background is built from that measure's
  own null. A tests the detectors; it does not test
  [ADR 2026-12-12-f31e](2026-12-12-f31e-the-primary-result-is-a-per-slice-excess-with-an-interval-de.md)'s
  measure.
- The simulated-folder writer the route owes is still owed. A's backgrounds are written in the
  Replicant format the search already reads.

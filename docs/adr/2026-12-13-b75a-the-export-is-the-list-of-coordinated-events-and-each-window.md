# ADR 2026-12-13-b75a: The export is the list of coordinated events and each window's denominators

Status: Accepted, 2026-12-13, by Tony. Asked why the pipeline dry run's export carried a
statistic, he said: *"Out export is a list of coordinated event properties. Why a statistic?"*.
After denominators were explained, he answered *"Ok"* to the export being the event list plus
each window's denominators.

## Context

Two records on the open PR #1005 made a per-slice statistic the export:
- **2026-12-12-f31e (Proposed)** made a per-slice excess over a dither null the primary result,
  with detectors only locating events;
- **2026-12-12-dcef (marked Accepted)** had bugarach export each window's estimate and the
  within-slice paired difference, with intervals. Its own text says it rests on reading Tony's
  *"go"* as choosing that option, and that reading was never confirmed.

The fireflies session had asked for per-slice estimates. The pipeline dry run of 2026-12-13 built a
prototype export from those two records. Tony had never ruled that bugarach exports a statistic.

The dry run also showed why the event list needs company. Under APV-CNQX the event rate fell to
about a fifth, and calls per minute fell with it, for every detector and under every floor. The
share of events inside a call held steady. A count read from the list without the window's own
numbers reports a change in rate as a change in coordination.

## Decision

1. **The export is the list of coordinated events**, one row per call: onset, width,
   participants, strength, stream, window and its label, and the floor the call was made at.
   Under ADR-0008 decision 4 a treatment window's calls are listed at its own floor and at the
   baseline floor.
2. **Each window carries its denominators**, one row per window and stream:
   - the ROIs, and the ROIs with at least one event;
   - every event in the window, coordinated or not;
   - the minutes imaged (the window less any blanked gap);
   - both floors.

   These are the numbers that turn the list's counts into rates and shares.
3. **bugarach exports no per-slice statistic and no baseline-to-treatment difference.** Any rate,
   share or comparison is computed from the list and its denominators by fireflies
   ([ADR-0017](0017-group-and-treatment-comparisons-default-to-fireflies.md)). This replaces
   dcef's decision, and f31e's decision 1, that a per-slice estimate is the export or the primary
   result.
4. **Measures over a null stay as instrument checks.** Observed ÷ expected co-active pairs, the
   top-eigenvalue excess, and the excess of pairs and triples are measured to check the
   detectors and the floor, not exported as results.

## Consequences

- `tools/detect_with_floors.py` writes the denominators into `windows.csv`: `n_events`,
  `n_active_roi` and `minutes_imaged`, beside `n_roi` and both floors. Its `calls.csv` and
  `detections.csv` are the list.
- When PR #1005 lands, dcef and f31e decision 1 must be marked superseded by this record. That
  PR is frozen under review, so the marking waits for it.
- The fireflies session is told the export's form. Its request for per-slice estimates is
  answered by this record.

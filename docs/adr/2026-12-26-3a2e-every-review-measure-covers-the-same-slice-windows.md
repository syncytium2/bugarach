# ADR 2026-12-26-3a2e: Every measure in the coordinated-events review covers the same slice-windows

Status: Accepted, 2026-12-26 (Tony). Supersedes one consequence of
[ADR 2026-12-26-1492](2026-12-26-1492-the-review-analyses-four-treatment-windows-and-takes-13-minutes.md).

## Context

ADR 2026-12-26-1492 set a 13-minute floor on imaged time for the detector-free measures. The
event measures (frequency, amplitude, width) had no floor. One in-scope window fell below 13
minutes: gabazine in 20261020_434 (APV+CNQX, MALE, 10.2 minutes). It had event measures but no
detector-free ones, so the two sets of measures covered different slices. Tony was asked
whether to drop it from the event measures too, and answered: *"every measure covers the same
slices"*.

## Decision

The 13-minute floor applies to every measure in the review. The event measures and the
detector-free measures cover the same slice-windows.

## Consequences

- Gabazine in 20261020_434 leaves the frequency, amplitude and width tables as well as the
  detector-free ones. The review's event table drops 18 rows (2 designs × 3 streams × 3 measures).
- The detectors still run on the whole recording, and `detect/` and `measures/` still hold the
  window. The floor is applied where the review's tables are built.
- This replaces the consequence in ADR 2026-12-26-1492 that 20261020_434 *"keeps its frequency,
  amplitude and width"*. The rest of that record stands.

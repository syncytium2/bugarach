# ADR 2026-12-26-1492: The coordinated-events review analyses four treatment windows, and the detector-free measures take any window of 13 minutes or more

Status: Accepted, 2026-12-26 (Tony)

## Context

The internal review of coordinated events (2026-12-23) reports, per slice and group, three
event measures (frequency, amplitude, width) and three detector-free measures (background rate,
correlogram shoulder, jitter). It reports them for baseline and the treatment windows of two final
datasets: the senktide/TTX export of 2026-12-15 (66 recordings) and the APV+CNQX-then-gabazine
export of 2026-12-19 (14 recordings).

The detectors run on every region a recording declares, with no minimum length. The
detector-free tools (`measure_jitter_correlogram`, `measure_coordination_rates`) skipped any
window imaged for less than 15 minutes (`bench.MIN_BASELINE_SEC`, 900 s). The two sets of
measures therefore did not cover the same slices.

- Two treat1 windows fell under the 15-minute floor:
  - TTX, MALE, 20241211_127: 13.0 minutes.
  - senktide, ORX, 20250912_227: 14.9 minutes.
- The later regions held high K+, wash, and senktide after TTX. Those windows were run as
  `treat2` without being asked for, and the senktide/TTX treat2 correlogram crashed on an empty
  pool.

## Decision

Tony, 2026-12-26:

- **treat1** is analysed only where it is senktide, TTX or APV+CNQX.
- **treat2** is analysed only where it is gabazine after APV+CNQX.
- Every other window (high K+, wash, senktide after TTX) is ignored for now.
- The detector-free floor is **13 minutes** of imaged time, where it was 15.
- The detector-free measures use the same groups and treatment windows as the main
  (detector) pipeline.

Both tools take `--min-minutes`. The default stays 15 so that earlier runs reproduce, and the
review runs pass 13. A window of exactly 780 s is measured.

## Consequences

- 20241211_127 (TTX) and 20250912_227 (senktide) enter the treat1 background rate, shoulder and
  jitter.
- One window is still under the floor: gabazine in 20261020_434 (APV+CNQX, MALE, 10.2 minutes).
  It keeps its frequency, amplitude and width and has no detector-free measures.
- No baseline window is affected, because the shortest is 17.0 minutes.
- The windows ruled out here may still sit in the detector outputs (`detect/`, `measures/`).
  The review's tables for fireflies select only the four treatment windows named above.

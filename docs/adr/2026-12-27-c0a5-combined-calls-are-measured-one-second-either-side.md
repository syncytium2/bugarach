# ADR 2026-12-27-c0a5: Combined calls are measured one second either side

Status: Accepted, 2026-12-27 (Tony).

## Context

The width-and-strength tool (`bugarach.event_width_and_strength`) measures a call by looking
at the onsets within a fixed distance of its centre — the *aperture* — widened to the call's
own span. It splits those onsets wherever the gap between them exceeds the stream's merge gap
and keeps the group with the most cells. Width is that group's first-to-last onset, and
amplitude is its cells divided by its width.

The combined stream (every fast and slow onset) borrowed slow's ±5 s aperture, on the
reasoning that its calls can hold slow members and fast's ±1 s would cut them off. Combined's
merge gap is 1.5 s (ADR 2026-12-22-7242). On a busy recording, onsets less than 1.5 s apart
are continuous across ±5 s, so the kept group chained into neighbouring events. In the
internal review's windows, design B:

| combined, design B | call's own width | tool, ±5 s | tool, ±1 s | calls at the 10 s limit (±5 s) |
|---|---|---|---|---|
| senktide recordings, under senktide | 1.2 s | 6.1 s | 1.5 s | 31% |
| senktide recordings, baseline | 1.0 s | 5.0 s | 1.2 s | 9% |
| TTX recordings, under TTX | 1.1 s | 1.8 s | 1.2 s | 0.3% |
| APV recordings, baseline | 1.2 s | 3.5 s | 1.4 s | 5% |

Amplitude fell with it: 4.6 cells per second at ±5 s against 11.8 at ±1 s under senktide. As
measured, combined width and amplitude would have shown a senktide effect that belonged to the
tool. Only 0–6% of combined calls cover two or more fast calls, so the detector's calls were
not the cause.

The reasoning for ±5 s did not hold: the look already widens to the call's own span, so a
narrower aperture cannot cut off a member of the call. At ±1 s the measures are close to a
look confined to the call's span alone (aperture 0.05 s).

## Decision

The combined stream's aperture is ±1 s, the same as fast's. `DEFAULTS["combined"]` becomes
`(2.5, 1.0)`; the gap passed by the review (1.5 s) is unchanged.

## Consequences

- Combined width and amplitude are re-measured for both review cohorts, and the review's event
  table is rebuilt. Frequency does not change: it counts calls, and detection is not rerun.
- Fast and slow are unchanged.
- Every output still records the aperture it used (`half_aperture_sec`), so the old ±5 s
  results remain identifiable.
- The evidence is the diagnostic figure
  `swarm_roi_fast-combined_senktide-ttx-apv+cnqx-then-gz_di-ovx-male-orx_win20min_thr4x_20261226.png`
  in the darkroom's `2026-12-22-merge-window-rerun/` folder.

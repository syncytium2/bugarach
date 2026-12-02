---
status: open
filed: 2026-11-30
owner: interface2 (the fix); Tony (whether to fix, and whether to regenerate)
---

# Slow events cut off by the end of a recording ship as events 0.1 s wide

> ⚠ **Stale, 2026-12-02: cites a superseded export.** Numbers and figures cited here come from the
> 20261130 export (`apv-cnqx-then-gz_4x_20261130` and `apv-cnqx-then-gz_3x_20261130`), which
> interface2 decision 2026-12-02-a8d8 supersedes: dF/F0 was computed with F0 taken over the human-reviewed artifact windows instead of bridging them before F0 was estimated. The numbers and figures are rebuilt from the superseding
> export when it arrives, and none is quoted until then. The shift is not yet measured on every
> slice; the producer reports it concentrated on two of the 14. The cut-off itself is a detection
> issue that the re-export does not change.

## What is wrong

The slow stream's width gate does not work. In interface2's `aCa9a_slow_batch_v3.m` (line 297),
`peakWidth` is compared with `>= 1` in samples where seconds were meant. At a 0.1 s frame interval
that is a 0.1 s floor, so in practice there is no floor. The base slow detection,
`slow_filtfilt_ROI`, applies its gate correctly (narrowest event 1.2–1.4 s). Interface2 has the
bug filed as `2026-11-30-detect-slow-k-factored-*`.

What gets through the gap has, so far, one cause: a slow event that the end of the recording cuts
off. The slow-filtered trace is still rising when the data stop. The highest point is about 1 s
before the last frame, and the half-maximum width is whatever data remain, 0.1 s. The amplitude is
measured against an event baseline taken long before. In most of these panels it is a level the
cell had held for many seconds, not something that happened at the "peak".

That reading is interface2's (both sessions on WSMIP064, found independently) and is **provisional
until Tony has looked at the traces**.

## How big it is (2026-11-30)

| Data | Slow events | Under 1 s | Where they are |
|---|---|---|---|
| `event_archive_revised_2v`, 4 × sigma_est, 4 recordings checked | 3,957 | 18 events | 17 in 20240726_36 near 4198.9 s of 4199.9 s; 1 in 20240813_39 at 1798.7 s. All in the last 1–2 s of the recording |
| `event_archive_full_tracked_20261125` (the DI/MALE tracked study), 4 × sigma_est | 28,106 | 1 event | 20261020_434 ROI 2, peak 3433.9 s of 3434.9 s, width 0.10 s |
| the same, 3 × sigma_est | 35,265 | 1 event | the same event |

Per recording in the first row: 20240708_13 had 2,279 slow events and none under 1 s; 20240723_22
had 371 and none; 20240726_36 had 992 and 17; 20240813_39 had 315 and 1.

An 85-recording count on interface2's side found 51 more events under 1 s. Whether they are also at
recording ends is being checked on WSMIP065.

## Where it reaches bugarach

- **The DI/MALE exports.** The one tracked-study event is probably in 20261020_434's `slow` rows
  at both thresholds: the only standing blank is the first second of each recording, not the last.
  It may also have removed its nearest custard event from 434's `fast` rows, because a slow event
  cancels one custard event within 2 s
  ([ADR 2026-11-30-4493](../adr/2026-11-30-4493-a-slow-event-removes-one-custard-event-and-any-fast-event-le.md)).
  One event in one cell. It does not touch any period's event rate in a way a figure would show,
  but it is in the data.
- **The 66-recording senktide/TTX export.** It will go through the same slow driver
  (`if2_pilot_detect`), so the same edge effect will be in its `slow` stream, and through the
  fast/slow subtraction in its `fast` stream too, unless it is fixed first.
- **Spacing floors in export contract revision 12.** The slow floors quoted there (peak to peak
  4.1–4.7 s, onset to onset 3.20 s) were measured on the stream that has the bug. An event cut off
  at the end does not change a floor between two events, so the numbers stand, but the spec says
  where they came from.

## The figures

Darkroom, by "064 interface2 retracks":
`misc/slow_width_gate/explainer_slow-events-under-1s-fig{1..4}_20261130.pdf` (PNG alongside). All
18 archive events, each centred with ±20 s on each side, plus 3 typical 3–5 s events for comparison.
Each panel shows raw dF/F0, the slow-filtered trace, baseline, threshold, peak, half-max width, and
a line at the end of the recording.
The tracked-study event: `constellation/explainer_slow-events-under-1s-traces_20261130.pdf`.

## Decisions waiting on Tony

1. Is the reading right: are these cut-off rises, not narrow events?
2. If so, the fix. Two candidates, and they are not the same:
   - **Drop a slow event whose half-max window reaches the last frame**, the end counterpart of the
     first-second blank. It removes the cause.
   - **Repair the width gate** (seconds, not samples). It would also remove these 19 events, but
     only because they happen to be narrow. A cut-off event that is wider than the gate would
     still get through.
3. Whether to regenerate the DI/MALE folders for one event, or fix before the 66-recording export
   only.

Per ADR-0007 the fix and any re-export are interface2's work. bugarach states the outcome it
needs and does not edit the detector.

## Ruled, 2026-12-01

Tony: *"that's fine for the current data set. we're fixing it in detection for the next extraction of the senk/ttx data set."* So the 20261130 DI and MALE folders are not
regenerated, and the fix goes into the producer's detection before the senktide/TTX extraction. Which
of the two fixes detection takes is the producer's work and is not recorded here yet. This stays open
until that export arrives and is checked.

## Done when

Tony has ruled on 1–3, and an export bugarach reads has no slow event whose window reaches the last
frame, or its README says why one remains.

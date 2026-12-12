# ADR 2026-12-10-9d16: A re-segmented export is checked against its predecessor by event coincidence

Status: Accepted, 2026-12-10, by Tony: *"sure you can build it"*, answering the proposal to give
`--against` a tolerant match before the L0.7 folders arrived. Builds on
[ADR 2026-12-10-aa08](2026-12-10-aa08-a-new-export-is-checked-for-roi-identity-and-against-the-one.md)
and changes none of its decisions.

## Context

[ADR 2026-12-10-aa08](2026-12-10-aa08-a-new-export-is-checked-for-roi-identity-and-against-the-one.md)
matches an ROI to the earlier export by its exact event times. That works when a folder is
re-exported from the same masks. It cannot work when the masks change: the producer's L0.7
folders (the 70 % mask contour, stamp 20261210) are the same 14 recordings and the same viewer
ids as the L0.5 folders (20261209_v2), but every event has moved by a frame or two. Checked
exactly, the 4x L0.7 folder holds 0 of 14 recordings unchanged and reads as hundreds of "changed
events": true, and no help in telling whether a label still points at its cell. aa08 said so
in its consequences and left it to a person.

Measured on the six L0.7 folders against their L0.5 predecessors, 2026-12-10, matching each
event to an earlier event of the same stream within 0.2 s (two frames at 0.1 s):

- A label's events matched its own earlier ROI's a median 72 % (3x), 81 % (4x) and 84 % (5x) of
  the time.
- Another earlier ROI beat a label's own in 4 labels at 3x and 4 at 4x, of about 590 labels at
  each. Every one was a cell with 14 events or fewer, beaten by a single event: two cells in a
  synchronous field share events by chance.
- With eight labels shifted one place in each 4x L0.7 recording (the 452 fault, made on purpose
  in memory), the rule below flagged 94 of the 112 moved labels, and at least 3 in every one of
  the 14 recordings. The ones it missed have too few events to reach five.

## Decision

1. **`bugarach check <folder> --against <earlier> --tolerance <seconds>` matches labels by event
   coincidence.** An event matches when it lies within the tolerance of an earlier event of the
   same stream. A label is held when its own earlier ROI (or the one `roi_map.csv` gives it)
   explains its events. It **moved** when another earlier ROI holds at least 5 of its events, at
   least half of them, and at least twice as many as its own: that fails the check, exit 1, as
   a moved label does under aa08. The three bars together are what keep chance coincidence from
   failing it; each alone would have failed the L0.7 folders on cells with a handful of events.
2. **A low match does not fail.** A re-segmentation can split or merge events as well as move
   them, so the share of each held label's events that matched is reported (median, and how many
   labels matched under half) for a person to read.
3. **New and gone ROIs are reported, and do not fail**, as under aa08. A different mask can
   leave a cell with no events, and the producer's dead-ROI rule then drops it.
4. **Without `--tolerance`, nothing changes.** A re-export from the same masks is still matched
   exactly; the tolerance is for a folder the producer says was segmented differently.

## Consequences

- The L0.7 folders pass at every threshold with `--tolerance 0.2`: no label moved. They differ
  from L0.5 in their cell sets. At 4x, 20260917_411 drops ROIs 3, 16, 17 and 23, which have no
  events at L0.7. At 5x, 411 gains ROI 1 and drops 4, 6, 16 and 23, 20260925_431 drops ROI 2,
  and 20261020_439 drops ROI 33. At 3x the cell sets are identical.
- A fault that moves only cells with fewer than five events would pass. The fault this check
  exists for moves a run of consecutive labels, and every recording tried had cells enough to
  show it.
- The bars are constants in `src/bugarach/conform.py` (`MOVED_MIN_EVENTS`, `MOVED_MIN_SHARE`,
  `MOVED_OVER_OWN`), chosen on one re-segmentation. A second one that fails on chance
  coincidence is a reason to revisit them, in a new record.
- Tests: `tests/test_conform.py`, the `--against --tolerance` section.

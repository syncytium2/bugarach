---
status: open
filed: 2026-12-18
---

# The export contract cannot say that one ROI went unobserved for a stretch

**Waits on Tony.** It is a contract revision, so it needs his yes before anyone writes it.

[`docs/export_folder_spec.md`](../export_folder_spec.md) has two ways to say "missing", and neither fits a
stream that can lose one cell for part of a recording:

- `time_sec = NA` on a row means the ROI was **observed and produced nothing**. Writing it for
  a stretch nobody could see turns "not seen" into "silent", which is the error that section
  exists to prevent.
- `imaging.csv` declares gaps **per recording**, for every ROI at once.

The MLspike stream (jsMLspike, through interface2) needs the third case: *ROI r was not
observed by stream s over [t0, t1]*. That covers a chunk the deconvolution refused or had no
kernel for, and a stretch the cleaning step removed from one cell.

interface2 decided on 2026-11-19 not to export the MLspike stream to bugarach until this
contract can say that. The request was queued for Tony and a bugarach session, and this file
puts it on bugarach's side of the queue; until now it had no entry here. interface2's side is
built. Per ROI it has jump times with spike counts, and the observed runs for each ROI. All that
is missing is the file format below and the export step that writes it.

## What a revision would need to settle

- **The file:** probably an optional table shaped like `imaging.csv` (`slice_id`, `stream`,
  `roi`, `start_sec`, `end_sec`), listing unobserved stretches or observed ones. It must
  decide which of the two it lists.
- **What readers do with it:** per-ROI rates and every per-ROI quantity divide by observed
  time, not recording time. The co-activity count and the event floor count an ROI as
  available only where it was observed. Detection already splices recording-wide gaps
  (`bugarach.imaging`), and a per-ROI gap is a new case for it.
- **The time definition:** MLspike times are `jump_time` (the frame of the calcium jump), not
  t50rise, and they travel with that name (contract rule 6).

## Interim

Until then, the producer may drop the ROI from a window it did not observe, which narrows the
population: the contract allows that. interface2 currently holds the stream back altogether.
Choosing between the two is Tony's call, and the jsMLspike session has put it to him.

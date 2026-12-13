# ADR 2026-12-13-c4e1: Floors are shown under three nulls until directed review settles one

Status: Accepted, 2026-12-13, by Tony: *"Show all three for now. These will all be under directed
review once the data are in front of me."* The same day, on the own and baseline floors: *"Our
approach is show the human both."* Amends decision 2 of
[ADR-0008](0008-the-event-floor-is-set-per-window-from-its-own-null.md) for the time being; changes
none of its other settings.

## Context

ADR-0008 sets each window's event floor from one null: every ROI's train slid by its own offset,
uniform in ±20 s. Comparison runs on the treatment-1 instrument check (ADR 2026-12-13-93c3) tried
two more nulls beside it: rigid ±5 s, and interval jitter, which moves each onset to a uniform frame
within its own 5 s block. The three give different floors when a treatment changes the event rate.
Which null the final analysis uses had been listed as a choice waiting on Tony. A pipeline that has
to run correctly the first time on the release data cannot wait on that choice.

## Decision

1. **Every floor is computed under all three nulls, and all three are shown**:
   - `rigid20`: ADR-0008's null, and the default.
   - `rigid5`: the same with ±5 s.
   - `jitter5`: interval jitter in 5 s blocks.

   Each null keeps every other setting of ADR-0008 (3-ROI minimum, 2 s co-activity window, 1 null
   call per hour, 1000 draws) and uses the same seeds.
2. **The pipeline makes no choice among them.** `tools/detect_with_floors.py --nulls rigid20 rigid5
   jitter5` runs each in full. Every row of `windows.csv`, `calls.csv` and `detections.csv` names its
   null in `floor_null`, beside `variant` (own floor or baseline floor). The review pages draw one
   lane per floor per null.
3. **Tony settles it in directed review of the release data.** Until then, nothing reports one null
   as the answer. Whatever he settles on lands as a new ADR.
4. Run without `--nulls`, the tool behaves as before: rigid ±20 s only, with the same floors and
   calls, and with the null named.

## Consequences

- A run takes about three times as long. Unfloored detectors' calls are written once per null and
  are the same under each; the review page draws them once.
- Results that read `floors` from `results.json` find it keyed by null first when more than one
  null was run.
- `bugarach.event_floor` gains `NULLS`, `DEFAULT_NULL`, `jitter_frames` and a `null` argument to
  `window_floor`. Each `Floor` records its null.

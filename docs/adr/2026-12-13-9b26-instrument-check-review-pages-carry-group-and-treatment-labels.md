# ADR 2026-12-13-9b26: Instrument-check review pages carry group and treatment labels

Status: Accepted, 2026-12-13, by Tony: *"Group and treatment labels."* He was answering whether the
dry run's review page for calls through each period may label its rows. Amends decision 2 of
[ADR 2026-12-13-93c3](2026-12-13-93c3-treatment-1-windows-may-be-read-to-check-the-instrument.md).

## Context

ADR 2026-12-13-93c3 lets treatment-1 windows be read to check the instrument, "with no group labels
joined". The pipeline dry run then needed Review C, the step where Tony looks at the calls through
each period. The only real-data page that draws it, `tools/make_group_raster_summary.py`, lays
recordings out by group and labels each row with its group and the periods with their treatments.
It has no ungrouped layout.

## Decision

1. **A review page made for the instrument check may carry group and treatment labels**: the
   raster pages of `make_group_raster_summary.py` with the detectors' calls in lanes above them.
2. **Nothing else in ADR 2026-12-13-93c3 changes.** Summaries, tables and exports from the check
   still join no group label and report no treatment effect. The labels are there so a person can
   read the page, not to compare groups or treatments on it.
3. These are diagnostic pages. Paper figures and group or treatment figures are still Fritz's
   ([ADR 2026-12-07-3f7e](2026-12-07-3f7e-paper-and-group-figures-are-fritzs.md)).

## Consequences

- The dry run's Review C pages are in the darkroom, under
  `2026-12-12-replicants/pages/simple-vs-pipeline/065/dryrun/`.
- FOUNDATIONS §11's entry for the check points here as well as to ADR 2026-12-13-93c3.

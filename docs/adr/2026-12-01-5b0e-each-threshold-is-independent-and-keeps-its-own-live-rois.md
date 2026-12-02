# ADR 2026-12-01-5b0e: Each threshold is independent and keeps its own live ROIs

Status: Accepted, 2026-12-01, by Tony: *"no each threshold is independent."*

## Context

The draft of export contract revision 12 said a folder exported at a second threshold holds exactly
the default folder's ROIs. The 20261130 pair does not: `20260917_411` ROI 31 has no events at 4 x
its noise estimate, so the dead-ROI screen removed it there, and has 2 fast and 2 slow events at
3 x, so it was kept. The other 13 recordings have the same ROIs at both. Tony was asked whether the
two folders should have the same ROIs.

## Decision

Each threshold is screened on its own events and keeps its own live ROIs. The 20261130 folders are
right as they are, and neither is re-exported for this.

## Consequences

- Revision 12 says so, and an ROI id present in both folders is the same cell in both.
- **A per-ROI quantity compared between thresholds may have a different denominator in each.** The
  comparison states both counts. bugarach does not reduce either folder to the shared ROIs, which
  would be an exclusion of its own.

## Amendments

- **2026-12-02, pointer note; no decision changes.** The 20261130 folders named here are
  superseded by interface2 decision 2026-12-02-a8d8 (dF/F0 was computed with F0 taken over the human-reviewed artifact windows instead of bridging them before F0 was estimated), so "the 20261130 folders are right as they are" no longer
  holds for their dF/F0. The ruling itself, that each threshold is screened on its own events and
  keeps its own live ROIs, carries over to the superseding export unchanged.

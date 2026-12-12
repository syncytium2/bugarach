# ADR 2026-12-12-1551: Human-marked events are not collected

Status: Accepted, 2026-12-12

## Context

No detector setting in this repository has been scored against truth independent of its own
instruments on a real recording. Planted truth inherits the instrument that set the simulation's
parameters. The 2026-12-12 review of every pipeline effort found this the common failure, and proposed
people's marks on real recordings as the one reference outside every instrument.

Tony first proposed that fallback on 2026-10-22: a test sheet in which people mark coordinated events on
real and synthetic rows. Only a synthetic-only pilot was built
([`todo/2026-10-23-the-human-rater-sheet.md`](../todo/2026-10-23-the-human-rater-sheet.md)).

Tony ruled on 2026-12-12: *"there's no time for B and it is incredibly dependent on how one views the
rasters. the ratio of width to height alone can wipe out apparent coordination"*.

## Decision

1. **People's marks on real recordings are not collected** for this run, and are not used as a
   reference for detectors or measures.
2. The reason is on record. The marks depend on the display: the raster's width-to-height ratio alone
   can make coordination appear or vanish. A mark would measure the drawing as much as the data.

## Consequences

- No reference independent of the instruments remains. Coordination is therefore defined, by a null
  ([ADR 2026-12-12-e5d2](2026-12-12-e5d2-coordination-is-co-activity-in-excess-of-a-whole-train-dithe.md)),
  rather than discovered from marks.
- Detector settings are checked by planting known events into real backgrounds
  ([ADR 2026-12-12-3e42](2026-12-12-3e42-detector-settings-meet-real-backgrounds-before-adoption-at-r.md))
  and on the Replicants, not against marks.
- The rater-sheet todo stays open as future work. It is not on this run's path.

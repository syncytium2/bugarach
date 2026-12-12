# ADR 2026-12-12-aa06: Shared rate change is background; the target is near-simultaneous coordination a person can see

Status: Accepted, 2026-12-12

## Context

A shared rate change is a rise and fall in the event rate of many ROIs at once, over tens of seconds to
minutes. It moves every coordination measure in this repository and the null floors under them. The
2d11 proposal, open on the `adr-shared-rate-change` branch, measured how much it moves them, and asked
whether to make it a twin feature, model it in the null, or re-tune the twins with it in place.

On 2026-12-12 Tony asked for a review of every pipeline effort in the repository, framed as a
differential diagnosis. During that review a check of the top-eigenvalue measure planted a shared rate
change, with nothing coordinated, into the nothing-planted Replicants. The shared change was read as
coordination at every period tried, unless the null kept it ([ADR 2026-12-12-e5d2](2026-12-12-e5d2-coordination-is-co-activity-in-excess-of-a-whole-train-dithe.md)).

Asked whether that shared change is part of what bugarach is meant to measure, Tony ruled, on
2026-12-12: *"for our purposes the shared rate change is an obstacle to detecting coordinated events.
humans can see the shared rate change easily so it is hard to justify focusing on this without a lot of
work and we are out of time. so the biology is cool and very interesting, but our target is the
coordination that humans can see (under the right conditions)"*.

## Decision

1. **The target is near-simultaneous coordination**: many ROIs with onsets close together in time, the
   kind a person sees as a vertical stripe in a raster drawn under suitable conditions.
2. **Shared rate change is background.** A null, a bench background or a detector setting is chosen so
   that a shared rate change, on its own, is not reported as coordination.
3. **Shared rate change is not studied for its own sake** in this run. It is not a target of measurement,
   and no work goes into characterizing it beyond what removing it requires.

## Consequences

- The 2d11 proposal's open options are answered in direction. Shared rate change is to be removed, not
  modelled as a twin feature of interest. Its measurements still say how large an obstacle it is, and
  which nulls remove it.
- How "near-simultaneous" is made exact is the width W of the dither null
  ([ADR 2026-12-12-e5d2](2026-12-12-e5d2-coordination-is-co-activity-in-excess-of-a-whole-train-dithe.md)).
- "A person can see" names the target. It does not make human marks the reference: those are not
  collected ([ADR 2026-12-12-1551](2026-12-12-1551-human-marked-events-are-not-collected.md)).
- A finding that shared rate change differs between groups or treatments would be biology. It belongs
  to fireflies ([ADR-0017](0017-group-and-treatment-comparisons-default-to-fireflies.md)), and nothing
  here builds it.

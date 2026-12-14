---
status: open
filed: 2026-12-14
---

# A twin of a near-silent recording can have no extent, and `build_twins.py` stops on it

**What happens.** `twins.make_twin` builds a twin with `simulate_coordination` and no regions, so
the twin's extent is taken from its onsets alone (`detectors.rate.recording_extent`). A recording
whose baseline holds almost no onsets in a stream gives a twin that can come out with fewer than two
onsets. Then no positive extent can be derived, `bench.with_floor` cannot compute the floor, and
`tools/build_twins.py` stops with *"could not derive a positive recording extent from the slice"*.

**Where it was hit.** Stage 2 on the provisional senktide/TTX export (Tony, 2026-12-14), on a
recording whose fast baseline held about two onsets. The r5 walk never hit it, because every r5
recording has enough onsets.

**Why it matters.** The twins README says that a recording with no coordinated events gets a twin
with none: *"a silent twin is a test of false calls, not a recording to skip"*. A twin with no
background has nowhere to go, so the folder cannot be built at all.

**What was done in the meantime.** The stage 2 run used a local, uncommitted fallback. When, and
only when, the extent cannot be derived, the twin is rebuilt with one region over its duration.
Every other twin is unchanged. The run's README in the darkroom names the twins that took it.

**The fix to decide.** There are two options.

- **Always declare the region.** Every twin carries one region over `duration_sec`. Its extent is
  then its declared length, not the span of its onsets. This moves every twin's floor slightly,
  so every built twin set changes.
- **Fall back only when needed.** Use the region only when the onsets cannot give an extent. No
  existing twin changes.

Either needs a test with a twin of zero and of one onset. Which one is Tony's call.

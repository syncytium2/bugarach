# ADR 2026-12-01-c7e4: The shipped bench and the settings tuned on it are stale

Status: Accepted, 2026-12-01, by Tony: *"shipped bench is now stale. it is based on ancient data"*.
Extends [ADR 2026-11-13-43ba](2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md).

## Context

ADR 2026-11-13-43ba ruled the September benches (`bench.py`, `bench_slow.py`, `bench_combined.py`)
stale, and the code went on using them: `bugarach detect` without a settings file runs every detector
at settings tuned on them, and said nothing. Measured on `apv-cnqx-then-gz_4x_20261130`, baseline (stage 1
records of 2026-12-01):

| stream | median gap between coordinated events | gaps under the bench's 120 s minimum | events per hour, recordings | events per hour, bench |
|---|---|---|---|---|
| fast | 34 s | 79 % | 34.9 | 20 |
| slow | 22 s | 94 % | 67.1 | 20 |
| combined | 21 s | 93 % | 74.6 | 20 |

## Decision

The shipped bench is stale. Scores on it are history, not current values.

## Consequences

The points below are the session's reading of the ruling, except where Tony is quoted.

- The shipped settings were tuned on that bench, so calls made at them are not results.
- **Detection refuses** (Tony, 2026-12-01, asked whether it should refuse rather than warn: *"yes"*).
  `detect_folder` without a settings file raises `StaleSettings` unless `BUGARACH_STALE_SETTINGS`
  gives a reason, which is echoed. The tests set it, because they check plumbing and parity.
  The browser viewer and tools that call a detector directly are not covered.
- **There are no current settings.** Tony, the same day: *"there are no settings because we just
  received the first valid tracked data set"*.
- A settings file is not checked. One searched on the September bench is equally stale, and nothing
  detects that.
- No setting or bench constant changes here. What replaces them is
  [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md),
  Proposed, and adoption is Tony's.

## Amendments

- **2026-12-02, pointer note; no decision changes.** The table under *Context* was measured on
  the 20261130 export, which interface2 decision 2026-12-02-a8d8 supersedes (dF/F0 was computed with F0 taken over the human-reviewed artifact windows instead of bridging them before F0 was estimated). The decision stands: the measured
  median gaps (21 to 34 s) sit far below the bench's 120 s minimum, and the correction moves combined
  event counts by a few percent. The table is re-measured on the superseding export, and its
  numbers are not quoted until then.

# ADR 2026-12-07-3f7e: Paper and group figures are Fritz's; diagnostic figures stay here

Status: Accepted, 2026-12-06, by Tony: *"1 new central repo is Fritz. 2 and 3 Fritz will handle"*,
answering a question to every session about how the estate should produce figures. He confirmed
in this repository's session that Fritz is live and has a session. Extends
[ADR-0017](0017-group-and-treatment-comparisons-default-to-fireflies.md) on where its figures are
drawn; it does not change who does the comparisons.

## Context

The same plots were being drawn in four languages: the manuscript's figures in Igor from a
MATLAB export with hand styling, interface2's review pages in MATLAB and R, jsMLspike's per-ROI
pages in Python, and this repository's rasters and figures (78 `tools/make_*.py` scripts:
matplotlib, plus HoloViews and Bokeh pages). The conventions drifted between them. bugarach's
conventions live in its CLAUDE.md: a black-and-white raster with nothing drawn on it, minute
ticks, the group order DI, OVX, MALE, ORX, male blues and female reds, numbered figures, and a
unit on every number. Asked where figures should live, this repository proposed splitting by
audience. Tony ruled on the three points put to him: (1) a new central repository, Fritz; (2)
and (3) the shared style vocabulary, and the provenance and table formats that link the estate's
outputs, are Fritz's too.

## Decision

1. **Paper figures and figures that compare groups or treatments are drawn in Fritz**
   (`syncytium2/fritz`), from outputs this repository states. Their output goes to the
   `kndyCa2` darkroom.
2. **Diagnostic figures stay here, with the code they diagnose.** They show what a detector did
   on a recording: the raster pages, detector lanes, benches and sweeps. They change whenever a
   detector changes.
3. **The style vocabulary is Fritz's.** That covers colours, group order, ticks and figure
   numbering, and the provenance and table formats. Once Fritz publishes it, this repository's
   plot conventions follow Fritz, and a conflict is raised there rather than settled here.
4. **Fireflies is not expanded.** Under ADR-0017, group and treatment comparisons remain
   fireflies' by default. Fritz draws them.

## Consequences

- A request for a manuscript figure, or for any figure whose point is a difference between
  groups or treatments, is Fritz's work. A bugarach session says so and supplies the data Fritz
  asks for, in the format Fritz states.
- The plot conventions in CLAUDE.md still govern diagnostic figures until Fritz publishes its
  vocabulary. Then they are reconciled against it in one change, not one rule at a time.
- What bugarach hands Fritz is not yet specified. The likely start is `detections.csv`, the
  per-window measures, and the dataset stamp each one carries.

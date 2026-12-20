# ADR 2026-12-13-904f: Participation under treatment is a finding, and bugarach measures it

Status: Accepted, 2026-12-13, by Tony. His words were *"If we can prove participation changes with
treatment that is more than just something to overcome. It is a finding about the network and
should be reported as such"*, then, when a session proposed leaving the analysis to fireflies:
*"Fireflies is a general tool for plotting results and statistics from those results. It is not
intended to run specific analyses like you are suggesting"*.

## Context

[ADR-0017](0017-group-and-treatment-comparisons-default-to-fireflies.md) leaves comparisons
between baseline and a treatment to fireflies, and [ADR 2026-12-13-93c3](2026-12-13-93c3-treatment-1-windows-may-be-read-to-check-the-instrument.md)
decision 4 kept the finding about the preparation there too. Both assumed that fireflies would run
the analysis that makes a finding. It does not: fireflies plots results and computes statistics
from them. An analysis specific to this instrument has to be run where the instrument is.

The case that raised it is participation: how many ROIs take part in each coordinated event.
Under senktide the event rate surges, and the ROIs active by chance near a call inflate the export's
participant count. The local-rate threshold work treated that as a bias to remove. Tony's point is
that a real change in participation under treatment is not only a bias. It is a property of the
network, and the instrument's job is to measure it without bias across rate levels.

## Decision

1. **Participation per coordinated event under treatment is bugarach's analysis.** bugarach
   measures it for each treatment window and its own baseline, and reports a change that survives
   the checks below as a finding about the network.
2. **The measure is chosen on the treatment bench first.** It must recover the planted
   participation on twins whose event rate follows the treatment's course, without a bias that
   grows with the rate ([ADR-0013](0013-the-bench-simulates-treatment-periods.md) open point 7). A measure that
   fails there is not reported.
3. **fireflies plots and runs statistics on bugarach's outputs.** It is not asked to run an
   analysis specific to this instrument. The per-event and per-window participation values go
   into the export or beside it, with the threshold's basis, so fireflies can do that.
4. **This amends ADR 2026-12-13-93c3 decision 4 for participation only.** Other findings about
   the preparation stay under ADR-0017 and FOUNDATIONS §11.

## Consequences

- FOUNDATIONS §11 lists this beside the existing exceptions.
- A session measuring participation under treatment cites this record and needs no fresh yes.
- Until the bench has chosen the measure, participation under treatment is an instrument check
  under ADR 2026-12-13-93c3, and its values stay in the darkroom.

# ADR 2026-12-13-5d0a: The dead-ROI rule is full-trace, and `bugarach check` refuses anything else

Status: Accepted, 2026-12-13, by Tony. On the rule: *"The dead Roi rule rejects Rois with no events.
One event anywhere fast or slow preserves the Roi."* On the check: *"Make a hard check for the dead
Roi rule before final run."*

## Context

Which ROIs are alive is the producer's decision, applied before the export ("the export folder is
the input"). bugarach does not filter ROIs and does not re-derive the verdict. But it needs to know
which rule was applied, because a rule that drops live cells biases every per-ROI quantity.

interface2's dead-ROI step has two modes:

- **Full-trace**, Tony's rule. An ROI is rejected only when it has no event anywhere in the
  recording.
- **Windowed.** This mode also rejects an ROI that is silent in the judged windows (baseline, first
  drug, high K+), even if it has events elsewhere.

The provisional SENK/TTX folder of 2026-12-13 was built windowed. interface2 measured that 64 of its
87 rejected ROIs have at least one event somewhere in the recording. Those quiet live cells are
missing from the population, so per-ROI rates and floors come out high. Nothing downstream can see
this: `bugarach check` reported "0 with no events" either way.

## Decision

1. **The dead-ROI rule this project analyses under is full-trace.** An ROI with no event anywhere in
   the recording, fast or slow, is dead, and one event anywhere keeps it.
2. **`bugarach check` refuses a folder whose dead-ROI step was not full-trace.** It reads the
   producer's `manifest.json`, `screens.dead_roi`, and reports a failure, not a note. So the
   final run stops at stage 0.
   - The check uses the field `mode` (`full_trace`) when the producer writes it, and otherwise the
     words of `rule`.
   - Windowed fails. A manifest that does not say which mode was used also fails.
3. **A folder with no `manifest.json` is not judged on this rule.** Outside producers' folders carry
   none, and the rule is this lab's.
4. bugarach still does not filter ROIs. A failure is a conversation with the producer, and the fix is
   the folder rebuilt.

## Consequences

- The provisional SENK/TTX folder now fails `bugarach check`. Tony asked for work to continue on it
  as a dry run, so analyses that do not run the check still read it. The final run's stage 0 is the
  gate.
- interface2 is asked to write `screens.dead_roi.mode` explicitly, so the check does not depend on
  wording.
- The function is `conform.dead_roi_rule_error`. Tests are in `tests/test_conform.py`.

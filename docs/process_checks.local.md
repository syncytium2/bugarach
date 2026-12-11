# Process checks — where bugarach enforces each

The checks themselves are [`process_checks.md`](process_checks.md), vendored from armory and
never edited here. This file is bugarach's own: one row per check, saying what enforces it here,
or that nothing does yet. Bugarach is where the checks came from (its history page,
[`learned/2026-12-08-the-whole-history.md`](learned/2026-12-08-the-whole-history.md)).

| check | enforced here by | kind |
|---|---|---|
| 1. Every result names its input, nothing mixes inputs | `dataset.stamp()` on every result; `tools/check_scored_dataset.py` at start-up; the twin builder and round trip refuse inputs from two exports (`twins.check_same_dataset`) | mechanized |
| 2. No measured value copied into code by hand | `tests/test_bench_is_measured_on_the_declared_folder.py` for the September bench only; the twins read their values from records | partly; review otherwise |
| 3. Show the instrument works before using it | `tools/round_trip_twins.py` (ADR 2026-11-24-1063 decision 3); nothing yet stops a search that skips it | a tool, not a gate |
| 4. Measure the cost before quoting it | review | review only |
| 5. A measurement is not a decision | the strength column of `MILESTONES.md` and `tools/check_milestones.py` | mechanized |
| 6. Find the scope boundary before building | `CLAUDE.md` (ADR-0007, ADR-0017, the export-folder rule); the twin records refuse any key naming a group | prose, one mechanized piece |
| 7. Record a decision where the next session reads first | `tools/guard_local_board.sh` at the commit; `tests/test_index_resolves.py` | mechanized |
| 8. Check your own facts before writing them down | review | review only |
| 9. A known defect in the input stops the work | `dataset.refuse_if_contaminated()` in the loader | mechanized |
| 10. A check must be shown able to fail | `sapper --selftest`, run by `tests/test_sapper.py` | mechanized |
| 11. Land small steps; leave nothing local | the briefing's unpushed-work alarm | partly; review otherwise |
| 12. The lab's findings outrank textbook priors | `CLAUDE.md` sends every session to `FOUNDATIONS.md` first | prose |

# ADR 2026-12-01-9372: The slice is the unit of analysis

Status: Accepted, 2026-12-01, by Tony: *"i just noticed this appears be mouse rather than slice
level data. please treat the data at the slice level. make that an adr."*

## Context

Tony read the baseline pages of the revised DI and MALE study. Their points were slices already,
but they were coloured and keyed by mouse, and the pooled correlogram added up the pair counts of
every slice, so the slices with the most pairs set the curve. Behind the pages, two measuring tools
treat the mouse as the unit when a group's interval or a difference between groups is computed:

- `tools/measure_jitter_correlogram.py --by-group` (`group_boot`, `label_permutation`);
- `tools/measure_coordination_rates.py --by-group` (`influence.mouse_bootstrap`).

`tools/measure_bench_sets.py` copies the first one's group interval for jitter into each group's
bench record. Their reason was that slices from one mouse are not independent draws. No ADR and no
line of FOUNDATIONS made that a rule.

## Decision

1. **One slice (one recording) is one observation.** Points, medians, intervals, resampling and
   label shuffling are over slices.
2. **A figure identifies slices, not mice.** Colour, key and label follow the slice.

The session that wrote this reads the same ruling as settling three details, which Tony has not
stated separately:

3. **A summary over slices weighs each slice once.** A curve pooled over slices by pair count is
   named as pooled and stands beside the slice-level one.
4. **The mouse stays in the record as a fact about a slice.** Nothing drops `mouse_id`.
5. An n is stated in slices.

## Consequences

- **The baseline pages follow this now**: every slice's correlogram superimposed on one plot per
  threshold, the median slice of each group in place of the pooled curve, and slices as the key.
- **Intervals resampled over slices treat two slices from one mouse as independent.** If slices of
  one mouse resemble each other, those intervals are too narrow and a test over slices is too ready
  to find a difference. This is the cost of the choice, stated so a reader can weigh it. Group
  comparisons remain fireflies' by default
  ([ADR-0017](0017-group-and-treatment-comparisons-default-to-fireflies.md)), and this record does
  not say what unit fireflies uses.
- **The mouse-clustered intervals and permutation tests already in the stage 1 records stay as
  records of their date and are not quoted.** No point estimate changes: the mouse entered only the
  intervals and tests.
- **Owed:** the two tools above resample over slices, with their tests. Until then their
  `--by-group` intervals and tests are not used.
- **Owed:** the bench's jitter is read from a correlogram pooled over slices by pair count, which
  point 3 rules out. Changing it moves every bench set's jitter, so it is done with the next bench
  build. The paired simulations use a slice's own jitter where it can be read and that pooled value
  where it cannot.
- Records and reports written before this one are not edited.

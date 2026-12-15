# ADR 2026-12-10-aa08: A new export is checked for ROI identity and against the one it replaces

Status: Accepted, 2026-12-10, by Tony: *"build both checks"*, answering the two upgrades proposed
after the r5 viewer-id re-export.

## Context

**r5's first folders shipped one recording with its ROI labels on the wrong cells.** The
`20261207_v2` folders labelled ROIs by their position in the producer's store. In
`20261023_452` one viewer ROI had been dropped before extraction, so ten labels sat one below the
viewer's ids, and a duplicate cell shipped in place of one the ruling kept. The folders
conformed, every analysis ran on them, and the fault was found by the producer, not by bugarach.
The re-export of 2026-12-09 (`20261209_v2`) labels ROIs by viewer id.

**bugarach could not have caught it.** `bugarach check` reads a folder for shape, and a
mislabelled ROI has a perfect shape. Two things now can:

- **The producer's own record.** With the re-export the producer began writing, per folder, a
  check that every label is bound to its own events, one row per recording with a verdict. Its
  name, `roi_identity.tsv`, is registered in armory naming (armory PR #61).
- **The folder it replaces.** Between two exports of the same recordings, a cell that is the same
  cell keeps its events exactly. A label that now holds another label's events has moved, and
  `roi_map.csv` (contract revision 12) is where a producer says it moved on purpose.

**What each can and cannot see.** Held against the `20261205_v2` folder before it, the faulty
`20261207_v2` folder shows 452 unchanged ROI for ROI: the bad labels were already there. So the
comparison catches a label that *moves*, and cannot catch a fault the earlier export already had;
the producer's record is what catches that. Held against `20261207_v2` with its `roi_map.csv`
removed, the corrected folder fails on eight labels in 452, each naming the ROI whose events it
now holds. With the map, it passes, and reports the one new cell and the one gone.

## Decision

1. **`bugarach check` reads `roi_identity.tsv` when a folder carries it** (export contract
   revision 14). A recording fails on a verdict other than PASS, on having no row, and on an
   `n_shipped` that is not the ROI count its file holds; a row for a recording the folder lacks
   fails the folder. Rows whose `consumer` is not `bugarach` are not this folder's. Absent is
   allowed: every export before 2026-12-10 is absent, and the record is the producer's.
2. **`bugarach check <folder> --against <earlier>` holds each recording against the earlier
   export ROI by ROI**, matching cells by their event times in every stream. It fails, exit 1, on
   a label that holds another label's events with no `roi_map.csv` row mapping one to the other,
   and on a map row naming an ROI that does not exist. It reports, and does not fail on, ROIs
   that are new, gone or whose events changed under the same label: a re-export with new blanking
   changes events, and a revised cell set adds and drops cells, so those are for a person to read.
   Map rows whose `previous_export` names another folder are not applied, and it says so.
3. **Every new folder is checked against the one it replaces before it becomes the default**,
   at each threshold against that threshold's previous folder. This is stage 0's gate in
   [`pipelines/stream-readiness.md`](../pipelines/stream-readiness.md).
4. **`--against` reads an archived folder by name, without `BUGARACH_REPRODUCE`.** Comparing
   labels is reading it on purpose, and it reads ROI ids and event times only; nothing is
   analysed. It takes a path, a folder name, a role in `current_export.toml`, or `default`.

## Consequences

- The verdict a producer reads is still conformance. The comparison is a second verdict printed
  under it (`LABELS MOVED — n change(s)` or `no label moved without a roi_map.csv row`), so a
  folder can conform and still fail arrival.
- *2026-12-10, pointer:* a folder re-segmented from new masks is now matched by event
  coincidence with `--tolerance`
  ([ADR 2026-12-10-9d16](2026-12-10-9d16-a-re-segmented-export-is-checked-against-its-predecessor-by.md));
  the next point describes the exact match, which is unchanged.
- A recording that was re-segmented changes most of its ROIs at once. That reads as many changed,
  new and gone ROIs, and as a failure wherever two cells happen to keep identical events under
  different numbers. The contract already says a re-segmented recording is named in the folder's
  README and must not be matched across; the check cannot read a README, so a person reads both.
- The per-cohort `roi_identity_<cohort>.tsv` files of the first 20261209 delivery are not read;
  a folder that still carries one gets a note naming the registered file.
- Tests: `tests/test_conform.py`, the `roi_identity.tsv` and `--against` sections.

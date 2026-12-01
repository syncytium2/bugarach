---
status: open
filed: 2026-12-01
owner: Tony (whether to split, and where the recordings with both treatments go); the producer builds the folders
---

# The senktide/TTX study may become two studies

Tony, 2026-12-01: *"next we have the senk/ttx study, which we may want to break into senk and ttx,
since the treatments are rather different"*. Not decided.

## What the split meets

Counted from `regions.csv` of the 2026-09-23 export (archived, 66 recordings). The next export may
hold others.

| group | TTX, no senktide | senktide, no TTX | TTX then senktide | recordings |
|---|---|---|---|---|
| DI | 10 | 6 | 1 | 17 |
| OVX | 8 | 8 | 1 | 17 |
| MALE | 7 | 5 | 1 | 13 |
| ORX | 8 | 10 | 1 | 19 |
| all | 33 | 29 | 4 | 66 |

The four recordings with TTX then senktide are the open part. They can go in the TTX folder, in a
folder of their own, or be read in TTX up to the senktide period. They do not belong in a senktide
folder as if senktide were the only treatment, because their senktide is given in or after TTX.

Which recordings a folder holds is Tony's and the producer's, so a split is two or three export
folders, not a filter here.

## Names

Tables in `current_export.toml` are named treatments, threshold, export date. For this study that
gives `senktide_4x_<date>`, `ttx_4x_<date>` and, if it gets its own folder, `ttx-then-senktide_4x_<date>`,
each with a 3x table. The archived tables `senktide`, `ttx` and `senktide_ttx` already exist, so the
date is what tells them apart.

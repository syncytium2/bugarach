---
status: open
filed: 2026-12-04
owner: the session that registers the re-export replacing the 20261202 folders
---

# Events Tony ruled real must still be in the re-export

On 2026-12-04 Tony ruled that the coordinated events below are real, not steps or any other
artifact, and that they stay in every bugarach analysis and figure. The ruling was relayed by the
interface2 explainer-review session, and interface2 keeps it in its rulings list. None of these
events goes into the producer's r4 blanking list, so the re-export that replaces
`apv-cnqx-then-gz_4x_20261202` and `_3x_20261202` (both stopped 2026-12-03 for remaining
artifacts) should still carry every one of them.

bugarach does not filter artifacts, because the export folder is the input. So the check is
whether the folder still holds these events. Run it before the re-export becomes the default.

| Recording | Time | In the 20261202 4x folder (combined stream, ±4 s) |
|---|---|---|
| 20260925_427 | 443 s | 29 events across 26 ROIs |
| 20260925_427 | 450 s | 30 events across 26 ROIs |
| 20260925_427 | 724 s | 37 events across 26 ROIs |
| 20261020_434 | 882 s | 62 events across 59 ROIs |
| 20261020_434 | 901 s | 62 events across 59 ROIs |
| 20261117_472 | 983 s | 83 events across 69 ROIs |
| 20261117_472 | 1001 s | 95 events across 72 ROIs |
| 20261117_472 | 1060 s | 102 events across 75 ROIs |
| 20261117_472 | 1123 s | 70 events across 66 ROIs |
| 20260925_431 | 0 to 1200 s, the regular fast events about 3 s apart | 3,419 fast events |

A window that comes back empty, or far thinner than its row above, goes to the producer as a
question that day: what the folder should hold afterwards, not how to make it. It is not a
bugarach filter or patch.

**A recording whose window changed comes back with different events, and that is expected.**
The producer re-detects that recording, and its events can change anywhere in it. Check two
things: no other recording differs, and the producer's record names the change. Then report
the difference. Do not refuse on it, and do not explain how the producer calls events. That is
in interface2's record. Tony, 2026-12-07, on r5 (relayed by interface2): *"we did this with our
eyes open and documented everything"*.

## Checks so far

- **2026-12-07, `20261205_v2` (gapped r4):** every row present.
- **2026-12-07, `20261207_v2` (r5):** the nine 427, 434 and 472 windows have the same event and
  ROI counts as `20261205_v2`, at 4x and 3x. Only 431 differs (212 rows at 4x, 248 at 3x), the
  recording whose window W003 changed. Its fast events at or before 1200 s went from 3,411 to
  3,400 at 4x and from 4,196 to 4,185 at 3x.
- **2026-12-10, `20261209_v2` (r5 labelled by viewer id):** every row present, unchanged. The
  files of 427, 431, 434 and 472 are byte-identical to `20261207_v2` at 3x, 4x and 5x; only
  452 changed, which holds no ruled-real window.

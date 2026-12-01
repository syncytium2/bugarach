# Export contract: the senktide study and the TTX study

**Status: DRAFT, HELD. Not sent to interface2.** The data are not ready (Tony, 2026-12-01: *"prepare
this as an export contract with interface2. the data are not ready yet, so do not place the
request"*). No session posts, sends or opens an issue from this file until Tony says to. Tony posts
it ([ADR-0007](../adr/0007-bugarach-sessions-do-not-act-in-interface2.md)).

Between interface2 (producer) and bugarach (consumer). The file format is
[`docs/export_folder_spec.md`](../export_folder_spec.md), revision 12 when this was drafted; the
spec wins where the two differ. This page adds what these two studies need and how both sides know
it is done.

## 1. What should exist

| study | recordings | folders |
|---|---|---|
| Senktide | first treatment after baseline is senktide | one at 4 x sigma_est, one at 3 x |
| TTX | first treatment after baseline is TTX, **including** recordings given senktide later | one at 4 x, one at 3 x |

- **The first treatment after baseline decides** (Tony, 2026-12-01: *"just treat1 = senk or ttx"*).
  There is no TTX-then-senktide study for now.
- **The recordings with senktide after TTX stay in the TTX study** (Tony, 2026-12-01, confirming).
  Their `regions.csv` rows stay as recorded, the later senktide period included. bugarach does not
  analyse that period for now.
- **Each recording is in one study only.** The two studies together hold every recording the
  combined export would have held. Which recordings those are is Tony's and the producer's call.
- **The same within a recording.** Events, ROIs, periods and windows are what the combined export
  would have carried. Splitting changes which folder a recording is in and nothing else.
- **Groups DI, OVX, MALE and ORX are all in both studies**, as far as their recordings allow.
- **Existing export folders are not changed.**

## 2. What to expect

From `regions.csv` of the 2026-09-23 export, 66 recordings. These are for comparison, not a
requirement: if the new counts differ, the folder's provenance says which recordings came or went
and why.

| group | senktide study | TTX study | of which senktide follows TTX | recordings |
|---|---|---|---|---|
| DI | 6 | 11 | 1 | 17 |
| OVX | 8 | 9 | 1 | 17 |
| MALE | 5 | 8 | 1 | 13 |
| ORX | 10 | 9 | 1 | 19 |
| all | 29 | 37 | 4 | 66 |

The four are `20240930_65`, `20241002_72`, `20241211_127` and `20241212_131`.

## 3. Conditions on the data

Already ruled, or already in the spec:

1. **No known contamination ships.** Recordings redone from rigid motion correction, the defect
   review, and the blanking are finished and applied, or the folder is not built. Background:
   [the pinning census](../todo/2026-10-05-the-pinning-census-undercounts-on-the-default-folder.md)
   and [the defect review](../todo/2026-10-14-a-defect-review-viewer-belongs-to-interface2.md).
   bugarach refuses a folder that declares an unmarked contamination.
2. **Slow events cut off by the end of the recording are fixed in detection first** (Tony,
   2026-12-01). See [the todo](../todo/2026-11-30-slow-events-cut-off-by-the-end-of-the-recording.md).
   The fix reaches the fast stream too, because a slow event removes a custard event.
3. **Each threshold is independent.** The 4x and 3x folders of a study hold the same recordings,
   periods and blanking, and may hold different ROIs
   ([ADR 2026-12-01-5b0e](../adr/2026-12-01-5b0e-each-threshold-is-independent-and-keeps-its-own-live-rois.md)).
4. **The folder ships clean**: exclusions applied before export, with the records of what was
   removed beside the data (revision 12).
5. **Three streams**: fast, slow and combined, with `source_stream` on every combined row
   (revision 10). Fast and slow follow
   [ADR 2026-11-30-4493](../adr/2026-11-30-4493-a-slow-event-removes-one-custard-event-and-any-fast-event-le.md).
6. **Silent ROIs are present**: one row with no time for an ROI with no events in a stream.

Asked for here. Items 7 and 8 are in revision 12, agreed with interface2 for the next DI and MALE
export; interface2 on WSMIP065 was asked about this one and has not answered as far as this draft
knows. Items 9 to 11 are new:

7. **`thresholds.csv`**, one row per ROI and stream, pooled stream included. The DI and MALE
   folders of 20261130 have none.
8. **`roi_map.csv`** where ROIs were renumbered since the 2026-09-23 export, and the folder's README
   naming the recordings that were re-segmented, whose ROI numbers must not be matched across.
9. **A README in each folder**: study, threshold, motion correction, noise units, window rule,
   known exceptions. The 20261130 folders have none, and their facts sit in four other files.
10. **`manifest.json`** in the 20261130 form, with two additions: the study, and the name of the
    sibling folder at the other threshold.
11. **Period ends that were not measured are marked.** In the 2026-09-23 export, 11 of 194 period
    ends were set to the last frame because db4 had none.

## 4. Open questions

| # | question | who answers | bugarach's preference |
|---|---|---|---|
| A | Which detection fix for cut-off slow events: drop an event whose half-maximum window reaches the last frame, or repair the width gate? | interface2, Tony | the first: it removes the cause at any width |
| B | Are the analysis windows the 20-minute rule of the 2026-09-23 export? There, 57 of 66 baselines are 20 min, 8 are 19 and 1 is 17, to the nearest minute. | Tony, interface2 | the same rule for both studies, stated in the README |
| C | Does the 2026-09-23 inclusion rule still apply? It left out a last period shorter than 240 s unless it was high K+, which removed one: `20260702_338` TTX, 0 s. | interface2 | yes, with every period left out listed by recording |
| D | Do the TTX recordings with `wash` periods need anything beyond their rows? | Tony | no |
| E | What are the folders called? The estate naming scheme does not cover export folders yet. | interface2 | follow the 20261130 pattern: treatments, groups in the order DI, OVX, MALE, ORX, threshold, date |

High K+ is a positive control in these recordings where it was given, and does not decide the study.

## 5. How both sides know it is done

Before delivery, interface2 runs `bugarach check` on each of the four folders and gets exit 0. On
receipt, bugarach checks:

1. At each threshold, no recording id is in both studies, and the union equals the producer's
   stated list.
2. In every recording, region 1 is `baseline` and region 2 is the study's treatment.
3. A study's 4x and 3x folders have the same recordings and identical `regions.csv` rows.
4. Every recording has its group, and the counts per group match the manifest.
5. interface2 states how many slow events have a window that reaches the last frame: 0, or a README
   list of those that remain. The folder holds no traces, so bugarach cannot count them itself.
6. Nothing in the README, manifest or provenance declares a contamination the data do not mark.
7. Every recording has fast, slow and combined, and combined holds every event of the other two.

A failed check is a question to interface2. bugarach does not filter around it.

## 6. After delivery, on bugarach's side

Tables in `current_export.toml`: `senktide_4x_<date>`, `senktide_3x_<date>`, `ttx_4x_<date>` and
`ttx_3x_<date>`. The archived tables `senktide`, `ttx` and `senktide_ttx` already exist, so the date
tells them apart. Which table is the default is Tony's decision at that point. There is one default,
and two studies, so one of them will be read by name.

## 7. Before this is sent

- [ ] Tony says the data are ready.
- [ ] Section 3, items 7 to 11, and the open questions are settled, or sent as questions.
- [ ] The counts in section 2 are still the right comparison.
- [ ] The spec revision named at the top is still current.

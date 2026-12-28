# Goal: one stream for coordination, and a call that says which events it recruited

**Set by Tony, 2026-09-22.** Combine fast and slow into a single stream for coordination
detection, and — the part that makes it worth doing — identify the individual events from
each stream inside a coordinated event.

> ⚠ **Read this first (2026-12-08).** Combined is now **the producer's third stream**: the
> export carries it, and bugarach does not build, split or deduplicate streams
> ([ADR-0023](../adr/0023-bugarach-does-not-combine-streams-the-export-is-final.md), contract
> revision 10). It is measured and simulated as a stream in its own right, and nothing in the
> generator, the search or the scoring reads which stream an onset came from
> ([ADR 2026-11-24-1063](../adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md),
> decision 9). **All three open questions below are closed**: question 1 by
> [ADR 2026-11-30-4493](../adr/2026-11-30-4493-a-slow-event-removes-one-custard-event-and-any-fast-event-le.md),
> questions 2 and 3 by Tony on 2026-09-22 (the next paragraph). **Dropped:** the September
> combined run (18,866 calls on 84 recordings, its raster pages and the combined settings) and
> the fireflies export prepared from it. They rest on bugarach's own merge, which ADR-0023
> retired; on the combined bench, which is stale
> ([ADR 2026-11-13-43ba](../adr/2026-11-13-43ba-the-september-bench-is-stale-and-is-not-re-measured.md));
> and on a September export of the senktide/TTX study, which is archived. ⚠ The drop follows from those
> rulings; no separate word from Tony withdrew the export, so a question about sending it is
> still his to close.

**Status: built as a third stream, 2026-09-23; measured and searched overnight on a
workstation** (history: see above). Tony, 2026-09-22 ~22:00 EDT, asked for fast and slow onsets fed through the
pipeline as one stream with their labels kept, characterised and simulated as one stream,
a third parameter set, two-colour rasters and the fireflies export — *"just like fast and
slow"*. That answers open questions 2 and 3 below: now, and **beside** the two passes.

| settled | where |
|---|---|
| the stream: every fast and slow onset of a ROI, time-ordered, **nothing deduplicated**, each onset labelled with its source | **the producer's export, since 2026-11-12** (ADR-0023; contract revision 10). `src/bugarach/combined.py` reads it (`only_combined`, `stream_of`) and no longer builds it |
| each event keeps its own stream's width; `width_def` names both rules | the export (it was `combine`, retired by ADR-0023) |
| detectors run on the combined stream **alone**, never beside fast and slow, so the three shared-RNG ports do not move a fast or slow draw | `detect_folder.detect_slice`, `only_combined` |
| a third bench, laid out like the slow bench, **provisional** until measured. ⚠ **Stale**: measured on bugarach's merge and the September folder (ADR-0023, ADR 2026-11-13-43ba); a combined twin per recording replaces it (ADR 2026-11-24-1063, decision 9) | `src/bugarach/bench_combined.py` — its docstring is the route |
| every stage takes `combined`: correlogram (`--streams combined`), bench measure (`measure_slow_bench.py --stream combined`), coordination rates, budgets (`measure_slow_budgets.py --bench combined`), search (`--bench combined`), settings file (`tools/settings_from_bench.py`), detect (`--stream combined --settings`), rasters (`--streams combined`: fast in the raster ink, slow in the second), call measures (fast's ±1 s aperture, ADR 2026-12-27-c0a5) | `tests/test_combined.py`, `tests/test_group_raster_summary.py` |

**Not deduplicating is a choice, and it keeps question 1 open rather than answering it.**
Dropping a slow onset near a fast one would decide by construction that they are one event.
`combined.near_coincident` counts how often the question arises, for the gap figure below.

---

## The goal

Every coordination result this repository has produced runs **one stream at a time**. A
coordinated event that recruits three cells in the fast stream and two in the slow one is
not a five-cell event in any output today: it is a three-cell call and a two-cell call, or
it is below threshold in both passes and is nothing at all. The goal is a detection that
sees the recruitment whole, and a call whose membership still names which stream each
recruited event came from — the second half being what keeps the result interpretable
rather than merely larger.

## The question that comes first, and it is not ours to answer

**The two streams may be drawing from one pool of events.** If they are, a combined stream
double-counts, and every number built on it inherits that.

What the export contract already settles
([`export_folder_spec.md`](../export_folder_spec.md), extended 2026-08-28):

> Event detection in this lab's pipeline is **methodically identical** in the fast and slow
> streams. What differs is a preprocessing step applied only when exporting to bugarach —
> full width at half maximum as the fast stream's duration, the rising phase for the slow
> one. Nothing upstream of the export differs, so this is a property of *the file*, not of
> the recording and not of the detection.

That settles the **width**. It says nothing about **membership**: what decides that a given
calcium event is a fast event rather than a slow one, and whether one transient can produce
an event in both streams. The contract's own sentence is the reason to ask rather than
assume — if the detection is methodically identical, the split has to come from somewhere,
and that somewhere is upstream of anything this repository can see.

**That question goes to the producer** (interface2), by the same rule that governs the
pinning question in [`decisions_pending.md`](../decisions_pending.md): the export folder is
the input, the store is closed, and a property of the preparation or the export is the
producer's to state rather than ours to re-derive. Three parts:

1. What assigns an event to the fast stream or the slow one?
2. Can one calcium transient yield an event in both streams?
3. If it can, is there a key — an event id, a source index — that would let a consumer pair
   them, or is pairing ours to infer?

### The working rule until the producer says otherwise (Tony, 2026-10-07)

Tony's answer to all three, given as the rule to work under *"for now"*:
- **custard** (the producer's event detection) finds every event, and a slow pass finds the slow
  ones.
- **fast is custard minus the custard event within 2 s of each slow event.** So no event appears
  in both streams.

**Settled 2026-11-30** ([ADR 2026-11-30-4493](../adr/2026-11-30-4493-a-slow-event-removes-one-custard-event-and-any-fast-event-le.md)).
The producer's code (interface2 `aCa9z_custard_minus_slow.m`) confirms the rule, with one
correction: the 2 s match is between **peak** times, and each slow event removes at most one
custard event, the nearest one still available. Tony ruled that a fast event left beside a slow one
is a separate event. The rule has three consequences:

1. **The combined stream does not double-count.** fast plus slow is custard's event set, with
   each matched event represented once, by its slow onset. Question 2 is answered no, and
   question 3 does not arise.
2. **The gap figure below cannot test the rule.** Each slow event takes exactly one custard
   event (Tony, 2026-10-07), so any other custard event within 2 s of it, or during it, stays in
   fast. A fast onset sitting next to a slow onset is therefore allowed by the rule, and no gap
   distribution contradicts it. What the figure measures is how often fast events occur alongside
   slow ones on the same ROI. That is a property of the data, not a check on the export.
   (A first draft of this section predicted a hole near zero. That was wrong for this reason.)
3. **Fast loses one event per slow event, and only that one.** In each ROI, fast's event count
   is custard's minus slow's. Fast-only analyses are missing the custard event matched to each
   slow event, and nothing else. Whether that thinning matters for fast's rates or its shift null
   is unmeasured; it should be small where slow events are rare.

## What we can measure here first, without waiting

⚠ **Superseded as a test by the working rule above** (consequence 2). The figure below still
shows how often fast and slow events sit together on a ROI, but it cannot decide whether the
streams share events. The reasoning is kept as written in 2026-09.

**One figure answers whether the pool is shared, on the default export folder, today.** Per
ROI, take every slow onset and find the nearest fast onset in the same ROI; plot the
distribution of those gaps against the frame interval. A mass piled at zero, within a frame
or two, is a shared pool: the same transient recorded twice under two width rules. A
distribution with no such peak is two populations, and the goal is straightforwardly
worth building.

This is cheap — it reads onsets that are already loaded, needs no detector and no
simulation — and it is the kind of evidence the producer's answer should be checked
against rather than replaced by. Related and already measured: the onset correlogram in
`docs/learned/runs/2026-09-22-jitter-correlogram/` notes that the slow stream's peak carries
a tail one jitter does not make, **and that a shared same-frame artefact would read the same
way**. That is a hint pointing at this question, from a measurement made for another one.

## Step 1 — one raster, both streams, coordination in the lane above

Tony's first step, and the drawing primitive for it already exists.
`bugarach.ui.diagnostic.raster_panel` takes `marked` / `marked_ink`, and its docstring
argues the case in terms of the never-draw-on-the-raster rule: a second ink is allowed here
because **nothing is added** — each event is still drawn exactly once, in exactly one place,
and the ink says which of two populations *the producer* put it in. Drawing the producer's
own partition of their own events is the raster, not an annotation on it. Detections stay in
the lane above, where this project's own claims live (sapper SAP009).

So: fast and slow onsets on one set of ROI rows, the slow ones in the second ink, the
coordination calls in the lane above, pointing down. What does not exist yet:

- ~~Nothing in the tree combines two streams.~~ `bugarach.combined.combine` did, from
  2026-09-23 to 2026-11-12; the producer ships the stream now (ADR-0023). The **width** keeps each event's own rule, and `width_def` names both; locust
  reads that column, so what a mixed width does to it is something the combined search measures.
- **ROI identity across streams is safe to assume.** FOUNDATIONS §9: an ROI verdict is
  computed once on the combined signal, precisely so that an ROI alive in the slow stream is
  not rejected on the fast one. The ROI is already one object to the exporter.

## What it costs, in the terms this repository already uses

| what it needs | why, and what already exists |
|---|---|
| **A third parameter set** | `detect_folder.load_settings` keys rows by `(detector, stream)`, so a combined stream is a third value in a column that already exists rather than a new mechanism. ⚠ `bench.OPERATING_POINTS` has **no** stream dimension and must not grow one for this — the slow settings are already kept out of it for the same reason |
| **A third bench** | `bench.py` is fast, `bench_slow.py` is slow, both under the stopgap that [`todo/2026-09-21-one-stream-aware-bench.md`](../todo/2026-09-21-one-stream-aware-bench.md) exists to end. A third copy of the scoring path is a strong argument for that rebuild landing **before** this goal starts, not after |
| **Another set of rasters** | the per-cohort raster pages are built per stream today (the slow set landed 2026-09-22, PR #719) |
| **Another fireflies cohort** | `stream` is a column every consumer parses, and their adapter reads by name with no fallback. A third value is a contract change, and one is already in flight — see item 4 of [`decisions_pending.md`](../decisions_pending.md) |

## Open questions

1. **Producer:** the three membership questions above. **Answered provisionally by Tony on
   2026-10-07**, in the working rule above. **Closed 2026-11-30**: the producer's code states the
   rule, and Tony ruled on the pairs it leaves (ADR 2026-11-30-4493, linked above).
2. **Tony:** does this start before or after the jitter ruling and the slow stream's last
   step? Both of those move benches this goal would inherit. **Answered 2026-09-22**: now
   (the status paragraph at the top).
3. **Tony:** does a combined stream **replace** the two passes or sit beside them? Three
   streams reaching fireflies is a different contract change from two. **Answered 2026-09-22**:
   beside them, as a third stream; the producer now exports it (ADR-0023).

## Where the work lives

The code landed 2026-09-23 (`combined.py`, `bench_combined.py`, and a `combined` value on
every stage). ⚠ **Dropped, 2026-12-08: everything in this list is history** (see the box at the
top). It rests on bugarach's merge, the stale combined bench and an archived folder, and the
producer's combined stream is re-measured rather than carried over (ADR-0023, consequences).
**The real-data run was:**
- #754 has the bench measured (jitter 0.148 s), all six detectors searched, and chorus trained
  (best of 5 seeds, mean F1 0.802).
- #757 installed SPIKE-synch (+0.131) after the integer fix in #755.
- The cohort run gave 18,866 calls on 84 recordings and 10 raster pages, in
  `<darkroom>/bugarach/2026-09-23-full-cohort-combined/`.
- The fireflies export is prepared but not sent.

Run records are under `docs/learned/runs/2026-09-23-*` with `combined` in the name. The night's
record is [`handoffs/2026-09-22-overnight.md`](../handoffs/2026-09-22-overnight.md). This
paragraph said review of the combined parameter set and sending it to fireflies were still
Tony's, and that question 1 was still the producer's. Question 1 closed on 2026-11-30 (ADR
2026-11-30-4493); the parameter set and the export are dropped with the rest of the run (⚠ by consequence of
the rulings, as the box at the top says).

## Keeping this page true

A result lands in the same change as the page row that describes it. If this page and the
tree disagree, the tree wins and the page is wrong — fix it in the same commit as whatever
you were doing.

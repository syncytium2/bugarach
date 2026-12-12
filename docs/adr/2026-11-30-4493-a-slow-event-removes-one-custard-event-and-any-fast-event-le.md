# ADR 2026-11-30-4493: A slow event removes one custard event and any fast event left beside it is a separate event

Status: Accepted, 2026-11-30, by Tony: *"Slow cancels one custard event in the fast channel. If
there's still a fast event it counts as a separate event."*

## Context

The producer detects every event with custard (its peak detector) and the slow ones with a
separate slow pass. The fast stream is what custard found minus the events the slow pass claimed.
Since 2026-10-07 bugarach has worked under Tony's description of that rule
([goal page](../goals/combined-stream-coordination.md), *The working rule*), recorded as an
assumption until the producer stated it.

The producer's code states it now. An interface2 session read it on 2026-11-30 for export contract
revision 12 (interface2 `aCa9z_custard_minus_slow.m`, line 37 and lines 240 to 300):

- each slow event removes **at most one** custard event: the nearest one not already removed, and
  only if its **peak** is under 2 s from the slow event's peak (`max_gap_for_deletion = 2`);
- the custard events that remain are the fast stream.

The 2 s match is between peak times, not onsets, which the working rule did not say. In the
DI and MALE baseline export, 8 to 20 % of combined onsets have an onset from the other stream in
the same ROI within 0.5 s (the bench-coverage proposal, PR #947, open point 4). The code leaves such a pair
where the nearest custard peak was 2 s or more from the slow peak, or where a second custard event
sat beside the one removed. Whether that pair is one calcium event was Tony's to say.

## Decision

1. **A slow event cancels at most one custard event**, as the producer's code does. bugarach does
   not re-derive or re-apply the rule; it reads the streams as exported
   ([ADR-0023](0023-bugarach-does-not-combine-streams-the-export-is-final.md)).
2. **A fast event that remains beside a slow event is a separate event**, however close the two
   are. A fast and a slow onset in the same ROI within 0.5 s are two events in the combined stream,
   not one event counted twice.
3. This replaces the working rule of 2026-10-07 as the authority for which events the streams
   share: none.

## Consequences

- **The goal page's working rule becomes a ruling.** Its consequences 1 to 3 stand, with the
  match now stated on peaks. Route item 9 ("the producer's own statement of what assigns an event
  to fast or slow") is closed.
- **Combined twins plant both events of a pair.** For the bench-coverage proposal (PR #947), open point 4: a combined
  twin is the fast twin plus the slow twin, and a fast onset planted beside a slow one is scored as
  its own event, not merged into it.
- **Export contract revision 12** states the rule as the producer's, citing the interface2 code.

## Amendments

- **2026-12-08, pointer note; no decision changes.** The consequence *"Combined twins plant both
  events of a pair … a combined twin is the fast twin plus the slow twin"* was declined by
  [ADR 2026-11-24-1063](2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md),
  decision 9 (Tony, 2026-12-08): combined is treated as a third stream, measured from the
  exported combined stream and simulated from those measurements, and nothing in the generator,
  the search or the scoring reads which stream an onset came from. Decisions 1 to 3 here stand:
  a fast event beside a slow one is still two events, and 1063 cites this record for it.

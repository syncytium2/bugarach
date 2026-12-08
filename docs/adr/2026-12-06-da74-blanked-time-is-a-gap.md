# ADR 2026-12-06-da74: Blanked time is a gap

Status: Accepted, 2026-12-06, by Tony: *"blanked times are handled as gaps throughout the estate"*.

## Context

The 20261205 export (export-r4) blanks 44 windows across its 14 recordings, 239 s in all. Every
window covers all ROIs, detection read the blanked frames as missing, and no event starts inside
one. The folder lists the windows in `review_blank_windows.tsv` but has no `imaging.csv`, so to
bugarach the blanked time is ordinary recording time. A null that shuffles events over the
recording then places some in windows where the data can hold none. The exporter asked whether
blanked time should show as gaps in `imaging.csv`.

The contract's gap rules (revision 11) require every event to lie inside one stretch. In the 4 x
folder, 212 events start before a blanked window and run into it: 200 in the five windows whose
rule removes only events that start inside, and 12 in windows that remove events starting or
peaking inside.

## Decision

Blanked time is a gap. The folder declares it in `imaging.csv`, as it declares time that was not
imaged, and bugarach handles it the way it handles every gap. Contract revision 13.

## Consequences

- export-r4 as shipped needs the gaps added before it is the default. The request to the producer
  states the outcome: the same folder, with an `imaging.csv` that breaks each recording at its
  blanked windows and every event inside one stretch.
- The 212 events that run into a window are the producer's to resolve before export, for example
  by ending them at the window or dropping them. bugarach does not trim events.
- bugarach reads no blanking file of its own. `review_blank_windows.tsv` stays carried and unread,
  because the export folder is the input and `imaging.csv` is where the contract puts gaps.

## Amendments

- **2026-12-06, pointer note; no bugarach decision changes.** The resolution left to the producer
  above was settled by Tony the same day and passed to the exporter. An event that runs into a
  window blanking events by onset or peak ends at the window's start. A window that removes only
  events starting inside it ("onset only") is a gap from the latest end among the events it keeps
  (those starting before it) to the window's end. So those events stay whole, and the window is
  no gap at all if they run past its end.
- **2026-12-06, correction; no decision changes.** *"bugarach handles it the way it handles every
  gap"* above is true of the load check only. ADR 2026-11-14-7a3a designed detection to splice
  the stretches, but the route from a folder to calls has never been wired to do it, as that
  ADR's Consequences say. So today every detector, null, rate and raster page reads a gap as
  recording time. That was harmless while no lab folder had gaps, and every lab folder will have
  them from the first export under this decision. Wiring the route is the open item in the DANDI
  seam todo, and it comes before a gapped folder is analysed.

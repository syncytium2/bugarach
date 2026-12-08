"""The troubleshooting view: detector lanes over an ROI raster, sharing an x-axis.

The interactive viewer in :mod:`bugarach.ui.app` browses a slice. This answers a
different question — *why did this detector fire there, and did it find what was
planted?* — and returns a figure you can save next to a run.

Structure, and why it is two panels rather than one
---------------------------------------------------
A first version drew the detector lanes *inside* the raster axes, the way
``explore_sce``'s ``drawStream`` does, with lane names written as floating text
at the left edge. In MATLAB that works because the text is placed in normalized
figure coordinates outside the data area. Rebuilt naively it does not: the labels
land **on top of the data**, and there is no axis to hang them off.

So the lanes get their own panel with a real categorical y-axis, x-linked to the
raster through the shared ``t`` dimension. Detector names are tick labels — they
cannot collide with anything, at any zoom, by construction.

Reading it
----------
* **Lanes panel** — the **planted** row first, then one row per detector. Ground
  truth leads because every row under it is an attempt at it, and a reader
  scanning down should meet the answer before the attempts. A bar spans
  ``onset → onset + width``: that is what the detector claimed. A **✕** marks a
  detection that matched no planted event (a false alarm), a **○** a duplicate
  of one another detection already claimed. On the planted row, a green ▼ marks
  an event some detector recovered and a red ▼ one every detector missed, with ▽
  distractors riding above. Every marker in this panel points **down**, at the
  raster it is about.
* **Raster** — one row per ROI, sorted quietest at the bottom, so coordination
  can be found as a vertical stripe when you zoom, rather than being scattered by
  store order — at page width the stripe is faint, and the interactive version is
  where that sort pays off. **Every onset
  is drawn the same.** An earlier version inked the onsets inside a detected
  window and muted the rest, which showed a per-onset verdict none of the six
  *returns*. Their results carry a window, and for five of them how many ROIs
  were in it; not one carries which ones. Three — CICADA, binned SCE and LoCo —
  build the participating set internally and hand back only its size. So the ink
  was located by this figure's own rule (*is this onset inside the window*), and
  a reader had no way to tell that apart from the detector's own answer. What was
  claimed is in the lanes and markers above, at the resolution it was claimed at.

  What that costs is worth stating: the participant count five of them do report
  is now drawn nowhere. Removing a wrong proxy for a real quantity is not the
  same as showing the quantity —
  ``docs/todo/2026-08-18-the-participant-count-is-reported-and-never-drawn.md``.
* **Shaded band** — a dense-but-random block containing **no** planted events by
  construction. Detections inside it are false alarms, and a detector that keys
  on rate rather than coordination lights it up. That is the promiscuity probe.

Colour is used for one thing at a time: detector identity in the lanes, and
found/missed in the ground-truth row. The raster is deliberately monochrome so
it never competes with them.

Plot conventions follow CLAUDE.md: 60-base time ticks via the shared
``_time_axis_hook``, identity in the y-label, x linked through ``t``.
"""

from __future__ import annotations

import holoviews as hv
import numpy as np

from bugarach.score import TOL_SEC, score_detections
from bugarach.ui.app import COLORS, TITLES, _signal_row, _time_axis_hook

FOUND = "#1b7f3b"
MISSED = "#b3261e"
FALSE_ALARM = "#b3261e"
#: One ink for every onset. The raster shows what the recording did; what a
#: detector made of it belongs to the lanes above it.
RASTER_INK = "#2b2b2b"
#: The SECOND raster ink, for a partition the producer shipped with the events —
#: never for anything this project inferred. See `raster_panel`'s `marked`.
MARKED_INK = "#c1272d"
PROBE_BAND = "#e8a33d"

#: Treatment-region fills for `region_lane_panel`. Baseline is deliberately the
#: quietest: it is the reference every other span is read against, and a
#: reference that shouts is read as a result. Unknown labels fall back to grey
#: rather than being dropped — a region drawn nowhere is a region a reader
#: assumes was not there.
REGION_FILL = {
    "baseline": "#b9c3cc",
    "TTX": "#3f7fbf",
    "senktide": "#c86a1f",
    "SB222200": "#7d5ba6",
    "wash": "#8fa89b",
    "high K+": "#8a8a8a",
}

#: The PAIRS5 before/after windows in `region_lane_panel`, one ink per pair: pair 1 is
#: baseline's last 5 min against treatment 1's first, pair 2 is treatment 1's last 5 min
#: against treatment 2's first. Chosen apart from every period fill and from the scored
#: window's near-black.
PAIR_INK = {1: "#2962ff", 2: "#d81b60"}

#: A gap in imaging, blanked windows included, in `region_lane_panel`: a white block across
#: the whole lane height, hatched in GAP_INK and edged with a dashed GAP_INK line. It was
#: solid black until Tony, 2026-12-07: *"black for blank conflicts with black for scoring"* —
#: the scored window is a solid near-black strip. Hatch is the usual mark for "no data", but a
#: 2 s gap is a pixel or two wide at page width, where the hatch cannot show and a black edge
#: read as one more black line; so the ink is a cyan no period fill, PAIR_INK or MARKED_INK
#: uses, and the dashed edge keeps the thinnest gap visible. The elements carry
#: `group=GAP_GROUP`.
GAP_INK = "#00a3c4"
GAP_FILL = "#ffffff"
GAP_DASH = "3 2"
GAP_GROUP = "Gap"


def _gap_hatch(plot, element):
    """Bokeh hook: holoviews has no hatch option for Rectangles, the glyph does."""
    glyph = plot.handles["glyph"]
    glyph.hatch_pattern = "/"
    glyph.hatch_color = GAP_INK
    glyph.hatch_scale = 6.0
    glyph.hatch_weight = 1.0

#: How far apart, in pixels, two marks in one lane have to be before this figure
#: is entitled to give them different verdicts. The ✕ is about 5 px across; two
#: of them a pixel apart are one blot, and a reader asked to tell a false alarm
#: from the hit beside it has nothing to look at. Used by `lane_panel` to decide
#: which false alarms it can honestly draw as such — never by the scorer.
SEPARABLE_PX = 5.0


def _spans(onsets, widths, ext):
    """(onset, width) -> [(t0, t1)] clipped to the extent: **the width the call reports and
    nothing more**. A zero or non-finite width is a zero-length span, still returned.

    **This used to pad every span to a minimum, in seconds, and that was the defect.** First
    0.2% of the record (3.6 s on a 30-minute figure), then that capped at the matching
    tolerance, 2.5 s. Either way a 0.4 s call was drawn 2.5 s wide, and the padding was fixed
    in seconds when the figure was built: zoom in on the interactive page and the bar still
    covered 2.5 s of raster beside a column of onsets 0.4 s wide (Tony, 2026-10-07: "coordinated
    event width is wrong for all detectors", his third report of a bar wider than its call).

    What the padding was for is real: a call drawn as zero pixels reads as "the detector found
    nothing here". That job now belongs to :func:`_ticks`, a mark whose size is in screen pixels,
    so it is visible at any zoom and claims no time at all.
    """
    if onsets is None or np.size(onsets) == 0:
        return []
    o = np.asarray(onsets, dtype=float).ravel()
    w = np.asarray(widths, dtype=float).ravel() if widths is not None \
        else np.zeros_like(o)
    if w.size != o.size:
        w = np.zeros_like(o)
    out = []
    for a, b in zip(o, w):
        if not np.isfinite(a):
            continue
        ww = b if np.isfinite(b) and b > 0 else 0.0
        out.append((max(a, ext[0]), min(a + ww, ext[1])))
    return out


#: Stroke of the per-call tick, in screen pixels. Thin enough that a bar wider than this
#: swallows it, so the tick only shows where the bar alone would vanish.
TICK_PX = 1.5


def _ticks(onsets, y: float, ext, *, colour, row_px: int, info=None, label: str = ""):
    """One vertical tick per call at its onset, as tall as the lane's bars and :data:`TICK_PX`
    wide **in screen pixels**: what keeps a short call visible on a long page without drawing
    it wider than it is. With ``info``, the tick carries the call's line on hover."""
    o = np.asarray(onsets, dtype=float).ravel()
    keep = np.isfinite(o) & (o >= ext[0]) & (o <= ext[1])
    if not keep.any():
        return None
    opts = dict(marker="dash", angle=90, size=max(4.0, 0.6 * row_px), color=colour,
                line_width=TICK_PX, alpha=0.9)
    if info is None:
        return hv.Scatter((o[keep], np.full(int(keep.sum()), float(y)))).opts(**opts)
    from bokeh.models import HoverTool

    text = [str(t) for t, k in zip(info, keep) if k]
    return hv.Scatter((o[keep], np.full(int(keep.sum()), float(y)), text),
                      vdims=["lane_y", "call"]).opts(
        tools=[HoverTool(tooltips=[(label, "@call")])], **opts)


def _base(ext, ydim: str):
    """An invisible t-dimensioned point, placed FIRST in every overlay.

    Two jobs, both learned by getting them wrong:

    1. HoloViews takes its x-dimension from the first element, and
       ``Rectangles`` carries ``x0`` — leading with one relabels the shared axis
       to "x0" and silently unlinks it from the raster. ``ui.app`` documents this
       trap for the signal rows; this is the same trap one element type over.
    2. The y-dimension NAME is what links y-ranges between panels. Sharing a name
       across the lane panel and the raster made the lanes inherit the raster's
       0–30 ROI range and collapse into a sliver at the bottom. Each panel passes
       its own name, which is the same rule CLAUDE.md already states for the
       signal rows: unique value dimension per row, so y never links; x links
       through the shared ``t``.
    """
    return hv.Scatter(([ext[0]], [0.0]), kdims=["t"], vdims=[ydim]).opts(alpha=0)


def lane_panel(lanes: dict, *, ext, gt=None, tol_sec: float = TOL_SEC,
               width: int = 1000, row_px: int = 26, not_run=(), names=None,
               colors=None):
    """Detector lanes with a real categorical y-axis (labels cannot collide).

    ``not_run`` NAMES THE ROWS THAT NEVER RAN, and they are drawn differently on
    purpose. An empty lane already means something — the detector ran and called
    nothing — so a detector that could not run at all cannot be shown as an
    empty lane without saying the one thing that is not true. Those rows get a
    hatched grey band across the whole extent and "(not run)" on the label, so
    the absence is visible as an absence. Pass names that are also keys of
    ``lanes`` (with empty arrays) or names that appear only here.

    It exists because the pilot cohort's learned models cannot run on real data
    at all — nothing persists a trained model — and leaving them off the page
    made the gap invisible to the one reader who asked where they were.
    """
    lanes = lanes or {}
    not_run = set(not_run)
    # Ground truth goes at the TOP: it is what every other row is judged
    # against, and a reader scanning down should meet the answer before the
    # attempts at it (Tony, 2026-08-15). Distractors ride just above it and
    # still clear `ylim` — the top row sits 0.8 units below the limit and the
    # marker needs about 0.14.
    rows = (["planted"] if gt is not None else []) + list(lanes)
    rows += [n for n in not_run if n not in rows]
    ypos = {name: len(rows) - 1 - i for i, name in enumerate(rows)}
    items = [_base(ext, "lane")]

    # The "never ran" band goes down FIRST, so any lane drawn on top of it still
    # reads. A row that is both in `lanes` and in `not_run` is a caller error,
    # but drawing it this way makes the error visible rather than silent.
    for name in not_run:
        y = ypos[name]
        items.append(hv.Rectangles([(ext[0], y - 0.34, ext[1], y + 0.34)]).opts(
            color="#d8d8d8", line_color="#bdbdbd", line_width=0.6, alpha=0.55))

    if gt is not None:
        hw = gt.params.get("hot_window")
        if hw is not None:
            items.append(hv.VSpan(float(hw[0]), float(hw[1])).opts(
                color=PROBE_BAND, alpha=0.16))

    for key, ev in lanes.items():
        y = ypos[key]
        colour = (colors or {}).get(key) or COLORS.get(key, "#555555")
        info = ev[2] if len(ev) > 2 else None
        sp = _spans(ev[0], ev[1] if len(ev) > 1 else None, ext)
        tick = _ticks(ev[0], y, ext, colour=colour, row_px=row_px, info=info, label=str(key))
        if tick is not None:
            items.append(tick)
        if sp and info is not None:
            # A LANE THAT CARRIES A LINE PER CALL shows it on hover, and only there: a number
            # about a call (its participants, its window's floor) belongs in the lane's hover
            # or label, never on the raster (CLAUDE.md; ADR-0010 part 6). Spans are rebuilt
            # call by call so each keeps its own line; the ink is the same as below.
            from bokeh.models import HoverTool

            o = np.asarray(ev[0], dtype=float).ravel()
            w = (np.asarray(ev[1], dtype=float).ravel() if len(ev) > 1 and ev[1] is not None
                 else np.zeros_like(o))
            rows_ = []
            for a, b, text in zip(o, w if w.size == o.size else np.zeros_like(o), info):
                for s0, s1 in _spans([a], [b], ext):
                    rows_.append((s0, y - 0.30, s1, y + 0.30, str(text)))
            items.append(hv.Rectangles(rows_, vdims=["call"]).opts(
                color=colour, line_color=None, line_alpha=0, alpha=0.9,
                tools=[HoverTool(tooltips=[(str(key), "@call")])]))
        elif sp:
            # No stroke. A 1 px outline on a bar whose fill is under a pixel
            # wide is most of the ink, and it is ink that stands for nothing —
            # it made every detection look about 3 px of time across whatever
            # the detector reported.
            items.append(hv.Rectangles(
                [(a, y - 0.30, b, y + 0.30) for a, b in sp]
            ).opts(color=colour, line_color=None, line_alpha=0, alpha=0.9))
        if gt is not None:
            # spans, not points — the same rule the scoreboard and the bench
            # use. Scored as points, a binned detector's bin edge lands up to a
            # bin-width early and gets an ✕ beside the very event it found:
            # every SCE detection was marked a false alarm while sitting on top
            # of a planted one.
            sc = score_detections(gt, ev[0],
                                  widths=ev[1] if len(ev) > 1 else None,
                                  tol_sec=tol_sec)
            # a duplicate — a second detection of an event another detection
            # already claimed — is not the same failure as firing at nothing,
            # and drawing both as ✕ is what made the lanes look like every
            # detector was hallucinating next to real events.
            dup = set(np.round(sc.dup_times, 6).tolist())
            spurious = np.array([t for t in sc.fa_times
                                 if round(float(t), 6) not in dup])
            # AND THE SAME MISTAKE ONE PIXEL OVER. `dup` catches a second call
            # that lands *within tolerance* of a claimed event. It does not catch
            # one that lands just outside — 6 s from a planted event this figure
            # draws at 1.8 s per pixel — where the reader sees a single column of
            # ink carrying both a hit and an ✕ and can only conclude the ✕ marks
            # the hit. Three of them did exactly that on the published page. So a
            # spurious call closer to one of this detector's own matched calls
            # than this figure can separate gets the duplicate ring rather than
            # the ✕: the arithmetic is untouched — it is still a false alarm and
            # still costs precision — but the picture stops asserting a
            # distinction it has no pixels to show.
            if spurious.size and np.isfinite(sc.matched).any():
                sec_per_px = float(ext[1] - ext[0]) / max(width, 1)
                near = sec_per_px * SEPARABLE_PX
                won = sc.matched[np.isfinite(sc.matched)]
                unseparable = np.array(
                    [np.min(np.abs(won - t)) <= near for t in spurious])
                dup_times = np.concatenate([sc.dup_times,
                                            spurious[unseparable]])
                spurious = spurious[~unseparable]
            else:
                dup_times = sc.dup_times
            if spurious.size:
                items.append(hv.Scatter(
                    (spurious, np.full(spurious.size, y + 0.40))).opts(
                    marker="x", size=5.5, color=FALSE_ALARM, line_width=1.4,
                    alpha=0.95))
            if dup_times.size:
                items.append(hv.Scatter(
                    (dup_times, np.full(dup_times.size, y + 0.40))).opts(
                    marker="circle", size=4, color=FALSE_ALARM, alpha=0.55,
                    line_color=FALSE_ALARM, line_width=1, fill_alpha=0.0))

    if gt is not None and len(getattr(gt, "distractors", [])):
        # A named element with no ink reads as deliberate: the report header
        # counts distractors, so the figure has to show them.
        dt = np.asarray(gt.distractor_times, dtype=float)
        items.append(hv.Scatter((dt, np.full(dt.size, ypos["planted"] + 0.42))).opts(
            marker="inverted_triangle", size=7, color="#5a5a5a",
            fill_alpha=0.0, line_width=1.2))

    if gt is not None:
        y = ypos["planted"]
        planted = np.asarray(gt.times, dtype=float)
        if planted.size:
            found = np.zeros(planted.size, dtype=bool)
            for ev in lanes.values():
                found |= score_detections(gt, ev[0],
                                          widths=ev[1] if len(ev) > 1 else None,
                                          tol_sec=tol_sec).hits
            # BOTH POINT DOWN. Every mark in this lane is an annotation on the
            # raster underneath it, and an annotation points at the thing it
            # annotates — the up-triangle over a recovered event pointed at the
            # panel border (Tony, 2026-08-26). Recovered and missed are still
            # told apart by colour, which is what told them apart already; the
            # shape was carrying "look down here" for one and "look up there"
            # for the other, and only one of those is true of either.
            for mask, colour in ((found, FOUND), (~found, MISSED)):
                if np.any(mask):
                    items.append(hv.Scatter(
                        (planted[mask], np.full(int(mask.sum()), y))
                    ).opts(marker="inverted_triangle", size=10, color=colour,
                           line_color="white", line_width=1))

    # `names` overrides the viewer's display map. It exists because that map
    # still calls locust "sixth", a stale label with an open item against it, and
    # a figure that goes to an outside reader must not carry a name the project
    # has already retired just because the viewer has not caught up.
    shown = {**TITLES, **(names or {})}
    yticks = [(ypos[n], shown.get(n, n) + (" (not run)" if n in not_run else ""))
              for n in rows]
    return hv.Overlay(items).opts(
        width=width, height=max(90, row_px * len(rows) + 46),
        xlim=tuple(ext), ylim=(-0.8, len(rows) - 0.2),
        yticks=yticks, ylabel="", xlabel="", title="", xaxis=None,
        fontsize={"yticks": "9pt"},
        show_legend=False, hooks=[_time_axis_hook],
        tools=["xwheel_zoom", "xpan", "reset", "hover"],
        active_tools=["xpan"], default_tools=["reset"],
    )


def raster_panel(stream, *, ext, gt=None, name="events",
                 width: int = 1000, height: int | None = None,
                 mark_px: float = 2.0, marked=None, marked_ink=None,
                 ydim: str = "roi", ticks: str = "auto", sort: str = "freq",
                 marked_px: float | None = None):
    """ROI raster, quietest ROI at the bottom, every onset drawn identically.

    Takes no detection spans on purpose. Inking the onsets inside a detected
    window asserts which events a detector *recruited*, and none of the six
    reports that — they report a window, and membership was the figure's own
    inference. Detections belong to the lanes and the top markers.

    ``marked`` IS NOT AN EXCEPTION TO THAT, AND THE DIFFERENCE IS THE WHOLE
    REASON IT IS ALLOWED HERE. It takes one array of onset times per ROI, index-
    aligned to ``stream.t50rise``, and draws those onsets in a second ink. The
    rule it has to clear is *"one ink, one mark per event, and nothing competing
    with it"* — and it clears it because nothing is added: each event is still
    drawn exactly once, in exactly one place, and the ink says which of two
    populations the producer put it in. The thing the rule forbids is a mark
    that rides *over* the data and annotates it, which is what a detection span
    is and what `gt`'s markers are — those still live in the lane above.

    The distinction that decides it is **who is asserting**. A detection is this
    project's claim about an event and belongs where its claims live; membership
    of ``marked`` is a property the EXPORTER shipped, decided upstream and
    already true of the row before anything here read it. Drawing the producer's
    own partition of their own events is not annotation, it is the raster.

    So the honest constraint is on the caller, not the parameter: pass something
    that came in with the data. ``tools/make_group_raster_summary.py`` passes
    interface2's confirmed field-step verdicts. Passing a detector's output here
    would break the rule while satisfying the signature, and no check can tell
    those apart — this paragraph is the check.

    **The raster is drawn short on purpose, and the marks short with it.** What
    the reader is asked to see is a *column* — many ROIs firing at once — and
    vertical alignment is a judgement human vision makes better the less
    distance it has to carry it across. Spread thirty rows over 560 px, which is
    what this drew until 2026-08-26, and a planted event is a handful of
    unrelated dashes with white between them; fold the same rows into 200 and
    the same dashes fuse into a stripe you cannot miss. The compression has one
    cost: the row pitch comes down to meet the mark, and a dash as tall as its
    own row makes every column look solid whether or not anything coordinated.
    So `mark_px` came down with it, from 5 px to 2, and wants to stay under
    about a third of the pitch (`height / n_roi`).

    ``ydim`` MUST BE UNIQUE WHEN MORE THAN ONE RASTER IS ON A PAGE. The default
    is fine for the single-recording diagnostic this was written for, and wrong
    the moment a second raster appears: the y-dimension NAME is what links
    y-ranges between panels, so eighteen rasters all called "roi" share one
    range, and every recording is drawn against the ROI count of the largest one
    on the page. A 19-ROI recording then fills the bottom 40% of its band and
    reads as a sparse recording rather than a small one — the panels stay the
    same height while the ink does not, which is precisely the comparison a
    constant row height is for. `_base` documents the trap; this parameter is
    how a caller avoids it. Same rule CLAUDE.md states for the signal rows:
    unique value dimension per row, so y never links; x links through ``t``.
    """
    n_roi = stream.n_rois
    # Order by what this raster actually DRAWS, which is `ext` — not by the whole
    # recording. The two agree whenever a caller draws everything, and they come apart
    # the moment one draws a window: a panel showing the 20-minute baseline of a
    # 50-minute recording would otherwise sort its rows by drug and high-K+ activity,
    # so the row a reader meets at the top as "the busiest" can be drawn nearly empty.
    # Found in review on a baseline-only assessment figure, 2026-09-07.
    #
    # ``sort="freq"`` IS THE DEFAULT AND SHOULD STAY IT (Tony, 2026-09-08). Store
    # order is an arbitrary label; firing frequency is a coordinate, and sorting
    # by it is what turns a row's height into information — the same rule
    # `learn.encode` follows when it ranks rows busiest-first before a model sees
    # them. ``sort="store"`` keeps the producer's order for the rare case where a
    # caller needs to point at "the third ROI in the file".
    counts = []
    for v in stream.t50rise:
        a = np.asarray(v, dtype=float)
        counts.append(int(np.sum(np.isfinite(a) & (a >= ext[0]) & (a <= ext[1]))))
    if sort == "store":
        order = np.arange(len(counts))
    elif sort == "freq":
        order = np.argsort(counts, kind="stable")
    else:
        raise ValueError(f"sort must be 'freq' or 'store', got {sort!r}")

    ts, ys, mts, mys = [], [], [], []
    for row, roi in enumerate(order):
        v = np.asarray(stream.t50rise[roi], dtype=float)
        v = v[np.isfinite(v) & (v >= ext[0]) & (v <= ext[1])]
        hit = np.zeros(v.size, dtype=bool)
        if marked is not None and roi < len(marked):
            m = np.asarray(marked[roi], dtype=float).ravel()
            if m.size and v.size:
                # Rounded rather than compared raw: both sides are written by the
                # producer at %.6f and parsed by the same reader, so equality
                # holds today — and a join that silently depends on that is one
                # format-string change away from losing every mark it should draw.
                hit = np.isin(np.round(v, 6), np.round(m, 6))
        if np.any(~hit):
            ts.append(v[~hit])
            ys.append(np.full(int((~hit).sum()), row))
        if np.any(hit):
            mts.append(v[hit])
            mys.append(np.full(int(hit.sum()), row))
    t = np.concatenate(ts) if ts else np.zeros(0)
    y = np.concatenate(ys) if ys else np.zeros(0)
    mt = np.concatenate(mts) if mts else np.zeros(0)
    my = np.concatenate(mys) if mys else np.zeros(0)

    items = [_base(ext, ydim)]
    if gt is not None:
        hw = gt.params.get("hot_window")
        if hw is not None:
            items.append(hv.VSpan(float(hw[0]), float(hw[1])).opts(
                color=PROBE_BAND, alpha=0.16))
    if t.size:
        items.append(hv.Scatter((t, y), kdims=["t"], vdims=[ydim]).opts(
            marker="dash", angle=90, size=mark_px, color=RASTER_INK,
            alpha=0.9))
    if mt.size:
        # LAST, and a size larger. Drawn first it disappears under the next
        # thousand black dashes; drawn at the same size it is a third of a
        # pixel, because the moment it stands for is two seconds wide on a page
        # that is an hour across. The mark keeps its own time and its own ROI —
        # only the ink and the stroke change.
        # ``marked_px`` for a partition that is half the events rather than a rare
        # flag — the combined stream's slow onsets — where the larger stroke would
        # make one population outweigh the other.
        items.append(hv.Scatter((mt, my), kdims=["t"], vdims=[ydim]).opts(
            marker="dash", angle=90,
            size=max(mark_px * 2.5, 5.0) if marked_px is None else marked_px,
            color=marked_ink or MARKED_INK, alpha=1.0))

    if height is None:
        height = int(np.clip(20 + 6 * n_roi, 110, 320))
    # ``ticks="minimal"`` keeps the two that bound the axis and drops the ladder
    # between them. The row count is already in the y-LABEL, which is where this
    # project puts identity and counts, so an auto ladder of 0/5/10/15/20/25 is
    # the same fact five more times — and on a page of twelve stacked rasters it
    # is the densest text on the page (Tony, 2026-09-08: "minimalist the ticks").
    # An ROI's index is not a quantity anyone reads off a raster anyway; what the
    # axis has to say is where the rows start and stop.
    extra = {}
    if ticks == "minimal":
        extra["yticks"] = [(0, "1"), (max(n_roi - 1, 0), str(n_roi))]
    return hv.Overlay(items).opts(
        width=width, height=height, xlim=tuple(ext), ylim=(-1, n_roi),
        ylabel=f"{name} · {n_roi} ROI", title="",
        fontsize={"ylabel": "10pt", "yticks": "8pt"}, **extra,
        show_legend=False, hooks=[_time_axis_hook],
        tools=["xwheel_zoom", "xpan", "reset", "hover"],
        active_tools=["xpan"], default_tools=["reset"],
    )


def region_lane_panel(regions, *, ext, width: int = 1000, height: int = 30,
                      shift: float = 0.0, ylabel: str = "", ydim: str = "region",
                      analysis=None, pairs=None, gaps=None):
    """The treatment regions, as a lane ABOVE the raster they describe.

    ``gaps`` is the recording's unimaged spans on the real clock (``imaging.gaps``),
    blanked windows included; each is drawn across the whole lane in ``GAP_INK``.

    A treatment window is exactly the kind of cue CLAUDE.md sends to a lane: it
    is context about the recording, not an event in it, and painted across the
    raster as a `VSpan` it tints every mark it covers — which is how a reader
    ends up comparing ink density between a shaded half and an unshaded one and
    seeing an effect that is the shading. So it gets its own strip, x-linked
    through the shared ``t``, with the raster underneath it.

    **No marker, so nothing to point down.** The down-triangle rule exists
    because a directional glyph in a lane has to say which raster it belongs to;
    a bar spanning a time range says that by its extent, and adding an arrowhead
    to it would be decoration carrying a second meaning. The lane sits directly
    above its own raster and touches it.

    ``shift`` is subtracted from every bound, so a caller that has re-zeroed its
    event times to some anchor can hand the regions over unmodified and get a
    lane on the same axis. Label text is NOT drawn — at this height it would sit
    on top of its own bar, and the key belongs in the header.

    ``pairs`` adds a third strip at the bottom of the lane: the 5-minute before/after
    windows fireflies compares (PAIRS5), as ``(start, end, window_id, pair_id)``. They
    are a second timing regime beside the scored window, not a replacement for it (Tony,
    2026-12-01: both are correct, for different questions, and a review raster marks
    both). Coloured by pair, window id on hover.
    """
    items = [_base(ext, ydim)]
    # Three strips when the PAIRS5 windows are drawn, two otherwise.
    top_floor, scored = ((0.66, (0.36, 0.58)) if pairs else (0.40, (0.0, 0.30)))
    for r in regions or []:
        a = float(r.start_sec) - shift
        b = float(r.end_sec) - shift
        if b <= ext[0] or a >= ext[1]:
            continue
        label = (r.name or "").strip()
        # The period bar keeps the TOP of the lane; the bottom third is reserved
        # for the window that was scored, so the two never overlap and neither
        # has to be read through the other.
        floor = top_floor if (analysis or pairs) else 0.0
        items.append(hv.Rectangles(
            [(max(a, ext[0]), floor, min(b, ext[1]), 1.0)]
        ).opts(color=REGION_FILL.get(label, "#9e9e9e"),
               line_color="white", line_width=0.6, alpha=0.95))

    # THE WINDOW THAT WAS SCORED, under the period that was recorded. They are
    # different facts and only the producer knows the second one: a period runs
    # from when the drug went on to when it came off, and the analysis window is
    # the part of it anyone agreed to measure. Where a producer declares no
    # window, bugarach derives one by its own convention — so drawing it is the
    # only way a reader can see whether what was scored is the whole period or
    # some trimmed part of it, and whether the convention did anything at all.
    # Drawn as a dark rule along the bottom edge of the bar it belongs to, which
    # cannot be confused with the bar and cannot hide it.
    for w in analysis or []:
        a = float(w[0]) - shift
        b = float(w[1]) - shift
        if b <= ext[0] or a >= ext[1]:
            continue
        items.append(hv.Rectangles(
            [(max(a, ext[0]), scored[0], min(b, ext[1]), scored[1])]
        ).opts(color="#222222", line_color="white", line_width=0.6, alpha=0.9))

    for a, b, wid, pid in pairs or []:
        a, b = float(a) - shift, float(b) - shift
        if b <= ext[0] or a >= ext[1]:
            continue
        items.append(hv.Rectangles(
            [(max(a, ext[0]), 0.0, min(b, ext[1]), 0.28, wid)], vdims=["window"]
        ).opts(color=PAIR_INK.get(int(pid), "#666666"), line_color="white",
               line_width=0.6, alpha=0.95, tools=["hover"]))

    # GAPS IN IMAGING, LAST, ACROSS THE WHOLE LANE. Time nothing was imaged, or that the
    # producer blanked, cuts through the period and the scored window alike, because no event
    # could be seen there (ADR 2026-12-06-da74). Hatched white with a dashed edge (GAP_INK's
    # note says why not solid), so a 2 s blanked window still shows as a dashed line at page
    # width. Never on the raster.
    for a, b in gaps or []:
        a, b = float(a) - shift, float(b) - shift
        if b <= ext[0] or a >= ext[1]:
            continue
        items.append(hv.Rectangles(
            [(max(a, ext[0]), 0.0, min(b, ext[1]), 1.0)], group=GAP_GROUP
        ).opts(color=GAP_FILL, line_color=GAP_INK, line_width=1.2, line_dash=GAP_DASH,
               alpha=1.0, hooks=[_gap_hatch]))
    return hv.Overlay(items).opts(
        width=width, height=height, xlim=tuple(ext), ylim=(0.0, 1.0),
        # ONE BLANK TICK, not an empty list. `yticks=[]` reaches bokeh's
        # `get_ticker_axis_props`, which unpacks the pairs and raises
        # "not enough values to unpack" on the empty sequence — a strip with no
        # y-axis has to be spelled as a tick with nothing written on it.
        # A strip with no label needs no y-axis at all. Left on, the blank tick
        # and the spine cross into a small "+" at the left end of every lane —
        # a mark in no key, on a page whose whole discipline is that every mark
        # means something (murderboard 2026-09-07, role 10).
        yticks=[(0.5, "")], ylabel=ylabel, xlabel="", title="", xaxis=None,
        **({} if ylabel else {"yaxis": None}),
        fontsize={"ylabel": "8pt"},
        show_legend=False, hooks=[_time_axis_hook],
        tools=["xwheel_zoom", "xpan", "reset"],
        active_tools=["xpan"], default_tools=["reset"],
    )


#: Roughly the pixels one character of a **rotated** 9pt y-label occupies. The
#: label runs along the row's height, so a long detector name is bounded by
#: `height`, not by `width` — which is why adding one long name clipped a row
#: that had been fine for six short ones. See `trace_panel`.
_YLABEL_PX_PER_CHAR = 4.6


def trace_panel(traces: dict, *, ext, width: int = 1000, height: int = 112):
    """One analysis trace per detector, x-linked to the raster above.

    The lanes say *what* a detector claimed; these say **why**. Each row is the
    statistic the detector actually thresholds — distinct-ROI coactivity, event
    rate against its rolling context, the SPIKE-synchrony profile — drawn with
    its threshold and its claimed windows shaded on top. A detection is then
    readable as a crossing rather than as an assertion, and a *miss* becomes
    legible too: a peak that rose and stopped short is a different failure from
    a statistic that never moved.

    It answers questions the lanes cannot. SCE's ceiling on a long recording
    looks like a bad threshold until you see the trace — a 10 s-binned staircase
    against a flat percentile line, where the percentile is taken over bins, so
    the number of bins that can clear it is set by how long the recording is.

    Rows reuse ``ui.app._signal_row`` — but each one is given an **explicit
    ylim**, which the viewer does not need and this figure does.

    The unique-value-dimension trick that keeps y unlinked in ``ui.app`` is not
    sufficient inside an ``hv.Layout`` with ``shared_axes``. The curve's value
    dimension is per-detector, but the detection shading is ``hv.Rectangles``,
    whose ``y0``/``y1`` dimensions are named identically in every row — so the
    ranges link through the shading instead of through the curve. Measured
    before this line existed: five of six rows rendered at y=(-3.7, 40.7),
    squashing spike-sync's 0–1 synchrony profile into a flat line at the bottom
    of an ROI-count axis. It looked like a detector that never fired, on a row
    labelled with its 222 detections.

    That is the same trap ``_base`` documents for the x-axis, one element type
    over. Pinning the limits from each row's own data is the fix that does not
    depend on getting HoloViews dimension matching exactly right.
    """
    # The comment below has always said "height is set by the longest of them".
    # That was true and it was not enforced: the number was a default chosen when
    # every name was short, so the first long one — "centre−surround (learned)" —
    # clipped to "entre−surround (learned)" and read as a typo rather than a
    # layout bug. Make the sentence literal instead of aspirational.
    labels = [f"{TITLES.get(det, det)} ({len(ev[0]) if ev else 0})"
              for det, (_t, _y, ev, _x) in traces.items()]
    if labels:
        height = max(height,
                     int(max(len(s) for s in labels) * _YLABEL_PX_PER_CHAR) + 24)

    rows = []
    for det, (t, y, events, extra) in traces.items():
        fy = np.asarray(y, dtype=float)
        fy = fy[np.isfinite(fy)]
        top = float(fy.max()) if fy.size else 1.0
        bottom = min(0.0, float(fy.min()) if fy.size else 0.0)
        pad = max((top - bottom) * 0.08, 1e-9)
        # Full name, not the viewer's abbreviation: this figure's rows are tall
        # enough to carry it, and the rotated y-label is the only place a reader
        # learns which detector a trace belongs to. `height` is set by the
        # longest of them — "rate+context (14)" runs ~100px at 9pt, so a row
        # short enough for "CIC" clips it.
        rows.append(_signal_row(det, t, y, events, extra, ext,
                                label=TITLES.get(det, det)).opts(
            width=width, height=height, xaxis=None,
            ylim=(bottom - pad, top + pad)))
    if rows:
        rows[-1] = rows[-1].opts(height=height + 28, xaxis="bottom")
    return rows


def coordination_diagnostic(stream, *, ext, lanes=None, gt=None,
                            tol_sec: float = TOL_SEC, name: str = "events",
                            traces=None,
                            width: int = 1000, height: int | None = None,
                            mark_px: float | None = None):
    """Lanes over raster over analysis traces, all x-linked.

    ``traces`` is ``ui.app._compute``'s output for one stream, keyed by detector
    — ``{det: (t, y, (onsets, widths), extra)}``. Omit it for the lanes-only
    figure.

    ``height`` and ``mark_px`` are the raster's, and they move together — see
    `raster_panel`, which is also where the default mark size lives. Passing it
    on only when a caller asked for one keeps that number in a single place
    rather than restating it in every signature it travels through.
    """
    lanes = lanes or {}
    top = lane_panel(lanes, ext=ext, gt=gt, tol_sec=tol_sec, width=width)
    bottom = raster_panel(stream, ext=ext, gt=gt, name=name,
                          width=width, height=height,
                          **({} if mark_px is None else {"mark_px": mark_px}))
    # shared_axes links by DIMENSION NAME: both panels use "t" for x, and their
    # y dimensions are deliberately named differently ("lane" vs "roi") so only
    # x links. Same rule as the signal rows in ui.app.
    panels = [top, bottom]
    if traces:
        # the raster stops drawing an x-axis once something sits below it
        panels[1] = bottom.opts(xaxis=None)
        panels += trace_panel(traces, ext=ext, width=width)
    layout = panels[0]
    for p in panels[1:]:
        layout = layout + p
    # toolbar=None: these render to static PNG for documents, and live
    # pan/zoom/save icons baked into an image are chrome a reader tries
    # to click. The interactive HTML keeps its own.
    return layout.cols(1).opts(shared_axes=True, merge_tools=True,
                               toolbar=None)


def _key(kind: str, colour: str, size: int = 16) -> str:
    """One legend key, drawn as SVG rather than typed as a character.

    The first version used Unicode glyphs — ``&#10005;`` for the false alarm and
    ``&#9711;`` for the duplicate. They do not line up: U+2715 and U+25EF carry
    different vertical metrics in every system font, so the two markers that
    have to read as a matched pair sat at visibly different heights, and a
    reader could not tell whether the offset meant something (Tony, 2026-08-15).
    In the *plot* they were always aligned — both are drawn at ``y + 0.40`` —
    which made the legend actively misleading about the figure it explains.

    Drawing them puts the baseline under our control and makes each key the same
    shape bokeh renders, instead of the nearest character to it.
    """
    c = size / 2
    body = {
        "x": f'<path d="M{c-4.6} {c-4.6}L{c+4.6} {c+4.6}M{c+4.6} {c-4.6}'
             f'L{c-4.6} {c+4.6}" stroke="{colour}" stroke-width="2.2" '
             f'stroke-linecap="round" fill="none"/>',
        "circle": f'<circle cx="{c}" cy="{c}" r="4.1" stroke="{colour}" '
                  f'stroke-width="1.5" fill="none"/>',
        # No "triangle": nothing in these figures points up any more. See the
        # marker block in `lane_panel` for why.
        "inverted": f'<path d="M{c} {c+5}L{c+5} {c-3.8}L{c-5} {c-3.8}Z" '
                    f'fill="{colour}" stroke="white" stroke-width="1"/>',
        "inverted_open": f'<path d="M{c} {c+4.6}L{c+4.6} {c-3.5}L{c-4.6} '
                         f'{c-3.5}Z" stroke="{colour}" stroke-width="1.3" '
                         f'fill="none"/>',
        "bar": f'<rect x="{c-5.5}" y="{c-5.5}" width="11" height="11" '
               f'fill="{colour}"/>',
        "tick": f'<line x1="{c}" y1="{c-5.5}" x2="{c}" y2="{c+5.5}" '
                f'stroke="{colour}" stroke-width="2.6"/>',
        "dotted": f'<line x1="0.5" y1="{c}" x2="{size-0.5}" y2="{c}" '
                  f'stroke="{colour}" stroke-width="1.8" stroke-dasharray="2 2"/>',
        "band": f'<rect x="0" y="{c-6}" width="{size}" height="12" '
                f'fill="{colour}" opacity="0.35"/>',
    }[kind]
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" '
            f'style="display:block">{body}</svg>')


def legend_html(lanes: dict, gt=None, member_source: str | None = None) -> str:
    """The key. A reader should never have to guess what a marker means.

    Laid out as a legend and not as prose: **symbol first, then what it means**,
    one entry per row, keys aligned in their own column. The earlier version ran
    the symbols inline through sentences, so finding out what ``✕`` meant took
    reading a paragraph to locate it (Tony, 2026-08-15).
    """
    src = member_source or (next(iter(lanes)) if lanes else None)

    def row(key: str, text: str) -> str:
        return (f'<div style="display:flex;gap:9px;align-items:flex-start;'
                f'margin:3px 0">'
                f'<div style="flex:0 0 18px;padding-top:2px">{key}</div>'
                f'<div>{text}</div></div>')

    swatches = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:4px;'
        f'margin-right:11px">{_key("bar", COLORS.get(k, "#555"), 12)}'
        f'{TITLES.get(k, k)}</span>' for k in lanes)

    # ▼ is listed only when some planted event was missed by every detector. A key
    # entry for a glyph that is not in the picture sends a reader hunting for it.
    any_missed = False
    if gt is not None and len(getattr(gt, "times", [])) and lanes:
        from bugarach.score import score_detections
        found = np.zeros(len(gt.times), dtype=bool)
        for ev in lanes.values():
            sc = score_detections(gt, ev[0], widths=ev[1] if len(ev) > 1 else None)
            found |= np.asarray(sc.hits, dtype=bool)   # per planted event, gt order
        any_missed = not found.all()

    entries = [
        (_key("bar", COLORS.get(src, "#555")),
         "<b>Lane bar</b> — one row per detector; the bar spans a detection's "
         "<i>onset → onset + width</i>, and never more than the matching "
         "tolerance when that window is too narrow to draw. Most of these "
         "windows run under two seconds, which is about a pixel here, so the "
         "bars are hairlines by honesty rather than by style; SCE bins at ten "
         "seconds and its bars are visibly wider because they are. "
         "Color is detector identity:<br>"
         f'<div style="display:flex;flex-wrap:wrap;margin-top:3px">{swatches}</div>'),
        (_key("x", FALSE_ALARM),
         "<b>False alarm</b> — a detection near <b>no</b> planted event, and far "
         "enough from this detector's own hits to be told apart from them here."),
        (_key("circle", FALSE_ALARM),
         "<b>Second call, not an independent one</b> — a detection that costs "
         "precision like any other false alarm, but that a reader should not "
         "count as a separate miss-fire. Either it lands on a real event another "
         "detection already claimed (matching is one-to-one, so it is left over "
         "— fragmentation, not hallucination), or it sits closer to one of this "
         "detector's own hits than this figure can separate."),
        (_key("inverted", FOUND),
         "<b>Planted event, recovered</b> by at least one detector. Green, and "
         "pointing down at the raster like everything else in that lane."),
        *([(_key("inverted", MISSED),
            "<b>Planted event, missed</b> by all of them. Same shape, red — "
            "the verdict is the color.")] if any_missed else []),
        (_key("inverted_open", "#5a5a5a"),
         "<b>Distractor</b> — a correlated burst that is real coincidence but "
         "<b>not</b> a coordinated event."),
        (_key("tick", RASTER_INK),
         "<b>Raster onset</b> — one event, drawn the same wherever it falls. One "
         "raster row per ROI, quietest at the bottom. Which onsets a detector "
         "gathered into an event is deliberately not drawn — no detector here "
         "returns that list, so shading it would be this figure's inference "
         "wearing the detector's authority."),
        (_key("dotted", "#333"),
         "<b>Threshold</b> — a detector's own cut on its own trace (four of the "
         "six expose one)."),
        (_key("band", PROBE_BAND),
         "<b>Dense-but-random block</b> — elevated firing rate and <b>no planted "
         "events</b>, so every detection inside it is a false alarm by "
         "construction."),
    ]
    body = "".join(row(k, t) for k, t in entries)
    return f"""
<div style="font:13px/1.5 system-ui,sans-serif;color:#222;max-width:1000px">
  <div style="font-weight:700;margin-bottom:5px">How to read this</div>
  {body}
</div>"""


def score_table(gt, lanes: dict, *, tol_sec: float = TOL_SEC) -> str:
    """Plain-text scoreboard — the numbers behind the picture, in a form that
    can travel into a commit message or a log where a figure cannot.

    Scored the same way :mod:`bugarach.bench` scores: **spans, not points**, and
    the promiscuity probe kept out of precision. Both matter here or the table
    contradicts the bench it sits beside. Measured while wiring this up: scoring
    SCE's 10 s bin edges as points read 0.20 recall against the bench's 0.73–0.87
    on the same recording, and folding the probe into precision took it to 0.07.
    A caption that disagrees with the measurement is worse than no caption.
    """
    rows = ["detector      recall  prec    F1   FA  probe  by participation",
            "-" * 76]
    for key, ev in lanes.items():
        onsets, widths = ev[0], ev[1]
        s = score_detections(gt, onsets, widths=widths, tol_sec=tol_sec)
        scored = s.n_detected - s.hot_fa          # probe firings are their own number
        prec = s.n_hit / scored if scored else float("nan")
        f1 = (2 * s.recall * prec / (s.recall + prec)
              if np.isfinite(s.recall) and np.isfinite(prec) and (s.recall + prec)
              else float("nan"))
        by = " ".join(f"{int(f * 100)}%:{s.recall_at(f):.2f}"
                      for f in sorted(s.by_frac, reverse=True))
        rows.append(f"{TITLES.get(key, key):<13s} {s.recall:5.2f}  {prec:5.2f}  "
                    f"{f1:5.2f} {s.n_fa - s.hot_fa:4d}  {s.hot_fa:4d}   {by}")
    return "\n".join(rows)

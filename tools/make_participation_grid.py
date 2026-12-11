#!/usr/bin/env python3
"""Participation against background in the middle of a 3 x 3 grid, with a raster in each place.

    python tools/make_participation_grid.py [--out DIR]

The position grid (``make_lag_position_grid.py``) redrawn on the axis Tony chose on 2026-12-02:
**participation**, the share of ROIs joining each coordinated event, with **coordinated events
per minute** under it on the same background axis. Both come from the factorial cumulants of the
population count in 1 s windows, minus shift surrogates (``measure_coordination_rates``, fixed-k
model; Kuhn et al. 2003, Staude et al. 2010). Independent onsets add nothing to those cumulants,
so neither quantity moves with background by construction, and the ratio's ceiling is gone.

Centre: every slice and stream of the default dataset (4x, baseline only) in grey, when the
dataset may be read; while it is stopped for a known contamination (``dataset.default()``
refuses), the centre holds the simulated points alone and the refusal is printed. Around it:
eight simulated 60 s rasters of 40 ROIs, lettered A to H in reading order, the same letter on
their points in both panels. Columns are background 0.2, 1 and 5 onsets per min per ROI; the top
row has one event per minute joined by all 40 ROIs, the middle row three events per minute joined
by 14, the bottom row none. The points are measured from exactly the onsets drawn.

Under each raster is its correlogram (Tony, 2026-12-04): onset pairs between two different ROIs
at each 0.1 s lag out to ±3 s (black), and the count chance predicts from each ROI's onset count
alone (dashed grey), from ``measure_jitter_correlogram.pairs``. Counts, not the explainer's
observed / chance − 1: on a sparse raster most lags hold no pair, and the ratio then reads −1,
a dip that is not there. Each correlogram has its own y scale; at a high background the same
coordination stands less far above chance, which is why the centre's axis is participation.

Where the estimator finds no excess pairs or triples it returns no number. Those points are drawn
at 0 in both panels: no coordinated events found. Simulation only for the rasters; nothing is
validated (FOUNDATIONS §0), and nothing is compared between groups: every recording is the same grey.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

import make_lag_axis_candidates as cand
import make_lag_explainer as ex
import measure_coordination_rates as mcr

LAG_SHOWN = 30     # frames: the correlograms run to ±3 s
WINDOW_SEC = mcr.PRIMARY_W        # production's, not a copy (murderboard 2026-12-09)
N_SURR = mcr.N_SURR
# (grid row, grid column): background per min per ROI, events in the 60 s, members, jitter SD (s)
CELLS = {
    (0, 0): (0.2, 1, 40, 0.131),
    (0, 1): (1.0, 1, 40, 0.131),
    (0, 2): (5.0, 1, 40, 0.131),
    (1, 0): (0.2, 3, 14, 0.131),
    (1, 2): (5.0, 3, 14, 0.131),
    (2, 0): (0.2, 0, 0, 0.0),
    (2, 1): (1.0, 0, 0, 0.0),
    (2, 2): (5.0, 0, 0, 0.0),
}


def times_for(m):
    return tuple(float(t) for t in (np.arange(m) + 0.5) * ex.T_SEC / max(m, 1) + 1.3)


def participation(trains, L, seed=0):
    """(share of ROIs per coordinated event, coordinated events per min); (0, 0) if none found."""
    wf = int(round(WINDOW_SEC / mcr.DT))
    f2, f3 = mcr.excess_cumulants(trains, L, wf, N_SURR, np.random.RandomState(seed))
    r = mcr.solve(f2, f3, len(trains), WINDOW_SEC, "fixed")
    if not np.isfinite(r["k"]):
        return 0.0, 0.0, False
    return r["k"] / len(trains), r["lam"] * 60, True


def draw(path: Path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec

    import measure_jitter_correlogram as mjc

    try:
        rows, name = cand.recordings(lambda tr, L: participation(tr, L))
    except SystemExit as stop:  # the dataset's contamination stop: draw the simulations alone
        print(f"recordings not drawn: {stop}")
        rows, name = [], "none (the default dataset is stopped)"
    plt.rcParams["font.size"] = 8.5
    fig = plt.figure(figsize=(11, 13))
    gs = GridSpec(3, 3, figure=fig, hspace=0.3, wspace=0.38)
    inner = GridSpecFromSubplotSpec(2, 1, gs[1, 1], height_ratios=[2, 1], hspace=0.12)
    top = fig.add_subplot(inner[0])
    bot = fig.add_subplot(inner[1], sharex=top)
    none = sum(1 for r in rows if not r[4][2])
    for _, _, _, b, (q, e, _) in rows:
        top.plot(b, q, "o", color="#b5b5b5", ms=5, mec="white", mew=0.4, zorder=2)
        bot.plot(b, e, "o", color="#b5b5b5", ms=5, mec="white", mew=0.4, zorder=2)
    top.set_xscale("log")
    top.set(xlim=(0.1, 10), ylim=(-0.03, 1.05), yticks=[0, 0.25, 0.5, 0.75, 1])
    top.set_ylabel("share of ROIs joining\neach coordinated event")
    top.tick_params(labelbottom=False)
    bot.set_xticks([0.1, 0.2, 0.5, 1, 2, 5, 10], ["0.1", "0.2", "0.5", "1", "2", "5", "10"])
    bot.set_xticks([], minor=True)
    bot.set_xlabel("background: events per min per ROI (log scale)")
    bot.set_ylabel("coordinated\nevents per min")
    for a in (top, bot):
        a.spines[["top", "right"]].set_visible(False)
    print(f"dataset: {name}; {len(rows)} points, {none} with no coordination found (drawn at 0)")
    pts = []
    for k, ((r, c), (bg, m, p, j)) in enumerate(sorted(CELLS.items()), 1):
        tr, n_bg, L = ex.simulate(bg, p, j, times_for(m), np.random.RandomState(ex.SEED + 97 * k))
        x = n_bg / ex.N_ROI / (ex.T_SEC / 60)
        q, e, found = participation(tr, L, seed=k)
        print(f"{chr(64 + k)}: cell {r},{c}: background {x:.2f}; {m} events of {p} ROIs, jitter {j} s -> "
              f"share {q:.2f}, events per min {e:.2f}" + ("" if found else " (none found)"))
        cell = GridSpecFromSubplotSpec(2, 1, gs[r, c], height_ratios=[1.7, 1], hspace=0.55)
        raster = fig.add_subplot(cell[0])
        lag = fig.add_subplot(cell[1])
        for i, v in enumerate(tr):
            raster.vlines(v * mjc.DT, i + 0.6, i + 1.4, color="k", lw=0.9)
        raster.set(xlim=(0, ex.T_SEC), ylim=(0.2, ex.N_ROI + 0.8), yticks=[1, 20, 40])
        raster.set_xticks([0, 30, 60], ["0s", "30s", "1m"])
        raster.set_ylabel(f"ROI ({ex.N_ROI})")
        # the correlogram: two-sided, because pairs are unordered
        obs, exp = (np.asarray(v, float)[:LAG_SHOWN + 1] for v in mjc.pairs(tr, L, LAG_SHOWN))
        # pairs() counts each pair once at lag k > 0 and halves lag 0. Mirrored, every signed lag
        # counts ordered ROI pairs (the usual cross-correlogram), so lag 0 is doubled back.
        obs[0] *= 2
        exp[0] *= 2
        o2, e2 = (np.concatenate([v[LAG_SHOWN:0:-1], v]) for v in (obs, exp))
        edges = (np.arange(2 * LAG_SHOWN + 2) - LAG_SHOWN - 0.5) * mjc.DT
        lag.stairs(o2, edges, baseline=0, fill=True, color="k")
        lag.stairs(e2, edges, baseline=None, color="#999", lw=1.0, ls="--", zorder=3)
        lag.set(xlim=(edges[0], edges[-1]), ylim=(0, max(o2.max(), e2.max(), 1) * 1.1))
        lag.set_xticks([-3, 0, 3], ["−3", "0", "3"])
        lag.set_ylabel("event pairs\nper 0.1 s bin")
        lag.set_xlabel("interval between events in two ROIs (s)")
        for a in (raster, lag):
            a.spines[["top", "right"]].set_visible(False)
        ax = raster
        # the raster's number sits outside its plot area, never on the marks; its points carry it too
        ax.text(-0.2, 1.02, chr(64 + k), transform=ax.transAxes, fontsize=14, fontweight="bold",
                ha="left", va="bottom")
        pts.append((k, x, q, e))
    ymax = max([6.0, max(e for *_, e in pts) * 1.15] + [r[4][1] * 1.05 for r in rows])
    bot.set_ylim(-0.03 * ymax, ymax)
    for k, x, q, e in pts:
        for a, y, ms, fs in ((top, q, 14, 9), (bot, e, 11, 7.5)):
            a.plot(x, y, "o", mfc="white", mec="k", mew=1.2, ms=ms, zorder=5, clip_on=False)
            a.annotate(chr(64 + k), (x, y), ha="center", va="center", fontsize=fs,
                       fontweight="bold", zorder=6, annotation_clip=False)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


PAGE_SLIDES = ("ABC", "DEF", "GHI")   # a grid row per slide
LETTERS = "ABCDEFGHI"                  # reading order; the centre plot is E


def correlogram_counts(trains, L):
    """(observed, chance, bin edges in s) of the mirrored correlogram: every signed lag counts
    ordered ROI pairs, so ``pairs()``'s halved lag 0 is doubled back."""
    import measure_jitter_correlogram as mjc

    obs, exp = (np.asarray(v, float)[:LAG_SHOWN + 1] for v in mjc.pairs(trains, L, LAG_SHOWN))
    obs[0] *= 2
    exp[0] *= 2
    o2, e2 = (np.concatenate([v[LAG_SHOWN:0:-1], v]) for v in (obs, exp))
    edges = (np.arange(2 * LAG_SHOWN + 2) - LAG_SHOWN - 0.5) * mjc.DT
    return o2, e2, edges


OVERLAY = "#e07b00"    # a second correlogram drawn over the first (Figure 5's twin and recording)


def correlogram(ax, trains, L, ymax=None, overlay=None):
    """Intervals between events in two different ROIs per 0.1 s bin to ±3 s (black), and what
    each ROI's event count alone predicts (dashed). ``overlay``: another correlogram's observed
    counts, drawn over this one as a line (the redesign of Figure 5, 2026-12-09); ``ymax`` sets a
    y scale shared with it."""
    o2, e2, edges = correlogram_counts(trains, L)
    ax.stairs(o2, edges, baseline=0, fill=True, color="k")
    ax.stairs(e2, edges, baseline=None, color="#999", lw=1.0, ls="--", zorder=3)
    if overlay is not None:
        ax.stairs(overlay, edges, baseline=None, color=OVERLAY, lw=1.3, zorder=4)
    top = ymax if ymax is not None else max(o2.max(), e2.max(), 1) * 1.1
    ax.set(xlim=(edges[0], edges[-1]), ylim=(0, top))
    ax.set_xticks([-3, 0, 3], ["−3s", "0", "3s"])
    ax.yaxis.set_major_locator(__import__("matplotlib").ticker.MaxNLocator(2, integer=True))
    ax.set_ylabel("event pairs\nper 0.1 s")


def page_grid(cells, grey, marks, nudge=None, col_labels=None, row_labels=None, planted=None,
              roi_labels=None):
    """The grid at the journal page's width (``page_style``), shared by the simulated and the
    real figure. ``cells``: {(row, col): (shown trains, seconds shown, all trains, L)};
    ``grey``: [(background, share, events per min)] for the centre; ``marks``: {(row, col):
    (background, share, events per min)}; ``nudge(ax, marks, i, ms)`` keeps circles apart.

    The redesign of 2026-12-09 (Tony: *"Run the full redesign"*, keeping his rule that a figure
    carries no text but axis labels) says what the rows and columns are where a reader looks:
    ``col_labels`` are the top row's x-axis labels, drawn above it, and ``row_labels`` go in the
    left column's y-axis labels. ``planted``: {(row, col): (share, events per min)}, drawn in the
    centre as a small + joined to its lettered circle by a line, so what the estimate reads can be
    seen against what was planted. ``roi_labels``: {(row, col): y label} for a raster, in place
    of "ROI"."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patheffects as patheffects
    import matplotlib.transforms as mtransforms

    import measure_jitter_correlogram as mjc
    import page_style as ps

    ps.setup()
    fig = plt.figure(figsize=(ps.PAGE_W, 9.4), layout="constrained")
    fig.get_layout_engine().set(h_pad=0.05, w_pad=0.03, hspace=0.08, wspace=0.06)
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1.3, 1], width_ratios=[1, 1.3, 1])
    for (row, col), (shown, sec, trains, L) in sorted(cells.items()):
        letter = LETTERS[3 * row + col]
        sub = gs[row, col].subgridspec(2, 1, height_ratios=[1.5, 1], hspace=0.05)
        raster, lag = sub.subplots()
        lag.set_box_aspect(0.75)        # narrower than the raster, centred under it
        for i, v in enumerate(shown):
            raster.vlines(v * mjc.DT, i + 0.6, i + 1.4, color="k", lw=0.6)
        raster.set(xlim=(0, sec), ylim=(0.2, len(shown) + 0.8), yticks=[1, len(shown)])
        raster.set_xticks([0, sec / 2, sec], ["0s", f"{sec / 2:.0f}s", "1m"])
        ylab = (roi_labels or {}).get((row, col), "ROI")
        if row_labels and col == 0:
            ylab = f"{row_labels[row]}\n{ylab}"
        raster.set_ylabel(ylab)
        # every raster names its time axis (murderboard 2026-12-09, round 4, role 10); the
        # column title, an axis label too, moves to an empty axis on top
        raster.set_xlabel("time")
        if col_labels and row == 0:
            top = raster.secondary_xaxis("top")
            top.set_xticks([])
            top.spines["top"].set_visible(False)
            top.set_xlabel(col_labels[col])
        correlogram(lag, trains, L)
        lag.set_xlabel("lag between ROIs")
        ps.letter(raster, letter, x=-0.22, y=1.17)   # clear of a one-line y label (round 6, role 10)
        ps.tag(letter, raster, lag)
    top, bot = gs[1, 1].subgridspec(2, 1, height_ratios=[1.2, 1], hspace=0.05).subplots(
        sharex=True)
    for b, q, e in grey:
        top.plot(b, q, "o", color="#b5b5b5", ms=4.5, mec="white", mew=0.4, zorder=2)
        bot.plot(b, e, "o", color="#b5b5b5", ms=4.5, mec="white", mew=0.4, zorder=2)
    top.set_xscale("log")
    # headroom so a lettered circle at 0 or 1 clears the axes (murderboard 2026-12-09)
    top.set(xlim=(0.1, 10), ylim=(-0.14, 1.14), yticks=[0, 0.5, 1])
    top.set_ylabel("share of ROIs")
    bot.set_xticks([0.1, 1, 10], ["0.1", "1", "10"])
    bot.set_xticks([], minor=True)
    bot.set_xlabel("background (events\nper min per ROI)")
    bot.set_ylabel("coordinated\nevents per min")
    ymax = max([6.0] + [m[2] * 1.15 for m in marks.values()] + [g[2] * 1.05 for g in grey]
               + [p[1] * 1.15 for p in (planted or {}).values()])
    bot.set_ylim(-0.14 * ymax, ymax * 1.08)
    ps.letter(top, "E", x=-0.3, y=1.06)
    ps.tag("E", top, bot)
    ms = 14
    keys = sorted(marks)
    pts = [(LETTERS[3 * r + c], *marks[(r, c)]) for r, c in keys]
    for ax, i in ((top, 2), (bot, 3)):
        pins = [(j, marks[key][0], planted[key][i - 2]) for j, key in enumerate(keys)
                if key in (planted or {})]
        offs = nudge(ax, pts, i, ms, pins) if nudge else [(0, 0)] * len(pts)
        # A planted + and its line sit at their true values; only the circles are pushed aside,
        # and a pushed circle gets a thin leader back to its true value (murderboard 2026-12-09,
        # round 6, roles 3, 4, 8, 10: a + that moved with its circle drew I's planted 0 below 0).
        for key in keys:
            if key not in (planted or {}):
                continue
            x, my = marks[key][0], marks[key][i - 1]
            py = planted[key][i - 2]
            ax.plot([x, x], [py, my], color="k", lw=0.8, zorder=3, clip_on=False)
            # the + is drawn over every circle, so no + can hide under another minute's circle
            # (round 3: F's + lay under I's); dark gray, so a + crossing a circle does not read
            # as part of its letter (round 4, role 10: "I" read as a dagger)
            # lab revision 2026-12-11: the planted + was hard to see; larger and darker
            ax.plot(x, py, "+", color="#333", ms=12, mew=2.0, zorder=7, clip_on=False)
        for p, (dx, dy) in zip(pts, offs):
            if np.hypot(dx, dy) > 2:
                ax.annotate("", xy=(p[1], p[i]), xytext=(dx, dy), textcoords="offset points",
                            arrowprops=dict(arrowstyle="-", lw=0.6, color="k", shrinkA=ms / 2,
                                            shrinkB=0), zorder=4, annotation_clip=False)
        for p, (dx, dy) in zip(pts, offs):
            at = mtransforms.offset_copy(ax.transData, fig=fig, x=dx, y=dy, units="points")
            ax.plot(p[1], p[i], "o", mfc="white", mec="k", mew=1.0, ms=ms, zorder=5,
                    clip_on=False, transform=at)
            # the letter sits over the +, haloed in white, so a + crossing a circle never
            # strikes through its letter
            ax.text(p[1], p[i], p[0], ha="center", va="center", fontweight="bold", zorder=8,
                    clip_on=False, transform=at,
                    path_effects=[patheffects.withStroke(linewidth=2.5, foreground="white")])
    return fig


def page_figure():
    """The simulated grid at page width; the centre's grey points are every recording and stream
    of the default dataset, measured the way the real grid measures them."""
    import make_participation_grid_real as pgr

    try:
        grey = [(r["bg"], r["q"], r["e"]) for r in pgr.survey()]
    except SystemExit as stop:
        print(f"recordings not drawn: {stop}", file=sys.stderr)
        grey = []
    cells, marks, planted = {}, {}, {}
    for k, ((r, c), (bg, m, p, j)) in enumerate(sorted(CELLS.items()), 1):
        tr, n_bg, L = ex.simulate(bg, p, j, times_for(m), np.random.RandomState(ex.SEED + 97 * k))
        q, e, found = participation(tr, L, seed=k)
        x = n_bg / ex.N_ROI / (ex.T_SEC / 60)
        print(f"{LETTERS[3 * r + c]}: background {x:.2f}; {m} events of {p} ROIs, jitter {j} s "
              f"-> share {q:.2f}, events per min {e:.2f}" + ("" if found else " (none found)"),
              file=sys.stderr)
        cells[(r, c)] = (tr, ex.T_SEC, tr, L)
        marks[(r, c)] = (x, q, e)
        planted[(r, c)] = (p / ex.N_ROI if m else 0.0, m / (ex.T_SEC / 60))
    print(f"centre: {len(grey)} recordings and streams, "
          f"{sum(1 for g in grey if g[1] == 0)} with none found", file=sys.stderr)
    return page_grid(cells, grey, marks, nudge=pgr.nudges, col_labels=SIM_COLS,
                     row_labels=SIM_ROWS, planted=planted)


# What the rows and columns hold, as axis labels (the redesign, 2026-12-09)
SIM_COLS = ("background 0.2\nper min per ROI", "background 1\nper min per ROI",
            "background 5\nper min per ROI")
SIM_ROWS = ("1 coordinated\nevent, 40 ROIs", "3 coordinated\nevents, 14 ROIs", "none planted")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="directory (default: the darkroom folder)")
    a = ap.parse_args(argv)
    from naming import artifact_name

    if a.out is None:
        from bugarach import paths
        a.out = paths.darkroom() / "2026-12-01-lag-explainer"
    path = a.out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="png",
                                       topic="participation-position-grid", date="20261204")
    draw(path)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

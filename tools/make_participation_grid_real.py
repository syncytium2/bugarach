#!/usr/bin/env python3
"""The participation grid with real recordings in place of the simulated rasters.

    BUGARACH_ACK_CONTAMINATION='<why>' python tools/make_participation_grid_real.py [--out DIR]
    ... [--survey]   (print every recording's numbers and stop)

Same layout as ``make_participation_grid.py``: participation (share of ROIs joining each
coordinated event) and coordinated events per minute against background in the centre, a raster
with its correlogram in each of the eight places around it. Here each place holds a real
recording and stream of the default dataset (baseline window only), chosen by rule:

* **Columns** split the recordings into thirds by background (events per min per ROI, log scale).
* **Rows**, within a column: the highest participation, the one nearest the column's median, and
  the lowest (no estimate counts as lowest). The centre place is the figure.
* No slice appears twice.

Background is each ROI's event rate minus the coordinated share the estimator assigns it,
``rate − λk/N``. Participation and events per minute are ``measure_coordination_rates``' fixed-k
estimate over the whole baseline window (1 s bins, 20 shift surrogates), as in the simulated grid.
The correlogram counts every interval between events in two different ROIs over the whole
window. The raster shows **60 s** of it: the minute centred on the 1 s bin holding the most
events, the same rule in every place, so the strongest moment of each recording is the one shown.

**Embargoed data** (Tony, 2026-12-04: the blanking and detection are being revised, and these
examples will be redrawn). The figure goes to the darkroom only. No number from it belongs in
the repo, which is public. Nothing is compared between groups: every recording is the same grey.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

import make_participation_grid as pg
import measure_coordination_rates as mcr
import measure_jitter_correlogram as mjc

SHOW_SEC = 60.0
STREAMS = ("fast", "slow", "combined")


PAD_S = max(max(mcr.WINDOWS), mjc.MAX_LAG * mjc.DT)    # s: 10, the correlogram's widest lag


def survey(folder=None, skipped=None):
    """Every recording × stream of ``folder`` (default: the default dataset), baseline only.
    ``skipped``: a list to collect ``(slice_id, reason)`` for a recording whose window is not
    inside its baseline, instead of stopping; without it, such a recording stops the survey."""
    from bugarach import dataset
    from bugarach.assess_folder import generation_window
    from bugarach.imaging import for_measurement, imaged_seconds
    from bugarach.io import load_folder

    out = []
    for sl in load_folder(folder if folder is not None else dataset.default()):
        # Gaps (blanked windows included) spliced out and padded by the widest counting window,
        # as the production route reads a recording (``measure_coordination_rates._real``;
        # ADR 2026-12-06-da74), so no count or shuffled copy spans time not imaged and a rate is
        # per imaged second (murderboard 2026-12-09, round 3, role 7).
        # the pad is the wider of the two tools' windows, so the correlogram's baseline lags
        # (5 to 10 s) never span a gap either (murderboard 2026-12-09, round 4, role 7)
        sl, sp = for_measurement(sl, pad_sec=PAD_S)
        (lo, hi), _ = generation_window(sl)
        label = next((r.name for r in sl.regions if r.start_sec <= lo and hi <= r.end_sec), "")
        if label.lower() != "baseline":
            if skipped is None:
                raise SystemExit(f"{sl.slice_id}: the window is not inside the baseline")
            skipped.append((sl.slice_id, "the measuring window is not inside the baseline"))
            continue
        L = int(round((hi - lo) / mcr.DT))
        for s in STREAMS:
            st = sl.streams[s]
            tr = [np.minimum(mcr._frames(v, lo, hi), L - 1) for v in (st.t50rise or st.locs)]
            N = len(tr)
            q, e, found = pg.participation(tr, L)
            T = imaged_seconds(sp, lo, hi)
            rate = sum(map(len, tr)) / N / (T / 60)                 # events per min per ROI
            bg = max(rate - (e * q if found else 0.0), 1e-3)        # λk/N per min = e·q
            out.append(dict(slice=sl.slice_id, stream=s, N=N, T=T, trains=tr, L=L,
                            bg=bg, q=q, e=e, found=found))
    return out


def choose(recs):
    """(grid row, grid column) -> record, by the rule in the docstring."""
    order = sorted(recs, key=lambda r: r["bg"])
    thirds = np.array_split(np.arange(len(order)), 3)
    used, picks = set(), {}
    for c, idx in enumerate(thirds):
        col = [order[i] for i in idx]
        med = np.median([r["q"] for r in col])
        wants = {0: lambda r: -r["q"], 1: lambda r: abs(r["q"] - med),
                 2: lambda r: (r["found"], r["q"])}
        for row in (0, 2, 1):
            if (row, c) == (1, 1):
                continue
            for r in sorted(col, key=wants[row]):
                if r["slice"] not in used:
                    picks[(row, c)] = r
                    used.add(r["slice"])
                    break
    return picks


def excerpt(tr, L):
    """Frames of the 60 s centred on the 1 s bin holding the most events, shifted to start at 0."""
    wf = int(round(1.0 / mcr.DT))
    allf = np.concatenate(tr)
    peak = (np.bincount(allf // wf).argmax() + 0.5) * wf
    n = int(round(SHOW_SEC / mcr.DT))
    a = int(np.clip(peak - n / 2, 0, max(L - n, 0)))
    return [t[(t >= a) & (t < a + n)] - a for t in tr], a * mcr.DT


GAP_PT = 3.0   # clear space between two circles, and between a circle and another's +


def nudges(ax, marks, i, ms, fixed=()):
    """Offsets in points that keep two lettered circles from covering each other.

    Any two circles closer than one diameter plus ``GAP_PT`` are pushed apart along the line
    between them, each by half the shortfall, so a letter can sit up to about half a circle from
    its true place (Tony, 2026-12-04: "nudge C and E apart for clarity"). Repeated until no two
    overlap, since pushing one pair apart can close another (murderboard 2026-12-09, round 3).
    The gap was 1 pt until round 5 (role 10: circles still read as touching). ``fixed``:
    [(owner, x, y)] in data units, a planted + that stays at its true value; any circle but its
    owner's is pushed off it (round 5, role 10: F's + sat on I's circle in Figure 3 E). Until
    round 6 the + moved with its owner's circle, which drew I's planted 0 below zero (roles 3, 4,
    8, 10). No circle is pushed below the zero line, or below where its own value puts it."""
    fig = ax.figure
    fig.canvas.draw()
    per_pt = fig.dpi / 72
    xy = ax.transData.transform([(m[1], m[i]) for m in marks]) / per_pt   # points
    pins = [(o, ax.transData.transform((x, y)) / per_pt) for o, x, y in fixed]
    y0 = ax.transData.transform((1, 0))[1] / per_pt if ax.get_yscale() == "linear" else -np.inf
    floor = np.minimum(xy[:, 1], y0 + ms / 2)            # lowest a circle's centre may go
    off = np.zeros_like(xy)
    for _ in range(400):
        moved = False
        for a in range(len(xy)):
            for b in range(a + 1, len(xy)):
                d = (xy[b] + off[b]) - (xy[a] + off[a])
                dist = float(np.hypot(*d))
                if dist < ms + GAP_PT:
                    u = d / dist if dist > 0 else np.array([1.0, 0.0])
                    push = (ms + GAP_PT - dist) / 2 + 0.25
                    off[a] -= u * push
                    off[b] += u * push
                    moved = True
            for owner, p in pins:
                if owner == a:
                    continue
                d = (xy[a] + off[a]) - p                  # a + stays at its true value
                dist = float(np.hypot(*d))
                if dist < ms / 2 + 5.0:
                    u = d / dist if dist > 0 else np.array([0.0, 1.0])
                    off[a] += u * (ms / 2 + 5.0 - dist + 0.25)
                    moved = True
        low = xy[:, 1] + off[:, 1] < floor - 1e-6
        if low.any():
            off[low, 1] = floor[low] - xy[low, 1]
            moved = True
        if not moved:
            break
    return [tuple(o) for o in off]


def draw(path: Path, recs, picks, name):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.transforms as mtransforms
    from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec

    import measure_jitter_correlogram as mjc

    plt.rcParams["font.size"] = 8.5
    fig = plt.figure(figsize=(11, 13))
    gs = GridSpec(3, 3, figure=fig, hspace=0.3, wspace=0.38)
    inner = GridSpecFromSubplotSpec(2, 1, gs[1, 1], height_ratios=[2, 1], hspace=0.12)
    top = fig.add_subplot(inner[0])
    bot = fig.add_subplot(inner[1], sharex=top)
    for r in recs:
        top.plot(r["bg"], r["q"], "o", color="#b5b5b5", ms=5, mec="white", mew=0.4, zorder=2)
        bot.plot(r["bg"], r["e"], "o", color="#b5b5b5", ms=5, mec="white", mew=0.4, zorder=2)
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
    ymax = max([1.0] + [r["e"] * 1.1 for r in recs])
    bot.set_ylim(-0.03 * ymax, ymax)
    print(f"dataset: {name}; {len(recs)} points, "
          f"{sum(not r['found'] for r in recs)} with no coordination found (drawn at 0)")
    lag_n = pg.LAG_SHOWN
    marks = []
    for k, ((row, c), r) in enumerate(sorted(picks.items()), 1):
        shown, t0 = excerpt(r["trains"], r["L"])
        print(f"{chr(64 + k)}: cell {row},{c}: {r['slice']} {r['stream']}, {r['N']} ROIs, "
              f"{r['T'] / 60:.1f} min; background {r['bg']:.2f}, share {r['q']:.2f}, "
              f"events per min {r['e']:.2f}; raster from {t0:.0f} s")
        cell = GridSpecFromSubplotSpec(2, 1, gs[row, c], height_ratios=[1.7, 1], hspace=0.55)
        raster = fig.add_subplot(cell[0])
        lag = fig.add_subplot(cell[1])
        for i, v in enumerate(shown):
            raster.vlines(v * mjc.DT, i + 0.6, i + 1.4, color="k", lw=0.9)
        raster.set(xlim=(0, SHOW_SEC), ylim=(0.2, r["N"] + 0.8), yticks=[1, r["N"]])
        raster.set_xticks([0, 30, 60], ["0s", "30s", "1m"])
        raster.set_ylabel(f"ROI ({r['N']})")
        obs, exp = (np.asarray(v, float)[:lag_n + 1] for v in mjc.pairs(r["trains"], r["L"], lag_n))
        obs[0] *= 2     # ordered pairs at every signed lag; see make_participation_grid
        exp[0] *= 2
        o2, e2 = (np.concatenate([v[lag_n:0:-1], v]) for v in (obs, exp))
        edges = (np.arange(2 * lag_n + 2) - lag_n - 0.5) * mjc.DT
        lag.stairs(o2, edges, baseline=0, fill=True, color="k")
        lag.stairs(e2, edges, baseline=None, color="#999", lw=1.0, ls="--", zorder=3)
        lag.set(xlim=(edges[0], edges[-1]), ylim=(0, max(o2.max(), e2.max(), 1) * 1.1))
        lag.set_xticks([-3, 0, 3], ["−3", "0", "3"])
        lag.set_ylabel("event pairs\nper 0.1 s bin")
        lag.set_xlabel("interval between events in two ROIs (s)")
        for a in (raster, lag):
            a.spines[["top", "right"]].set_visible(False)
        raster.text(-0.2, 1.02, chr(64 + k), transform=raster.transAxes, fontsize=14,
                    fontweight="bold", ha="left", va="bottom")
        marks.append((chr(64 + k), r["bg"], r["q"], r["e"]))
    for a, i, ms, fs in ((top, 2, 14, 9), (bot, 3, 11, 7.5)):
        for letter, x, y, (dx, dy) in zip([m[0] for m in marks], [m[1] for m in marks],
                                          [m[i] for m in marks], nudges(a, marks, i, ms)):
            at = mtransforms.offset_copy(a.transData, fig=fig, x=dx, y=dy, units="points")
            a.plot(x, y, "o", mfc="white", mec="k", mew=1.2, ms=ms, zorder=5, clip_on=False,
                   transform=at)
            a.text(x, y, letter, ha="center", va="center", fontsize=fs, fontweight="bold",
                   zorder=6, clip_on=False, transform=at)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


PAGE_SLIDES = pg.PAGE_SLIDES


def page_figure():
    """The real grid at page width, laid out by ``make_participation_grid.page_grid``. The
    numbers it prints are embargoed: they go to the terminal, never into the repo."""
    import sys

    recs = survey()
    picks = choose(recs)
    cells, marks = {}, {}
    for (row, c), r in sorted(picks.items()):
        shown, t0 = excerpt(r["trains"], r["L"])
        cells[(row, c)] = (shown, SHOW_SEC, r["trains"], r["L"])
        marks[(row, c)] = (r["bg"], r["q"], r["e"])
        print(f"{pg.LETTERS[3 * row + c]}: {r['slice']} {r['stream']}, {r['N']} ROIs, "
              f"{r['T'] / 60:.1f} min; background {r['bg']:.2f}, share {r['q']:.2f}, events per "
              f"min {r['e']:.2f}; raster from {t0:.0f} s", file=sys.stderr)
    labels = {rc: f"ROI, {r['stream']}" for rc, r in picks.items()}
    return pg.page_grid(cells, [(r["bg"], r["q"], r["e"]) for r in recs], marks, nudge=nudges,
                        col_labels=REAL_COLS, row_labels=REAL_ROWS, roi_labels=labels)


# The rule that picked each place, as axis labels (the redesign, 2026-12-09)
REAL_COLS = ("background:\nlowest third", "background:\nmiddle third",
             "background:\nhighest third")
REAL_ROWS = ("highest share", "share nearest\nthe median", "lowest share")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="directory (default: the darkroom folder)")
    ap.add_argument("--survey", action="store_true", help="print every recording and stop")
    a = ap.parse_args(argv)
    from bugarach import dataset
    from naming import artifact_name

    name = dataset.stamp()["name"]
    recs = survey()
    if a.survey:
        for r in sorted(recs, key=lambda r: r["bg"]):
            print(f"{r['slice']:>14} {r['stream']:>8} N {r['N']:3d} T {r['T'] / 60:5.1f} min  "
                  f"bg {r['bg']:6.2f}  share {r['q']:.2f}  ev/min {r['e']:6.2f}"
                  + ("" if r["found"] else "  (none found)"))
        return 0
    if a.out is None:
        from bugarach import paths
        a.out = paths.darkroom() / "2026-12-01-lag-explainer"
    path = a.out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="png",
                                       topic="participation-grid-real", date="20261204")
    draw(path, recs, choose(recs), name)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

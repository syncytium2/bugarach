#!/usr/bin/env python3
"""Participation against background in the middle of a 3 x 3 grid, with a raster in each place.

    python tools/make_participation_grid.py [--out DIR]

The position grid (``make_lag_position_grid.py``) redrawn on the axis Tony chose on 2026-12-02:
**participation**, the share of ROIs joining each coordinated event, with **coordinated events
per minute** under it on the same background axis. Both come from the factorial cumulants of the
population count in 1 s windows, minus shift surrogates (``measure_coordination_rates``, fixed-k
model; Kuhn et al. 2003, Staude et al. 2010). Independent onsets add nothing to those cumulants,
so neither quantity moves with background by construction, and the ratio's ceiling is gone.

Centre: every slice and stream of the default dataset (4x, baseline only) in grey. Around it:
eight simulated 60 s rasters of 40 ROIs, numbered 1 to 8 in reading order, the same number on
their points in both panels. Columns are background 0.2, 1 and 5 onsets per min per ROI; the top
row has one event per minute joined by all 40 ROIs, the middle row three events per minute joined
by 14, the bottom row none. The points are measured from exactly the onsets drawn.

Where the estimator finds no excess pairs or triples it returns no number. Those points are drawn
at 0 in both panels: no coordinated events found. Simulation only for the rasters; nothing is
validated (FOUNDATIONS §0), and nothing is compared between groups: every recording is the same grey.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

import make_lag_axis_candidates as cand
import make_lag_explainer as ex
import measure_coordination_rates as mcr

WINDOW_SEC = 1.0
N_SURR = 20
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

    rows, name = cand.recordings(lambda tr, L: participation(tr, L))
    plt.rcParams["font.size"] = 8.5
    fig = plt.figure(figsize=(11, 11))
    gs = GridSpec(3, 3, figure=fig, hspace=0.35, wspace=0.35)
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
    bot.set_xlabel("background: onsets per min per ROI (log scale)")
    bot.set_ylabel("coordinated\nevents per min")
    for a in (top, bot):
        a.spines[["top", "right"]].set_visible(False)
    print(f"dataset: {name}; {len(rows)} points, {none} with no coordination found (drawn at 0)")
    pts = []
    for k, ((r, c), (bg, m, p, j)) in enumerate(sorted(CELLS.items()), 1):
        tr, n_bg, L = ex.simulate(bg, p, j, times_for(m), np.random.RandomState(ex.SEED + 97 * k))
        x = n_bg / ex.N_ROI / (ex.T_SEC / 60)
        q, e, found = participation(tr, L, seed=k)
        print(f"{k}: cell {r},{c}: background {x:.2f}; {m} events of {p} ROIs, jitter {j} s -> "
              f"share {q:.2f}, events per min {e:.2f}" + ("" if found else " (none found)"))
        ax = fig.add_subplot(gs[r, c])
        for i, v in enumerate(tr):
            ax.vlines(v * mjc.DT, i + 0.6, i + 1.4, color="k", lw=0.9)
        ax.set(xlim=(0, ex.T_SEC), ylim=(0.2, ex.N_ROI + 0.8), yticks=[1, 20, 40])
        ax.set_xticks([0, 30, 60], ["0s", "30s", "1m"])
        ax.set_ylabel(f"ROI ({ex.N_ROI})")
        if r == 2:
            ax.set_xlabel("time")
        ax.spines[["top", "right"]].set_visible(False)
        # the raster's number sits outside its plot area, never on the marks; its points carry it too
        ax.text(-0.2, 1.02, str(k), transform=ax.transAxes, fontsize=14, fontweight="bold",
                ha="left", va="bottom")
        pts.append((k, x, q, e))
    ymax = max(6.0, max(e for *_, e in pts) * 1.15,
               max(r[4][1] for r in rows) * 1.05)
    bot.set_ylim(-0.03 * ymax, ymax)
    for k, x, q, e in pts:
        for a, y, ms, fs in ((top, q, 14, 9), (bot, e, 11, 7.5)):
            a.plot(x, y, "o", mfc="white", mec="k", mew=1.2, ms=ms, zorder=5, clip_on=False)
            a.annotate(str(k), (x, y), ha="center", va="center", fontsize=fs,
                       fontweight="bold", zorder=6, annotation_clip=False)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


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
                                       topic="participation-position-grid", date="20261202")
    draw(path)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

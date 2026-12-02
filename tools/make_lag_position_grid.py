#!/usr/bin/env python3
"""The background-against-excess graph in the middle of a 3 x 3 grid, with a raster in each place.

    python tools/make_lag_position_grid.py [--out DIR]

Centre: every slice and stream of the default dataset (4x, baseline only), in grey, on the axes of
``2026-12-01-revised-study-baseline/background_vs_excess.py``, with the ceiling ``30 / background``
(per minute) as a grey curve. Around it: eight simulated 60 s rasters of 40 ROIs, each placed where
its own point lands, numbered 1 to 8 in reading order, the same number on its point. Columns are low, middle and high
background; rows are strong coordination, some, and none. At a high background the ceiling keeps
even the strongest raster, every ROI in every event, low on the graph (Tony, 2026-12-02: *"top
right would be roughly middle"*).

Each raster's settings are found by search: for its background, the event count, members, jitter
and seed whose point lands closest to its target. The points are measured from exactly the onsets
drawn, with ``measure_jitter_correlogram.pairs``. No text but axis labels, like the lag explainer.
Nothing is compared between groups: every recording is the same grey.
"""
from __future__ import annotations

import argparse
import itertools
from pathlib import Path

import numpy as np

import make_lag_axis_candidates as cand
import make_lag_explainer as ex

# (grid row, grid column): background per min per ROI, target excess, search space
# search: (event counts, member counts, jitter SDs in s)
TOP = (8, 14, 20, 26, 32, 40)
CELLS = {
    (0, 0): (0.2, 30.0, ((1,), TOP, (0.131,))),
    # many members, spread wider than the 0.2 s summed: an event the statistic half-sees
    (1, 0): (0.2, 12.0, ((1,), TOP, (0.4, 0.7, 1.0))),
    (2, 0): (0.2, 0.0, ((0,), (0,), (0.0,))),
    (0, 1): (1.0, 24.0, ((1, 2, 3), TOP, (0.131, 0.0))),
    (2, 1): (1.0, 0.0, ((0,), (0,), (0.0,))),
    (0, 2): (5.0, 99.0, ((2, 3, 4, 5, 6, 8), (40,), (0.0,))),   # as high as it can go
    (1, 2): (5.0, 2.0, ((1, 2, 3), TOP, (0.131,))),
    (2, 2): (5.0, 0.0, ((0,), (0,), (0.0,))),
}
SEEDS = range(12)


def times_for(m):
    return tuple(float(t) for t in (np.arange(m) + 0.5) * ex.T_SEC / max(m, 1) + 1.3)


def best(bg, target, space):
    out = None
    for m, p, j, s in itertools.product(*space, SEEDS):
        if (m == 0) != (p == 0):
            continue
        tr, n_bg, L = ex.simulate(bg, p, j, times_for(m), np.random.RandomState(ex.SEED + 97 * s))
        y = cand.measures(tr, L)[0]
        x = n_bg / ex.N_ROI / (ex.T_SEC / 60)
        score = abs(y - target) + 3 * abs(np.log(max(x, 1e-3) / bg))
        if out is None or score < out[0]:
            out = (score, tr, x, y, (m, p, j, s))
    return out[1:]


def draw(path: Path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    import measure_jitter_correlogram as mjc

    rows, name = cand.recordings()
    plt.rcParams["font.size"] = 8.5
    fig, axes = plt.subplots(3, 3, figsize=(11, 11))
    mid = axes[1, 1]
    for _, _, _, b, m in rows:
        mid.plot(b, m[0], "o", color="#b5b5b5", ms=5, mec="white", mew=0.4, zorder=2)
    cb = np.geomspace(0.1, 10, 200)
    mid.plot(cb, 30 / cb, color="#999", lw=0.8, ls="--", zorder=1)
    mid.axhline(0, color="#999", lw=0.8, zorder=1)
    mid.set_xscale("log")
    mid.set(xlim=(0.1, 10), ylim=(-3, 42))
    mid.set_xticks([0.1, 0.2, 0.5, 1, 2, 5, 10], ["0.1", "0.2", "0.5", "1", "2", "5", "10"])
    mid.set_xticks([], minor=True)
    mid.set_xlabel("background: onsets per min per ROI (log scale)")
    mid.set_ylabel("excess pairs, lag 0 to 0.2 s\n(observed / chance − 1)")
    mid.spines[["top", "right"]].set_visible(False)
    print(f"dataset: {name}; {len(rows)} points")
    for k, ((r, c), (bg, target, space)) in enumerate(sorted(CELLS.items()), 1):
        tr, x, y, how = best(bg, target, space)
        print(f"{k}: cell {r},{c}: background {x:.2f}, excess {y:.2f} (target {target}); "
              f"events, members, jitter, seed = {how}")
        ax = axes[r, c]
        for i, v in enumerate(tr):
            ax.vlines(v * mjc.DT, i + 0.6, i + 1.4, color="k", lw=0.9)
        ax.set(xlim=(0, ex.T_SEC), ylim=(0.2, ex.N_ROI + 0.8), yticks=[1, 20, 40])
        ax.set_xticks([0, 30, 60], ["0s", "30s", "1m"])
        ax.set_ylabel(f"ROI ({ex.N_ROI})")
        if r == 2:
            ax.set_xlabel("time")
        ax.spines[["top", "right"]].set_visible(False)
        # the raster's number sits outside its plot area, never on the marks; its point carries it too
        ax.text(-0.2, 1.02, str(k), transform=ax.transAxes, fontsize=14, fontweight="bold",
                ha="left", va="bottom")
        mid.plot(x, y, "o", mfc="white", mec="k", mew=1.2, ms=14, zorder=5, clip_on=False)
        mid.annotate(str(k), (x, y), ha="center", va="center", fontsize=9, fontweight="bold",
                     zorder=6, annotation_clip=False)
    fig.tight_layout(h_pad=2.5, w_pad=2.5)
    fig.savefig(path, dpi=150)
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
                                       topic="lag-position-grid", date="20261202")
    draw(path)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

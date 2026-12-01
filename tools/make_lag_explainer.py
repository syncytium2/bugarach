#!/usr/bin/env python3
"""One page: what the lag plot and the background number each read off a raster.

    python tools/make_lag_explainer.py [--out DIR] [--also PATH]

Three simulated 60 s rasters of 40 ROIs, each beside the lag plot measured from exactly the onsets
drawn and the one point it becomes on the background-against-excess axes. Top: independent onsets at a high rate, so the lag plot sits at chance. Middle: almost no
background and one event with no jitter. Bottom: one event at the slow stream's measured values.
No text but the axis labels (Tony, 2026-12-01).

The lag plot is ``measure_jitter_correlogram.pairs`` (observed cross-ROI onset pairs over chance,
minus 1). The shaded first three bins (0, 0.1 and 0.2 s) are the ones the y axis of the
background-against-excess figure sums (``2026-12-01-revised-study-baseline/background_vs_excess.py``).
The background in each raster's label counts the onsets not planted as event members; on real
recordings it is estimated, by subtracting the coordinated share. No recording is read.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import measure_jitter_correlogram as mjc  # noqa: E402

N_ROI, T_SEC, EVENT_SEC, SEED = 40, 60.0, 30.0, 20261201
K = 3            # lag bins summed by the excess-pairs axis: 0, 0.1 and 0.2 s
LAG_SHOWN = 30   # frames: 3 s
# (background onsets per min per ROI, event members, jitter SD in s)
ROWS = (
    (8.0, 0, 0.0),      # near the highest background in the revised study (8.5, combined at 3x)
    (0.2, 20, 0.0),
    # slow stream, 4x, all 14 recordings (2026-12-01-revised-study-stage1): median background
    # 0.65, jitter 0.131 s; members = 0.57 (median peak_count / ROIs, 313 slow events) x 40 ROIs
    (0.65, 23, 0.131),
)


def simulate(bg_per_min, members, jitter, rng):
    """Frame indices per ROI, and how many of them are background."""
    L = int(round(T_SEC / mjc.DT))
    out = [set(rng.randint(0, L, rng.poisson(bg_per_min * T_SEC / 60)).tolist())
           for _ in range(N_ROI)]
    n_bg = sum(map(len, out))
    for roi in rng.permutation(N_ROI)[:members]:
        out[roi].add(int(round((EVENT_SEC + rng.randn() * jitter) / mjc.DT)))
    return [np.array(sorted(v), int) for v in out], n_bg, L


def draw(path: Path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(3, 3, figsize=(14, 8.5), sharex="col",
                             gridspec_kw={"width_ratios": [2.2, 1, 1]})
    for i, (bg, members, jitter) in enumerate(ROWS):
        trains, n_bg, L = simulate(bg, members, jitter, np.random.RandomState(SEED + i))
        obs, exp = (np.asarray(v, float) for v in mjc.pairs(trains, L))
        x = mjc.excess(obs, exp)
        k3 = obs[:K].sum() / exp[:K].sum() - 1
        print(f"row {i + 1}: {sum(map(len, trains))} onsets, {n_bg} background, zero-lag excess "
              f"{x[0]:.2f}, excess 0 to 0.2 s {k3:.2f}, 1 to 3 s mean {x[10:31].mean():.2f}")
        raster, lag, point = axes[i]
        # the third column has one pair of axes for all rows, so the points compare down the page
        point.plot(n_bg / N_ROI / (T_SEC / 60), k3, "o", color="k", ms=8, clip_on=False, zorder=3)
        point.axhline(0, color="#999", lw=0.8, zorder=1)
        point.set_xscale("log")
        point.set(xlim=(0.08, 12), ylim=(-4, 84), yticks=[0, 20, 40, 60, 80])
        point.set_xticks([], minor=True)
        point.set_ylabel("excess onset pairs, lag 0 to 0.2 s\n(observed / chance − 1)")
        for r, v in enumerate(trains):
            raster.vlines(v * mjc.DT, r + 0.6, r + 1.4, color="k", lw=1.3)
        raster.set(xlim=(0, T_SEC), ylim=(0.2, N_ROI + 0.8), yticks=[1, 20, 40])
        raster.set_ylabel(f"ROI ({N_ROI})\nbackground {n_bg / N_ROI / (T_SEC / 60):.2g}\n"
                          "onsets per min per ROI")
        lag.axvspan(-0.05, (K - 0.5) * mjc.DT, color="#e4e4e4", lw=0, zorder=0)
        lag.axhline(0, color="#999", lw=0.8, zorder=1)
        edges = (np.arange(LAG_SHOWN + 2) - 0.5) * mjc.DT
        lag.stairs(x[:LAG_SHOWN + 1], edges, baseline=0, fill=True, color="k")
        lag.set_xlim(edges[0], edges[-1])
        top = max(x[:LAG_SHOWN + 1].max() * 1.08, 20.0)
        lag.set_ylim(-0.05 * top - 1, top)
        lag.set_ylabel("excess onset pairs\n(observed / chance − 1)")
        for ax in axes[i]:
            ax.spines[["top", "right"]].set_visible(False)
    ticks = [0, 15, 30, 45, 60]
    axes[2, 0].set_xticks(ticks, ["0s", "15s", "30s", "45s", "1m"])
    axes[2, 0].set_xlabel("time")
    axes[2, 1].set_xticks([0, 1, 2, 3])
    axes[2, 1].set_xlabel("lag between onsets in two ROIs (s)")
    axes[2, 2].set_xticks([0.1, 0.5, 1, 2, 5, 10], ["0.1", "0.5", "1", "2", "5", "10"])
    axes[2, 2].set_xlabel("background: onsets per min\nper ROI (log scale)")
    fig.align_ylabels()
    fig.tight_layout(h_pad=2.0, w_pad=2.0)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="directory (default: the darkroom folder)")
    ap.add_argument("--also", type=Path, help="a second copy, written to this path")
    a = ap.parse_args(argv)
    from naming import artifact_name

    if a.out is None:
        from bugarach import paths
        a.out = paths.darkroom() / "2026-12-01-lag-explainer"
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="png",
                                       topic="lag-and-background", date="20261201")
    draw(path)
    if a.also:
        shutil.copyfile(path, a.also)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""One page: what the lag plot and the background number each read off a raster.

    python tools/make_lag_explainer.py [--out DIR] [--also PATH]

Four simulated 60 s rasters of 40 ROIs, each beside the lag plot measured from exactly the onsets
drawn and the one point it becomes on the background-against-excess axes. Top: independent onsets at a high rate, so the lag plot sits at chance. Second: almost no
background and one event with no jitter. Third: one event at the slow stream's measured values.
Fourth: the most the statistic can read at the top row's background, every ROI in eight zero-jitter
events. No recording looks like it. No text but the axis labels (Tony, 2026-12-01).

The curve in the third column is the ceiling, ``1 / (20 b dt)`` for a background of b onsets per
second per ROI (30 / b per minute). Chance grows with the square of all onsets, so m events of all
N ROIs at one frame give at most m N^2 / 2 pairs over 2.5 dt N^2 (b T + m)^2 / T, which is largest
at m = b T; N and T cancel. It assumes a constant background and one onset per ROI per event.

The lag plot is ``measure_jitter_correlogram.pairs`` (observed cross-ROI onset pairs over chance,
minus 1). Each lag plot's inset expands ±0.5 s, with diamonds at ±0.2 s: the first three bins (0, 0.1 and 0.2 s) are the ones the y axis of the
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

N_ROI, T_SEC, SEED = 40, 60.0, 20261201
K = 3            # lag bins summed by the excess-pairs axis: 0, 0.1 and 0.2 s
LAG_SHOWN = 30   # frames: 3 s
# (background onsets per min per ROI, event members, jitter SD in s, event times in s)
ROWS = (
    (8.0, 0, 0.0, ()),      # near the highest background in the revised study (8.5, combined at 3x)
    (0.2, 20, 0.0, (30.0,)),
    # slow stream, 4x, all 14 recordings (2026-12-01-revised-study-stage1): median background
    # 0.65, jitter 0.131 s; members = 0.57 (median peak_count / ROIs, 313 slow events) x 40 ROIs
    (0.65, 23, 0.131, (30.0,)),
    # m = b T = 8 events, all ROIs, no jitter: the ceiling. Spaced over 3 s apart, unevenly.
    (8.0, 40, 0.0, (4.0, 9.7, 18.1, 25.4, 31.9, 41.2, 47.3, 55.8)),
)


def simulate(bg_per_min, members, jitter, times, rng):
    """Frame indices per ROI, and how many of them are background."""
    L = int(round(T_SEC / mjc.DT))
    out = [set(rng.randint(0, L, rng.poisson(bg_per_min * T_SEC / 60)).tolist())
           for _ in range(N_ROI)]
    n_bg = sum(map(len, out))
    for t in times:
        for roi in rng.permutation(N_ROI)[:members]:
            out[roi].add(int(round((t + rng.randn() * jitter) / mjc.DT)))
    return [np.array(sorted(v), int) for v in out], n_bg, L


def draw(path: Path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.size"] = 8
    fig, axes = plt.subplots(4, 3, figsize=(8.5, 11), sharex="col",
                             gridspec_kw={"width_ratios": [1.6, 1.4, 1]})
    ceil_b = np.geomspace(0.08, 12, 200)
    for i, (bg, members, jitter, times) in enumerate(ROWS):
        trains, n_bg, L = simulate(bg, members, jitter, times, np.random.RandomState(SEED + i))
        obs, exp = (np.asarray(v, float) for v in mjc.pairs(trains, L))
        x = mjc.excess(obs, exp)
        k3 = obs[:K].sum() / exp[:K].sum() - 1
        print(f"row {i + 1}: {sum(map(len, trains))} onsets, {n_bg} background, zero-lag excess "
              f"{x[0]:.2f}, excess 0 to 0.2 s {k3:.2f}, 1 to 3 s mean {x[10:31].mean():.2f}")
        raster, lag, point = axes[i]
        # the third column has one pair of axes for all rows, so the points compare down the page
        point.plot(n_bg / N_ROI / (T_SEC / 60), k3, "o", color="k", ms=6, clip_on=False, zorder=3)
        point.plot(ceil_b, 60 / (20 * mjc.DT * ceil_b), color="#999", lw=0.8, zorder=1)
        point.axhline(0, color="#999", lw=0.8, zorder=1)
        point.set_xscale("log")
        point.set(xlim=(0.08, 12), ylim=(-4, 84), yticks=[0, 20, 40, 60, 80])
        point.set_xticks([], minor=True)
        point.set_ylabel("excess pairs, lag 0 to 0.2 s\n(observed / chance − 1)")
        for r, v in enumerate(trains):
            raster.vlines(v * mjc.DT, r + 0.6, r + 1.4, color="k", lw=1.0)
        raster.set(xlim=(0, T_SEC), ylim=(0.2, N_ROI + 0.8), yticks=[1, 20, 40])
        raster.set_ylabel(f"ROI ({N_ROI})\nbackground {n_bg / N_ROI / (T_SEC / 60):.2g}\n"
                          "onsets per min per ROI")
        # Two-sided: pairs are unordered, so the measured lags 0..3 s are mirrored about 0.
        two = np.concatenate([x[LAG_SHOWN:0:-1], x[:LAG_SHOWN + 1]])
        edges = (np.arange(2 * LAG_SHOWN + 2) - LAG_SHOWN - 0.5) * mjc.DT
        top = max(two.max() * 1.08, 20.0)
        inset = lag.inset_axes([0.66, 0.42, 0.34, 0.54])  # the peak, time axis expanded
        for ax in (lag, inset):
            ax.axhline(0, color="#999", lw=0.8, zorder=1)
            ax.stairs(two, edges, baseline=0, fill=True, color="k")
            ax.set_ylim(-0.05 * top - 1, top)
        lag.set_xlim(edges[0], edges[-1])
        inset.set_xlim(-0.55, 0.55)
        inset.set_xticks([-0.5, 0, 0.5], ["−0.5", "0", "0.5"])
        inset.set_yticks([])
        inset.tick_params(labelsize=6.5, length=2, pad=3)
        inset.spines[["top", "right", "left"]].set_visible(False)
        # 0.2 s: the last of the three summed bins, marked on the axis
        inset.plot([-0.2, 0.2], [0, 0], "D", color="k", ms=3, clip_on=False, zorder=5, ls="",
                   transform=inset.get_xaxis_transform())
        lag.set_ylabel("excess onset pairs\n(observed / chance − 1)")
        for ax in axes[i]:
            ax.spines[["top", "right"]].set_visible(False)
    ticks = [0, 15, 30, 45, 60]
    axes[3, 0].set_xticks(ticks, ["0s", "15s", "30s", "45s", "1m"])
    axes[3, 0].set_xlabel("time")
    axes[3, 1].set_xticks([-3, 0, 3], ["−3", "0", "3"])
    axes[3, 1].set_xlabel("lag between onsets\nin two ROIs (s)")
    axes[3, 2].set_xticks([0.1, 0.5, 2, 10], ["0.1", "0.5", "2", "10"])
    axes[3, 2].set_xlabel("background: onsets per\nmin per ROI (log scale)")
    fig.align_ylabels()
    fig.tight_layout(h_pad=1.5, w_pad=1.0)
    fig.savefig(path, dpi=150)
    plt.close(fig)


PAGE_SLIDES = ("A", "B", "C", "D")   # a row, one simulated minute, per slide


# What each row plants, as the raster's y-axis label (redesign, 2026-12-09: no text on a figure
# but axis labels, so the row's identity goes where the house rules put identity).
ROW_LABELS = ("none planted", "1 coordinated\nevent, 20 ROIs", "1 coordinated\nevent, 23 ROIs",
              "8 coordinated\nevents, 40 ROIs")


def page_figure():
    """The same four minutes at the journal page's width (``page_style``): 10 pt Arial and up,
    short labels, the rest in the legend. Each row is a panel. Returns the figure."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    import page_style as ps

    ps.setup()
    fig, axes = plt.subplots(4, 3, figsize=(ps.PAGE_W, 9.3), sharex="col", layout="constrained",
                             gridspec_kw={"width_ratios": [1.45, 1.35, 1]})
    fig.get_layout_engine().set(h_pad=0.06, w_pad=0.03, hspace=0.07, wspace=0.03)
    ceil_b = np.geomspace(0.08, 12, 200)
    for i, (bg, members, jitter, times) in enumerate(ROWS):
        trains, n_bg, L = simulate(bg, members, jitter, times, np.random.RandomState(SEED + i))
        obs, exp = (np.asarray(v, float) for v in mjc.pairs(trains, L))
        x = mjc.excess(obs, exp)
        k3 = obs[:K].sum() / exp[:K].sum() - 1
        b = n_bg / N_ROI / (T_SEC / 60)
        print(f"page row {i + 1}: {sum(map(len, trains))} events, {n_bg} background "
              f"({b:.2f} per min per ROI), excess 0 to 0.2 s {k3:.2f}, zero-lag {x[0]:.2f}, "
              f"peak {x.max():.1f}", file=sys.stderr)
        raster, lag, point = axes[i]
        for r, v in enumerate(trains):
            raster.vlines(v * mjc.DT, r + 0.6, r + 1.4, color="k", lw=0.6)
        raster.set(xlim=(0, T_SEC), ylim=(0.2, N_ROI + 0.8), yticks=[1, N_ROI])
        raster.set_ylabel(f"{ROW_LABELS[i]}\nROI")
        two = np.concatenate([x[LAG_SHOWN:0:-1], x[:LAG_SHOWN + 1]])
        edges = (np.arange(2 * LAG_SHOWN + 2) - LAG_SHOWN - 0.5) * mjc.DT
        top = max(two.max() * 1.08, 20.0)
        inset = lag.inset_axes([0.68, 0.4, 0.32, 0.58])
        # murderboard 2026-12-09: framed, on white, so its bars cannot read as a second peak
        inset.set_facecolor("white")
        inset.set_zorder(4)
        for ax in (lag, inset):
            ax.axhline(0, color="#999", lw=0.8, zorder=1)
            ax.stairs(two, edges, baseline=0, fill=True, color="k")
            ax.set_ylim(-0.05 * top - 1, top)
        lag.set_xlim(edges[0], edges[-1])
        lag.set_ylabel("excess\ncoincidence")
        inset.set_xlim(-0.6, 0.6)
        inset.set_xticks([-0.5, 0.5], ["−0.5s", "0.5s"])
        inset.set_yticks([])
        inset.tick_params(length=2, pad=2)
        for sp in inset.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.8)
        inset.plot([-0.2, 0.2], [0, 0], "D", color="k", ms=3.5, clip_on=False, zorder=5, ls="",
                   transform=inset.get_xaxis_transform())
        point.plot(ceil_b, 60 / (20 * mjc.DT * ceil_b), color="#999", lw=1.0, zorder=1)
        # the reachable region shaded, so a point under a curve that has left the axes (B, at a
        # background of 0.12) is visibly inside it (murderboard 2026-12-09, round 2)
        point.fill_between(ceil_b, 0, 60 / (20 * mjc.DT * ceil_b), color="#ececec", lw=0,
                           zorder=0)
        point.axhline(0, color="#999", lw=0.8, zorder=1)
        point.plot(b, k3, "o", color="k", ms=6, clip_on=False, zorder=3)
        point.set_xscale("log")
        point.set(xlim=(0.08, 12), ylim=(-4, 84), yticks=[0, 40, 80])
        point.set_xticks([], minor=True)
        point.set_ylabel("excess coincidence,\nlags 0 to 0.2 s")
        ps.letter(raster, "ABCD"[i], x=-0.2, y=1.0)
        ps.tag("ABCD"[i], raster, lag, point)
    # every row keeps its tick labels: on the review slides a row is read on its own
    axes[3, 0].set_xticks([0, 15, 30, 45, 60], ["0s", "15s", "30s", "45s", "1m"])
    axes[3, 1].set_xticks([-3, 0, 3], ["−3s", "0", "3s"])
    axes[3, 2].set_xticks([0.1, 1, 10], ["0.1", "1", "10"])
    for ax in axes.flat:
        ax.tick_params(labelbottom=True)
    # every row names its axes too: on the review slides a row is read on its own
    # (murderboard 2026-12-09)
    for i in range(4):
        axes[i, 0].set_xlabel("time")
        axes[i, 1].set_xlabel("lag between ROIs")
        axes[i, 2].set_xlabel("background (events\nper min per ROI)")
    fig.align_ylabels()
    return fig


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

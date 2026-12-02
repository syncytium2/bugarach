#!/usr/bin/env python3
"""Three y axes for "how coordinated is it?", against background.

    python tools/make_lag_axis_candidates.py [--out DIR]

Top row: identical planted coordination (one event a minute, 23 of 40 ROIs, jitter 0.131 s, 20 min)
with only the background changed, median and 10th to 90th percentile of 40 simulations, beside the
same background with nothing planted (dashed). A measure of coordination should not move along it.
Bottom row: the four rasters of the lag explainer (numbered) over every slice and stream of the
revised study at 4x, baseline window only. Nothing is compared between groups.

All three read the same pair counts over lags 0, 0.1 and 0.2 s (``measure_jitter_correlogram.pairs``):

* ratio: observed / chance - 1, the axis in use.
* difference: (observed - chance) / ROI pairs / minutes. Extra shared onsets per pair per minute.
* per onset: 2 (observed - chance) / (onsets x (ROIs - 1)). Given an onset in one ROI, the added
  share of the other ROIs with an onset within 0.2 s.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import make_lag_explainer as ex
import measure_coordination_rates as mcr
import measure_jitter_correlogram as mjc

BACKGROUNDS = (0.1, 0.2, 0.5, 1, 2, 5, 10)
SEEDS = 40
SIM_SEC = 1200.0
NAMES = ("excess pairs, lag 0 to 0.2 s\n(observed / chance − 1)",
         "extra shared onsets\nper ROI pair per min (observed − chance)",
         "added share of other ROIs with\nan onset within 0.2 s of an onset")


def measures(trains, L):
    obs, exp = (np.asarray(v, float)[:ex.K].sum() for v in mjc.pairs(trains, L))
    N, n = len(trains), sum(map(len, trains))
    extra = obs - exp
    return (obs / exp - 1, extra / (N * (N - 1) / 2) / (L * mjc.DT / 60),
            2 * extra / (n * (N - 1)))


def sweep(members):
    """(backgrounds, seeds, measures); the event times are the same at every background."""
    out = np.empty((len(BACKGROUNDS), SEEDS, 3))
    L = int(round(SIM_SEC / mjc.DT))
    for i, b in enumerate(BACKGROUNDS):
        for s in range(SEEDS):
            g = np.random.RandomState(1000 * s + i)
            t = [set(g.randint(0, L, g.poisson(b * SIM_SEC / 60)).tolist()) for _ in range(ex.N_ROI)]
            for at in np.arange(30.0, SIM_SEC, 60.0):
                for r in g.permutation(ex.N_ROI)[:members]:
                    t[r].add(int(round((at + g.randn() * 0.131) / mjc.DT)))
            out[i, s] = measures([np.array(sorted(v), int) for v in t], L)
    return out


def recordings(measure=None):
    """One row per slice and stream: (stream, group, slice, background per min, ``measure``'s
    result on that recording's onset frames). ``measure(trains, L)`` defaults to ``measures``."""
    from bugarach import dataset
    from bugarach.assess_folder import generation_window
    from bugarach.io import load_folder

    name = dataset.stamp()["name"]
    p = (ex.REPO / "docs/learned/runs/2026-12-01-revised-study-stage1/4x/rates"
         / "coordination_rates.json")
    rec = json.loads(p.read_text(encoding="utf-8"))
    if rec["dataset"]["name"] != name:
        raise SystemExit(f"the rates record is from {rec['dataset']['name']}")
    bg = {(s, r["slice_id"]): 60 * max(r["rate_hz"] - (r.get("share_hz") or 0.0), 0.0)
          for s, v in rec["streams"].items() for r in v["per_recording"]}
    rows = []
    for sl in load_folder(dataset.default()):
        (lo, hi), _ = generation_window(sl)
        label = next((r.name for r in sl.regions if r.start_sec <= lo and hi <= r.end_sec), "")
        if label.lower() != "baseline":
            raise SystemExit(f"{sl.slice_id}: the window is not inside the baseline")
        for s in ("fast", "slow", "combined"):
            st = sl.streams[s]
            tr = [mcr._frames(v, lo, hi) for v in (st.t50rise or st.locs)]
            rows.append((s, str(sl.meta.get("group_id")).strip().upper(), sl.slice_id,
                         bg[(s, sl.slice_id)],
                         (measure or measures)(tr, int(round((hi - lo) / mcr.DT)))))
    return rows, name


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="directory (default: the darkroom folder)")
    a = ap.parse_args(argv)
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    from bugarach.groups import in_group_order
    from naming import artifact_name

    on, off = sweep(23), sweep(0)
    rows, name = recordings()
    examples = []
    for i, (bg, members, jitter, times) in enumerate(ex.ROWS):
        tr, n_bg, L = ex.simulate(bg, members, jitter, times, np.random.RandomState(ex.SEED + i))
        examples.append((n_bg / ex.N_ROI / (ex.T_SEC / 60), measures(tr, L)))
    for b, m in zip(BACKGROUNDS, np.median(on, axis=1)):
        print(f"planted, background {b}: ratio {m[0]:.2f}, difference {m[1]:.3f}, per onset {m[2]:.3f}")
    for i, (b, m) in enumerate(examples, 1):
        print(f"row {i}: bg {b:.2f} ratio {m[0]:.2f} difference {m[1]:.3f} per onset {m[2]:.3f}")
    R = np.array([[r[3], *r[4]] for r in rows])
    rank = np.argsort(np.argsort(R, axis=0), axis=0)
    for k, what in enumerate(("ratio", "difference", "per onset"), 1):
        print(f"{what}: rank correlation with background {np.corrcoef(rank[:, 0], rank[:, k])[0, 1]:.2f}"
              f", range {R[:, k].min():.3g} to {R[:, k].max():.3g}, points {len(R)}")
    for j, s in enumerate(("fast", "slow", "combined")):
        i = [k for k, r in enumerate(rows) if r[0] == s]
        rk = np.argsort(np.argsort(R[i], axis=0), axis=0)
        print(s, "rank correlation with background:",
              [round(float(np.corrcoef(rk[:, 0], rk[:, k])[0, 1]), 2) for k in (1, 2, 3)])
        for k in sorted(i, key=lambda q: -R[q, 2])[:3]:
            print("   highest difference:", rows[k][2][-3:], np.round(R[k], 3))

    pal = {"DI": {"fast": "#7F0020", "slow": "#E02050", "combined": "#F7A1B5"},
           "MALE": {"fast": "#08306B", "slow": "#2171B5", "combined": "#9ECAE1"}}
    mark = {"fast": "o", "slow": "s", "combined": "D"}
    plt.rcParams["font.size"] = 8.5
    fig, axes = plt.subplots(2, 3, figsize=(12, 7.8))
    for k in range(3):
        up, dn = axes[0, k], axes[1, k]
        for y, ls in ((on, "-"), (off, "--")):
            q = np.percentile(y[:, :, k], (10, 50, 90), axis=1)
            up.fill_between(BACKGROUNDS, q[0], q[2], color="#ccc", lw=0)
            up.plot(BACKGROUNDS, q[1], color="k", ls=ls, marker="o", ms=3.5)
        for s, g, _, b, m in rows:
            dn.plot(b, m[k], mark[s], color=pal[g][s], ms=6, mec="white", mew=0.5)
        for i, (b, m) in enumerate(examples, 1):
            dn.plot(b, m[k], "o", mfc="white", mec="k", ms=12, zorder=5)
            dn.annotate(str(i), (b, m[k]), ha="center", va="center", fontsize=8, zorder=6)
        for ax in (up, dn):
            ax.set_xscale("log")
            ax.set_xlim(0.08, 13)
            ax.set_xticks([0.1, 0.5, 1, 2, 5, 10], ["0.1", "0.5", "1", "2", "5", "10"])
            ax.set_xticks([], minor=True)
            ax.axhline(0, color="#999", lw=0.8, zorder=0)
            ax.set_ylabel(NAMES[k])
            ax.spines[["top", "right"]].set_visible(False)
        if k == 1:  # linear below 0.05, logarithmic above: the recordings span 0.002 to 1.6
            dn.set_yscale("symlog", linthresh=0.05)
            dn.set_yticks([0, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10], ["0", "0.05", "0.1", "0.2", "0.5", "1", "2", "5", "10"])
            dn.set_yticks([], minor=True)
            dn.set_ylim(-0.01, 12)
        dn.set_xlabel("background: onsets per min per ROI (log scale)")
    h = [Line2D([], [], color="k", marker="o", ms=3.5, label="planted: 1 event per min"),
         Line2D([], [], color="k", marker="o", ms=3.5, ls="--", label="nothing planted")]
    h += [Line2D([], [], ls="", marker=mark[s], color=pal[g][s], label=f"{g} · {s}")
          for g in in_group_order({r[1] for r in rows}) for s in mark]
    h += [Line2D([], [], ls="", marker="o", mfc="white", mec="k", ms=9, label="explainer row")]
    fig.text(0.01, 0.99, "Figure 1. Three candidate y axes: simulated with only the background "
             "changed (top), and the recordings with the explainer's four rows (bottom).", va="top")
    fig.legend(handles=h, ncol=9, loc="upper left", bbox_to_anchor=(0.005, 0.97), frameon=False,
               fontsize=7.5, columnspacing=1.1, handletextpad=0.4)
    fig.text(0.01, 0.008, f"Dataset: {name}. 42 points: 14 slices, 3 streams, baseline only. No "
             "comparison between groups.", fontsize=7, color="#555")
    fig.tight_layout(rect=(0, 0.025, 1, 0.925))
    if a.out is None:
        from bugarach import paths
        a.out = paths.darkroom() / "2026-12-01-lag-explainer"
    path = a.out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="png",
                                       topic="coordination-axis-candidates", date="20261201")
    fig.savefig(path, dpi=150)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

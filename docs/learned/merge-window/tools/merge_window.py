"""How far apart are the onsets of one coordinated event? Measured, not chosen.

Per cohort and stream, over every baseline window: the lag between every pair of onsets in
DIFFERENT ROIs, up to TOP s (the population cross-correlogram). The same for SHUFFLES copies of
each window with every ROI's train shifted by its own whole-frame offset in +/-20 s, wrapped
(detect_floor_designs' null: each ROI keeps its count and its slow rate, the timing between ROIs
is broken). Lags more common than chance are onsets of the same event; where that excess ends is
how far one event spreads, which is what the merge window has to bridge and no more.

First version (same day) histogrammed the silence between consecutive pooled onsets: any
background onset breaks that silence, so it only saw coincidences under 0.2 s, and its 0.1 s bin
edges sat on the 0.1 s frame grid, so rounding combed the real histogram. Both fixed here.

    python merge_window.py <out folder> <jobs>
"""
import csv
import json
import subprocess
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

WA = Path.home() / "bugarach/bugarach-worktrees/design-a-vs-b"
for p in (WA / "src", WA / "tools"):
    sys.path.insert(0, str(p))

COHORTS = (("senktide/TTX", "senk-ttx_final_20261215"),
           ("APV+CNQX then GZ", "apv-cnqx-then-gz_4x_final_20261219"))
STREAMS = ("fast", "slow", "combined")
SHUFFLES, SHIFT = 20, 20.0
DT, TOP = 0.1, 8.0                      # s; every recording's frame interval is 0.1 s
BIN = DT
EDGES = np.arange(-DT / 2, TOP + DT, DT)   # centred on whole frames: lag 0 is its own bin


def lags(trains):
    """Lags between onsets in different ROIs, 0 to TOP s."""
    t = np.concatenate([np.asarray(x, float) for x in trains if len(x)] or [np.empty(0)])
    r = np.concatenate([np.full(len(x), i) for i, x in enumerate(trains) if len(x)] or
                       [np.empty(0, int)])
    o = np.argsort(t, kind="stable")
    t, r = t[o], r[o]
    out = []
    for k in range(1, t.size):
        d = t[k:] - t[:-k]
        keep = d <= TOP + DT / 2
        if not keep.any():
            break
        out.append(d[keep & (r[k:] != r[:-k])])
    return np.concatenate(out) if out else np.empty(0)


def one(args):
    import closing_check as cc
    folder, i = args
    sid, per_stream = cc._onsets((folder, i, STREAMS))
    out = {}
    for st, wins in per_stream.items():
        real = np.zeros(EDGES.size - 1)
        null = np.zeros(EDGES.size - 1)
        n_on = 0
        for idx, trains, lo, hi in wins:
            ev = [np.asarray(t, float) for t in trains]
            n_on += sum(t.size for t in ev)
            real += np.histogram(lags(ev), EDGES)[0]
            rng = np.random.default_rng(zlib.crc32(f"{sid}|{st}|{idx}".encode()))
            k = int(round(SHIFT / DT))
            for _ in range(SHUFFLES):
                sh = [lo + np.mod(t - lo + rng.integers(-k, k + 1) * DT, hi - lo) for t in ev]
                null += np.histogram(lags(sh), EDGES)[0] / SHUFFLES
        out[st] = (real, null, n_on)
    return sid, out


def end_of_excess(real, null):
    """The first lag (s, a whole frame) at which the real count is no longer above chance by
    more than chance's own spread (Poisson, 2 sd)."""
    for b in range(real.size):
        if real[b] <= null[b] + 2 * np.sqrt(max(null[b], 1.0)):
            return round(float(EDGES[b] + DT / 2), 1)
    return float("nan")


def main():
    out, jobs = Path(sys.argv[1]), int(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    from bugarach import dataset
    from bugarach.io import load_folder
    res = {}
    for name, role in COHORTS:
        dataset.refuse_if_contaminated(role)
        folder = dataset.current(role)
        n = len(load_folder(folder))
        with ProcessPoolExecutor(jobs) as ex:
            parts = list(ex.map(one, [(str(folder), i) for i in range(n)]))
        for st in STREAMS:
            real = sum(p[st][0] for _, p in parts if st in p)
            null = sum(p[st][1] for _, p in parts if st in p)
            n_on = sum(p[st][2] for _, p in parts if st in p)
            res[(name, st)] = dict(real=real, null=null, onsets=int(n_on),
                                   recordings=sum(st in p for _, p in parts),
                                   end=end_of_excess(real, null),
                                   dataset=dataset.stamp(role)["name"])
            print(f"{name} {st}: {n_on} onsets, excess ends at {res[(name, st)]['end']:.1f} s",
                  flush=True)
    with (out / "merge_window.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["cohort", "stream", "silence_lo_sec", "silence_hi_sec", "real", "chance_mean"])
        for (name, st), r in res.items():
            for b in range(EDGES.size - 1):
                w.writerow([name, st, f"{EDGES[b]:.1f}", f"{EDGES[b+1]:.1f}", int(r["real"][b]),
                            f"{r['null'][b]:.2f}"])
    (out / "merge_window.json").write_text(json.dumps(
        {f"{k[0]} | {k[1]}": dict(end_of_excess_sec=v["end"], onsets=v["onsets"],
                                  recordings=v["recordings"], dataset=v["dataset"])
         for k, v in res.items()} | dict(shuffles=SHUFFLES, shift_sec=SHIFT, bin_sec=BIN,
                                          windows="baseline analysis windows"), indent=1),
        encoding="utf-8")
    figure(res, out)


def figure(res, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from naming import artifact_name
    fig, axs = plt.subplots(2, 3, figsize=(13, 7.4), sharex=True)
    ctr = EDGES[:-1]
    for r, (name, _) in enumerate(COHORTS):
        for c, st in enumerate(STREAMS):
            ax, d = axs[r, c], res[(name, st)]
            ax.step(ctr, d["real"], where="post", color="#222222", lw=1.4, label="real onsets")
            ax.step(ctr, d["null"], where="post", color="#e07b00", lw=1.4,
                    label="chance (ROIs shifted ±20 s, mean of 20 copies)")
            ax.set_yscale("log")
            top = max(d["real"].max(), d["null"].max())
            ax.set_ylim(0.5, top * 4)
            if np.isfinite(d["end"]):
                ax.plot([d["end"]], [top * 2], marker="v", color="#222222", ms=9, ls="none",
                        label="excess over chance ends")
            ax.set_xlim(0, TOP)
            ax.set_ylabel(f"{name} · {st}\nonset pairs ({d['onsets']:,} onsets)", fontsize=9)
            ax.text(0.98, 0.95, f"excess ends at {d['end']:.1f} s", transform=ax.transAxes,
                    ha="right", va="top", fontsize=9)
            if r == 1:
                ax.set_xlabel("lag between two onsets in different ROIs (s)")
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.text(0.01, 0.015, "Figure 1. How far apart one event's onsets are. Every baseline "
             "window; the lag between every two onsets in different ROIs, one bin per 0.1 s "
             "frame. Lags more common than chance belong to the same event; ▼ marks the first "
             "lag where the excess falls within 2 sd of chance.", fontsize=9, wrap=True)
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.055))
    fig.tight_layout(rect=(0, 0.11, 1, 1))
    fn = artifact_name.build(artifact_name.load_codes(), type="report", ext="png", date="20261222",
                             signal="roi", stream="fast-slow-combined",
                             treatment="baseline", groups="di-ovx-male-orx", win="win20min",
                             thr="thr4x")
    fig.savefig(out / fn, dpi=150)
    print(out / fn)


if __name__ == "__main__":
    main()

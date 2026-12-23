"""merge_window.py's measurement in every analysis window, split by the window's label (baseline,
senktide, TTX, APV+CNQX, gabazine; high K+ and wash left out). Same lags, same whole-frame
+/-20 s chance, same end-of-excess rule. A check of the detector's merge setting in each
condition, groups pooled; no group and no treatment is compared.

    python merge_window_by_label.py <out folder> <jobs>
"""
import csv
import json
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import merge_window as mw  # noqa: E402  (puts the worktree's src and tools on the path)

ROWS = (("senktide/TTX", "senk-ttx_final_20261215", ("baseline", "senktide", "TTX")),
        ("APV+CNQX then GZ", "apv-cnqx-then-gz_4x_final_20261219",
         ("baseline", "APV+CNQX", "gabazine")))


def one(args):
    import detect_with_floors as dwf
    from bugarach.detect_folder import folder_analysis_windows
    from bugarach.detectors._shared import clip_sorted
    from bugarach.detectors.rate import stream_trains
    from bugarach.io import load_folder

    folder, i, keep = args
    s0 = load_folder(Path(folder))[i]
    s, windows = folder_analysis_windows(s0)
    out = {}
    k = int(round(mw.SHIFT / mw.DT))
    for j, w in enumerate(windows):
        label = (w.label or "").strip()
        label = "baseline" if dwf.is_baseline(label or None) else label
        if label not in keep:
            continue
        lo, hi = float(w.win_start), float(w.win_end)
        for st in mw.STREAMS:
            if not (hi > lo and st in s.streams):
                continue
            ev = [np.asarray(t, float) for t in clip_sorted(stream_trains(s.streams[st], (lo, hi)), lo, hi)]
            real = np.histogram(mw.lags(ev), mw.EDGES)[0].astype(float)
            null = np.zeros_like(real)
            rng = np.random.default_rng(zlib.crc32(f"{s0.slice_id}|{st}|{j}|{label}".encode()))
            for _ in range(mw.SHUFFLES):
                sh = [lo + np.mod(t - lo + rng.integers(-k, k + 1) * mw.DT, hi - lo) for t in ev]
                null += np.histogram(mw.lags(sh), mw.EDGES)[0] / mw.SHUFFLES
            a = out.setdefault((label, st), [np.zeros_like(real), np.zeros_like(real), 0, 0])
            a[0] += real
            a[1] += null
            a[2] += sum(t.size for t in ev)
            a[3] += 1
    return out


def replot(out):
    """Figure 2 from the CSV and JSON this script wrote, without measuring again."""
    meta = json.loads((out / "merge_window_by_label.json").read_text(encoding="utf-8"))
    res = {}
    with (out / "merge_window_by_label.csv").open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            key = (row["cohort"], row["label"], row["stream"])
            r = res.setdefault(key, dict(real=[], null=[], **{
                k: meta[" | ".join(key)][m] for k, m in
                (("end", "end_of_excess_sec"), ("onsets", "onsets"), ("windows", "windows"))}))
            r["real"].append(float(row["real"]))
            r["null"].append(float(row["chance_mean"]))
    for r in res.values():
        r["real"], r["null"] = np.array(r["real"]), np.array(r["null"])
    figure(res, out)


def main():
    if len(sys.argv) > 2 and sys.argv[2] == "replot":
        return replot(Path(sys.argv[1]))
    out, jobs = Path(sys.argv[1]), int(sys.argv[2])
    from bugarach import dataset
    from bugarach.io import load_folder
    res = {}
    for name, role, labels in ROWS:
        dataset.refuse_if_contaminated(role)
        folder = dataset.current(role)
        n = len(load_folder(folder))
        with ProcessPoolExecutor(jobs) as ex:
            parts = list(ex.map(one, [(str(folder), i, labels) for i in range(n)]))
        for lab in labels:
            for st in mw.STREAMS:
                got = [p[(lab, st)] for p in parts if (lab, st) in p]
                real, null = sum(g[0] for g in got), sum(g[1] for g in got)
                r = dict(real=real, null=null, onsets=int(sum(g[2] for g in got)),
                         windows=int(sum(g[3] for g in got)), end=mw.end_of_excess(real, null),
                         dataset=dataset.stamp(role)["name"])
                res[(name, lab, st)] = r
                print(f"{name} | {lab} | {st}: {r['windows']} windows, {r['onsets']} onsets, "
                      f"excess ends at {r['end']:.1f} s", flush=True)
    with (out / "merge_window_by_label.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["cohort", "label", "stream", "lag_sec", "real", "chance_mean"])
        for (name, lab, st), r in res.items():
            for b in range(mw.EDGES.size - 1):
                w.writerow([name, lab, st, f"{mw.EDGES[b] + mw.DT / 2:.1f}", int(r["real"][b]),
                            f"{r['null'][b]:.2f}"])
    (out / "merge_window_by_label.json").write_text(json.dumps(
        {" | ".join(k): dict(end_of_excess_sec=v["end"], onsets=v["onsets"],
                             windows=v["windows"], dataset=v["dataset"])
         for k, v in res.items()}, indent=1), encoding="utf-8")
    figure(res, out)


def figure(res, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from naming import artifact_name
    rows = [(name, lab) for name, _, labels in ROWS for lab in labels]
    fig, axs = plt.subplots(len(rows), 3, figsize=(13, 2.3 * len(rows) + 1.2), sharex=True)
    x = mw.EDGES[:-1]
    for r, (name, lab) in enumerate(rows):
        for c, st in enumerate(mw.STREAMS):
            ax, d = axs[r, c], res[(name, lab, st)]
            ax.step(x, d["real"], where="post", color="#222222", lw=1.3, label="real onsets")
            ax.step(x, d["null"], where="post", color="#e07b00", lw=1.3,
                    label="chance (ROIs shifted ±20 s, mean of 20 copies)")
            ax.set_yscale("log")
            top = max(d["real"].max(), d["null"].max(), 1.0)
            lo = max(min(d["real"][d["real"] > 0].min(initial=top), d["null"].min()) / 3, 0.5)
            ax.set_ylim(lo, top * 4)
            if np.isfinite(d["end"]):
                ax.plot([d["end"]], [top * 2], marker="v", color="#222222", ms=8, ls="none",
                        label="excess over chance ends")
            ax.set_xlim(0, mw.TOP)
            ax.set_ylabel(f"{name}\n{lab} · {st}\npairs ({d['onsets']:,} onsets)", fontsize=8)
            ax.text(0.98, 0.93, f"excess ends at {d['end']:.1f} s", transform=ax.transAxes,
                    ha="right", va="top", fontsize=8)
            if r == len(rows) - 1:
                ax.set_xlabel("lag between two onsets in different ROIs (s)")
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.03))
    fig.text(0.01, 0.005, "Figure 2. How far apart one event's onsets are, in each kind of "
             "window.\nAs Figure 1, every analysis window with that label; groups pooled. ▼ marks "
             "the first lag where the excess over chance falls within 2 sd of chance.", fontsize=9)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fn = artifact_name.build(artifact_name.load_codes(), type="report", ext="png", date="20261222",
                             signal="roi", stream="fast-slow-combined",
                             treatment="senktide+ttx+apv+cnqx",   # "-then-gz" breaks the 100-character cap
                             groups="di-ovx-male-orx", win="win20min", thr="thr4x")
    fig.savefig(out / fn, dpi=130)
    print(out / fn)


if __name__ == "__main__":
    main()

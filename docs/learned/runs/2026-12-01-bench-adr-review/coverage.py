"""Coverage of the revised study, 14 recordings, 4x and 3x baseline: the bench ADR's evidence, again."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path[:0] = ["src", "tools"]
import make_review_a_pages as ra
from bugarach import bench_sets, dataset
from bugarach.io import load_folder

OUT = Path(sys.argv[1])
RUN = Path("docs/learned/runs/2026-12-01-revised-study-stage1")
rows = []
for thr, role in (("4x", "apv-cnqx-then-gz_4x_20261130"), ("3x", "apv-cnqx-then-gz_3x_20261130")):
    ss = load_folder(dataset.current(role))
    d = json.loads((RUN / thr / "rates/coordination_rates.json").read_text())
    bg = {(st, r["slice_id"]): max(r["rate_hz"] - (r.get("share_hz") or 0), 0) * 60
          for st, v in d["streams"].items() for r in v["per_recording"]}
    win = {(r["stream"], r["slice_id"]): r for r in csv.DictReader((RUN / thr / "intervals/windows.csv").open())}
    pk, gp = defaultdict(list), defaultdict(int)
    for r in csv.DictReader((RUN / thr / "intervals/events.csv").open()):
        pk[r["stream"], r["slice_id"]].append(int(r["peak_count"]))
    for r in csv.DictReader((RUN / thr / "intervals/gaps.csv").open()):
        gp[r["stream"], r["slice_id"]] += 1
    for s in ss:
        for st in ra.STREAMS:
            lo, hi = ra._window(s)
            S = s.streams[st]
            tr = [ra._in(v, lo, hi) for v in (S.t50rise or S.locs)]
            o, e = map(lambda q: np.asarray(q, float), ra.correlogram(tr, hi - lo))
            w = win.get((st, s.slice_id))
            k = (st, s.slice_id)
            rows.append(dict(slice=s.slice_id, group=s.meta["group_id"], stream=st, thr=thr, rois=len(tr),
                             bg=bg.get(k, np.nan), eph=len(pk[k]) / float(w["hours"]) if w else np.nan,
                             n_ev=len(pk[k]), n_gap=gp[k], part=np.median(pk[k]) / len(tr) if pk[k] else np.nan,
                             excess=o[:3].sum() / e[:3].sum() - 1, mins=(hi - lo) / 60))
with (OUT / "coverage_revised.csv").open("w", newline="", encoding="utf-8") as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for thr in ("4x", "3x"):
    for st in ra.STREAMS:
        for g in ("DI", "MALE"):
            q = [r for r in rows if (r["thr"], r["stream"], r["group"]) == (thr, st, g)]
            print(thr, st, g, len(q), {f: (round(np.nanmin([r[f] for r in q]), 2), round(np.nanmax([r[f] for r in q]), 2))
                                      for f in ("rois", "bg", "eph", "part", "excess", "mins")},
                  "events<5:", sum(r["n_ev"] < 5 for r in q), "gaps<10:", sum(r["n_gap"] < 10 for r in q))
for thr in ("4x", "3x"):
    for st in ra.STREAMS:
        v = json.loads((RUN / thr / f"bench_sets/{st}_all_rev{'_3x' if thr == '3x' else ''}.json").read_text())["values"]
        print(thr, st, {k: round(v[k]["measured"], 4) for k in ("n_roi", "participation", "jitter_sec", "regime_quiet_hz", "regime_busy_hz") if k in v})
# share of cross-ROI short-lag pairs on identical frames and on-grid onsets
s = load_folder(dataset.current("apv-cnqx-then-gz_4x_20261130"))
on = tot = 0
for a in s:
    for v in (a.streams["fast"].t50rise or a.streams["fast"].locs):
        v = np.asarray(v, float); v = v[np.isfinite(v)]
        tot += v.size; on += int((np.abs(v * 10 - np.round(v * 10)) < 1e-6).sum())
print("fast onsets on a 0.1 s grid", on, tot)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 3, figsize=(13, 7.6), sharex="col")
INK = {"DI": "#d81b60", "MALE": "#1565c0"}
for j, st in enumerate(ra.STREAMS):
    for i, (f, lab) in enumerate((("eph", "coordinated events per hour"), ("part", "participation (median event peak, share of ROIs)"))):
        a = ax[i, j]
        for g in ("DI", "MALE"):
            q = [r for r in rows if r["thr"] == "4x" and r["stream"] == st and r["group"] == g]
            a.scatter([r["bg"] for r in q], [r[f] for r in q], s=45, color=INK[g], marker="o" if g == "DI" else "s",
                      label=f"{g}, {len(q)} recordings")
        mod = {"fast": (.0049, .0169), "slow": (.0024, .0093), "combined": (.0071, .0292)}[st]
        yv = 20 if f == "eph" else {"fast": .203, "slow": .375, "combined": .25}[st]
        a.scatter([m * 60 for m in mod], [yv] * 2, s=120, marker="X", color="black", label="stale shipped bench, 2 backgrounds")
        a.set_xscale("log"); a.set_ylabel(f"{st}: {lab}", fontsize=8)
        if i: a.set_xlabel("background (onsets per minute per ROI)")
        a.spines[["top", "right"]].set_visible(False)
h, l = ax[0, 0].get_legend_handles_labels()
fig.legend(h, l, ncol=3, loc="upper center", frameon=False)
from matplotlib import ticker
for a in ax.ravel():
    a.xaxis.set_major_locator(ticker.LogLocator(subs=(1, 2, 5)))
    a.xaxis.set_major_formatter(ticker.FormatStrFormatter("%g"))
    a.xaxis.set_minor_locator(ticker.NullLocator())
fig.tight_layout(rect=(0, 0, 1, .95)); fig.savefig(OUT / "coverage_revised.png", dpi=150)
if "--darkroom" in sys.argv:
    sys.path.insert(0, "tools/naming")
    import artifact_name
    from bugarach import paths
    dest = paths.darkroom() / "2026-12-01-bench-adr-review"
    dest.mkdir(exist_ok=True)
    name = artifact_name.build(artifact_name.load_codes(), type="baseline-by-group", ext="png", date="20261201",
                               signal="roi", stream="fast-slow-combined", treatment="baseline",
                               groups="di+male", win="win20min", thr="thr4x")
    fig.savefig(dest / name, dpi=150)
    print(dest / name)

"""Figure 3: the merge-window measurement as one grid on one scale.

Rows TTX, senktide, APV+CNQX then GZ; columns DI, OVX, MALE, ORX, each split fast | slow |
combined. In every panel the recording's baseline and its treatment(s) are superimposed, each as
real pairs / chance pairs at each lag (merge_window.py's lags and whole-frame +/-20 s chance), so
every panel shares the same y and x. A check of the detector's merge setting; it is not a group
or treatment finding.

    python merge_window_grid.py <out folder> <jobs>          measure, cache, draw
    python merge_window_grid.py <out folder> replot          draw from the cache
"""
import json
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import merge_window as mw  # noqa: E402

GROUPS = ("DI", "OVX", "MALE", "ORX")            # bugarach.groups.GROUP_ORDER
ROWS = (  # (row label, table, the treatment that picks the recordings, [labels drawn])
    ("TTX", "senk-ttx_final_20261215", "TTX", ("baseline", "TTX")),
    ("senktide", "senk-ttx_final_20261215", "senktide", ("baseline", "senktide")),
    ("APV+CNQX then GZ", "apv-cnqx-then-gz_4x_final_20261219", "APV+CNQX",
     ("baseline", "APV+CNQX", "gabazine")),
)
# baseline the neutral ink; treatments in hues kept away from the red/pink (female) and blue
# (male) families the columns already mean.
COLOUR = {"baseline": "#1a1a1a", "TTX": "#2ca25f", "senktide": "#2ca25f", "APV+CNQX": "#2ca25f",
          "gabazine": "#b8860b"}
STYLE = {"baseline": "-", "TTX": "-", "senktide": "-", "APV+CNQX": "-", "gabazine": "-"}
YLIM = (0.2, 20.0)
XMAX = 6.0


def one(args):
    import detect_with_floors as dwf
    from bugarach.detect_folder import folder_analysis_windows
    from bugarach.detectors._shared import clip_sorted
    from bugarach.detectors.rate import stream_trains
    from bugarach.io import load_folder

    folder, i = args
    s0 = load_folder(Path(folder))[i]
    s, windows = folder_analysis_windows(s0)
    k = int(round(mw.SHIFT / mw.DT))
    out = {"slice_id": str(s0.slice_id), "group": s0.meta.get("group_id", ""), "hist": {}}
    for j, w in enumerate(windows):
        label = (w.label or "").strip()
        label = "baseline" if dwf.is_baseline(label or None) else label
        if label in ("high K+", "wash", ""):
            continue
        lo, hi = float(w.win_start), float(w.win_end)
        for st in mw.STREAMS:
            if not (hi > lo and st in s.streams):
                continue
            ev = [np.asarray(t, float)
                  for t in clip_sorted(stream_trains(s.streams[st], (lo, hi)), lo, hi)]
            real = np.histogram(mw.lags(ev), mw.EDGES)[0].astype(float)
            null = np.zeros_like(real)
            rng = np.random.default_rng(zlib.crc32(f"{s0.slice_id}|{st}|{j}|{label}".encode()))
            for _ in range(mw.SHUFFLES):
                sh = [lo + np.mod(t - lo + rng.integers(-k, k + 1) * mw.DT, hi - lo) for t in ev]
                null += np.histogram(mw.lags(sh), mw.EDGES)[0] / mw.SHUFFLES
            key = f"{label}|{st}"
            if key in out["hist"]:
                out["hist"][key][0] += real
                out["hist"][key][1] += null
            else:
                out["hist"][key] = [real, null]
    return out


def measure(out, jobs):
    from bugarach import dataset
    from bugarach.io import load_folder
    recs = {}
    for table in dict.fromkeys(r[1] for r in ROWS):
        dataset.refuse_if_contaminated(table)
        folder = dataset.current(table)
        with ProcessPoolExecutor(jobs) as ex:
            recs[table] = list(ex.map(one, [(str(folder), i)
                                            for i in range(len(load_folder(folder)))]))
        recs[table + "#stamp"] = dataset.stamp(table)["name"]
    cache = {}
    for table, rs in recs.items():
        if table.endswith("#stamp"):
            continue
        for r in rs:
            for key, (real, null) in r["hist"].items():
                cache[f"{table}|{r['slice_id']}|{r['group']}|{key}|real"] = real
                cache[f"{table}|{r['slice_id']}|{r['group']}|{key}|null"] = null
    np.savez_compressed(out / "merge_window_grid.npz", **cache)
    (out / "merge_window_grid.json").write_text(json.dumps(
        {k: v for k, v in recs.items() if k.endswith("#stamp")} |
        dict(shuffles=mw.SHUFFLES, shift_sec=mw.SHIFT, bin_sec=mw.DT), indent=1),
        encoding="utf-8")


def load(out):
    z = np.load(out / "merge_window_grid.npz")
    recs = {}            # (table, slice) -> {"group":, "hist": {(label, st): [real, null]}}
    for name in z.files:
        table, sid, group, label, st, kind = name.split("|")
        r = recs.setdefault((table, sid), {"group": group, "hist": {}})
        r["hist"].setdefault((label, st), [None, None])[kind == "null"] = z[name]
    return recs


def figure(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from naming import artifact_name

    recs = load(out)
    ns = len(mw.STREAMS)
    widths = []
    for g in range(len(GROUPS)):
        widths += [1.0] * ns + ([0.35] if g < len(GROUPS) - 1 else [])
    fig, grid = plt.subplots(len(ROWS), len(widths), figsize=(22, 3.0 * len(ROWS) + 1.8),
                             sharex=True, sharey=True,
                             gridspec_kw=dict(wspace=0.08, hspace=0.32, width_ratios=widths))
    for ax in grid[:, [g * (ns + 1) + ns for g in range(len(GROUPS) - 1)]].ravel():
        ax.set_visible(False)
    keep = [g * (ns + 1) + c for g in range(len(GROUPS)) for c in range(ns)]
    axs = grid[:, keep]
    fig.subplots_adjust(left=0.045, right=0.995, top=0.88, bottom=0.13)
    x = mw.EDGES[:-1] + mw.DT / 2
    ends = {}
    for r, (row, table, picks, labels) in enumerate(ROWS):
        chosen = [v for (t, _), v in recs.items()
                  if t == table and (picks, "fast") in v["hist"]]
        for g, group in enumerate(GROUPS):
            mine = [v for v in chosen if v["group"].upper() == group]
            for c, st in enumerate(mw.STREAMS):
                ax = axs[r, g * len(mw.STREAMS) + c]
                ax.set_yscale("log")
                ax.grid(axis="y", which="major", color="#dddddd", lw=0.6)
                if not mine:
                    ax.text(0.5, 0.5, "no recordings", transform=ax.transAxes, ha="center",
                            va="center", fontsize=8, color="#888888")
                for k, lab in enumerate(labels):
                    got = [v["hist"][(lab, st)] for v in mine if (lab, st) in v["hist"]]
                    if not got:
                        continue
                    real = sum(h[0] for h in got)
                    null = sum(h[1] for h in got)
                    ratio = np.where(null > 0, real / np.maximum(null, 1e-12), np.nan)
                    ax.step(x, ratio, where="mid", color=COLOUR[lab], lw=1.2,
                            ls=STYLE[lab], alpha=0.95)
                    end = mw.end_of_excess(real, null)
                    ends[f"{row} | {group} | {st} | {lab}"] = dict(
                        end_of_excess_sec=end, recordings=len(got))
                    if np.isfinite(end):
                        ax.plot([end], [YLIM[1] * 0.62 / (1.35 ** k)], marker="v",
                                color=COLOUR[lab], ms=6, ls="none")
                if c == 1:
                    p = ax.get_position()
                    fig.text((p.x0 + p.x1) / 2, p.y1 + 0.006,
                             f"{group} · {len(mine)} recordings" if mine else group,
                             ha="center", va="bottom", fontsize=9, color="#333333")
                ax.set_xlim(0, XMAX)
                ax.set_ylim(*YLIM)
                if r == len(ROWS) - 1:
                    ax.set_xlabel(f"{st} · lag (s)", fontsize=8)
                if g * len(mw.STREAMS) + c == 0:
                    ax.set_ylabel(f"{row}\nreal ÷ chance pairs", fontsize=9)
                ax.tick_params(labelsize=7)
    for g, group in enumerate(GROUPS):
        p0, p1 = axs[0, g * ns].get_position(), axs[0, g * ns + ns - 1].get_position()
        fig.text((p0.x0 + p1.x1) / 2, p0.y1 + 0.03, group, ha="center", va="bottom",
                 fontsize=13, weight="bold")
    handles = [Line2D([], [], color=COLOUR["baseline"], lw=1.6, label="baseline"),
               Line2D([], [], color=COLOUR["TTX"], lw=1.6,
                      label="treatment 1 (TTX, senktide, APV+CNQX)"),
               Line2D([], [], color=COLOUR["gabazine"], lw=1.6, label="treatment 2 (gabazine)"),
               Line2D([], [], color="#555555", marker="v", ls="none",
                      label="excess over chance ends (in the line's colour)")]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.035), fontsize=9)
    fig.text(0.01, 0.008, "Figure 3. How far apart one event's onsets are, by group, stream and "
             "condition, on one scale.\nFor every two onsets in different ROIs, the lag between "
             "them; real pairs ÷ chance pairs (each ROI shifted by its own whole-frame offset in "
             "±20 s, mean of 20 copies), 0.1 s bins, a recording's own windows pooled. Above 1 "
             "is coordination; ▼ marks the lag where it ends (excess within 2 sd of chance).",
             fontsize=9)
    fn = artifact_name.build(artifact_name.load_codes(), type="report", ext="png", date="20261222",
                             signal="roi", stream="fast-slow-combined",
                             treatment="senktide+ttx+apv+cnqx",   # "-then-gz" breaks the cap
                             groups="di-ovx-male-orx", win="win20min", thr="thr4x")
    path = out / fn          # Figure 2 had this name; it moved to superseded/ (its own scale per panel)
    fig.savefig(path, dpi=140)
    (out / "merge_window_grid_ends.json").write_text(json.dumps(ends, indent=1),
                                                     encoding="utf-8")
    print(path)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    if sys.argv[2] != "replot":
        measure(out, int(sys.argv[2]))
    figure(out)

"""The 2026-11-24 background-against-excess figure, on the revised study, in its own units.

    python docs/learned/runs/2026-12-01-revised-study-baseline/background_vs_excess.py [output.png]

One mark per slice and stream. Same statistic as the first version
(``2026-11-24-bench-coverage/figure1.py``, PR #947): observed cross-ROI onset pairs over chance,
summed over the first three lag bins (0, 0.1 and 0.2 s), minus 1. Background is the mean onset
rate per ROI less the coordinated share, from the stage 1 rates record. Each threshold is measured
on its own, because the two exports no longer list the same ROIs. Also prints, per slice, the
single zero-lag value the correlogram pages draw, so the two can be compared.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import measure_coordination_rates as mcr  # noqa: E402
import measure_jitter_correlogram as mjc  # noqa: E402
from bugarach import dataset  # noqa: E402
from bugarach.assess_folder import generation_window  # noqa: E402
from bugarach.groups import in_group_order  # noqa: E402
from bugarach.io import load_folder  # noqa: E402

ROLES = {"4x": "apv-cnqx-then-gz_4x_20261130", "3x": "apv-cnqx-then-gz_3x_20261130"}
STREAMS = ("fast", "slow", "combined")
K = 3  # lag bins: 0, 0.1 and 0.2 s

rows, names = [], {}
for thr, role in ROLES.items():
    names[thr] = dataset.stamp(role)["name"]
    rec = json.loads((HERE.parent / "2026-12-01-revised-study-stage1" / thr / "rates" /
                      "coordination_rates.json").read_text(encoding="utf-8"))
    if rec["dataset"]["name"] != names[thr]:
        raise SystemExit(f"the {thr} rates record is from {rec['dataset']['name']}")
    bg = {(s, r["slice_id"]): 60 * max(r["rate_hz"] - (r.get("share_hz") or 0.0), 0.0)
          for s, v in rec["streams"].items() for r in v["per_recording"]}
    for sl in load_folder(dataset.current(role)):
        (lo, hi), _ = generation_window(sl)
        label = next((r.name for r in sl.regions if r.start_sec <= lo and hi <= r.end_sec), "")
        if label.lower() != "baseline":
            raise SystemExit(f"{sl.slice_id}: the window is not inside the baseline")
        for s in STREAMS:
            st = sl.streams[s]
            tr = [mcr._frames(v, lo, hi) for v in (st.t50rise or st.locs)]
            o, e = (np.asarray(x, float) for x in mjc.pairs(tr, int(round((hi - lo) / mcr.DT))))
            rows.append(dict(thr=thr, stream=s, rec=sl.slice_id, rois=len(tr),
                             group=str(sl.meta.get("group_id")).strip().upper(),
                             bg=bg[(s, sl.slice_id)], excess=o[:K].sum() / e[:K].sum() - 1,
                             zero=o[0] / e[0], obs3=o[:K].sum(), exp3=e[:K].sum(),
                             obs0=o[0], exp0=e[0]))
for x in rows:
    print(f"{x['thr']} {x['stream']:9} {x['group']:5} {x['rec']} bg {x['bg']:6.3f} | 3 bins: "
          f"{x['obs3']:.0f} pairs, chance {x['exp3']:.1f}, excess {x['excess']:.2f} | zero lag: "
          f"{x['obs0']:.0f}, chance {x['exp0']:.1f}, x chance {x['zero']:.2f}")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

# Females red to pink, males blue (CLAUDE.md, plot conventions).
PAL = {"DI": {"fast": "#7F0020", "slow": "#E02050", "combined": "#F7A1B5"},
       "MALE": {"fast": "#08306B", "slow": "#2171B5", "combined": "#9ECAE1"}}
LINE = {"DI": "#E02050", "MALE": "#2171B5"}
MARK = {"fast": "o", "slow": "s", "combined": "D"}
AREA = 2.6
groups = in_group_order({x["group"] for x in rows})
fig, axes = plt.subplots(1, 2, figsize=(14, 6.8), sharey=True)
xs = [x["bg"] for x in rows if x["bg"] > 0]
for ax, thr in zip(axes, ROLES):
    for x in (r for r in rows if r["thr"] == thr):
        c = PAL[x["group"]][x["stream"]]
        ax.scatter(x["bg"], x["excess"], marker=MARK[x["stream"]], s=AREA * x["rois"], color=c,
                   edgecolors="white", linewidths=0.6, alpha=0.9, zorder=3)
        ax.annotate(x["rec"][-3:], (x["bg"], x["excess"]), textcoords="offset points",
                    xytext=(3 + 0.55 * np.sqrt(AREA * x["rois"]), 2), fontsize=7, alpha=0.85,
                    color=LINE[x["group"]] if x["stream"] == "combined" else c)
    ax.set_xscale("log")
    ax.set_xticks([0.1, 0.2, 0.5, 1, 2, 5, 10])
    ax.set_xticks([], minor=True)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.axhline(0, color="#999", lw=0.8)
    ax.set_xlim(min(xs) / 1.4, max(xs) * 1.4)
    ax.set_ylim(-1.5, max(r["excess"] for r in rows) * 1.08)
    ax.set_xlabel("background: onsets per minute per ROI, coordinated share removed (log scale)")
    ax.set_ylabel(f"{thr} export · excess pairs, lag 0 to 0.2 s (observed / chance − 1)")
    ax.yaxis.set_tick_params(labelleft=True)
    ax.spines[["top", "right"]].set_visible(False)
handles = [Line2D([], [], marker=MARK[s], ls="", ms=7, color=PAL[g][s], label=f"{g} · {s}")
           for g in groups for s in STREAMS]
handles += [Line2D([], [], marker="o", ls="", color="#888", ms=np.sqrt(AREA * n), label=f"{n} ROIs")
            for n in (20, 40, 70)]
fig.legend(handles=handles, ncol=9, loc="upper left", bbox_to_anchor=(0.01, 0.955), frameon=False,
           fontsize=8.5)
fig.text(0.01, 0.99, "Figure 1. Each slice's background against its excess onset pairs, every "
         "stream, at 4x (left) and 3x (right). 0 is chance. Baseline only; the number is the slice.",
         fontsize=10, va="top")
fig.text(0.01, 0.006, "Mark area is proportional to the slice's ROI count (regions of "
         "interest). No comparison between groups.\n"
         f"Datasets: {names['4x']}; {names['3x']}.", fontsize=7,
         color="#555")
fig.tight_layout(rect=(0, 0.045, 1, 0.91))
if len(sys.argv) > 1:
    out = Path(sys.argv[1])
else:
    from bugarach import paths
    from naming import artifact_name
    out = paths.darkroom() / "2026-12-01-revised-study-baseline" / artifact_name.build(
        artifact_name.load_codes(), type="baseline-by-group", ext="png", date="20261201",
        signal="roi", stream="-".join(STREAMS), treatment="baseline", groups="di+male",
        win="win20min")
fig.savefig(out, dpi=150)
print("wrote", out.name)

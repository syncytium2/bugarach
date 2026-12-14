#!/usr/bin/env python3
"""Tables and heat-table figures from a rate-window sweep (``tools/rate_window_sweep.py``).

    python tools/summarize_rate_window_sweep.py --run <sweep folder> [--out <folder>]

One figure per question, each a heat table with one row per configuration (rate window × guard)
and one column per time bin since the rate change, one panel per stream:

1. calibration: the level each configuration needed for 1 chance call per hour, and whether it got
   there at all;
2. false calls per hour after a shared up-step (nothing planted), at 1.5×, 2.5× and 4×;
3. the same after a down-step;
4. false calls per hour in the first minute after a 2.5× up-step, by rise time;
5. recall of planted events (coordination at the twin's own values) after a 2.5× up-step and
   through the bench's high and burst rate courses;
6. participation: measured over planted (peak less chance) on recalled events, and the 1.5×
   participation change recovered (``part15`` over ``base``, against the planted ratio);
7. the share of time the threshold sat at its minimum of 3 ROIs;
8. dither: the share of calls left after every ROI's train is shifted by up to ±d s, on null
   twins and on twins with coordination planted.

Every number is a pooled rate over recordings and seeds: summed calls over summed hours, never a
mean of per-recording rates. Writes ``summary_*.csv`` beside the figures.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

STREAMS = ("fast", "slow", "combined")
BIN_ORDER = ["baseline", "pre", "0-10", "10-20", "20-30", "30-60", "60-120", "120-300", "300-600",
             "600-end"]


def name_for(topic):
    from naming import artifact_name
    return artifact_name.build(artifact_name.load_codes(), type="heatmap", ext="png",
                               source="synth", form="plot", topic="rate-window-" + topic)


def config_order(cfgs):
    def key(c):
        w, g = c.split("_", 1)
        wv = 1e9 if w == "whole" else float(w[1:])
        return (wv, ("none", "g2", "twopass").index(g))
    return sorted(cfgs, key=key)


def heat(panels, title, fname, out, fmt, vmax, cmap, flags=None, path=None):
    """``panels``: list of (label, DataFrame rows=config, cols=bins)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    panels = [(lab, df) for lab, df in panels if df is not None and df.size]
    if not panels:
        return None
    h = sum(0.28 * df.shape[0] + 1.0 for _, df in panels)
    fig, axes = plt.subplots(len(panels), 1, figsize=(1.0 + 0.85 * max(df.shape[1] for _, df in
                                                                        panels) + 1.5, h + 0.6),
                             squeeze=False)
    for ax, (lab, df) in zip(axes[:, 0], panels):
        M = df.to_numpy(float)
        ax.imshow(np.minimum(np.nan_to_num(M, nan=0.0), vmax), aspect="auto", cmap=cmap, vmin=0,
                  vmax=vmax)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if np.isfinite(M[i, j]):
                    ax.text(j, i, fmt(M[i, j]), ha="center", va="center", fontsize=6.5,
                            color="white" if M[i, j] > 0.6 * vmax else "black")
        rows = [r + (" ⚠" if flags and r in flags.get(lab.split(" ·")[0], []) else "")
                for r in df.index]
        ax.set_yticks(range(len(rows)), rows, fontsize=7)
        ax.set_xticks(range(df.shape[1]), [str(c) for c in df.columns], fontsize=7)
        ax.set_ylabel(lab, fontsize=8)
    import textwrap
    width_in = fig.get_size_inches()[0]
    wrapped = textwrap.fill(title, max(40, int(width_in * 15)))
    fig.suptitle(wrapped, fontsize=9, x=0.01, ha="left")
    top_in = 0.2 * (wrapped.count("\n") + 1) + 0.1
    fig.tight_layout(rect=(0, 0, 1, 1 - top_in / fig.get_size_inches()[1]))
    p = path or out / name_for(fname)
    fig.savefig(p, dpi=140)
    plt.close(fig)
    return p


def table(d, value, index="config", columns="bin"):
    g = d.groupby([index, columns]).sum(numeric_only=True)
    if value == "false_per_hour":
        v = g["false_calls"] / g["hours"]
    elif value == "recall":
        v = g["recalled"] / g["planted"].replace(0, np.nan)
    elif value == "k3":
        v = g["k3_sec"] / g["finite_sec"].replace(0, np.nan)
    elif value == "part_excess":
        v = ((g["k_peak_recalled"] - g["k_expected_recalled"]) / g["recalled"].replace(0, np.nan)) \
            / (g["k_planted_all"] / g["planted"].replace(0, np.nan))
    elif value == "part_pad":
        v = (g["k_measured_recalled"] / g["recalled"].replace(0, np.nan)) \
            / (g["k_planted_all"] / g["planted"].replace(0, np.nan))
    else:
        raise ValueError(value)
    t = v.unstack(columns)
    cols = [c for c in BIN_ORDER if c in t.columns] + [c for c in t.columns if c not in BIN_ORDER]
    return t.reindex(index=config_order(t.index), columns=cols)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--real-dither", type=Path, default=None,
                    help="dither.csv from tools/real_rate_dither.py (Figures 9 and 10)")
    a = ap.parse_args(argv)
    import pandas as pd

    out = a.out or (a.run / "summary")
    out.mkdir(parents=True, exist_ok=True)
    cal = {}
    for f in sorted(a.run.glob("calibration_*.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        for st in c["chosen"]:
            cal[st] = c
    flags = {st: c.get("over_budget", {}).get(st, []) for st, c in cal.items()}

    def load(kind):
        fr = [pd.read_csv(f, keep_default_na=False) for f in sorted(a.run.glob(f"{kind}_*.csv"))]
        return pd.concat(fr, ignore_index=True) if fr else None

    sc = load("scores")
    di = load("dither")
    streams = [s for s in STREAMS if sc is not None and s in set(sc.stream)]
    made = []

    # 1. calibration
    if cal:
        rows = []
        for st, c in cal.items():
            for cfg, p in c["chosen"][st].items():
                rows.append(dict(stream=st, config=cfg, level=p,
                                 chance_per_hour_at_level=c["chance_calls_per_hour"][st][cfg].get(str(p)),
                                 over_budget=cfg in flags.get(st, []),
                                 null_hours=c["chance_calls_per_hour"][st][cfg]["null_hours"]))
        cdf = pd.DataFrame(rows)
        cdf.to_csv(out / "summary_calibration.csv", index=False)
        piv = cdf.pivot(index="config", columns="stream", values="chance_per_hour_at_level")
        piv = piv.reindex(index=config_order(piv.index), columns=[s for s in STREAMS if s in piv])
        made.append(heat([("chance calls per hour at the chosen level", piv)],
                         "Figure 1. Calibration on null twins of the calibration half: chance calls "
                         "per hour at the level chosen (budget 1). ⚠ in Figure 2 on: no level reached "
                         "it; scored at the strictest", "calibration", out,
                         lambda v: f"{v:.2f}", 2.0, "Reds"))

    if sc is None:
        print("no scores")
        return 0
    sc = sc[sc.dither_sec.astype(float) == 0]
    sc.to_csv(out / "summary_scores_rows.csv", index=False) if len(sc) < 2e5 else None

    def per_stream(sel, value, label_fn):
        panels = []
        for st in streams:
            d = sel(sc[sc.stream == st])
            if len(d):
                panels.append((label_fn(st), table(d, value)))
        return panels

    # 2. and 3. false calls after steps
    for n, d_, rs in ((2, "up", ("1.5x", "2.5x", "4x")), (3, "down", ("1.5x", "2.5x", "4x"))):
        panels = []
        for st in streams:
            for r in rs:
                lv = f"step_{d_}{r}_rise10"
                d = sc[(sc.stream == st) & (sc.level == lv) & (sc.cond == "none")]
                if len(d):
                    panels.append((f"{st} · {r} {d_}, rise 10 s", table(d, "false_per_hour")))
        made.append(heat(panels, f"Figure {n}. False calls per hour after a shared {d_}-step, "
                                 "nothing planted, by seconds since the step starts (budget 1; "
                                 "'pre' is the 2 min before it)", f"false-calls-{d_}-step", out,
                         lambda v: f"{v:.1f}" if v < 100 else f"{v:.0f}", 10.0, "Reds", flags))

    # 4. rise-time sensitivity, first minute
    panels = []
    for st in streams:
        d = sc[(sc.stream == st) & sc.level.str.startswith("step_up2.5x") & (sc.cond == "none")
               & sc.bin.isin(["0-10", "10-20", "20-30", "30-60"])]
        if len(d):
            d = d.assign(rise=d.level.str.extract(r"rise(\d+)")[0].astype(int).map(
                lambda x: f"rise {x} s"))
            t = table(d, "false_per_hour", columns="rise")
            t = t[[c for c in ("rise 5 s", "rise 10 s", "rise 20 s", "rise 40 s") if c in t]]
            panels.append((f"{st} · 2.5× up, first minute", t))
    made.append(heat(panels, "Figure 4. False calls per hour in the first minute after a 2.5× "
                             "up-step, by how fast the rate rises", "false-calls-by-rise", out,
                     lambda v: f"{v:.1f}", 10.0, "Reds", flags))

    # 5. recall
    panels = []
    for st in streams:
        for lv, lab in (("step_up2.5x_rise10", "2.5× up-step"), ("high", "high course (15×)"),
                        ("burst", "burst course (40×)")):
            d = sc[(sc.stream == st) & (sc.level == lv) & (sc.cond == "base")]
            if len(d):
                panels.append((f"{st} · {lab}", table(d, "recall")))
    made.append(heat(panels, "Figure 5. Share of planted events recalled (coordination at the "
                             "twin's own values), by seconds since the change",
                     "recall", out, lambda v: f"{v:.2f}", 1.0, "Greens", flags))

    # 6. participation
    panels = []
    for st in streams:
        for lv, lab in (("step_up2.5x_rise10", "2.5× up-step"), ("burst", "burst course (40×)")):
            d = sc[(sc.stream == st) & (sc.level == lv) & (sc.cond == "base")]
            if len(d):
                panels.append((f"{st} · {lab}", table(d, "part_excess")))
    made.append(heat(panels, "Figure 6. Participation, peak less the chance count from each "
                             "configuration's own rate estimate, over planted, on recalled events "
                             "(1.00 is unbiased)", "participation", out, lambda v: f"{v:.2f}", 2.0,
                     "RdBu_r", flags))

    # 7. pinned at the minimum
    panels = []
    for st in streams:
        d = sc[(sc.stream == st) & (sc.level == "step_up2.5x_rise10") & (sc.cond == "none")]
        if len(d):
            panels.append((f"{st} · 2.5× up-step", table(d, "k3")))
    made.append(heat(panels, "Figure 7. Share of time the threshold sat at its minimum of 3 ROIs "
                             "(of the time it was set), nothing planted", "at-minimum", out,
                     lambda v: f"{v:.2f}", 1.0, "Purples", flags))

    # 8. dither survival
    if di is not None:
        di = di[di.bin != "baseline"]
        g = di.groupby(["stream", "cond", "config", "dither_sec"])["calls"].sum().unstack(
            "dither_sec")
        if 0.0 in g.columns or "0.0" in g.columns:
            g.columns = [float(c) for c in g.columns]
            surv = g.div(g[0.0].replace(0, np.nan), axis=0).drop(columns=[0.0])
            surv.columns = [f"±{c:g} s" for c in surv.columns]
            surv.to_csv(out / "summary_dither.csv")
            panels = []
            for st in streams:
                for cd, lab in (("none", "nothing planted"), ("base", "coordination planted")):
                    if (st, cd) in surv.index.droplevel(2).unique():
                        t = surv.loc[(st, cd)]
                        panels.append((f"{st} · {lab}", t.reindex(config_order(t.index))))
            made.append(heat(panels, "Figure 8. Calls left after every ROI's train is shifted by "
                                     "its own offset, up to ±d, as a share of calls without it "
                                     "(treatment window; flat, high, 2.5× steps)", "dither", out,
                             lambda v: f"{v:.2f}", 1.0, "Blues", flags))
    if a.real_dither is not None:
        made += real_figures(a.real_dither, out)
    made.append(consequences(sc, di, a.real_dither, out, flags, streams))
    print("\n".join(str(p) for p in made if p))
    return 0


def consequences(sc, di, real_path, out, flags, streams):
    """Figure 11: one row per configuration, one column per consequence, pooled over streams.

    Every column is a pooled rate or ratio (summed over recordings, seeds and streams). Each
    column is shaded on its own scale, in the direction stated in its heading.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    first = ["0-10", "10-20", "20-30", "30-60"]
    none = sc[sc.cond == "none"]
    up, dn = none[none.level.str.startswith("step_up")], none[none.level.str.startswith("step_down")]

    def fph(d):
        g = d.groupby("config")[["false_calls", "hours"]].sum()
        return g.false_calls / g.hours

    cols = {}
    cols["baseline\nfalse calls/h"] = fph(none[none.bin == "baseline"])
    cols["up-step, first min\nfalse calls/h"] = fph(up[up.bin.isin(first)])
    cols["up-step, 1–5 min\nfalse calls/h"] = fph(up[up.bin.isin(["60-120", "120-300"])])
    cols["down-step, first min\nfalse calls/h"] = fph(dn[dn.bin.isin(first)])
    cols["rate courses, treatment\nfalse calls/h"] = fph(
        none[~none.level.str.startswith("step") & (none.bin != "baseline")])
    b = sc[(sc.cond == "base") & (sc.level == "burst") & (sc.bin != "baseline")]
    g = b.groupby("config").sum(numeric_only=True)
    cols["participation, burst\nmeasured ÷ planted"] = (
        ((g.k_peak_recalled - g.k_expected_recalled) / g.recalled.replace(0, np.nan)) /
        (g.k_planted_all / g.planted.replace(0, np.nan)))
    g = sc.groupby("config")[["k3_sec", "finite_sec"]].sum()
    cols["time at the\n3-ROI minimum"] = g.k3_sec / g.finite_sec.replace(0, np.nan)
    if di is not None and len(di):
        d = di[di.cond == "base"].groupby(["config", "dither_sec"]).calls.sum().unstack()
        d.columns = [float(c) for c in d.columns]
        cols["bench: left after ±5 s\n(coordination planted)"] = d[5.0] / d[0.0]
    if real_path is not None:
        r = pd.read_csv(real_path)
        r = r[r.bin == "all"]
        k = ["config", "dither_sec"]
        s = r[(r.window == "treat1") & (r.label == "senktide")]
        m = (s.groupby(k).calls.sum() / s.groupby(k).seed.nunique()).unstack()
        cols["real senktide: left\nafter ±5 s"] = m[5.0] / m[0.0]
        cols["real senktide: left\nafter ±10 s"] = m[10.0] / m[0.0]
        for lab in ("senktide", "TTX"):
            t = r[(r.window == "treat1") & (r.label == lab) & (r.dither_sec == 0)]
            bb = r[(r.window == "baseline") & r.recording.isin(t.recording.unique()) &
                   (r.dither_sec == 0)]
            cols[f"real {lab} ÷\nbaseline, calls/h"] = (
                (t.groupby("config").calls.sum() / t.groupby("config").hours.sum()) /
                (bb.groupby("config").calls.sum() / bb.groupby("config").hours.sum()))
    T = pd.DataFrame(cols)
    T = T.reindex(config_order(T.index))
    T.to_csv(out / "summary_consequences.csv")
    # shading per column: (vmax, colormap); false calls against the 1/h budget
    shade = {c: ((5.0, "Reds") if "false" in c else (1.0, "Purples") if "minimum" in c else
                 (2.0, "RdBu_r") if "participation" in c else (5.0, "Oranges") if "÷" in c
                 else (1.0, "Blues")) for c in T.columns}
    M = T.to_numpy(float)
    fig, ax = plt.subplots(figsize=(1.05 * M.shape[1] + 1.6, 0.3 * M.shape[0] + 1.9))
    rgba = np.zeros(M.shape + (4,))
    for j, c in enumerate(T.columns):
        vmax, cm = shade[c]
        rgba[:, j] = plt.get_cmap(cm)(np.clip(np.nan_to_num(M[:, j]) / vmax, 0, 1) * 0.85)
    ax.imshow(rgba, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if np.isfinite(M[i, j]):
                dark = np.clip(M[i, j] / shade[T.columns[j]][0], 0, 1) > 0.6
                ax.text(j, i, f"{M[i, j]:.2f}" if M[i, j] < 10 else f"{M[i, j]:.0f}",
                        ha="center", va="center", fontsize=6.5,
                        color="white" if dark else "black")
    allflag = set().union(*flags.values()) if flags else set()
    rows = [r + (" ⚠" if r in allflag else "") for r in T.index]
    ax.set_yticks(range(len(rows)), rows, fontsize=7)
    ax.set_xticks(range(M.shape[1]), list(T.columns), fontsize=6.5)
    ax.xaxis.tick_top()
    import textwrap
    title = ("Figure 11. What each rate window and guard does, pooled over the "
             f"{', '.join(streams)} streams. Bench columns: held-out replicants at each "
             "configuration's calibrated level (budget 1 false call per hour). Real columns: the "
             "provisional senktide/TTX export, first treatment window. ⚠ reached the budget at no "
             "level on some stream.")
    wrapped = textwrap.fill(title, int(fig.get_size_inches()[0] * 15))
    fig.suptitle(wrapped, fontsize=8.5, x=0.01, ha="left")
    top_in = 0.18 * (wrapped.count("\n") + 1) + 0.1
    fig.tight_layout(rect=(0, 0, 1, 1 - top_in / fig.get_size_inches()[1]))
    p = out / name_for("consequences")
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p


def real_figures(path: Path, out: Path):
    """Figures 9 and 10 from ``tools/real_rate_dither.py``, one file per stream: real values, so a
    darkroom ``--out``. Calls per draw (each dither has several draws, the undithered run one),
    pooled over recordings, in the whole window. A real-data heatmap name has no topic field, so
    each figure has its own folder.
    """
    import pandas as pd
    from naming import artifact_name

    r = pd.read_csv(path)
    r = r[r.bin == "all"]
    made = []

    def per_draw(d):
        k = ["config", "dither_sec"]
        return (d.groupby(k).calls.sum() / d.groupby(k).seed.nunique()).unstack("dither_sec")

    def name(folder, st):
        (out / folder).mkdir(parents=True, exist_ok=True)
        return out / folder / artifact_name.build(
            artifact_name.load_codes(), type="heatmap", ext="png", signal="roi", stream=st,
            treatment="senktide+ttx", groups="di-ovx-male-orx", win="win20min", thr="thr4x")

    for st in STREAMS:
        rs = r[r.stream == st]
        if not len(rs):
            continue
        panels, ratio = [], {}
        sets = [("baseline", rs[rs.window == "baseline"])]
        for lab in ("senktide", "TTX"):
            t = rs[(rs.window == "treat1") & (rs.label == lab)]
            if not len(t):
                continue
            sets.append((f"{lab}, first treatment window", t))
            b = rs[(rs.window == "baseline") & rs.recording.isin(t.recording.unique()) &
                   (rs.dither_sec == 0)]
            u = t[t.dither_sec == 0]
            ratio[f"{lab} ({t.recording.nunique()} recordings)"] = (
                (u.groupby("config").calls.sum() / u.groupby("config").hours.sum()) /
                (b.groupby("config").calls.sum() / b.groupby("config").hours.sum()))
        for lab, d in sets:
            m = per_draw(d)
            sv = m.div(m[0.0].replace(0, np.nan), axis=0).drop(columns=[0.0])
            sv.columns = [f"±{c:g} s" for c in sv.columns]
            panels.append((f"{st} · {lab}", sv.reindex(config_order(sv.index))))
        made.append(heat(panels, f"Figure 9 ({st}). Real recordings, provisional export: calls "
                                 "left after every ROI's train is shifted by its own offset, up "
                                 "to ±d, as a share of calls without it (compare Figure 8)",
                         "", out, lambda v: f"{v:.2f}", 1.0, "Blues", None,
                         path=name("figure09-real-dither", st)))
        if ratio:
            t = pd.DataFrame(ratio)
            made.append(heat([(f"{st} · treatment ÷ baseline", t.reindex(config_order(t.index)))],
                             f"Figure 10 ({st}). Real recordings, provisional export: calls per "
                             "hour in the first treatment window over the same recordings' "
                             "baseline, undithered", "", out, lambda v: f"{v:.2f}", 5.0,
                             "Oranges", None, path=name("figure10-real-ratio", st)))
    return made

if __name__ == "__main__":
    sys.exit(main())

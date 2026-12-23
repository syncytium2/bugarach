#!/usr/bin/env python3
"""Tables and figures from ``tools/treatment_bench.py`` runs, one stream per run folder.

    python tools/summarize_treatment_bench.py --runs <bench>/fast <bench>/slow <bench>/combined \
        --out <folder>

Every number is read per stream, threshold, rate level and segment, never pooled across them
(ADR-0013 decision 5). Pooling is over twins and seeds only: false calls per hour is false calls
divided by hours, recall is events recalled divided by events planted.

Writes ``summary.csv`` (every cell) and three figures, each one heat table per stream, thresholds in
rows and level × segment in columns, the value written in each cell:

* ``fig1_false_calls``: false calls per hour on the twins with nothing planted (condition ``none``):
  every call there is a false alarm. The budget the floors are set for is 1 per hour;
* ``fig2_recall``: share of planted events recalled at the twin's own coordination (``base``);
* ``fig3_unmeasurable``: share of the segment's time where the threshold asked for more ROIs than
  the recording has, so no call was possible (ADR-0013 decision 5, "unmeasurable");
* ``fig4_participation_<measure>``: on recalled events at the twin's own coordination, the mean
  measured participation over the mean planted participation of ALL planted events in the segment
  (1.00 = unbiased; it carries both which events get called and how each is counted), for three
  measures: ``pad`` (the export's rule, ROIs with an onset within 1 s of the call), ``peak`` (most
  ROIs in any 1 s window inside the call) and ``excess`` (peak less the count chance gives there,
  from each ROI's own rate within ±30 s). ADR-0013 open point 7: a baseline-versus-treatment
  difference in participation is only readable where this ratio holds across levels.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ORDER = ("own", "baseline", "own_rigid5", "own_jitter5", "block5", "block2_rigid5", "local30",
         "local60", "local30_base")
LEVELS = ("flat", "down", "mid", "high", "burst")
SEGS = ("baseline", "surge", "steady1", "steady2")
SEG_LABEL = {"baseline": "base", "surge": "surge", "steady1": "post 0-5m", "steady2": "post 5m+"}


def load(runs):
    import pandas as pd
    frames = [pd.read_csv(Path(r) / "scores.csv", keep_default_na=False) for r in runs]
    return pd.concat(frames, ignore_index=True)


def summarize(d):
    g = d.groupby(["stream", "candidate", "level", "cond", "segment"], as_index=False).agg(
        hours=("hours", "sum"), planted=("planted", "sum"), recalled=("recalled", "sum"),
        calls=("calls", "sum"), false_calls=("false_calls", "sum"),
        unmeasurable_sec=("unmeasurable_sec", "sum"), recordings=("seed", "size"),
        k_planted_all=("k_planted_all", "sum"), k_planted_recalled=("k_planted_recalled", "sum"),
        k_measured_recalled=("k_measured_recalled", "sum"),
        k_peak_recalled=("k_peak_recalled", "sum"),
        k_expected_recalled=("k_expected_recalled", "sum"))
    g["false_per_hour"] = g.false_calls / g.hours
    g["recall"] = np.where(g.planted > 0, g.recalled / g.planted.where(g.planted > 0, 1), np.nan)
    g["unmeasurable_share"] = g.unmeasurable_sec / (g.hours * 3600)
    return g


def heat(g, value, cond, title, fname, out, fmt, vmax, cmap):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    streams = [s for s in ("fast", "slow", "combined") if s in set(g.stream)]
    levels = [lv for lv in LEVELS if lv in set(g.level)]
    cols = [(lv, sg) for lv in levels for sg in SEGS if not (sg == "baseline" and lv != levels[0])]
    cands = [c for c in ORDER if c in set(g.candidate)]
    fig, axes = plt.subplots(len(streams), 1, figsize=(1.0 + 0.62 * len(cols), 0.9 + 0.34 *
                                                         len(cands) * len(streams) + 0.6 *
                                                         len(streams)), squeeze=False)
    for ax, st in zip(axes[:, 0], streams):
        M = np.full((len(cands), len(cols)), np.nan)
        for i, c in enumerate(cands):
            for j, (lv, sg) in enumerate(cols):
                # The baseline segment does not depend on the level; it is shown once, pooled over
                # levels, as the first column.
                sel = (g.stream == st) & (g.candidate == c) & (g.cond == cond) & (g.segment == sg)
                if sg != "baseline":
                    sel &= g.level == lv
                r = g[sel]
                if r.empty:
                    continue
                if value == "false_per_hour":
                    M[i, j] = r.false_calls.sum() / r.hours.sum()
                elif value == "recall":
                    M[i, j] = r.recalled.sum() / r.planted.sum() if r.planted.sum() else np.nan
                elif value.startswith("part_"):
                    if not (r.recalled.sum() and r.planted.sum()):
                        continue
                    true = r.k_planted_all.sum() / r.planted.sum()
                    num = {"part_pad": r.k_measured_recalled.sum(),
                           "part_peak": r.k_peak_recalled.sum(),
                           "part_excess": r.k_peak_recalled.sum() - r.k_expected_recalled.sum()
                           }[value]
                    M[i, j] = (num / r.recalled.sum()) / true
                else:
                    M[i, j] = r.unmeasurable_sec.sum() / (r.hours.sum() * 3600)
        ax.imshow(np.minimum(M, vmax), aspect="auto", cmap=cmap, vmin=0, vmax=vmax)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if np.isfinite(M[i, j]):
                    ax.text(j, i, fmt(M[i, j]), ha="center", va="center", fontsize=7,
                            color="white" if M[i, j] > 0.6 * vmax else "black")
        ax.set_yticks(range(len(cands)), cands, fontsize=8)
        ax.set_xticks(range(len(cols)),
                      [("baseline" if sg == "baseline" else f"{lv}\n{SEG_LABEL[sg]}")
                       for lv, sg in cols], fontsize=7)
        ax.set_ylabel(f"{st} · threshold", fontsize=8)
        for j, (lv, sg) in enumerate(cols):
            if sg == "surge":
                ax.axvline(j - 0.5, color="black", lw=0.8)
    fig.suptitle(title, fontsize=9, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(out / figure_name(fname), dpi=150)
    plt.close(fig)


def figure_name(topic: str) -> str:
    """The estate name for a bench figure (vendored ``tools/naming``): simulated data, so the
    synthetic source, a heatmap plot, and a topic saying which figure it is."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from naming import artifact_name

    return artifact_name.build(artifact_name.load_codes(), type="heatmap", ext="png",
                               source="synth", form="plot",
                               topic="treatment-bench-" + topic.replace("_", "-"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--runs", nargs="+", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    runs = [r for r in a.runs if (r / "scores.csv").exists()]
    if not runs:
        ap.error("no scores.csv in any run folder")
    g = summarize(load(runs))
    a.out.mkdir(parents=True, exist_ok=True)
    g.to_csv(a.out / "summary.csv", index=False)
    heat(g, "false_per_hour", "none",
         "Figure 1. False calls per hour on twins with nothing planted (budget: 1 per hour)",
         "false_calls", a.out, lambda v: f"{v:.1f}" if v < 100 else f"{v:.0f}", 10.0,
         "Reds")
    heat(g, "recall", "base",
         "Figure 2. Share of planted events recalled, coordination at the twin's own values",
         "recall", a.out, lambda v: f"{v:.2f}", 1.0, "Greens")
    heat(g, "unmeasurable", "base",
         "Figure 3. Share of time no call was possible (threshold above the ROI count)",
         "unmeasurable", a.out, lambda v: f"{v:.2f}", 1.0, "Greys")
    for m, name in (("pad", "the export's rule, onsets within 1 s of the call"),
                    ("peak", "most ROIs in any 1 s window inside the call"),
                    ("excess", "peak less the count chance gives there")):
        heat(g, f"part_{m}", "base",
             f"Figure 4{'abc'[('pad', 'peak', 'excess').index(m)]}. Measured over planted "
             f"participation on recalled events ({name}); 1.00 is unbiased",
             f"participation_{m}", a.out, lambda v: f"{v:.2f}", 2.0, "RdBu_r")
    print(f"{len(runs)} run(s), {len(g)} cells; wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""The fitted replicants on one page: which recordings converged, which could not be fitted and
why, and how far each setting had to move from what was measured.

    python tools/summarize_fitted_replicants.py <fit folder> [--step1 <step-1 measures CSV>]

Reads ``fits_<role>.csv`` (``tools/fit_replicants.py``) for every role in the folder and writes,
into the same folder:

* the report page (``report_..._<date>.html``, tools/naming): three numbered figures, then the
  text. Figure 1, the outcome per dataset and stream; Figure 2, each measure's replicant over
  real for every fit; Figure 3, each fitted setting over the value measured on the recording (the
  correction the fit made). Nothing is drawn in a plot but the data: no bands or reference lines.
* the per-recording table (``stats-table_..._<date>.csv``): one row per dataset × recording ×
  stream, its status over seeds and the medians over seeds;
* with ``--step1``, ``crosscheck_step1.csv``: the four real measures here beside the step-1
  table's, which used the same code paths.

Group labels ride in the table as labels; nothing compares groups or treatments (ADR-0017), and
every point in every figure is the same ink.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

MEASURES = (("bg", "background\n(events/min/ROI)"), ("q", "participation\n(share of ROIs)"),
            ("e", "coordinated events\nper min"), ("w", "correlogram HWHM (s)"))
SETTINGS = (("bg", "bg", "background"), ("q", "q", "participation"),
            ("e", "e", "events per min"), ("sigma", "w", "jitter σ vs HWHM/1.665"))
STREAMS = ("fast", "slow", "combined")
DATE = "20261216"


def status(g):
    """A recording × stream over its seeds."""
    if (g["off"] == "not fitted").all():
        return "not fitted: " + g["failure"].iloc[0]
    if g["failure"].astype(str).str.startswith("error").all():
        return "error"
    n, k = len(g), int(g["converged"].astype(bool).sum())
    return ("converged, every seed" if k == n else "converged, some seeds" if k
            else "fitted, never within 10%")


def per_recording(f):
    rows = []
    for (ds, sid, st), g in f.groupby(["dataset", "slice_id", "stream"], sort=False):
        r = dict(dataset=ds, slice_id=sid, group=g["group"].iloc[0], stream=st,
                 n_roi=int(g["n_roi"].iloc[0]), imaged_sec=g["imaged_sec"].iloc[0],
                 seeds=len(g), seeds_converged=int(g["converged"].astype(bool).sum()),
                 status=status(g), failure=g["failure"].fillna("").iloc[0])
        for m, _ in MEASURES:
            r[f"real_{m}"] = g[f"real_{m}"].iloc[0]
            if f"rep_{m}" in g:
                r[f"replicant_{m}_median"] = g[f"rep_{m}"].median()
                r[f"ratio_{m}_median"] = g[f"ratio_{m}"].median()
        for k, _, _ in SETTINGS:
            if f"set_{k}" in g:
                r[f"fitted_{k}_median"] = g[f"set_{k}"].median()
        offs = [o for o in g["off"].fillna("") if o and o != "not fitted"]
        r["measures_off_any_seed"] = ";".join(sorted({x for o in offs for x in o.split(";")}))
        rows.append(r)
    return pd.DataFrame(rows)


def png(fig):
    import matplotlib.pyplot as plt

    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(b.getvalue()).decode()


def outcome_order(s):
    fixed = ["converged, every seed", "converged, some seeds", "fitted, never within 10%"]
    return fixed.index(s) if s in fixed else 3 + (s != "error")


def fig_outcome(t):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cats = sorted(t["status"].unique(), key=lambda s: (outcome_order(s), s))
    shades = plt.cm.Greys(np.linspace(0.85, 0.2, len(cats)))
    keys = [(ds, st) for ds in t["dataset"].unique() for st in STREAMS]
    fig, ax = plt.subplots(figsize=(10, 0.45 * len(keys) + 1.8))
    for i, (ds, st) in enumerate(keys):
        sub = t[(t.dataset == ds) & (t.stream == st)]
        left = 0
        for c, col in zip(cats, shades):
            n = int((sub["status"] == c).sum())
            if n:
                ax.barh(i, n, left=left, color=col, edgecolor="white")
                left += n
    ax.set_yticks(range(len(keys)), [f"{ds.split('_')[0]} · {st} ({int(((t.dataset == ds) & (t.stream == st)).sum())} recordings)"
                                     for ds, st in keys])
    ax.invert_yaxis()
    ax.set_xlabel("recordings")
    ax.spines[["top", "right"]].set_visible(False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=l) for l, c in zip(cats, shades)], frameon=False,
              fontsize=7.5, loc="upper left", bbox_to_anchor=(1.01, 1))
    return png(fig), cats


def fig_ratios(f):
    import matplotlib.pyplot as plt

    fitted = f[f["off"] != "not fitted"]
    keys = [(ds, st) for ds in f["dataset"].unique() for st in STREAMS]
    fig, axes = plt.subplots(1, 4, figsize=(13, 0.4 * len(keys) + 1.6), sharey=True)
    rng = np.random.RandomState(0)
    for ax, (m, lab) in zip(axes, MEASURES):
        for i, (ds, st) in enumerate(keys):
            v = fitted[(fitted.dataset == ds) & (fitted.stream == st)][f"ratio_{m}"]
            v = v[np.isfinite(v)]
            ax.plot(v, i + rng.uniform(-0.25, 0.25, len(v)), "o", ms=2.2, color="k", alpha=0.35,
                    mew=0)
        ax.set_xscale("log")
        ax.set_xlim(0.25, 4)
        ax.set_xticks([0.25, 0.5, 1, 2, 4], ["0.25", "0.5", "1", "2", "4"])
        ax.set_xticks([], minor=True)
        ax.set_xlabel(f"{lab}:\nreplicant / real (log)")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(range(len(keys)), [f"{ds.split('_')[0]} · {st}" for ds, st in keys])
    axes[0].invert_yaxis()
    return png(fig)


def fig_corrections(f):
    import matplotlib.pyplot as plt

    fitted = f[f["off"] != "not fitted"]
    keys = [(ds, st) for ds in f["dataset"].unique() for st in STREAMS]
    fig, axes = plt.subplots(1, 4, figsize=(13, 0.4 * len(keys) + 1.6), sharey=True)
    rng = np.random.RandomState(1)
    for ax, (k, m, lab) in zip(axes, SETTINGS):
        for i, (ds, st) in enumerate(keys):
            g = fitted[(fitted.dataset == ds) & (fitted.stream == st)]
            start = g[f"real_{m}"] / (1.665 if k == "sigma" else 1.0)
            v = (g[f"set_{k}"] / start).to_numpy(float)
            v = v[np.isfinite(v) & (v > 0)]
            ax.plot(v, i + rng.uniform(-0.25, 0.25, len(v)), "o", ms=2.2, color="k", alpha=0.35,
                    mew=0)
        ax.set_xscale("log")
        ax.set_xlim(1 / 16, 16)
        ax.set_xticks([1 / 16, 1 / 4, 1, 4, 16], ["1/16", "1/4", "1", "4", "16"])
        ax.set_xticks([], minor=True)
        ax.set_xlabel(f"{lab}:\nfitted setting / measured (log)")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(range(len(keys)), [f"{ds.split('_')[0]} · {st}" for ds, st in keys])
    axes[0].invert_yaxis()
    return png(fig)


def crosscheck(f, step1):
    s = pd.read_csv(step1)
    one = f.drop_duplicates(["dataset", "slice_id", "stream"])
    m = one.merge(s, on=["dataset", "slice_id", "stream"], how="outer", indicator=True)
    pairs = (("bg", "background_per_min_floored"), ("q", "participation"),
             ("e", "events_per_min"), ("w", "hwhm_s"))
    rows = []
    for mine, theirs in pairs:
        both = m[(m["_merge"] == "both")]
        a, b = both[f"real_{mine}"].astype(float), both[theirs].astype(float)
        ok = np.isfinite(a) & np.isfinite(b)
        rel = (np.abs(a[ok] - b[ok]) / np.maximum(np.abs(b[ok]), 1e-12))
        # a measure missing on one side only (no solution / no half-width)
        one_side = int((np.isfinite(a) != np.isfinite(b)).sum())
        rows.append(dict(measure=mine, step1_column=theirs, compared=int(ok.sum()),
                         max_rel_diff=float(rel.max()) if len(rel) else np.nan,
                         within_1e4=int((rel <= 1e-4).sum()), finite_on_one_side_only=one_side))
    return pd.DataFrame(rows), int((m["_merge"] != "both").sum())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--step1", type=Path)
    a = ap.parse_args(argv)
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from naming import artifact_name

    codes = artifact_name.load_codes()
    common = dict(signal="roi", stream="fast-slow-combined", treatment="baseline",
                  groups="di-ovx-male-orx", win="win20min", thr="thr4x", date=DATE)
    f = pd.concat([pd.read_csv(p) for p in sorted(a.folder.glob("fits_*.csv"))],
                  ignore_index=True)
    f["off"] = f["off"].astype(object).fillna("")
    f["failure"] = f["failure"].astype(object).fillna("")
    t = per_recording(f)
    t.to_csv(a.folder / artifact_name.build(codes, type="stats-table", ext="csv", **common),
             index=False)
    img1, cats = fig_outcome(t)
    img2, img3 = fig_ratios(f), fig_corrections(f)
    xc_html = ""
    if a.step1:
        xc, unmatched = crosscheck(f, a.step1)
        xc.to_csv(a.folder / "crosscheck_step1.csv", index=False)
        xc_html = (f"<h3>Cross-check against the step-1 table</h3><p>{a.step1.name}; "
                   f"{unmatched} recording × stream rows on one side only.</p>"
                   + xc.to_html(index=False, float_format=lambda v: f"{v:.3g}"))
    counts = t.groupby(["dataset", "stream", "status"]).size().unstack(fill_value=0)
    results = {p.stem: json.loads(p.read_text()) for p in a.folder.glob("results_*.json")}
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Fitted replicants</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1150px;margin:1.5em auto;color:#222}}
h2{{font-size:1.05em;margin:1.6em 0 .3em}}img{{max-width:100%}}table{{border-collapse:collapse;
font-size:.85em}}td,th{{border:1px solid #ccc;padding:2px 6px;text-align:right}}</style></head><body>
<h1>Fitted replicants, ADR 2026-12-04-fe4f route: baseline, every recording</h1>
<h2>Figure 1. Outcome per dataset and stream. Shades, darkest first: {', '.join(cats)}.</h2>
<img src="data:image/png;base64,{img1}">
<h2>Figure 2. Each measure, replicant over real, one dot per fit (recording × seed), fitted recordings only.</h2>
<img src="data:image/png;base64,{img2}">
<h2>Figure 3. Each fitted setting over the value measured on the recording: the correction the fit made.</h2>
<img src="data:image/png;base64,{img3}">
<h2>What is measured</h2>
<p>Every recording's baseline window, read with gaps spliced out and rates per imaged second.
Four measures, without a detector: participation and coordinated events per minute (fixed-<i>k</i>
solution of excess pairs and triples in 1 s bins over 20 shifted copies), background (rate per ROI
minus the coordinated share, λ<i>k</i>/<i>N</i>), and the half-width at half height (HWHM) of the
correlogram's peak. The generator is <code>bugarach.simulate.simulate_coordination</code>; its four
settings start at the measured values (jitter σ at HWHM/1.665) and are corrected four times by the
ratio of real to replicant, each seed its own fit. A fit <b>converges</b> when all four measures land
within 10% of the recording's. A recording the instrument cannot read is <b>not fitted</b>: no
setting is invented, and the reason is named (no fixed-<i>k</i> solution, with negative triples or no
excess pairs; fixed <i>k</i> between 2 and 3, fe4f's region where participation means nothing; no
half-width).</p>
<p>Reading Figure 2: a dot at 1 is a measure the replicant matched; the convergence test is 0.9 to
1.1 on all four at once. Reading Figure 3: a dot at 1 is a setting the fit left where it started;
participation is expected to sit above 1, because the estimator reads it low.</p>
<p>What the four measures cannot see (fe4f decision 3): propagation order, and the shape of the
timing distribution beyond its half-width. A converged replicant is matched on these four only.</p>
<h3>Counts</h3>{counts.to_html()}
{xc_html}
<p>Runs: {', '.join(f"{k}: {v['summary']['fits']} fits, seeds 1–{v['seeds']}, {v['tool']}" for k, v in results.items())}.
Group labels appear in the table only as labels; nothing here compares groups or treatments
(ADR-0017).</p></body></html>"""
    out = a.folder / artifact_name.build(codes, type="report", ext="html", **common)
    out.write_text(html, encoding="utf-8")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

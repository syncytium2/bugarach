#!/usr/bin/env python3
"""The correction sweep's page: each instrument's map from planted to measured, and what the real
recording's readings allow once it is inverted.

    python tools/make_correction_sweep_page.py [--sweep DIR]

Reads what ``correction_sweep.py`` wrote and puts PNG figures and one HTML page beside them.
Figures, then controls, then text (ADR-0014). Darkroom only; no group labels.
"""
from __future__ import annotations

import argparse
import base64
import csv
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import correction_sweep as cs  # noqa: E402

PT, PK, JOINT, INK = "#257de0", "#f47230", "#3a3a3a", "#1f1f1f"
COLOUR = {"pt": PT, "peaks": PK}


def rows_of(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = {}
            for k, v in r.items():
                try:
                    d[k] = float(v)
                except ValueError:
                    d[k] = v
            out.append(d)
    return out


def png(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(b.getvalue()).decode()


def map_figure(pts, real):
    """Measured median against planted, four panels, lines for the other planted setting."""
    qs = sorted({p["planted_share"] for p in pts})
    es = sorted({p["planted_events_per_min"] for p in pts})
    fig, ax = plt.subplots(1, 4, figsize=(15, 3.6))
    spec = [("pt", "pt_share", "planted_share", es, "planted_events_per_min", "share of ROIs"),
            ("pt", "pt_events_per_min", "planted_events_per_min", qs, "planted_share", "events per min"),
            ("peaks", "pk_share", "planted_share", es, "planted_events_per_min", "share of ROIs"),
            ("peaks", "pk_events_per_min", "planted_events_per_min", qs, "planted_share", "events per min")]
    for a, (ins, m, xk, levels, lk, unit) in zip(ax, spec):
        sel = levels[::max(1, len(levels) // 5)]
        shades = plt.cm.Greys(np.linspace(0.35, 0.95, len(sel)))
        for lv, c in zip(sel, shades):
            xs, ys, lo, hi = [], [], [], []
            for x in sorted({p[xk] for p in pts}):
                v = np.array([p[m] for p in pts if p[xk] == x and p[lk] == lv], float)
                v = v[np.isfinite(v)]
                if v.size >= 2:
                    xs.append(x); ys.append(np.median(v))
                    lo.append(np.percentile(v, 10)); hi.append(np.percentile(v, 90))
            if xs:
                a.fill_between(xs, lo, hi, color=c, alpha=0.15, lw=0)
                a.plot(xs, ys, color=c, lw=1.6,
                       label=f"{lk.replace('planted_', '').replace('_', ' ')} {lv:.2g}")
        lim = [min(a.get_xlim()[0], a.get_ylim()[0]), max(a.get_xlim()[1], a.get_ylim()[1])]
        a.plot(lim, lim, color="#b0b0b0", lw=1, ls="--")
        if np.isfinite(real.get(m, np.nan)):
            a.axhline(real[m], color=COLOUR[ins], lw=2)
        a.set_xlabel(f"planted {unit}")
        a.set_ylabel(f"{cs.INSTR[ins]}: measured {unit}")
        a.spines[["top", "right"]].set_visible(False)
        a.legend(fontsize=7, frameon=False, title=f"planted {lk.replace('planted_', '').replace('_', ' ')}",
                 title_fontsize=7)
    fig.tight_layout()
    return fig


def region_figure(pts, real):
    fig, a = plt.subplots(figsize=(5.6, 4.6))
    res = {}
    for combo, col, ls in ((("pt",), PT, "-"), (("peaks",), PK, "-"), (("pt", "peaks"), JOINT, "-")):
        r = cs.invert(pts, real, combo)
        res[combo] = r
        if r is None or not np.isfinite(r["z2_map"]).any():
            continue
        Z = r["z2_map"]
        if combo == ("pt", "peaks"):
            a.contourf(r["Q"], r["E"], (Z <= r["bound"]).T.astype(float), levels=[0.5, 1.5],
                       colors=[JOINT], alpha=0.25)
        a.contour(r["Q"], r["E"], Z.T, levels=[r["bound"]], colors=[col], linewidths=2)
        a.plot(r["best_share"], r["best_events_per_min"], "o", color=col, ms=8, mec="white", mew=1.5)
    # uncorrected readings: what each instrument would report
    if np.isfinite(real.get("pt_share", np.nan)):
        a.plot(real["pt_share"], real["pt_events_per_min"], "x", color=PT, ms=9, mew=2)
    if np.isfinite(real.get("pk_share", np.nan)):
        a.plot(real["pk_share"], real["pk_events_per_min"], "x", color=PK, ms=9, mew=2)
    qs = sorted({p["planted_share"] for p in pts})
    es = sorted({p["planted_events_per_min"] for p in pts})
    a.set_xlim(qs[0], qs[-1]); a.set_ylim(es[0], es[-1])
    a.set_xlabel("planted share of ROIs per coordinated event")
    a.set_ylabel("planted coordinated events per min")
    a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig, res


def summary_figure(reals, inv):
    """Per target: each instrument's reading (x), its own corrected estimate (filled, with its 95%
    range) and the joint estimate (grey) where one planted value fits both."""
    tg = [r["target"] for r in reals]
    fig, ax = plt.subplots(1, 2, figsize=(12, 0.62 * len(tg) + 1.4), sharey=True)
    combos = (("pairs-and-triples", PT, 0.22), ("peaks", PK, -0.22), ("pairs-and-triples + peaks", JOINT, 0.0))
    for a, (key, ptk, pkk, lo, hi, unit) in zip(ax, (
            ("share", "pt_share", "pk_share", "share_lo", "share_hi", "share of ROIs per coordinated event"),
            ("events", "pt_events_per_min", "pk_events_per_min", "events_lo", "events_hi",
             "coordinated events per min"))):
        for i, r in enumerate(reals):
            y = len(tg) - 1 - i
            a.plot(r[ptk], y + 0.22, "x", color=PT, ms=7, mew=1.8)
            a.plot(r[pkk], y - 0.22, "x", color=PK, ms=7, mew=1.8)
            for name, col, dy in combos:
                j = next((x for x in inv if x["target"] == r["target"] and x["instruments"] == name), None)
                if not j or not isinstance(j.get(lo), float) or not np.isfinite(j[lo]):
                    if name.endswith("peaks") and "+" in name:
                        a.annotate("no joint fit", (1.0, y), xycoords=("axes fraction", "data"), ha="left", va="center", fontsize=8, color=JOINT)
                    continue
                a.plot([j[lo], j[hi]], [y + dy, y + dy], color=col, lw=3, alpha=0.45, solid_capstyle="round")
                b = j["best_share"] if key == "share" else j["best_events_per_min"]
                a.plot(b, y + dy, "o", color=col, ms=7, mec="white", mew=1)
        a.set_xlabel(unit)
        a.grid(axis="x", color="#e4e4e4")
        a.spines[["top", "right"]].set_visible(False)
    ax[0].set_yticks(range(len(tg)))
    ax[0].set_yticklabels([t.replace("_", " ", 1).replace("_", " · ") for t in reversed(tg)])
    fig.tight_layout()
    return fig


CSS = """body{font:14px/1.45 system-ui,sans-serif;color:#1f1f1f;margin:24px auto;max-width:1240px;padding:0 16px}
h1{font-size:20px}h2{font-size:15px;margin-top:24px}.fh{font-weight:600;margin:20px 0 4px}
.key{margin-left:14px;font-weight:400;color:#444}.key i{display:inline-block;width:12px;height:3px;vertical-align:middle;margin-right:5px}
#controls{position:sticky;bottom:0;background:#fafafa;border-top:1px solid #ddd;padding:8px 10px;margin-top:16px}
.t{display:none}.t.on{display:block}.text{max-width:780px;margin-top:26px}
table{border-collapse:collapse;font-size:12px}td,th{padding:3px 9px;border-bottom:1px solid #eee;text-align:left}"""


def fmt(x, d=2):
    return f"{x:.{d}f}" if isinstance(x, float) and np.isfinite(x) else "–"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sweep", type=Path)
    a = ap.parse_args(argv)
    if a.sweep is None:
        from bugarach import paths
        a.sweep = paths.darkroom() / "2026-12-12-replicants" / "sweep"
    pts_all = rows_of(a.sweep / "sweep_points.csv")
    reals = rows_of(a.sweep / "sweep_real.csv")
    inv = rows_of(a.sweep / "sweep_inversion.csv")
    blocks, opts, table = [], [], []
    for k, r in enumerate(reals):
        t = r["target"]
        pts = [p for p in pts_all if p["target"] == t]
        f1 = png(map_figure(pts, r))
        fig2, res = region_figure(pts, r)
        f2 = png(fig2)
        on = " on" if k == 0 else ""
        blocks.append((t, on, f1, f2))
        opts.append(f'<option value="{t}">{t.replace("_", " ", 1).replace("_", " · ")}</option>')
        for x in inv:
            if x["target"] == t:
                table.append(f"<tr><td>{t.replace('_', ' ', 1).replace('_', ' · ')}</td><td>{x['instruments']}</td>"
                             f"<td>{fmt(x.get('best_share'))}</td><td>{fmt(x.get('share_lo'))}–{fmt(x.get('share_hi'))}</td>"
                             f"<td>{fmt(x.get('best_events_per_min'))}</td>"
                             f"<td>{fmt(x.get('events_lo'))}–{fmt(x.get('events_hi'))}</td>"
                             f"<td>{fmt(x.get('best_z2'), 1)} / {fmt(x.get('bound'), 1)}</td>"
                             f"<td>{'yes' if x.get('edge') == 'True' else ''}</td></tr>")
    f3 = png(summary_figure(reals, inv))
    n_seeds = int(max(p["seed"] for p in pts_all))
    sw = lambda c, d="": f'<span class="key"><i style="background:{c}"></i>{d}</span>'
    fig1 = "".join(f'<div class="t{on}" data-t="{t}"><img src="data:image/png;base64,{f1}" width="1180"></div>'
                   for t, on, f1, _ in blocks)
    fig2 = "".join(f'<div class="t{on}" data-t="{t}"><img src="data:image/png;base64,{f2}" width="560"></div>'
                   for t, on, _, f2 in blocks)
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Correction sweep: inverting pairs-and-triples and peaks</title><style>{CSS}</style></head><body>
<h1>Correction sweep: inverting pairs-and-triples and peaks</h1>
<div class="fh">Figure 1. Uncorrected readings and the corrected estimate, every recording-stream swept
{sw(PT, "pairs-and-triples")}{sw(PK, "peaks")}{sw(JOINT, "both jointly")}<span class="key">× uncorrected reading · ● corrected estimate, bar its 95% range</span></div>
<img src="data:image/png;base64,{f3}" width="1100">
<div class="fh">Figure 2. What each instrument measures against what was planted, for the recording-stream chosen below
<span class="key">grey lines: the other planted setting, light to dark; band: 10th–90th percentile over {n_seeds} seeds; dashed: measured = planted;</span>
{sw(PT, "real pairs-and-triples reading")}{sw(PK, "real peaks reading")}</div>
{fig1}
<div class="fh">Figure 3. Planted values the real readings allow (95%), for the recording-stream chosen below
{sw(PT, "pairs-and-triples alone")}{sw(PK, "peaks alone")}{sw(JOINT, "both (shaded)")}<span class="key">● best point · × uncorrected reading</span></div>
{fig2}
<div class="fh">Table 1. Inversion results</div>
<table><thead><tr><th>recording · stream</th><th>instruments</th><th>best share</th><th>share range</th>
<th>best events/min</th><th>events/min range</th><th>misfit z² / bound</th><th>range reaches grid edge</th></tr></thead>
<tbody>{''.join(table)}</tbody></table>
<div id="controls"><label>Figures 2 and 3, recording-stream: <select id="sel">{''.join(opts)}</select></label></div>
<div class="text">
<h2>What this is</h2>
<p>A trial of the post hoc correction you asked about: measure how each instrument misreads known planted
coordination, then invert that map for the real recording. For each recording-stream, simulated recordings
(the generator of the pairs-and-triples Replicants, flat rate, {n_seeds} seeds per point) plant coordinated
events over a grid of share of ROIs (0.4 to 3 times the pairs-and-triples reading) and events per minute
(0.2 to 3 times). Every ROI's total event rate is held at the real recording's, so the grid only moves how
much of the observed activity is coordinated. Points that would leave less than 10% of it as background are
not simulated (the blank corner of Figure 3).</p>
<p>Both instruments read the real recording and every simulated one through the same code. Peaks uses the
Replicants' ADR-0008 floor (<code>bench.recording_floor</code>) on both sides, so its real reading can
differ slightly from the stage-1 numbers, which use the window floor.</p>
<h2>How to read it</h2>
<p>Figure 2: a perfect instrument would follow the dashed line. Where a curve is flat, the instrument cannot
tell planted values apart and the correction there is noise. Where curves for different settings of the
other parameter separate, the instrument mixes up the two parameters (for example, events per minute read
higher when events are larger). The horizontal coloured line is the real reading. Where it crosses the curves
is what that instrument alone allows.</p>
<p>Figure 3: each contour encloses the planted values whose simulated readings match the real ones within
95% (misfit z² summed over the instrument's two measures, scaled by the spread over seeds, against chi-square
with 2 degrees of freedom; 4 for both instruments). A small shaded region means the two instruments agree on
one answer. No shaded region means no planted value reproduces both readings, which says the simulation is
missing something about this recording. A region running into the edge of the grid means the answer may lie
outside what was swept.</p>
<h2>Limits</h2>
<ul><li>The correction is only as good as the generator. It assumes coordination looks like the
pairs-and-triples Replicants: one event size, Gaussian jitter, a flat rate. If the real recording differs, the
inversion corrects toward the wrong model, and the joint misfit in Table 1 is the only warning.</li>
<li>Below the ADR-0008 floor, peaks reads nothing, so it cannot constrain small events there.</li>
<li>This is a flat-rate sweep. Rate change (the 5-minute profile) is not in it yet.</li>
<li>It contradicts the proposed shared-rate-change ADR's stance that measures are reported as measured
(decision 8). Nothing here is adopted.</li></ul>
<p>Sources: <code>sweep_points.csv</code>, <code>sweep_real.csv</code>, <code>sweep_inversion.csv</code>
beside this page (tool <code>correction_sweep.py</code>), page built by
<code>make_correction_sweep_page.py</code>.</p></div>
<script>document.getElementById('sel').addEventListener('change',e=>{{
document.querySelectorAll('.t').forEach(d=>d.classList.toggle('on',d.dataset.t===e.target.value));}});</script>
</body></html>"""
    out = a.sweep / "explainer_correction-sweep_20261212.html"
    out.write_text(page, encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

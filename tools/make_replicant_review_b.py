"""Review B page: the settings the search chose on Replicants, both pipelines side by side.

Reads ``detected/<pipeline>/search_<stream>.json`` written by ``search_on_replicants.py``
and writes one self-contained HTML page to ``<replicants>/pages/reviewB/``. The page is for
Tony's Review B (docs/pipelines/stream-readiness.md): nothing is adopted by building it.

Figures, then text (ADR-0014). Every figure is inline SVG with a hover title per mark.
No real values are written to the repo; the page goes to the darkroom only.
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from bugarach import paths

STREAMS = ("fast", "slow", "combined")
PIPELINES = ("estimator", "peaks")
FORMS = ("rate", "coact[sliding]", "coact[binned]", "loco[sliding]", "loco[binned]",
         "sce", "cicada", "sync")
NAMES = {"estimator": "pairs-and-triples", "peaks": "peaks"}
COLOUR = {"estimator": "#257de0", "peaks": "#f47230"}  # categorical slots 1, 2
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e4e4e4"


def load(root: Path) -> dict:
    out = {}
    for p in PIPELINES:
        for s in STREAMS:
            f = root / "detected" / p / f"search_{s}.json"
            if f.exists():
                out[(p, s)] = json.loads(f.read_text(encoding="utf-8"))
    return out


def esc(x) -> str:
    return html.escape(str(x))


def dotplot(data, value, *, x0, x1, ticks, fmt, unit, budget=None, start=None, fig_h_row=22):
    """Rows = detector forms, one panel per stream; a dot per pipeline."""
    pw, lw, gap, top = 220, 120, 44, 26
    W = lw + 3 * pw + 2 * gap + 60
    H = top + len(FORMS) * fig_h_row + 34
    X1 = lambda i: lw + i * (pw + gap) + pw
    sx = lambda v, i: lw + i * (pw + gap) + (min(max(v, x0), x1) - x0) / (x1 - x0) * pw
    o = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">']
    for i, s in enumerate(STREAMS):
        X = lw + i * (pw + gap)
        o.append(f'<text x="{X + pw / 2}" y="14" text-anchor="middle" class="h">{s}</text>')
        for t in ticks:
            x = sx(t, i)
            o.append(f'<line x1="{x}" x2="{x}" y1="{top - 4}" y2="{H - 30}" stroke="{GRID}"/>')
            o.append(f'<text x="{x}" y="{H - 16}" text-anchor="middle" class="t">{fmt(t)}</text>')
        if i == 1:
            o.append(f'<text x="{X + pw / 2}" y="{H - 2}" text-anchor="middle" class="t">{esc(unit)}</text>')
    for r, form in enumerate(FORMS):
        y = top + r * fig_h_row + fig_h_row / 2
        o.append(f'<text x="{lw - 8}" y="{y + 4}" text-anchor="end" class="l">{esc(form)}</text>')
        for i, s in enumerate(STREAMS):
            if budget:
                b = None
                for p in PIPELINES:
                    rec = data.get((p, s), {}).get("detectors", {}).get(form)
                    if rec:
                        b = budget(rec)
                if b is not None and b > x1:
                    o.append(f'<text x="{X1(i)}" y="{y + 4}" text-anchor="end" class="t">limit {fmt(b)}, off scale →</text>')
                elif b is not None and x0 <= b <= x1:
                    bx = sx(b, i)
                    tip = f"{esc(form)} {s}: limit {fmt(b)} {esc(unit)}"
                    o.append(f'<line x1="{bx}" x2="{bx}" y1="{y - 8}" y2="{y + 8}" stroke="{INK}" '
                             f'stroke-width="2"><title>{tip}</title></line>')
            for k, p in enumerate(PIPELINES):
                rec = data.get((p, s), {}).get("detectors", {}).get(form)
                if not rec:
                    continue
                dy = -4 if k == 0 else 4
                v = value(rec)
                if start is not None:
                    v0 = start(rec)
                    o.append(f'<line x1="{sx(v0, i)}" x2="{sx(v, i)}" y1="{y + dy}" y2="{y + dy}" '
                             f'stroke="{COLOUR[p]}" stroke-width="2" opacity="0.45"/>')
                    o.append(f'<circle cx="{sx(v0, i)}" cy="{y + dy}" r="3.5" fill="#fff" '
                             f'stroke="{COLOUR[p]}" stroke-width="1.5"><title>{NAMES[p]} · {esc(form)} · {s}: '
                             f'start {fmt(v0)}</title></circle>')
                o.append(f'<circle cx="{sx(v, i)}" cy="{y + dy}" r="4.5" fill="{COLOUR[p]}" stroke="#fff" '
                         f'stroke-width="1.5"><title>{NAMES[p]} · {esc(form)} · {s}: {fmt(v)} {esc(unit)}'
                         f'</title></circle>')
    o.append("</svg>")
    return "".join(o)


def legend(extra=""):
    items = "".join(f'<span class="key"><i style="background:{COLOUR[p]}"></i>{NAMES[p]} Replicants</span>'
                    for p in PIPELINES)
    return items + extra


def window_fig(data):
    """Held-out F1, sliding minus binned, per stream and pipeline."""
    rows = []
    for det in ("coact", "loco"):
        for s in STREAMS:
            for p in PIPELINES:
                d = data.get((p, s), {}).get("detectors", {})
                a, b = d.get(f"{det}[sliding]"), d.get(f"{det}[binned]")
                if a and b:
                    rows.append((det, s, p, a["held_out"]["objective"] - b["held_out"]["objective"]))
    lw, pw, rh, top = 150, 360, 16, 10
    H = top + len(rows) * rh + 34
    W = lw + pw + 20
    x0, x1 = -0.02, 0.08
    sx = lambda v: lw + (v - x0) / (x1 - x0) * pw
    o = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">']
    for t in (-0.02, 0, 0.02, 0.04, 0.06, 0.08):
        o.append(f'<line x1="{sx(t)}" x2="{sx(t)}" y1="{top}" y2="{H - 30}" stroke="{INK if t == 0 else GRID}"/>')
        o.append(f'<text x="{sx(t)}" y="{H - 16}" text-anchor="middle" class="t">{t:+.2f}</text>')
    o.append(f'<text x="{lw + pw / 2}" y="{H - 2}" text-anchor="middle" class="t">'
             f'held-out F1, sliding minus binned (right of 0: sliding better)</text>')
    for j, (det, s, p, dlt) in enumerate(rows):
        y = top + j * rh + rh / 2
        o.append(f'<text x="{lw - 8}" y="{y + 4}" text-anchor="end" class="l">{det} · {s}</text>')
        x = sx(dlt)
        base = sx(0)
        o.append(f'<rect x="{min(x, base)}" y="{y - 5}" width="{abs(x - base)}" height="10" rx="2" '
                 f'fill="{COLOUR[p]}"><title>{det} · {s} · {NAMES[p]}: {dlt:+.3f}</title></rect>')
    o.append("</svg>")
    return "".join(o)


def fmt_val(v):
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def same_val(a, b) -> bool:
    """Equal, with NaN equal to NaN: a setting a detector does not use is NaN on both sides."""
    if isinstance(a, float) and isinstance(b, float) and a != a and b != b:
        return True
    return a == b


def settings_table(data):
    out = ['<table class="set"><thead><tr><th>detector</th><th>stream</th><th>setting</th>'
           f'<th>{NAMES["estimator"]}</th><th>{NAMES["peaks"]}</th></tr></thead><tbody>']
    for form in FORMS:
        for s in STREAMS:
            a = data.get(("estimator", s), {}).get("detectors", {}).get(form)
            b = data.get(("peaks", s), {}).get("detectors", {}).get(form)
            if not (a and b):
                continue
            keys = [k for k in a["chosen"] if k != "window_mode"]
            for k in keys:
                va, vb = a["chosen"].get(k), b["chosen"].get(k)
                ea, eb = a.get("edges", {}).get(k), b.get("edges", {}).get(k)
                differ = not same_val(va, vb)
                cls = ' class="diff"' if differ else ""
                cell = lambda v, e: esc(fmt_val(v)) + (f' <span class="edge">at {e} edge</span>' if e else "")
                out.append(f'<tr{cls} data-diff="{int(differ)}"><td>{esc(form)}</td><td>{s}</td><td>{esc(k)}</td>'
                           f'<td>{cell(va, ea)}</td><td>{cell(vb, eb)}</td></tr>')
    out.append("</tbody></table>")
    return "".join(out)


def counts(data):
    n_diff = n_all = n_edge = 0
    for form in FORMS:
        for s in STREAMS:
            a = data.get(("estimator", s), {}).get("detectors", {}).get(form)
            b = data.get(("peaks", s), {}).get("detectors", {}).get(form)
            if a and b:
                same = all(same_val(a["chosen"].get(k), b["chosen"].get(k)) for k in a["chosen"])
                n_all += 1
                n_diff += not same
            for r in (a, b):
                if r and r.get("edges"):
                    n_edge += 1
    return n_all, n_diff, n_edge


CSS = """
body{font:14px/1.45 system-ui,sans-serif;color:#1f1f1f;margin:24px auto;max-width:1060px;padding:0 16px}
h1{font-size:20px;margin:0 0 14px}
h2{font-size:15px;margin:26px 0 6px}
.fh{font-weight:600;margin:22px 0 4px}
.key{margin-left:14px;font-weight:400;color:#444}.key i{display:inline-block;width:10px;height:10px;border-radius:5px;margin-right:5px}
svg text.h{font-size:12px;font-weight:600;fill:#1f1f1f}svg text.t{font-size:11px;fill:#6b6b6b}svg text.l{font-size:12px;fill:#1f1f1f}
table.set{border-collapse:collapse;font-size:12px;margin-top:6px}
table.set td,table.set th{padding:3px 10px;border-bottom:1px solid #eee;text-align:left}
table.set tr.diff td{background:#fff6e0}
.edge{color:#8a5a00;font-size:11px}
#controls{position:sticky;bottom:0;background:#fafafa;border-top:1px solid #ddd;padding:8px 10px;margin-top:18px}
.text{margin-top:28px;max-width:760px}
"""


def build(root: Path) -> str:
    data = load(root)
    missing = [f"{p}/{s}" for p in PIPELINES for s in STREAMS if (p, s) not in data]
    n_all, n_diff, n_edge = counts(data)
    recs = [(p, s, f, r) for (p, s), d in data.items() for f, r in d["detectors"].items()]
    f1s = sorted(recs, key=lambda x: x[3]["held_out"]["objective"])
    lo, hi = f1s[0][3]["held_out"]["objective"], f1s[-1][3]["held_out"]["objective"]
    weak = "; ".join(f"{f} on {s} ({NAMES[p]}, {r['held_out']['objective']:.2f})" for p, s, f, r in f1s[:3])
    frac = lambda r: r["held_out"]["null_per_hour"] / r["budgets"]["max_false_positives_per_hour"]
    inside = sum(frac(x[3]) <= 1 for x in recs)
    near = "; ".join(f"{f} on {s} ({NAMES[p]}, {r['held_out']['null_per_hour']:.2f} per hour against "
                     f"{r['budgets']['max_false_positives_per_hour']:g})"
                     for p, s, f, r in sorted(recs, key=lambda x: frac(x[3]), reverse=True)[:3])
    f1 = dotplot(data, lambda r: r["held_out"]["objective"], start=lambda r: r["start"]["held_out"]["objective"],
                 x0=0.7, x1=1.0, ticks=(0.7, 0.8, 0.9, 1.0), fmt=lambda v: f"{v:.2f}",
                 unit="held-out F1 (seeds 6–10), mean over 4 constructions")
    nulls = dotplot(data, lambda r: r["held_out"]["null_per_hour"],
                    budget=lambda r: r["budgets"]["max_false_positives_per_hour"],
                    x0=0, x1=2, ticks=(0, 0.5, 1, 1.5, 2), fmt=lambda v: f"{v:g}",
                    unit="calls per hour on Replicants with nothing planted (flat rate)")
    nrate = dotplot(data, lambda r: r["held_out"]["null_rate_per_min"],
                    x0=0, x1=0.15, ticks=(0, 0.05, 0.1, 0.15), fmt=lambda v: f"{v:g}",
                    unit="calls per minute on Replicants with nothing planted, 5-minute rate profile")
    win = window_fig(data)
    tbl = settings_table(data)
    bar = '<span class="key"><i style="background:#1f1f1f;border-radius:0;width:2px"></i>limit (stale bench, first gate)</span>'
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Review B: detector settings chosen on Replicants, two pipelines</title><style>{CSS}</style></head><body>
<h1>Review B: detector settings chosen on Replicants, two pipelines</h1>

<div class="fh">Figure 1. Held-out F1 by detector and stream {legend('<span class="key">hollow: starting settings · filled: chosen</span>')}</div>
{f1}
<div class="fh">Figure 2. Calls on Replicants with nothing planted, flat rate {legend(bar)}</div>
{nulls}
<div class="fh">Figure 3. Calls on Replicants with nothing planted, under the 5-minute rate profile {legend()}</div>
{nrate}
<div class="fh">Figure 4. Sliding against binned windows, coact and loco {legend()}</div>
{win}
<div class="fh">Figure 5. Chosen settings, both pipelines (shaded rows differ) <span class="key">“at … edge”: the search stopped at the end of its grid</span></div>
<div id="tbl">{tbl}</div>

<div id="controls"><label><input type="checkbox" id="onlydiff"> Figure 5: show only settings that differ between the pipelines</label></div>

<div class="text">
<h2>What this is</h2>
<p>Stage 5 of the stream-readiness workflow: a coordinate search over each detector's settings, run
separately on each pipeline's Replicants (simulated recordings built from 8 real recordings, 10 seeds each).
Seeds 1–5 chose the settings and seeds 6–10 scored them (held out). F1 is pooled over the four
constructions with something planted: flat, rate change on the background, on the events, and on both
(the 5-minute profile). <b>Nothing here is adopted.</b> These settings reach real data only after your Review B.</p>
<p><b>Pairs-and-triples Replicants</b> are calibrated with the pairs-and-triples estimator. <b>Peaks
Replicants</b> plant each recording's own peaks events, sized at the 25th, 50th and 75th percentiles at the
recording's peaks rate.</p>
<h2>How to read it</h2>
<p>Figure 1: each line runs from the starting settings (hollow) to the chosen ones (filled). Detectors reach
F1 {lo:.2f}–{hi:.2f}. The weakest are {weak}.
Figures 2 and 3: {inside} of {2 * n_all} chosen settings stay inside their limit. The closest are {near}.
The limits come from the stale bench and serve only as a first gate. Figure 4: sliding beats binned for coact
and loco on every stream and both pipelines.
Figure 5: of {n_all} detector-and-stream pairs, {n_diff} chose different settings on the two pipelines.
{n_edge} of the {2 * n_all} searches stopped with at least one setting at the end of its grid, so the best
value may lie outside it.</p>
<h2>Caveats you should weigh before adopting</h2>
<ul>
<li><b>The Replicants are too easy.</b> An F1 near 1 says the planted events are well spaced and that events
below the ADR-0008 floor drop out of scoring ("don't care", ADR-0009). On six recording-streams the
pairs-and-triples Replicants plant every event below the floor, so those streams add nothing to their F1.</li>
<li><b>Each pipeline reproduces only its own instrument's view</b> (recovery pages). These settings are tuned
to that instrument's view of the data, not to the data themselves.</li>
<li><b>Edges.</b> A setting at the end of its grid means the search wanted to go further.</li>
<li>Learned models have not been trained on these Replicants yet.</li>
</ul>
{'<p><b>Missing searches:</b> ' + ', '.join(missing) + '</p>' if missing else ''}
<p>Sources: <code>detected/&lt;pipeline&gt;/search_&lt;stream&gt;.json</code> (tool
<code>search_on_replicants.py</code>), page built by <code>make_replicant_review_b.py</code>.</p>
</div>
<script>
document.getElementById('onlydiff').addEventListener('change',e=>{{
 document.querySelectorAll('#tbl tr[data-diff]').forEach(r=>{{r.style.display=(e.target.checked&&r.dataset.diff==='0')?'none':'';}});
}});
</script>
</body></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=paths.darkroom() / "2026-12-12-replicants")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    out = a.out or a.root / "pages" / "reviewB" / "explainer_replicants-review-b_20261212.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(a.root), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()

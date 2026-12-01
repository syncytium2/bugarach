#!/usr/bin/env python3
"""Real baselines beside their paired simulations: one page per stream and threshold.

    python docs/learned/runs/2026-12-01-revised-study-twins/page.py --twins <folder> --out <dir>

Draws the record ``tools/simulate_twins.py`` wrote and measures nothing. Figures first, text last
(ADR-0014). Rasters are black on white with nothing drawn on them; a row is an ROI, busiest on top
within each panel, so rows are not matched between a recording and its simulations.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
KINDS = ("cumulant", "peak", "bench")
INK = {"cumulant": "#0072B2", "peak": "#D55E00", "bench": "#777777"}
MARK = {"cumulant": "o", "peak": "s", "bench": "^"}
LABEL = {"excess": "pair excess,\nlag 0 to 0.3 s (ratio)",
         "f2": "excess pairs per\n1 s window (pairs)", "f3": "excess triples per\n1 s window (triples)",
         "n_events": "events at the\nrecording's floor (events)",
         "median_peak": "median event\npeak (ROIs)", "half_width": "correlogram\nhalf-width (s)"}
OWN = {"cumulant": {"f2", "f3", "excess", "half_width"}, "peak": {"n_events", "median_peak", "half_width"},
       "bench": {"n_events", "half_width"}}


def png(fig) -> str:
    import matplotlib.pyplot as plt
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=110)
    plt.close(fig)
    return base64.b64encode(b.getvalue()).decode("ascii")


def med(xs):
    xs = [x for x in xs if x is not None and np.isfinite(x)]
    return float(np.median(xs)) if xs else None


def agreement(d, stream):
    import matplotlib
    import matplotlib.pyplot as plt
    import matplotlib.ticker

    real = [r for r in d["real"] if r["stream"] == stream]
    fig, axes = plt.subplots(2, 3, figsize=(11, 7.2))
    for ax, (key, lab) in zip(axes.ravel(), LABEL.items()):
        pts = []
        for kind in KINDS:
            for r in real:
                t = med([x[key] for x in d["sims"] if x["kind"] == kind
                         and x["slice_id"] == r["slice_id"] and x["stream"] == stream])
                if r[key] and r[key] > 0 and t and t > 0:
                    own = key in OWN[kind]
                    ax.scatter(r[key], t, marker=MARK[kind], s=28, edgecolors=INK[kind],
                               facecolors="none" if own else INK[kind], lw=1.1)
                    pts += [r[key], t]
        lim = (min(pts) / 1.3, max(pts) * 1.3)
        ax.plot(lim, lim, color="#999", lw=0.8)
        ax.set(xscale="log", yscale="log", xlim=lim, ylim=lim, xlabel=f"real: {lab}")
        ax.set_ylabel("simulated, median of 8 recordings")
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_minor_formatter(matplotlib.ticker.NullFormatter())
            axis.set_major_locator(matplotlib.ticker.LogLocator(subs=(1.0, 3.0) if lim[1] / lim[0] < 100 else (1.0,)))
            axis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    fig.tight_layout()
    return png(fig)


def rasters(d, stream):
    import matplotlib.pyplot as plt

    real = [r for r in d["real"] if r["stream"] == stream]
    out = []
    for r in real:
        first = {x["kind"]: x for x in d["sims"] if x["slice_id"] == r["slice_id"]
                 and x["stream"] == stream and "trains_sec" in x}
        fig, axes = plt.subplots(4, 1, figsize=(11, 0.4 + 4 * max(0.55, r["n_roi"] * 0.021)),
                                 sharex=True)
        for ax, (what, x) in zip(axes, [("real", r)] + [(k, first[k]) for k in KINDS]):
            tr = sorted(x["trains_sec"], key=len, reverse=True)
            ax.eventplot([np.asarray(t) / 60 for t in tr], colors="k", linelengths=0.9,
                         linewidths=0.6, lineoffsets=-np.arange(len(tr)))
            ax.set(yticks=[], xlim=(0, r["L"] * 0.1 / 60))
            ax.set_ylabel(f"{what}\n{len(tr)} ROIs\n{sum(map(len, tr))} onsets", rotation=0,
                          ha="right", va="center", fontsize=8)
        axes[-1].set_xticks(range(0, 21, 5), [f"{m}m" for m in range(0, 21, 5)])
        fig.subplots_adjust(left=0.12, right=0.99, top=0.99, hspace=0.12,
                            bottom=0.3 / fig.get_figheight())
        out.append((r["slice_id"], png(fig)))
    return out


def build(d, stream):
    thr, figs = d["threshold"], []
    key = "".join(f"<span style='color:{INK[k]}'>{g}</span> {k} &nbsp; "
                  for k, g in zip(KINDS, "●■▲"))
    figs.append(("simulated against real, every recording",
                 key + "open: the twin was built from this quantity · line: equal",
                 agreement(d, stream)))
    for sid, im in rasters(d, stream):
        figs.append((f"{sid}", "top to bottom: real, then one simulation (seed 1) of each kind", im))
    body = "".join(f"<figure><figcaption><b>Figure {i}, {n}.</b> {leg}</figcaption>"
                   f"<img alt='Figure {i}' src='data:image/png;base64,{im}'></figure>"
                   for i, (n, leg, im) in enumerate(figs, 1))
    notes = "".join(f"<li>{k.replace('|', ' · ')}: {', '.join(s['notes'])}</li>"
                    for k, s in d["specs"].items() if f"|{stream}|" in k and s["notes"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Paired simulations, {stream}, {thr}</title><style>
body{{font:14px/1.45 "Segoe UI",Helvetica,Arial,sans-serif;color:#111;background:#fff;margin:0}}
main{{max-width:1160px;margin:0 auto;padding:18px 20px 60px}} img{{max-width:100%;display:block}}
figure{{margin:18px 0 0}} h1{{font-size:20px}} p,li{{max-width:980px}}</style></head><body><main>
<h1>Real baselines and their paired simulations · {stream} stream · {thr}</h1>{body}
<p><b>What is drawn.</b> Each real recording's 20-minute baseline and simulations built from that
recording's own values. <b>cumulant</b>: participants and event rate from the pair and triple
counts. <b>peak</b>: one planted event per event the floor finds, at its peak ROI count less chance.
<b>bench</b>: the peak twin's events at the present bench's participation. No participation
measure has passed its planted-against-recovered check, so every participation here is chosen, not
measured.</p>
<p><b>How to read Figure 1.</b> One mark per recording and construction. An open mark is a quantity
the twin was built from, so agreement there is expected and is not evidence (half-width sets the jitter); a filled mark is a
test. Total onset rate is matched by construction and is not drawn. Excess is observed cross-ROI
onset pairs over chance, minus 1. Values at or below zero cannot be drawn on a log axis and are
left out.</p>
<p><b>Values taken from the pool rather than the recording:</b></p><ul>{notes}</ul>
<p>ROI: region of interest, one per cell. {thr}: event threshold as a multiple of sigma_est, the
producer's noise estimate. Dataset: {d['dataset']['name']}. Display only; no detector was run and
no group is compared. Working material, not murderboarded.</p></main></body></html>"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--twins", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None, help="default: the darkroom")
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args(argv)
    import matplotlib
    matplotlib.use("Agg")
    sys.path[:0] = [str(REPO / "src"), str(REPO / "tools")]
    from bugarach import paths

    root = a.out or paths.darkroom() / "2026-12-01-revised-study-baseline" / "paired"
    for p in sorted(a.twins.glob("twins_*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out = root / d["threshold"]
        out.mkdir(parents=True, exist_ok=True)
        for stream in ("fast", "slow"):
            cmd = [sys.executable, str(REPO / "tools/naming/artifact_name.py"), "build", "--type",
                   "report", "--signal", "roi", "--stream", stream, "--treatment", "baseline",
                   "--groups", "di+male", "--win", "win20min", "--date", "20261201", "--ext", "html"]
            if d["threshold"] == "3x":
                cmd += ["--thr", "thr3x"]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(r.stderr)
            f = out / r.stdout.strip().splitlines()[-1]
            f.write_text(build(d, stream), encoding="utf-8")
            print("wrote", f.name)
            if a.png:
                from make_diagnostic import _render_png
                _render_png(f, f.with_suffix(".png"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

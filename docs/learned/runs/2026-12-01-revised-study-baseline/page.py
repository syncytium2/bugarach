#!/usr/bin/env python3
"""The baseline characterization as a page a person can read: one page per stream.

    python docs/learned/runs/2026-12-01-revised-study-baseline/page.py --out <dir>

Draws `baseline_characterization.json` (written by `characterize.py` beside this file) and
measures nothing. Every slice is a dot, drawn at 4 x sigma_est and at 3 x sigma_est and
joined by a line, so the line's slope is what the threshold does to that recording. The slice is
the unit (docs/adr/2026-12-01-9372-the-slice-is-the-unit-of-analysis.md): a slice keeps one colour throughout. Figures first, text last (ADR-0014); each figure is numbered.

One page per stream because the filename scheme names one stream per file.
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
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tools"))

THRS = ("4x", "3x")                     # left and right of each pair
MIN_EXPECTED_PAIRS = 5.0                # below this a recording's own correlogram is not read
#: Seven slices a group at most. DI in cool colours, MALE in warm ones; a slice keeps its colour
#: in every figure.
SHADES = {"DI": ("#08306B", "#2171B5", "#4FA3E0", "#005F56", "#1B9E77", "#66C2A5", "#54278F"),
          "MALE": ("#7F0000", "#CB181D", "#FB6A4A", "#8C4A00", "#D9820F", "#C2A000", "#AE017E")}
OFF = {"4x": -0.17, "3x": 0.17}


def _png(fig) -> str:
    import matplotlib.pyplot as plt

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _groups(rec, stream):
    S = rec["by_threshold"]["4x"]["streams"][stream]
    return [g for g in S["pooled"] if g != "all"]


def short(slice_id: str) -> str:
    return slice_id.split("_")[-1]


def count(rec, stream, thr, g) -> str:
    rs = [r for r in rec["by_threshold"][thr]["streams"][stream]["per_recording"] if r["group"] == g]
    k = sum(r["corr_expected_pairs_at_zero_lag"] >= MIN_EXPECTED_PAIRS for r in rs)
    return f"({k} of {len(rs)} slices readable)"


def correlograms(rec, stream, thr, colors) -> str:
    """Every slice's own correlogram on one plot, with the median slice of each group."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

    recs = rec["by_threshold"][thr]["streams"][stream]["per_recording"]
    fig, ax = plt.subplots(figsize=(11.2, 6.6))
    lags = np.arange(101) * 0.1
    y, ok = {}, {}
    for r in recs:
        sid = r["slice_id"]
        y[sid] = np.array([np.nan if v is None or v <= 0 else v for v in r["corr_times_chance"]])
        ok[sid] = r["corr_expected_pairs_at_zero_lag"] >= MIN_EXPECTED_PAIRS
        ax.plot(lags, y[sid], color=colors[sid], lw=1.4 if ok[sid] else 0.9,
                ls="-" if ok[sid] else ":", alpha=0.9 if ok[sid] else 0.55)
    for g in _groups(rec, stream):
        # an empty lag is zero pairs, not a missing value, so zeros stay in the median
        m = [np.array([0.0 if v is None else v for v in r["corr_times_chance"]])
             for r in recs if r["group"] == g and ok[r["slice_id"]]]
        if m:
            med = np.median(m, axis=0)
            ax.plot(lags, np.where(med > 0, med, np.nan), color="#000",
                    ls="-" if g == "DI" else "--", lw=3.2)
    ax.axhline(1, color="#999", lw=0.8)
    ax.set_yscale("log")
    ax.set_ylim(0.2, max(np.nanmax(v) for v in y.values()) * 1.25)
    ax.yaxis.set_major_locator(LogLocator(subs=(1.0, 2.0, 5.0), numticks=30))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.10g}"))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_xscale("symlog", linthresh=1.0)
    ax.set_xlim(0, 10)
    ax.set_xticks([0, 0.5, 1, 2, 5, 10])
    ax.set_xticklabels(["0", "0.5", "1", "2", "5", "10"])
    ax.set_xlabel("lag between onsets in two ROIs (s)")
    ax.set_ylabel("onset pairs (× chance)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    return _png(fig)


def dots(rec, stream, value, ylabel, log, colors, extra=None, floor_note=None) -> str:
    """One dot per slice at each threshold, joined; a bar at the median slice."""
    import matplotlib.pyplot as plt

    groups = _groups(rec, stream)
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    per = {thr: {r["slice_id"]: r for r in rec["by_threshold"][thr]["streams"][stream]["per_recording"]}
           for thr in THRS}
    ids = list(per["4x"])
    vals = {thr: {sid: value(per[thr][sid]) for sid in ids} for thr in THRS}
    finite = [v for thr in THRS for v in vals[thr].values() if v is not None and (v > 0 or not log)]
    lo, hi = min(finite), max(finite)
    edge = lo / 2.2 if log else lo - 0.12 * (hi - lo)       # where unreadable recordings sit
    any_unreadable = False
    for gi, g in enumerate(groups):
        members = [sid for sid in ids if per["4x"][sid]["group"] == g]
        spread = np.linspace(-0.07, 0.07, len(members)) if len(members) > 1 else [0.0]
        for sid, dx in zip(members, spread):
            col = colors[sid]
            pts = []
            for thr in THRS:
                v = vals[thr][sid]
                x = gi + OFF[thr] + dx
                if v is None or (log and v <= 0):
                    ax.scatter([x], [edge], s=34, facecolors="none", edgecolors=col, lw=1.1, zorder=3)
                    any_unreadable = True
                    pts.append(None)
                else:
                    ax.scatter([x], [v], s=34, color=col, zorder=3)
                    pts.append((x, v))
                if extra is not None and v is not None:
                    for w, e in extra(per[thr][sid]):
                        if e is not None and (e > 0 or not log):
                            ax.scatter([x + (0.035 if w == 2 else 0.07)], [e], s=9, color=col,
                                       alpha=0.45, zorder=2)
            if pts[0] and pts[1]:
                ax.plot([pts[0][0], pts[1][0]], [pts[0][1], pts[1][1]], color=col, lw=0.9, alpha=0.7)
        for thr in THRS:
            ok = [vals[thr][sid] for sid in members
                  if vals[thr][sid] is not None and (vals[thr][sid] > 0 or not log)]
            if ok:
                m = float(np.median(ok))
                ax.plot([gi + OFF[thr] - 0.13, gi + OFF[thr] + 0.13], [m, m], color="#111", lw=2.2,
                        zorder=4)
    ticks, labels = [], []
    for gi, g in enumerate(groups):
        for thr in THRS:
            ticks.append(gi + OFF[thr])
            labels.append(f"{g}\n{thr}")
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.55, len(groups) - 0.45)
    if log:
        from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

        ax.set_yscale("log")
        bottom, top = ax.get_ylim()
        ax.yaxis.set_major_locator(LogLocator(
            subs=(1.0, 2.0, 5.0) if top / bottom < 2000 else (1.0,), numticks=30))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.10g}"))
        ax.yaxis.set_minor_formatter(NullFormatter())
    if any_unreadable:
        ax.axhline(edge, color="#bbb", lw=0.6, ls=":")
        ax.text(len(groups) / 2 - 0.5, edge, floor_note or "not readable", ha="center", va="bottom",
                fontsize=7, color="#555")
    ax.set_ylabel(ylabel)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    return _png(fig)


def readable(key):
    def f(r):
        if r["corr_expected_pairs_at_zero_lag"] < MIN_EXPECTED_PAIRS:
            return None
        return r[key]
    return f


def times_chance(r):
    x = readable("corr_excess_at_zero_lag")(r)
    return None if x is None else 1.0 + x


def build(rec, stream) -> str:
    per4 = rec["by_threshold"]["4x"]["streams"][stream]["per_recording"]
    n_in = {}
    colors = {}
    for r in per4:
        k = n_in.get(r["group"], 0)
        colors[r["slice_id"]] = SHADES[r["group"]][k]
        n_in[r["group"]] = k + 1
    key = " ".join(
        f"<b style='margin-left:10px'>{g}</b>" + "".join(
            f'<span class="key" style="background:{colors[r["slice_id"]]};'
            f'border-color:{colors[r["slice_id"]]}"></span>{short(r["slice_id"])}'
            for r in per4 if r["group"] == g) for g in _groups(rec, stream))
    pair_key = ('<span class="line" style="border-top:2px solid #111"></span>median of the '
                "slices in that cluster · each slice is one dot at 4x and one at 3x, "
                "joined by a line")
    figs = [
        *[(f"the onset correlogram of every slice, {thr}", key +
           ' <span class="line" style="border-top:4px solid #000"></span>median DI slice ' + count(rec, stream, thr, "DI") +
           '
           '<span class="line" style="border-top:4px dashed #000"></span>median MALE slice ' + count(rec, stream, thr, "MALE") +
           '
           '<span class="line" style="border-top:1px dotted #555"></span>too few pairs to read',
           correlograms(rec, stream, thr, colors)) for thr in THRS],
        ("onset rate per ROI", key + " · " + pair_key,
         dots(rec, stream, lambda r: 60.0 * r["rate_hz"], "onsets per minute per ROI", True, colors)),
        ("height of the correlogram peak at zero lag", key,
         dots(rec, stream, times_chance,
              "onset pairs at zero lag (× chance)", True, colors,
              floor_note=f"open: fewer than {MIN_EXPECTED_PAIRS:.0f} pairs expected by chance")),
        ("width of the correlogram peak", key,
         dots(rec, stream, readable("corr_half_width_sec"),
              "half-width at half height (s)", False, colors,
              floor_note=f"open: fewer than {MIN_EXPECTED_PAIRS:.0f} pairs expected by chance")),
        ("excess onset pairs", key + " · large dot: 1 s window; small dots to its right: 2 s, then 4 s",
         dots(rec, stream, lambda r: r["cum"]["1.0"]["f2"], "excess onset pairs per second of window",
              True, colors,
              extra=lambda r: [(2, r["cum"]["2.0"]["f2"] / 2.0), (4, r["cum"]["4.0"]["f2"] / 4.0)],
              floor_note="open: no excess over the shifted copies")),
    ]
    P = {thr: rec["by_threshold"][thr]["streams"][stream]["pooled"]["all"] for thr in THRS}
    names = {thr: rec["by_threshold"][thr]["dataset"]["name"] for thr in THRS}
    body = "".join(
        f'<figure><figcaption><b>Figure {i}, {name}.</b> {legend}</figcaption>'
        f'<img alt="Figure {i}, {name}" src="data:image/png;base64,{png}"></figure>'
        for i, (name, legend, png) in enumerate(figs, 1))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Baseline onset timing, {stream} stream, 3x and 4x</title>
<style>
  body {{ font: 14px/1.45 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color: #111;
         background: #fff; margin: 0; }}
  main {{ max-width: 1120px; margin: 0 auto; padding: 18px 20px 60px; }}
  h1 {{ font-size: 20px; margin: 0 0 6px; }}
  p {{ margin: 6px 0; max-width: 980px; }}
  figure {{ margin: 18px 0 0; }}
  figcaption {{ color: #222; margin: 0 0 4px; max-width: 1080px; }}
  img {{ display: block; max-width: 100%; }}
  .key {{ display: inline-block; width: 10px; height: 10px; border-radius: 5px; vertical-align: -1px;
         margin: 0 3px 0 10px; border: 1px solid #111; }}
  .line {{ display: inline-block; width: 22px; height: 0; vertical-align: 4px; margin: 0 4px 0 10px; }}
  .how {{ color: #333; }}
  .note {{ color: #555; font-size: 13px; }}
</style></head><body><main>
<h1>Baseline onset timing · {stream} stream · thresholds 4x and 3x</h1>
{body}
<p class="how"><b>What is measured.</b> Each recording's baseline analysis window only
(1,200 s per slice, {P['4x']['baseline_minutes']:.0f} min in all), in the {stream} stream as
exported. {P['4x']['recordings']} slices;
{P['4x']['rois']} ROIs (regions of interest, one per cell) and {P['4x']['onsets']:,} onsets at 4x,
{P['3x']['rois']} ROIs and {P['3x']['onsets']:,} onsets at 3x. "4x" and "3x" are the event
threshold, 4 or 3 times sigma_est, the producer's estimate of each trace's noise. No event of
coordinated activity is defined and no model is fitted. DI and MALE are shown apart to describe
the data for building synthetic recordings; nothing here tests one group against the other.</p>
<p class="how"><b>Figures 1 and 2, the onset correlogram of every slice, 4x and 3x.</b> Each
line is one slice. For every pair of different ROIs in that slice, the lag between an onset in one
and an onset in the other is counted in steps of one frame (0.1 s), and divided by the count
expected if the two ROIs were unrelated. 1 (the grey line) is chance; 5 is five times as many pairs
as chance. A peak at short lags is onsets shared between ROIs. The thick lines are the median over
slices, so every slice counts once, however many pairs it holds. A slice with fewer than
{MIN_EXPECTED_PAIRS:.0f} pairs expected by chance at zero lag is dotted and left out of the median.
A lag with no pairs at all leaves a gap in a slice's line and counts as zero in the median. The lag
axis is linear to 1 s and logarithmic beyond; the vertical axis is logarithmic.</p>
<p class="how"><b>Figure 3, onset rate per ROI.</b> The mean over a slice's ROIs of onsets per
minute.</p>
<p class="how"><b>Figures 4 and 5, the peak of each slice's own correlogram.</b> Its height at
zero lag, and its half-width at half height after the level at 5 to 10 s is subtracted. A narrower
peak means shared onsets are more tightly timed. A slice with fewer than
{MIN_EXPECTED_PAIRS:.0f} pairs expected by chance at zero lag has too few onsets for its own peak
to be read, and is drawn open on the dotted line at the bottom.</p>
<p class="how"><b>Figure 6, excess onset pairs.</b> Onsets of all ROIs are counted in a sliding
window. The number of onset pairs in a window beyond what independent ROIs would give, minus the
same count after every ROI's train is shifted in time by its own amount, divided by the window's
length. It grows with how often onsets are shared and with how many ROIs share them.</p>
<p class="note">Datasets: {names['4x']} and {names['3x']}. Working material, not
murderboarded. Record: docs/learned/runs/2026-12-01-revised-study-baseline/ in the
bugarach repository.</p>
</main></body></html>
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="destination (default: the darkroom)")
    ap.add_argument("--png", action="store_true", help="also write a flat .png of each page")
    a = ap.parse_args(argv)
    import matplotlib
    matplotlib.use("Agg")
    from bugarach import paths

    out = a.out or paths.darkroom() / "2026-12-01-revised-study-baseline"
    out.mkdir(parents=True, exist_ok=True)
    rec = json.loads((HERE / "baseline_characterization.json").read_text(encoding="utf-8"))
    for stream in rec["by_threshold"]["4x"]["streams"]:
        name = subprocess.run(
            [sys.executable, str(REPO / "tools/naming/artifact_name.py"), "build", "--type", "report",
             "--signal", "roi", "--stream", stream, "--treatment", "baseline", "--groups", "di+male",
             "--win", "win20min", "--date", "20261201", "--ext", "html"],
            capture_output=True, text=True)
        if name.returncode != 0 or not name.stdout.strip():
            raise SystemExit(f"naming tool refused: {name.stderr or name.stdout}")
        html = out / name.stdout.strip().splitlines()[-1]
        html.write_text(build(rec, stream), encoding="utf-8")
        print("wrote", html.name)
        if a.png:
            from make_diagnostic import _render_png
            shot = html.with_suffix(".png")
            print("wrote" if _render_png(html, shot, scale=2) else "no PNG for", shot.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

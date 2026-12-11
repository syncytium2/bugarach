#!/usr/bin/env python3
"""Where every recording sits on every feature a bench plants: the coverage gate.

    python tools/measure_coverage.py --stage1 <stage 1 run folder> --out <folder>
    python tools/measure_coverage.py --role apv-cnqx-then-gz_3x_20261209_v2 --stage1 <3x run> --out <folder>

**Why this exists.** [ADR 2026-11-24-1063](../docs/adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md),
decision 5 (accepted 2026-12-08): before a bench is built, every real recording's features are
placed against the bench's span, per stream and threshold, and the span is taken over **all**
the folder's baseline recordings, every group together. This tool writes that placement. It
measures each recording on its own; the stage 1 tools measure the folder pooled.

**What it measures, per recording and stream (fast, slow, combined),** on the baseline analysis
window, spliced at gaps, exactly as the stage 1 tools read it:

* ``rois``, ``participation_clustering`` (median participants over ROIs, at K = 4) and the onset
  trains: ``remeasure_bench._measure_recording``, the bench's own measurement;
* ``background_per_min``: mean onset rate per ROI minus the recording's coordinated share, the
  bench's definition (``remeasure_bench._values``), with the share read from the stage 1
  coordination-rates record;
* ``bg_rate_shape`` and ``bg_burst_shape_{300,60}s``: ``fit_background_shape.fit`` and
  ``fit_burst`` on this recording alone. Only where the recording passes that tool's own floors;
  a fit on one small recording can be unstable (ADR, Consequences), and the twin then takes the
  pooled shape, which the record says;
* ``events_per_hour``, ``median_gap_sec`` and
  ``participation_peaks`` (each event's peak ROI count over the recording's ROIs, median over its
  events): the stage 1 intervals record;
* ``jitter_sec``: this recording's cross-ROI correlogram half-width
  (``measure_jitter_correlogram.hwhm``), converted with the calibration curve in the stage 1
  jitter record. Empty where the recording has no measurable peak or the curve is not monotone;
* ``width_median_sec``: the median exported event width in the window;
* ``excess_0_to_0p3s``: observed over chance cross-ROI onset pairs at lag 0 to 0.3 s, minus 1.
  **Not a bench input**: it is the realism readout twins are checked on (decision 6).

Close-event separation is a set difficulty axis, not a measurement (ADR-0022), so it has no
column. The intervals record cannot show it either: it merges events closer than its 2 s window,
so no gap it reports is under 2 s.

**The span** (decision 2, Tony's ruling 2026-12-08): per stream and feature, 5 levels from the
minimum to the maximum over the recordings, plus one beyond each end, 7 in all. Log-spaced where
the maximum is more than ten times the minimum. A level beyond an end that would leave the
feature's domain (a share outside 0 to 1, a count or rate at or below 0) is dropped and the
record says so. The shipped bench's values are placed beside the span, for the record of what
the present bench misses.

**Groups appear only as a column**, to say where each recording sits. Nothing here compares them
(ADR-0017), and the span is taken over every recording together.

Writes ``coverage.csv`` (one row per recording and stream), ``coverage.json`` (the spans, the
bench's values, which recordings set each end, and which twins fall back to a pooled value) and
one figure per stream, named under the estate scheme (``tools/naming``), numbered from
``--figure``.
"""

from __future__ import annotations

import argparse
import csv
import importlib
import json
import math
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

STREAMS = ("fast", "slow", "combined")
EXCESS_FRAMES = 3                       # lag bins of 0.1 s: 0 to 0.3 s
LEVELS_IN_RANGE = 5
LOG_ABOVE = 10.0                        # max/min ratio above which levels are log-spaced
SURROGATES = 200                        # only participants and ROI count are read from it
SHAPE_BOUND = 0.99e4
"""``fit_background_shape.fit`` searches shapes up to 1e4; a fit there is a flat field."""

FEATURES = (
    # name, domain ("count", "positive", "share"), unit
    ("rois", "count", "ROIs"),
    ("background_per_min", "positive", "onsets per minute per ROI"),
    ("bg_rate_shape", "positive", "Gamma shape, dimensionless"),
    ("bg_burst_shape_300s", "positive", "Gamma shape, dimensionless"),
    ("bg_burst_shape_60s", "positive", "Gamma shape, dimensionless"),
    ("events_per_hour", "positive", "coordinated events per hour"),
    ("median_gap_sec", "positive", "s between coordinated events"),
    ("participation_clustering", "share", "share of ROIs"),
    ("participation_peaks", "share", "share of ROIs"),
    ("jitter_sec", "positive", "s"),
    ("width_median_sec", "positive", "s"),
)
"""The generator's inputs, as decision 1 lists them. Participation has two instruments that
disagree; both are placed until stage 3 decides between them (decision 3)."""

READOUTS = (("excess_0_to_0p3s", "pairs over chance minus 1, dimensionless"),)


def window_widths(st, lo: float, hi: float) -> list[float]:
    """Every exported event width whose onset falls in ``[lo, hi)``, on the clock the window is
    on. Shared with ``tools/build_twins.py``, so a twin's widths are the ones placed here."""
    widths = []
    for on, w in zip(st.t50rise or st.locs, st.width):
        on, w = np.asarray(on, float), np.asarray(w, float)
        keep = np.isfinite(on) & (on >= lo) & (on < hi) & np.isfinite(w)
        widths.extend(w[keep].tolist())
    return widths


def _measure(args):
    """One recording and stream. Top level, so Windows can spawn it."""
    folder, index, stream = args
    import fit_background_shape as fb
    import measure_jitter_correlogram as mjc
    import remeasure_bench as rb

    rec = rb._measure_recording((folder, index, stream, SURROGATES))
    out = {"slice_id": rec["slice_id"], "stream": stream, "skipped": rec["skipped"]}
    if rec["skipped"]:
        return out
    s, _ = rb.load_measured(folder, index, stream)
    out["group"] = str(s.meta.get("group_id") or "").strip().upper() or None
    counts = np.array([len(t) for t in rec["trains"]], float)
    out.update(rois=int(rec["n_roi"]), dur=float(rec["dur"]),
               mean_rate_hz=float(np.mean(counts / rec["dur"])),
               participation_clustering=(float(rec["part_n_obs"]) / rec["n_roi"]
                                         if rec["n_roi"] and np.isfinite(rec["part_n_obs"])
                                         else float("nan")),
               shape_usable=bool(rec["shape_usable"]))
    if rec["shape_usable"]:
        trains = [np.asarray(t, float) for t in rec["trains"]]
        out["bg_rate_shape"] = float(fb.fit([counts]))
        for b in (300.0, 60.0):
            out[f"bg_burst_shape_{b:.0f}s"] = float(fb.fit_burst([(trains, rec["dur"])], b))
        # A fit at the optimiser's upper bound found no spread at all: a flat field, whose
        # shape is unbounded. It is listed, not taken as the end of a span.
        out["at_fit_bound"] = []
        for k in ("bg_rate_shape", "bg_burst_shape_300s", "bg_burst_shape_60s"):
            if out[k] >= SHAPE_BOUND:
                out[k] = float("nan")
                out["at_fit_bound"].append(k)

    widths = window_widths(s.streams[stream], *rec["window"])
    out["width_median_sec"] = float(np.median(widths)) if widths else float("nan")

    real = mjc._real((folder, index, stream))
    if real is not None:
        _, o, e = real
        out["hwhm_sec"] = mjc.hwhm(o, e)
        with np.errstate(invalid="ignore", divide="ignore"):
            out["excess_0_to_0p3s"] = float(o[:EXCESS_FRAMES].sum() / e[:EXCESS_FRAMES].sum() - 1.0)
    return out


def _check(path: Path, name: str) -> dict:
    rec = json.loads(path.read_text(encoding="utf-8"))
    got = (rec.get("dataset") or {}).get("name")
    if got != name:
        raise SystemExit(f"{path} was measured on {got!r}, but this run reads {name!r}. Run stage 1 "
                         "on this folder first; a coverage report mixing two exports places "
                         "recordings from neither.")
    return rec


def _from_intervals(folder: Path, name: str):
    summ = _check(folder / "summary.json", name)
    del summ
    win = defaultdict(lambda: [0.0, 0, 0])
    with (folder / "windows.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            w = win[(r["stream"], r["slice_id"])]
            w[0] += float(r["hours"])
            w[1] += int(r["n_events"])
            w[2] = max(w[2], int(r["n_roi"]))
    peaks, gaps = defaultdict(list), defaultdict(list)
    with (folder / "events.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            peaks[(r["stream"], r["slice_id"])].append(int(r["peak_count"]))
    with (folder / "gaps.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            gaps[(r["stream"], r["slice_id"])].append(float(r["gap_sec"]))
    out = {}
    for key, (hours, n_ev, n_roi) in win.items():
        p, g = peaks.get(key, []), gaps.get(key, [])
        out[key] = dict(
            events_per_hour=n_ev / hours if hours else float("nan"),
            participation_peaks=float(np.median(p)) / n_roi if p and n_roi else float("nan"),
            median_gap_sec=float(np.median(g)) if g else float("nan"))
    return out


def levels(values, domain):
    """The 7 levels of decision 2 over ``values``: 5 in range, one beyond each end."""
    v = np.asarray([x for x in values if x is not None and np.isfinite(x)], float)
    if v.size < 2 or v.min() == v.max():
        return None
    lo, hi = float(v.min()), float(v.max())
    log = lo > 0 and hi / lo > LOG_ABOVE
    if log:
        step = (math.log(hi) - math.log(lo)) / (LEVELS_IN_RANGE - 1)
        inner = [math.exp(math.log(lo) + k * step) for k in range(LEVELS_IN_RANGE)]
        below, above = math.exp(math.log(lo) - step), math.exp(math.log(hi) + step)
    else:
        step = (hi - lo) / (LEVELS_IN_RANGE - 1)
        inner = [lo + k * step for k in range(LEVELS_IN_RANGE)]
        below, above = lo - step, hi + step
    dropped = []
    if below <= 0:
        dropped.append(f"below {below:.4g}: not above 0")
        below = None
    if domain == "share" and above > 1:
        dropped.append(f"above {above:.4g}: a share over 1")
        above = None
    if domain == "count":
        inner = [round(x) for x in inner]
        below = None if below is None else max(round(below), 1)
        above = None if above is None else round(above)
    lv = ([below] if below is not None else []) + inner + ([above] if above is not None else [])
    return {"min": lo, "max": hi, "spacing": "log" if log else "linear",
            "levels": lv, "dropped": dropped}


def bench_values(stream: str) -> dict:
    """What the shipped bench plants, in this record's units."""
    b = importlib.import_module({"fast": "bugarach.bench", "slow": "bugarach.bench_slow",
                                 "combined": "bugarach.bench_combined"}[stream])
    br = b.BENCH_RECORDING
    burst = br["bg_burst_shape"]
    bins = br["bg_burst_bin_sec"]
    burst, bins = (burst if isinstance(burst, tuple) else (burst,),
                   bins if isinstance(bins, tuple) else (bins,))
    out = {"rois": [br["n_roi"]],
           "background_per_min": [60.0 * r["bg_rate_hz"] for r in b.REGIMES.values()],
           "bg_rate_shape": [br["bg_rate_shape"]],
           "participation_clustering": list(br["participation"]),
           "participation_peaks": list(br["participation"]),
           "jitter_sec": [br["jitter_sec"]],
           "events_per_hour": [3600.0 * sum(br["n_per_level"]) / br["duration_sec"]]}
    for sh, bn in zip(burst, bins):
        out[f"bg_burst_shape_{bn:.0f}s"] = [sh]
    return out


def figure_name(stream: str, threshold: str, date: str, groups) -> str:
    """The figure's file name under the estate scheme (vendored ``tools/naming``): a per-slice
    swarm, baseline window only, one stream."""
    from naming import artifact_name

    return artifact_name.build(
        artifact_name.load_codes(), type="swarm", ext="png", date=date, signal="roi",
        stream=stream, treatment="baseline", groups="-".join(g.lower() for g in groups),
        win="win20min", thr=threshold)


def figure(rows, spans, benches, stream: str, path: Path, title: str) -> None:
    """One stream: a row per feature, a dot per recording."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from bugarach.groups import in_group_order

    feats = [f for f, _, _ in FEATURES]
    units = {f: u for f, _, u in FEATURES}
    groups = in_group_order(sorted({r["group"] for r in rows if r.get("group")}))
    # Reds and pinks for females, blues for males (CLAUDE.md plot conventions).
    palette = {"DI": "#c0392b", "OVX": "#e377c2", "MALE": "#1f5fa8", "ORX": "#5fa8d3"}
    fig, axes = plt.subplots(len(feats), 1, figsize=(8, 1.5 * len(feats)), squeeze=False)
    for j, stream in enumerate([stream]):
        for i, f in enumerate(feats):
            ax = axes[i][j]
            sp = spans.get(stream, {}).get(f)
            sel = [r for r in rows if r["stream"] == stream]
            for k, g in enumerate(groups):
                xs = [r.get(f) for r in sel if r.get("group") == g]
                xs = [x for x in xs if x is not None and np.isfinite(x)]
                ax.scatter(xs, np.full(len(xs), 0.6 - 0.25 * k), s=22, color=palette.get(g, "0.4"),
                           label=g if (i == 0 and j == 0) else None, zorder=3)
            if sp:
                for x in sp["levels"]:
                    ax.axvline(x, color="0.75", lw=0.8, zorder=1)
                if sp["spacing"] == "log":
                    ax.set_xscale("log")
            for x in benches.get(stream, {}).get(f, []):
                ax.scatter([x], [-0.2], marker="v", s=40, color="black", zorder=3,
                           label="shipped bench" if (i == 0 and j == 0) else None)
            ax.set_ylim(-0.5, 1.0)
            ax.set_yticks([])
            if j == 0:
                ax.set_ylabel(f.replace("_", " ") + f"\n({units[f]})", fontsize=7, rotation=0,
                              ha="right", va="center")
            ax.tick_params(axis="x", labelsize=7)
    fig.legend(loc="upper right", fontsize=8, ncol=len(groups) + 1, frameon=False,
               bbox_to_anchor=(1.0, 0.985))
    fig.suptitle(title, fontsize=9, x=0.01, y=0.998, ha="left", va="top", wrap=True)
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--role", default="default",
                    help="the declared table to read (default: the default)")
    ap.add_argument("--stage1", type=Path, required=True,
                    help="the stage 1 run folder for the same table: rates/, intervals/, jitter/")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--figure", type=int, default=1,
                    help="the first figure's number on the page that shows them; the streams "
                         "take it and the next two (default 1)")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)

    from bugarach import dataset
    from bugarach.io import load_folder

    dataset.refuse_if_contaminated(a.role)
    folder = dataset.current(a.role)
    stamp = dataset.stamp(a.role)
    name = stamp["name"]
    n = len(load_folder(folder))

    rates = _check(a.stage1 / "rates" / "coordination_rates.json", name)
    jitter = _check(a.stage1 / "jitter" / "jitter_correlogram.json", name)
    intervals = _from_intervals(a.stage1 / "intervals", name)

    tasks = [(str(folder), i, s) for s in STREAMS for i in range(n)]
    with ProcessPoolExecutor(a.jobs) as ex:
        recs = list(ex.map(_measure, tasks))

    skipped = [dict(slice_id=r["slice_id"], stream=r["stream"], why=r["skipped"])
               for r in recs if r["skipped"]]
    rows = []
    for r in recs:
        if r["skipped"]:
            continue
        stream, sid = r["stream"], r["slice_id"]
        shares = {x["slice_id"]: x.get("share_hz")
                  for x in rates["streams"].get(stream, {}).get("per_recording", [])}
        share = shares.get(sid)
        r["background_per_min"] = (60.0 * max(r["mean_rate_hz"] - share, 0.0)
                                   if share is not None else float("nan"))
        r.update(intervals.get((stream, sid), {}))
        cal = (jitter["streams"].get(stream) or {}).get("hwhm") or {}
        h = r.get("hwhm_sec", float("nan"))
        if cal.get("calibration_monotone") and np.isfinite(h):
            js = sorted((float(k), v) for k, v in cal["calibration_sec"].items())
            r["jitter_sec"] = float(np.interp(h, [w for _, w in js], [j for j, _ in js],
                                              left=np.nan, right=np.nan))
        else:
            r["jitter_sec"] = float("nan")
        rows.append(r)

    spans, benches, ends, pooled = {}, {}, {}, {}
    for stream in STREAMS:
        sel = [r for r in rows if r["stream"] == stream]
        benches[stream] = bench_values(stream)
        spans[stream], ends[stream], pooled[stream] = {}, {}, {}
        for f, domain, _ in FEATURES:
            vals = [r.get(f, float("nan")) for r in sel]
            spans[stream][f] = levels(vals, domain)
            fin = [(v, r["slice_id"]) for v, r in zip(vals, sel) if v is not None and np.isfinite(v)]
            if fin:
                ends[stream][f] = {"min": min(fin)[1], "max": max(fin)[1]}
            flat = sorted(r["slice_id"] for r in sel if f in r.get("at_fit_bound", []))
            pooled[stream][f] = sorted(r["slice_id"] for v, r in zip(vals, sel)
                                       if (v is None or not np.isfinite(v))
                                       and r["slice_id"] not in flat)
            if flat:
                pooled[stream][f + " (flat: fit at its bound, no spread)"] = flat
            out_of = [x for x in benches[stream].get(f, [])
                      if spans[stream][f] and not (spans[stream][f]["min"] <= x <= spans[stream][f]["max"])]
            if spans[stream][f] is not None:
                spans[stream][f]["bench_outside_range"] = out_of

    cols = (["slice_id", "group", "stream"] + [f for f, _, _ in FEATURES]
            + [f for f, _ in READOUTS] + ["shape_usable"])
    with (a.out / "coverage.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows, key=lambda r: (STREAMS.index(r["stream"]), r["slice_id"])):
            w.writerow({k: (round(v, 5) if isinstance(v, float) and np.isfinite(v)
                            else ("" if isinstance(v, float) else v))
                        for k, v in r.items() if k in cols})

    rec = {"dataset": stamp, "recordings": n, "streams": list(STREAMS),
           "adr": "2026-11-24-1063, decisions 1, 2 and 5",
           "levels": {"in_range": LEVELS_IN_RANGE, "beyond_each_end": 1,
                      "log_spaced_above_ratio": LOG_ABOVE},
           "units": {f: u for f, _, u in FEATURES} | dict(READOUTS),
           "spans": spans, "shipped_bench": benches, "ends_set_by": ends,
           "takes_pooled_value": pooled, "skipped": skipped,
           "stage1": str(a.stage1.as_posix())}
    (a.out / "coverage.json").write_text(json.dumps(rec, indent=1, default=float) + "\n",
                                         encoding="utf-8")
    import datetime as _dt
    import re

    from bugarach.groups import in_group_order

    thr = re.search(r"thr(\d+x)", name)
    thr = f"thr{thr.group(1)}" if thr else None
    groups = in_group_order(sorted({r["group"] for r in rows if r.get("group")}))
    date = _dt.date.today().strftime("%Y%m%d")
    for k, stream in enumerate(STREAMS):
        fname = figure_name(stream, thr, date, groups)
        figure(rows, spans, benches, stream, a.out / fname,
               f"Figure {a.figure + k}. {stream.capitalize()} stream, {thr[3:] if thr else ''}: "
               f"every recording on every bench feature (baseline). Grey lines: the 7 sweep "
               f"levels. Black triangles: the shipped bench.")
        print(f"wrote {a.out / fname}", file=sys.stderr)
    print(f"wrote {a.out / 'coverage.csv'} ({len(rows)} rows, {len(skipped)} skipped), "
          f"coverage.json", file=sys.stderr)
    for stream in STREAMS:
        for f, _, _ in FEATURES:
            sp = spans[stream][f]
            if sp is None:
                print(f"{stream:9} {f:26} no span (fewer than 2 values)")
                continue
            bo = sp["bench_outside_range"]
            flat = pooled[stream].get(f + " (flat: fit at its bound, no spread)", [])
            print(f"{stream:9} {f:26} {sp['min']:.4g} to {sp['max']:.4g} ({sp['spacing']}); "
                  f"pooled for {len(pooled[stream][f])}"
                  + (f"; flat for {len(flat)}" if flat else "")
                  + (f"; shipped bench outside: {', '.join(f'{x:.4g}' for x in bo)}" if bo else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

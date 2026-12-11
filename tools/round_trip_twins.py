#!/usr/bin/env python3
"""Planted against recovered on the twins: does each instrument recover what a twin plants?

    python tools/round_trip_twins.py --twins docs/learned/twins/<role> --stage1 <stage 1 run> \\
        --coverage <coverage folder> [--seeds 3] [--jobs 12] [--out <folder>]

**Why this exists.** [ADR 2026-11-24-1063](../docs/adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md),
decision 3: the instrument that sets a feature's value must recover what is planted, within 10 %
at the median, at the values it will set, before a bench is built from it. The twins
(``tools/build_twins.py``) are those values. This tool makes every twin at several seeds, runs on
it the same measuring code that measured the real recording, and divides recovered by planted.
Where two participation instruments disagree, this is the check stage 3 decides on.

**What is measured, and with what** — the coverage report's own instruments, on the twin's
single planted stream over its whole duration:

* ``participation_peaks``: ADR-0008's floor on the 2 s co-activity count, one event per run
  above it, merged under 2 s (``measure_real_intervals.events_of``), median peak count over ROIs;
* ``participation_clustering``: ``assess_coactivity`` at K = 4, median participants over ROIs;
* ``events_per_hour``: the peaks instrument's event count;
* ``median_gap_sec``: the gaps between those events;
* ``background_per_min``: mean onset rate per ROI minus the coordinated share
  (``measure_coordination_rates``, fixed model, 1 s window, f3/f2 pooled over the record's twins,
  as stage 1 pools it over the folder's recordings);
* ``jitter_sec``: the cross-ROI correlogram half-width (``measure_jitter_correlogram.hwhm``),
  through the stage 1 jitter record's calibration curve, as the coverage report converts it;
* ``bg_rate_shape`` and ``bg_burst_shape_<bin>``: ``fit_background_shape.fit`` and ``fit_burst``
  on all onsets, as the coverage report fits a real recording;
* ``width_median_sec``: median exported event width.

**Planted** is the generator's truth: the median planted participants over ROIs, the planted
events' count and gaps, the planted background rate, jitter and shapes, the width table's median.
Both participation instruments are compared with the same planted participation.

**The gate.** Per feature: recovered ÷ planted for every twin and seed where both are finite, the
median of those, and ``pass`` when it lies within 10 % of 1. A feature with no finite pair says so.
Beside it, report only: each twin's recovered value against its real recording's measured value
(``coverage.csv``), and the realism readout of decision 6, ``excess_0_to_0p3s``, twin against real.

Writes ``round_trip.csv`` (one row per twin, seed and feature) and ``round_trip.json`` (the gate
per record and feature), each carrying the dataset the twins were measured on.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tools"))

TOLERANCE = 0.10
SURROGATES = 200          # as the coverage report: only participants and ROI count are read
FEATURES = ("participation_peaks", "participation_clustering", "events_per_hour",
            "median_gap_sec", "background_per_min", "jitter_sec", "bg_rate_shape",
            "bg_burst_shape_300s", "bg_burst_shape_60s", "width_median_sec")
#: Each feature's planted counterpart: both participation instruments answer to one plant.
PLANTED_AS = {"participation_clustering": "participation_peaks"}


def planted(entry: dict, gt, dur: float) -> dict:
    from bugarach.simulate import MEASURED_WIDTH_QUANTILE_LEVELS as LEVELS

    p = entry["params"]
    n = p["n_roi"]
    ev = sorted(gt.events, key=lambda e: e.time)
    out = {"events_per_hour": len(ev) / (dur / 3600.0),
           "participation_peaks": (float(np.median([e.n_part for e in ev])) / n
                                   if ev else float("nan")),
           "median_gap_sec": (float(np.median(np.diff([e.time for e in ev])))
                              if len(ev) > 1 else float("nan")),
           "background_per_min": 60.0 * p["bg_rate_hz"],
           "jitter_sec": p["jitter_sec"] if ev else float("nan"),
           "bg_rate_shape": p["bg_rate_shape"],
           "width_median_sec": float(np.interp(50.0, LEVELS, p["width_quantiles"]))}
    for b, k in zip(np.atleast_1d(p["bg_burst_bin_sec"]), np.atleast_1d(p["bg_burst_shape"])):
        out[f"bg_burst_shape_{b:.0f}s"] = k
    return out


def _one(args):
    """One twin at one seed: planted, recovered, and the raw material the pooled share needs."""
    path, idx, seed = args
    import fit_background_shape as fb
    import measure_coordination_rates as mcr
    import measure_coverage as mc
    import measure_jitter_correlogram as mjc
    import measure_real_intervals as mri
    from bugarach import event_floor as ef
    from bugarach.assess import assess_coactivity
    from bugarach.bench import STREAM
    from bugarach.twins import make_twin

    rec = json.loads(Path(path).read_text(encoding="utf-8"))
    entry = rec["twins"][idx]
    s, gt = make_twin(entry, seed)
    dur = float(entry["params"]["duration_sec"])
    dt = s.require_dt()
    st = s.streams[STREAM]
    onsets = [np.sort(np.asarray(v, float)[np.isfinite(v)]) for v in (st.t50rise or st.locs)]
    onsets = [v[(v >= 0) & (v < dur)] for v in onsets]
    n = len(onsets)
    L = int(round(dur / dt))
    frames = [np.unique(np.floor(v / dt + 1e-9).astype(np.int64)) for v in onsets]
    got = {}

    wf = max(1, int(round(mri.MERGE_SEC / dt)))
    try:
        f = ef.window_floor(frames, L, dt, key=("round-trip", entry["recording"], seed))
        evs = mri.events_of(ef.coactive_counts(frames, L, wf), f.floor, dt, wf, 0.0)
    except ValueError:
        evs = None
    if evs is not None:
        got["events_per_hour"] = len(evs) / (dur / 3600.0)
        got["participation_peaks"] = (float(np.median([c for _, c in evs])) / n
                                      if evs else float("nan"))
        got["median_gap_sec"] = (float(np.median(np.diff([t for t, _ in evs])))
                                 if len(evs) > 1 else float("nan"))

    a = next(r for r in assess_coactivity(s, stream=STREAM, window=(0.0, dur),
                                          n_surrogates=SURROGATES, min_rois=(4,))
             if r.min_rois == 4)
    got["participation_clustering"] = (float(a.part_n_obs) / a.n_roi
                                       if a.n_roi and np.isfinite(a.part_n_obs) else float("nan"))

    counts = np.array([len(v) for v in onsets], float)
    got["mean_rate_hz"] = float(np.mean(counts / dur))
    if dur >= fb.MIN_DURATION_SEC and counts.sum() >= fb.MIN_EVENTS and n >= fb.MIN_ROIS:
        got["bg_rate_shape"] = float(fb.fit([counts]))
        for b in (300.0, 60.0):
            got[f"bg_burst_shape_{b:.0f}s"] = float(fb.fit_burst([(onsets, dur)], b))
        # At the optimiser's bound the fit found no spread: no value, as the coverage report has it.
        for k in ("bg_rate_shape", "bg_burst_shape_300s", "bg_burst_shape_60s"):
            if got[k] >= mc.SHAPE_BOUND:
                got[k] = float("nan")

    jt = [np.round(v / mjc.DT).astype(int) for v in onsets]
    o, e = mjc.pairs(jt, int(round(dur / mjc.DT)))
    got["hwhm_sec"] = mjc.hwhm(o, e)
    with np.errstate(invalid="ignore", divide="ignore"):
        got["excess_0_to_0p3s"] = float(o[:3].sum() / e[:3].sum() - 1.0)

    widths = [w for v, ws in zip(st.t50rise or st.locs, st.width)
              for t, w in zip(v, ws) if np.isfinite(t) and 0 <= t < dur and np.isfinite(w)]
    got["width_median_sec"] = float(np.median(widths)) if widths else float("nan")

    rt = [np.minimum(np.unique(np.round(v / mcr.DT).astype(int)), int(round(dur / mcr.DT)) - 1)
          for v in onsets]
    m = mcr.measure(rt, int(round(dur / mcr.DT)), np.random.RandomState(seed), windows=(mcr.PRIMARY_W,))
    return dict(path=path, recording=entry["recording"], stream=rec["stream"],
                instrument=rec["participation_instrument"], seed=seed,
                planted=planted(entry, gt, dur), got=got, rates=m)


def gate(rows):
    """Per feature: the median of recovered ÷ planted and whether it is within tolerance."""
    out = {}
    for f in FEATURES:
        r = [x["ratio"] for x in rows if x["feature"] == f and np.isfinite(x["ratio"])]
        if not r:
            out[f] = {"n": 0, "median_ratio": None, "pass": None,
                      "why": "no twin and seed where both planted and recovered are finite"}
            continue
        med = float(np.median(r))
        out[f] = {"n": len(r), "median_ratio": med, "q25": float(np.percentile(r, 25)),
                  "q75": float(np.percentile(r, 75)), "pass": bool(abs(med - 1.0) <= TOLERANCE)}
    return out


SHORT = {"participation_peaks": "participation\n(peaks)",
         "participation_clustering": "participation\n(clustering)",
         "events_per_hour": "events\nper hour", "median_gap_sec": "median\ngap",
         "background_per_min": "background\nrate", "jitter_sec": "jitter",
         "bg_rate_shape": "rate\nshape", "bg_burst_shape_300s": "burst shape\n300 s",
         "bg_burst_shape_60s": "burst shape\n60 s", "width_median_sec": "median\nwidth"}


def figure(records: dict, path: Path, number: int = 1) -> None:
    """One heatmap: a row per threshold, stream and instrument, a column per feature, the cell
    the median of recovered ÷ planted. Inside 10 % is pale, outside is coloured, by how far and
    which way. ``records``: threshold -> that threshold's ``round_trip.json``."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm

    rows, labels = [], []
    for thr, rec in records.items():
        for name, v in rec["records"].items():
            rows.append([v["gate"][f]["median_ratio"] for f in FEATURES])
            labels.append(f"{thr} · {v['stream']} · plant from {v['instrument']}")
    M = np.array([[np.nan if x is None else np.log2(x) for x in r] for r in rows])
    fig, ax = plt.subplots(figsize=(11, 0.34 * len(rows) + 1.6))
    im = ax.imshow(M, cmap="PuOr_r", norm=TwoSlopeNorm(0.0, -1.6, 1.6), aspect="auto")
    for i, r in enumerate(rows):
        for j, x in enumerate(r):
            if x is None:
                ax.text(j, i, "none", ha="center", va="center", fontsize=7, color="0.5")
                continue
            ok = abs(x - 1.0) <= TOLERANCE
            ax.text(j, i, f"{x:.2f}", ha="center", va="center", fontsize=7.5,
                    weight="normal" if ok else "bold", color="0.35" if ok else "black")
    ax.set_xticks(range(len(FEATURES)), [SHORT[f] for f in FEATURES], fontsize=8)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(labels)), labels, fontsize=8)
    ax.set_ylabel(f"{len(rows)} twin records (14 twins × 3 seeds each)")
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_ticks(np.log2([1 / 3, 0.5, 0.9, 1.1, 2, 3]), labels=["÷3", "÷2", "0.9", "1.1", "×2", "×3"])
    cb.set_label("median recovered ÷ planted (log scale); bold: outside 10 %", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "figure":
        # python tools/round_trip_twins.py figure <out.png> <threshold>=<round_trip.json> ...
        out = Path(argv[1])
        recs = {k: json.loads(Path(v).read_text(encoding="utf-8"))
                for k, v in (x.split("=", 1) for x in argv[2:])}
        figure(recs, out)
        print(out)
        return 0
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--twins", type=Path, required=True, help="a threshold's twin folder")
    ap.add_argument("--stage1", type=Path, required=True)
    ap.add_argument("--coverage", type=Path, required=True)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--out", type=Path, default=None, help="default: <twins>/round_trip")
    a = ap.parse_args(argv)
    import measure_coordination_rates as mcr
    from bugarach.twins import check_same_dataset

    out = a.out or a.twins / "round_trip"
    out.mkdir(parents=True, exist_ok=True)
    records = sorted(a.twins.glob("*_*.json"))
    recs = {p: json.loads(p.read_text(encoding="utf-8")) for p in records}
    jitter = json.loads((a.stage1 / "jitter" / "jitter_correlogram.json").read_text(encoding="utf-8"))
    cov = json.loads((a.coverage / "coverage.json").read_text(encoding="utf-8"))
    names = {f"twins_{p.stem}": r["dataset"]["name"] for p, r in recs.items()}
    check_same_dataset(jitter=jitter["dataset"]["name"], coverage=cov["dataset"]["name"], **names)
    name = jitter["dataset"]["name"]
    real = {}
    with (a.coverage / "coverage.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            real[(r["stream"], r["slice_id"])] = r

    tasks = [(str(p), i, seed) for p, r in recs.items() for i in range(len(r["twins"]))
             for seed in range(1, a.seeds + 1)]
    print(f"dataset: {name}; {len(records)} records, {len(tasks)} twin-seeds", file=sys.stderr)
    with ProcessPoolExecutor(a.jobs) as ex:
        res = list(ex.map(_one, tasks))

    rows, summary = [], {}
    for p in records:
        mine = [x for x in res if x["path"] == str(p)]
        stream = recs[p]["stream"]
        # The coordinated share as stage 1 takes it: f3/f2 pooled over the set, here the twins.
        shares = mcr.per_recording([x["rates"] for x in mine], mcr.PRIMARY_W, mcr.ADOPTED_MODEL)
        cal = (jitter["streams"].get(stream) or {}).get("hwhm") or {}
        js = (sorted((float(k), v) for k, v in cal["calibration_sec"].items())
              if cal.get("calibration_monotone") else None)
        mine_rows = []
        for x, sh in zip(mine, shares):
            g = x["got"]
            g["background_per_min"] = (60.0 * max(g["mean_rate_hz"] - sh["share"], 0.0)
                                       if np.isfinite(sh["share"]) else float("nan"))
            h = g.get("hwhm_sec", float("nan"))
            g["jitter_sec"] = (float(np.interp(h, [w for _, w in js], [j for j, _ in js],
                                               left=np.nan, right=np.nan))
                               if js and np.isfinite(h) else float("nan"))
            rr = real.get((stream, x["recording"]), {})
            for f in FEATURES + ("excess_0_to_0p3s",):
                pv = x["planted"].get(PLANTED_AS.get(f, f), float("nan"))
                gv = g.get(f, float("nan"))
                try:
                    rv = float(rr.get(f, "nan") or "nan")
                except ValueError:
                    rv = float("nan")
                with np.errstate(invalid="ignore", divide="ignore"):
                    ratio = gv / pv if (np.isfinite(gv) and np.isfinite(pv) and pv != 0) else float("nan")
                row = dict(record=p.stem, stream=stream, instrument=x["instrument"],
                           recording=x["recording"], seed=x["seed"], feature=f,
                           planted=pv, recovered=gv, ratio=ratio, real=rv)
                rows.append(row)
                mine_rows.append(row)
        summary[p.stem] = {"stream": stream, "instrument": recs[p]["participation_instrument"],
                           "twins": len(recs[p]["twins"]), "seeds": a.seeds,
                           "gate": gate(mine_rows)}
        bad = [f for f, v in summary[p.stem]["gate"].items() if v["pass"] is False]
        print(f"{p.stem:22s} " + ("all pass" if not bad else "outside 10 %: " + ", ".join(
            f"{f} {summary[p.stem]['gate'][f]['median_ratio']:.2f}" for f in bad)), flush=True)

    with (out / "round_trip.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO,
                            capture_output=True, text=True).stdout.strip()
    (out / "round_trip.json").write_text(json.dumps({
        "dataset": jitter["dataset"], "adr": "2026-11-24-1063 decision 3",
        "tolerance": TOLERANCE, "twins": str(a.twins), "stage1": str(a.stage1),
        "coverage": str(a.coverage), "seeds": a.seeds, "records": summary,
        "commit": commit, "tool": "tools/round_trip_twins.py"}, indent=1, default=float),
        encoding="utf-8")
    print(f"-> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

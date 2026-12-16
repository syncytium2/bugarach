#!/usr/bin/env python3
"""A fitted replicant for every baseline recording and stream, by ADR 2026-12-04-fe4f's route.

    python tools/fit_replicants.py --datasets <role> [<role> ...] [--seeds 3] [--workers 6]
        [--out DIR]

**What it runs.** For each dataset role (``current_export.toml``), every recording's baseline
window on the fast, slow and combined streams, read exactly as ``make_participation_grid_real.
survey`` reads it (gaps spliced and padded, rates per imaged second). Each recording × stream is
fitted by ``make_ground_truth_twins.fit``: the four measures (fixed-*k* participation and events
per minute from excess pairs and triples, background = rate − λk/N, the correlogram's
half-width at half height) set the generator, and the settings are corrected four times by the
ratio of real to replicant. Each seed is its own fit (fe4f open point 1 flagged the single seed).

**What it writes** (``--out``):

* ``fits.csv``: one row per dataset × recording × stream × seed: the real measures; the fitted
  settings; the replicant's measures after the last correction; each measure's ratio
  (replicant / real); ``converged`` (all four within ``TOLERANCE``); and ``failure``, the reason
  a fit cannot mean anything, by fe4f's "where it fails":
    - ``real: no excess pairs`` / ``real: negative triples`` / ``real: under 3 ROIs``: the fixed-k
      solution has no answer on the recording itself, so there is nothing to fit to;
    - ``replicant: no fixed-k solution``: the replicant reads no coordination after fitting;
    - ``real: share above 1``: the solution asks for more ROIs than the recording has;
* ``history.json``: every iteration's settings in and measures out (fe4f decision 1);
* ``replicants/<role>/<slice>_<stream>_fitted-fe4f_s<seed>.json``: the last iteration's replicant
  in the per-recording form of the existing replicant sets (``onsets_s`` per ROI on the imaged
  clock from 0, ``planted`` with each event's ROIs and onsets), plus its fitted settings and
  both sets of measures. Written for every fit, converged or not: ``converged`` and ``failure``
  ride in the file so a consumer chooses;
* ``results.json``: dataset stamps, counts, wall time. Written last, as the finish marker.

**Real values**: darkroom only. Nothing here compares groups (ADR-0017); the group is a label.
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np

import make_ground_truth_twins as gt
import make_participation_grid as pg
import make_participation_grid_real as gr
import measure_coordination_rates as mcr

TOLERANCE = 0.10
MEASURES = (("bg", "background (events/min/ROI)"), ("q", "participation (share of ROIs)"),
            ("e", "coordinated events per min"), ("w", "correlogram HWHM (s)"))
SEEDS = (20261204, 20261216, 20261217, 20261218, 20261219)
CONSTRUCTION = "fitted-fe4f"   # the replicant's name in replicants/: ADR 2026-12-04-fe4f's fit


def real_failure(rec) -> str | None:
    """Why the fixed-k solution has no answer on the recording, by the same instrument
    (``pg.participation``: same window, surrogates and seed)."""
    if rec["N"] < 3:
        return "real: under 3 ROIs"
    if rec["found"]:
        return "real: share above 1" if rec["q"] > 1 else None
    wf = int(round(pg.WINDOW_SEC / mcr.DT))
    f2, f3 = mcr.excess_cumulants(rec["trains"], rec["L"], wf, pg.N_SURR,
                                  np.random.RandomState(0))
    if not f2 > 0:
        return "real: no excess pairs"
    if not f3 > 0:
        return "real: negative triples"
    return "real: no fixed-k solution"


def task(args):
    role, rec, seed = args
    head = dict(dataset=role, slice_id=rec["slice"], stream=rec["stream"], seed=seed,
                n_roi=rec["N"], imaged_sec=round(rec["T"], 1))
    why = real_failure(rec)
    try:
        want, tr, Ls, gtruth, hist, shape = gt.fit(rec, seed=seed)
    except Exception as e:  # noqa: BLE001 - recorded, never dropped
        return dict(head, failure=f"error: {type(e).__name__}: {e}", converged=False), [], None
    p, got = hist[-1]
    row = dict(head, rate_shape=shape)
    for m, _ in MEASURES:
        row[f"real_{m}"] = want[m]
        row[f"rep_{m}"] = got[m]
        ok = np.isfinite(want[m]) and want[m] > 0 and np.isfinite(got[m])
        row[f"ratio_{m}"] = got[m] / want[m] if ok else float("nan")
    for k in ("bg", "q", "e", "sigma"):
        row[f"set_{k}"] = p[k]
    row["planted_events"] = int(len(gtruth.times))
    if why is None and not got["found"]:
        why = "replicant: no fixed-k solution"
    row["failure"] = why or ""
    row["converged"] = bool(why is None and all(
        np.isfinite(row[f"ratio_{m}"]) and abs(row[f"ratio_{m}"] - 1) <= TOLERANCE
        for m, _ in MEASURES))
    row["off"] = ";".join(m for m, _ in MEASURES
                          if not (np.isfinite(row[f"ratio_{m}"])
                                  and abs(row[f"ratio_{m}"] - 1) <= TOLERANCE))
    h = [dict(set=dict(s), got={k: v for k, v in g.items()}) for s, g in hist]
    rep = dict(
        dataset=dict(role=role), slice=rec["slice"], stream=rec["stream"],
        construction=CONSTRUCTION, seed=seed, duration_s=float(rec["T"]), frame_s=mcr.DT,
        n_rois=rec["N"], onsets_s=[[round(float(f) * mcr.DT, 4) for f in t] for t in tr],
        widths_s=None, width_def=None,
        planted=[dict(t_s=float(ev.time), rois=list(ev.rois), jitter_s=float(ev.jitter_sec),
                      onsets_s=[float(o) for o in ev.onsets]) for ev in gtruth.events],
        fitted_settings=dict(p), rate_shape=shape, real_measures=dict(want),
        replicant_measures=dict(got), converged=row["converged"], failure=row["failure"])
    return row, h, rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--datasets", nargs="+", required=True, help="roles in current_export.toml")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=None, help="first N recording × stream (test)")
    ap.add_argument("--out", type=Path, help="default: the darkroom")
    a = ap.parse_args(argv)
    from bugarach import dataset, paths

    out = a.out or paths.darkroom() / "2026-12-16-fitted-replicants"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    jobs, stamps, groups, skipped = [], {}, {}, {}
    for role in a.datasets:
        folder = dataset.current(role)
        stamps[role] = dataset.stamp(role)
        skipped[role] = []
        recs = gr.survey(folder, skipped=skipped[role])
        if a.limit:
            recs = recs[:a.limit]
        print(f"{role}: {len(recs)} recording × stream", file=sys.stderr)
        jobs += [(role, r, s) for r in recs for s in SEEDS[:a.seeds]]
        from bugarach.io import load_folder
        for sl in load_folder(folder):
            groups[(role, sl.slice_id)] = (sl.meta or {}).get("group_id")
    with mp.Pool(a.workers) as pool:
        res = pool.map(task, jobs, chunksize=1)
    rows = []
    hist = {}
    for (row, h, rep) in res:
        row["group"] = groups.get((row["dataset"], row["slice_id"]))
        rows.append(row)
        hist[f"{row['dataset']}|{row['slice_id']}|{row['stream']}|{row['seed']}"] = h
        if rep is not None:
            rep["dataset"] = dict(stamps[row["dataset"]])
            d = out / "replicants" / row["dataset"]
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{row['slice_id']}_{row['stream']}_{CONSTRUCTION}_s{row['seed']}.json"
             ).write_text(json.dumps(rep, default=float) + "\n")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (out / "fits.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    (out / "history.json").write_text(json.dumps(hist, default=float) + "\n")
    summary = dict(fits=len(rows), converged=sum(r["converged"] for r in rows),
                   failures={})
    for r in rows:
        if r["failure"]:
            summary["failures"][r["failure"]] = summary["failures"].get(r["failure"], 0) + 1
    (out / "results.json").write_text(json.dumps(dict(
        tool="fit_replicants", adr="2026-12-04-fe4f", datasets=stamps, seeds=SEEDS[:a.seeds],
        iterations=gt.ITERATIONS, tolerance=TOLERANCE, elapsed_sec=time.time() - t0,
        skipped_recordings=skipped,
        summary=summary), indent=1, default=float) + "\n")
    print(json.dumps(summary), f"{time.time() - t0:.0f} s; wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""The rate-window configurations on real recordings, with each ROI's train dithered.

    python tools/real_rate_dither.py --calibration <sweep folder> --out <folder> [--workers 6]

**Why.** The rate-window sweep (``tools/rate_window_sweep.py``) scores every window width and guard
on the bench, where the truth is known, and its ``dither`` phase shows which calls survive when each
ROI's whole train is shifted by its own offset, uniform in ±d s. Calls that survive a dither of d
come from structure slower than d: a shared rate change, not coordination at the scale of the 1 s
count window. This runs the same configurations, at the levels the sweep calibrated, on the real
recordings of the default export folder, so each configuration's real calls can be read against
its bench survival.

**What it runs.** Every recording of ``dataset.default()``; its baseline window and its first
treatment window (region 2; ADR 93c3: treatment windows are instrument checks, the first one
only); fast, slow and combined. For each configuration (``rate_window_sweep.configs``) at the level
``calibration_<stream>.json`` chose: undithered once, then each d in ``DITHERS`` with
``--seeds`` draws. Calls are counted in the whole window and in bins of time since the window's
start (the drug's arrival is not marked in the export, so the bins are only a coarse reading of
time on drug).

**What it writes** (``--out``, real values: a darkroom folder, never the repo): ``dither.csv``, one
row per recording × window × stream × configuration × d × seed × bin, and ``results.json``.
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import sys
import time
import zlib
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import rate_window_sweep as rws  # noqa: E402
import treatment_bench as tb  # noqa: E402

STREAMS = ("fast", "slow", "combined")
DITHERS = rws.DITHERS
REGIONS = {1: "baseline", 2: "treat1"}
BINS = ((0, 120), (120, 300), (300, 600), (600, 1e9))


def bins_of(lo, hi):
    out = [("all", lo, hi)]
    for a, b in BINS:
        A, B = lo + a, min(hi, lo + b)
        if A < hi:
            out.append((f"{a}-{b if b < 1e9 else 'end'}", A, B))
    return out


def recording_task(args):
    i, folder, chosen, seeds, dithers = args
    from bugarach.detect_folder import _region_index, folder_analysis_windows
    from bugarach.detectors import sliding as sl
    from bugarach.detectors.rate import stream_trains
    from bugarach.io import load_folder

    s = load_folder(Path(folder))[i]
    meta = getattr(s, "meta", {}) or {}
    head = dict(recording=s.slice_id, group=str(meta.get("group_id") or "").strip() or None)
    rows = []
    try:
        s, windows = folder_analysis_windows(s)
        for w in windows:
            idx = _region_index(w)
            if idx not in REGIONS:
                continue
            lo, hi = float(w.win_start), float(w.win_end)
            if hi <= lo:
                continue
            label = (w.label or "").strip() or None
            for sname in STREAMS:
                if sname not in s.streams or sname not in chosen:
                    continue
                base = [np.sort(np.asarray(t, float)) for t in
                        stream_trains(s.streams[sname], (lo, hi))]
                base = [t[(t >= lo) & (t < hi)] for t in base]
                n_roi = len(base)
                rng = np.random.default_rng(zlib.crc32(f"{s.slice_id}|{idx}|{sname}".encode()))
                for d in (0.0,) + tuple(dithers):
                    for seed in ((0,) if d == 0 else range(seeds)):
                        ev = base if d == 0 else rws.rigid_dither(base, d, rng, lo, hi)
                        starts, ends, S = sl.pieces(ev, tb.WIN_SEC, lo, hi)
                        for c, W, g in rws.configs():
                            if g == "floor":
                                p = "rigid20"
                                Kp = rws.floor_threshold(
                                    ev, starts, lo, hi,
                                    ("real-rate-dither", s.slice_id, idx, sname, d, seed))
                            else:
                                p = chosen[sname].get(c)
                                if p is None:
                                    continue
                                K, _ = rws.thresholds(ev, starts, ends, S, lo, hi, W, g, (p,))
                                Kp = np.asarray(K[p], float)
                            on, _wd = rws.calls_from(starts, ends, S, Kp, ev)
                            dur = np.diff(np.append(starts, hi)) if len(starts) else np.empty(0)
                            for bname, A, B in bins_of(lo, hi):
                                m = (on >= A) & (on < B)
                                pm = (starts >= A) & (starts < B)
                                rows.append(dict(
                                    **head, region_idx=idx, window=REGIONS[idx], label=label,
                                    stream=sname, n_roi=n_roi, config=c,
                                    window_sec=W if np.isfinite(W) else "whole", guard=g,
                                    pctile=p, dither_sec=d, seed=seed, bin=bname,
                                    hours=(B - A) / 3600.0, calls=int(m.sum()),
                                    k3_sec=float(dur[pm & (Kp <= 3)].sum()) if len(dur) else 0.0,
                                    unmeasurable_sec=float(dur[pm & ~np.isfinite(Kp)].sum())
                                    if len(dur) else 0.0,
                                    k_median=rws.weighted_median(
                                        Kp[pm & np.isfinite(Kp)], dur[pm & np.isfinite(Kp)])
                                    if len(dur) else float("nan")))
    except Exception as ex:  # noqa: BLE001
        return [dict(**head, error=repr(ex))]
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--calibration", required=True, type=Path,
                    help="the sweep folder holding calibration_<stream>.json")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--limit", type=int, default=None, help="first N recordings (smoke test)")
    ap.add_argument("--dithers", type=float, nargs="*", default=list(DITHERS),
                    help="dither half-widths in s; none given runs undithered only")
    ap.add_argument("--configs", nargs="+", default=None,
                    help="these configurations only (rate_window_sweep names; floor_rigid20 adds "
                         "ADR-0008's event floor)")
    ap.add_argument("--floor-draws", type=int, default=1000)
    a = ap.parse_args(argv)
    import os
    if a.configs:
        os.environ["RWS_CONFIGS"] = ",".join(a.configs)
    os.environ["RWS_FLOOR_DRAWS"] = str(a.floor_draws)

    from bugarach import dataset
    from bugarach.io import load_folder

    chosen = {}
    for st in STREAMS:
        f = a.calibration / f"calibration_{st}.json"
        if f.exists():
            chosen.update(json.loads(f.read_text())["chosen"])
    folder = dataset.default()
    n = len(load_folder(folder))
    if a.limit:
        n = min(n, a.limit)
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    tasks = [(i, str(folder), chosen, a.seeds, tuple(a.dithers)) for i in range(n)]
    rows, failed = [], []
    with mp.Pool(min(a.workers, 6)) as pool:
        for r in pool.imap_unordered(recording_task, tasks):
            for x in r:
                (failed if "error" in x else rows).append(x)
            print(f"{len(rows)} rows, {len(failed)} failed, {time.time() - t0:.0f}s", flush=True)
    keys = list(rows[0].keys()) if rows else []
    with open(a.out / "dither.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)
    res = dict(tool="real_rate_dither", dataset=dataset.stamp(), recordings=n, failed=failed,
               chosen=chosen, dithers=list(a.dithers), seeds=a.seeds,
               configs=[c for c, _, _ in rws.configs()],
               elapsed_sec=round(time.time() - t0, 1))
    (a.out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(dict(rows=len(rows), failed=len(failed)), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

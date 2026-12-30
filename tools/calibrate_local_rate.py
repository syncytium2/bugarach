#!/usr/bin/env python3
"""Calibrate count (sliding)'s local-rate threshold on the default dataset's baseline windows.

    python tools/calibrate_local_rate.py --out <folder> [--draws 50] [--workers 6]

The level at which the local-rate threshold (``count_sliding_detect(local_rate_sec=T,
local_pctile=p)``) makes about one chance call per hour, measured the way ADR-0008 measures its
floor: every baseline window of ``dataset.default()``, each ROI's onsets shifted by its own offset
uniform in ±20 s (``event_floor.NULLS["rigid20"]``), onsets pushed out dropped, the window read
trimmed by 20 s at each end. Every call on a shuffle is a chance call.

This redoes the September calibration (PR #856, darkroom ``archive/2026-09/2026-09-28-senktide-
rasters/local-rate-floor/calibrate_local.py``) for the detector as it now runs: a 1 s window and a
1 s merge gap, not 2 s and 3 s. It is the baseline half of the check only; whether the level holds
when the rate changes is the treatment bench's question (``tools/treatment_bench.py``).

Writes ``calibration.json``: chance calls per hour for every T and level on every stream, the
shuffled hours, the dataset stamp, and per T the smallest level at which every stream is at or under
the budget.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import sys
import warnings
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

PCT = (99.9, 99.95, 99.99, 99.995, 99.999, 99.9995, 99.9999)
TS = (30.0, 60.0)
J = 20.0
STREAMS = ("fast", "slow", "combined")
WIN_SEC = 1.0
MERGE_SEC = 1.0
BUDGET = 1.0


def job(args):
    folder, i, draws = args
    from bugarach.detect_folder import folder_analysis_windows
    from bugarach.detectors import sliding as sl
    from bugarach.detectors.count import local_thresholds
    from bugarach.detectors.rate import stream_trains
    from bugarach.io import load_folder

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        s = load_folder(Path(folder))[i]
        s, wins = folder_analysis_windows(s)
    w = next((x for x in wins if (x.label or "").strip().lower() == "baseline"), None)
    if w is None:
        return []
    lo, hi = float(w.win_start), float(w.win_end)
    a, b = lo + J, hi - J
    rng = np.random.default_rng(abs(hash((s.slice_id, "local-cal-1s"))) % 2 ** 32)
    out = []
    for sname in STREAMS:
        if sname not in s.streams:
            continue
        tr = [np.asarray(t, float) for t in stream_trains(s.streams[sname], (lo, hi))]
        calls = {T: {p: 0 for p in PCT} for T in TS}
        for _ in range(draws):
            sh = []
            for t in tr:
                u = t + rng.uniform(-J, J)
                sh.append(np.sort(u[(u >= a) & (u < b)]))
            starts, ends, S = sl.pieces(sh, WIN_SEC, a, b)
            for T in TS:
                K = local_thresholds(sh, starts, S, WIN_SEC, (a, b), T, PCT)
                for p in PCT:
                    sig = np.flatnonzero(S >= K[p])
                    calls[T][p] += len(sl.merge_runs(starts[sig], ends[sig], MERGE_SEC))
        out.append(dict(slice_id=s.slice_id, stream=sname, hours=draws * (b - a) / 3600.0,
                        calls={str(int(T)): {str(p): c for p, c in calls[T].items()} for T in TS}))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--draws", type=int, default=50)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    from bugarach import dataset
    from bugarach.io import load_folder

    folder = dataset.default()
    n = len(load_folder(Path(folder)))
    with mp.Pool(a.workers) as pool:
        rows = [r for part in pool.map(job, [(str(folder), i, a.draws) for i in range(n)])
                for r in part]
    res = {}
    for T in TS:
        for st in STREAMS:
            R = [r for r in rows if r["stream"] == st]
            h = sum(r["hours"] for r in R)
            res.setdefault(str(int(T)), {})[st] = dict(
                {str(p): sum(r["calls"][str(int(T))][str(p)] for r in R) / h for p in PCT},
                shuffled_hours=h, recordings=len(R))
    chosen = {}
    for T in TS:
        ok = [p for p in PCT if all(res[str(int(T))][st][str(p)] <= BUDGET for st in STREAMS)]
        chosen[str(int(T))] = min(ok) if ok else None
    a.out.mkdir(parents=True, exist_ok=True)
    rec = dict(dataset=dataset.stamp(), draws=a.draws, j_sec=J, win_sec=WIN_SEC,
               merge_gap_sec=MERGE_SEC, minimum=3, budget_per_hour=BUDGET, pctiles=PCT,
               chance_calls_per_hour=res, chosen=chosen, rows=rows)
    (a.out / "calibration.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps(dict(chance_calls_per_hour=res, chosen=chosen), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

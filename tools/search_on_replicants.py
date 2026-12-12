#!/usr/bin/env python3
"""Search the coded detectors' settings on Replicants, scored against what was planted in them.

    python tools/search_on_replicants.py --root <darkroom>/bugarach/2026-12-12-replicants \\
        --stream fast [--detectors rate coact ...] [--jobs 24] [--smoke]

**Why.** Tony, 2026-12-12: *"There are no current detector settings. We are starting from scratch.
Characterize the real data. Create simulated data. Optimize and train the detectors. Run on real
data."* This is the third step for the coded detectors. The simulated data are the Replicants of
the eight recordings chosen for the end-to-end run (the README in ``--root``): each one a recording's
copy with planted coordinated events whose times and member ROIs are known. The shipped bench and
its settings are stale (ADR 2026-12-01-c7e4) and are not the target here; this tool searches on the
Replicants instead of on ``bench.make_recording``.

**What is searched.** The axes ``search_all_settings`` searches (``bench*.FULL_GRIDS``, the
stream's own bench module), through its :func:`search_all_settings.choose_settings`, which never
sees a recording: the objective and the admissibility test are this tool's. The search starts from
the stream's shipped operating point, only because the coordinate search needs a start; nothing
about that point is assumed good.

**Objective**: F1 against planted events, pooled per construction over the eight recordings and the
selection seeds (1–5), then averaged over the planted constructions, so each way of building a
Replicant counts once whatever its event count. The per-construction F1 is kept, because whether
the constructions agree on the best settings is part of what the run is for.

**Admissible**: on ``estimator-null`` (nothing planted, flat) the calls per hour are within the
stream's ``MAX_FALSE_POSITIVES_PER_HOUR``, and on ``estimator-null-rate`` (nothing planted, the
recording's 5 min rate profile in background) the calls per min are within ``MAX_PROBE_PER_MIN``.
⚠ Those budgets were measured on the stale bench. They are kept as a first gate, named in the
record, and are Review B's to confirm or replace.

**Held out**: the chosen settings and the starting point are re-scored on seeds 6–10, which
nothing was chosen on, per construction.

**Widths**: a Replicant file may carry ``widths_s``; without it, widths are drawn from the stream's
measured width table and the record says so.

Writes ``<root>/detected/search_<stream>.json`` and ``detector_settings_<stream>.csv`` (the
``detector,stream,parameter,value`` form ``bugarach detect --settings`` reads). Nothing is adopted:
adoption is Tony's, after Review B. Embargoed: real-derived values stay in the darkroom.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

STREAMS = {"fast": "bugarach.bench", "slow": "bugarach.bench_slow",
           "combined": "bugarach.bench_combined"}
DETECTORS = ("rate", "coact", "loco", "sce", "cicada", "sync")
NULL, NULL_RATE = "estimator-null", "estimator-null-rate"
SELECT, HELD_OUT = (1, 2, 3, 4, 5), (6, 7, 8, 9, 10)
SUBFOLDERS = ("estimator", "planted")


def _module(stream):
    import importlib
    return importlib.import_module(STREAMS[stream])


def width_table(stream):
    from bugarach import simulate
    if stream == "fast":
        return simulate.MEASURED_WIDTH_QUANTILES, "simulate:MEASURED_WIDTH_QUANTILES"
    m = _module(stream)
    return m.MEASURED_WIDTH_QUANTILES, f"{STREAMS[stream]}:MEASURED_WIDTH_QUANTILES"


def load_replicant(path: Path, stream: str):
    """A Replicant JSON as ``(slice, ground_truth, info)``, ready for ``run_detector``."""
    from bugarach import simulate
    from bugarach.io import slice_from_events
    from bugarach.simulate import GroundTruth, PlantedEvent

    d = json.loads(Path(path).read_text())
    dt = float(d["frame_s"])
    per_roi = [np.sort(np.round(np.asarray(t, float) / dt) * dt) for t in d["onsets_s"]]
    n = len(per_roi)
    if "widths_s" in d:
        widths = [np.maximum(dt, np.asarray(w, float)) for w in d["widths_s"]]
        if any(len(w) != len(t) for w, t in zip(widths, d["onsets_s"])):
            raise ValueError(f"{path.name}: widths_s is not aligned with onsets_s")
        order = [np.argsort(np.asarray(t, float)) for t in d["onsets_s"]]
        widths = [w[o] for w, o in zip(widths, order)]
        wdef = "replicant:widths_s"
    else:
        table, wdef = width_table(stream)
        widths = simulate._draw_widths(per_roi, int(d["seed"]), dt, table)
    bench = _module(stream)
    s = slice_from_events({bench.STREAM: per_roi}, dt=dt, slice_id=path.stem,
                          durations={bench.STREAM: widths}, width_def={bench.STREAM: wdef})
    events = [PlantedEvent(time=float(e["t_s"]), frac=len(e["rois"]) / n, n_part=len(e["rois"]),
                           rois=tuple(sorted(int(r) for r in e["rois"])),
                           jitter_sec=float(e.get("jitter_s", float("nan"))),
                           onsets=tuple(float(x) for x in e.get("onsets_s", ())))
              for e in d.get("planted", [])]
    gt = GroundTruth(events=events, params=dict(duration_sec=float(d["duration_s"]), n_roi=n,
                                                source=d.get("tool", "")))
    s, gt = bench.with_floor((s, gt)) if hasattr(bench, "with_floor") else \
        _module("fast").with_floor((s, gt))
    info = dict(slice=d["slice"], stream=d["stream"], construction=d["construction"],
                seed=int(d["seed"]), duration_s=float(d["duration_s"]), widths=wdef)
    return s, gt, info


def find_files(root: Path, stream: str):
    out = []
    for sub in SUBFOLDERS:
        out += sorted((root / sub).glob(f"*_{stream}_*_seed*.json"))
    return out


# ---- worker side: each process loads its recordings once -------------------------------
_CACHE: dict = {}


def _get(path, stream):
    if path not in _CACHE:
        _CACHE[path] = load_replicant(Path(path), stream)
    return _CACHE[path]


def _run(job):
    """One detector at one setting on one Replicant: its score, or its call count on a null."""
    path, stream, det, items = job
    from bugarach.score import score_stream
    bench = _module(stream)
    s, gt, info = _get(path, stream)
    res = bench.run_detector(det, s, **dict(items))
    if info["construction"] in (NULL, NULL_RATE):
        n_calls = len(getattr(res, "onset_sec", getattr(res, "locs", [])))
        return info, None, n_calls
    return info, score_stream(gt, res), None


class Evaluator:
    def __init__(self, files, stream, pool, log):
        self.files, self.stream, self.pool, self.log = files, stream, pool, log
        self.cache: dict = {}

    def run(self, det, params, seeds):
        key = (det, tuple(sorted(params.items())), tuple(seeds))
        if key in self.cache:
            return self.cache[key]
        items = tuple(sorted(params.items()))
        jobs = [(str(f), self.stream, det, items) for f in self.files
                if int(f.stem.rsplit("seed", 1)[1]) in seeds]
        bench = _module(self.stream)
        by_con: dict = {}
        null_calls = {NULL: [0, 0.0], NULL_RATE: [0, 0.0]}
        for info, sc, n in self.pool.map(_run, jobs, chunksize=4):
            c = info["construction"]
            if sc is None:
                null_calls[c][0] += n
                null_calls[c][1] += info["duration_s"]
            else:
                by_con.setdefault(c, []).append(sc)
        f1 = {c: bench.pool_scores(v, detector=det, regime=c).f1 for c, v in by_con.items()}
        out = dict(f1=f1, objective=float(np.nanmean(list(f1.values()))) if f1 else float("nan"),
                   null_per_hour=(null_calls[NULL][0] / (null_calls[NULL][1] / 3600)
                                  if null_calls[NULL][1] else float("nan")),
                   null_rate_per_min=(null_calls[NULL_RATE][0] / (null_calls[NULL_RATE][1] / 60)
                                      if null_calls[NULL_RATE][1] else float("nan")))
        self.cache[key] = out
        return out


def admissible_for(det, stream):
    bench = _module(stream)
    fp = bench.MAX_FALSE_POSITIVES_PER_HOUR.get(det, float("inf"))
    pr = bench.MAX_PROBE_PER_MIN.get(det, float("inf"))

    def ok(r):
        a = r["null_per_hour"]
        b = r["null_rate_per_min"]
        return (math.isnan(a) or a <= fp) and (math.isnan(b) or b <= pr)
    return ok, dict(max_false_positives_per_hour=fp, max_probe_per_min=pr)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path)
    ap.add_argument("--stream", required=True, choices=sorted(STREAMS))
    ap.add_argument("--detectors", nargs="+", default=list(DETECTORS))
    ap.add_argument("--jobs", type=int, default=24)
    ap.add_argument("--max-rounds", type=int, default=4)
    ap.add_argument("--smoke", action="store_true", help="2 rounds, seeds 1 and 6 only")
    a = ap.parse_args(argv)
    if a.root is None:
        from bugarach import paths
        a.root = paths.darkroom() / "2026-12-12-replicants"
    os.environ["BUGARACH_SEARCH_BENCH"] = STREAMS[a.stream]
    import search_all_settings as sas
    sas.use_bench(a.stream)
    bench = _module(a.stream)
    select, held = ((1,), (6,)) if a.smoke else (SELECT, HELD_OUT)
    files = find_files(a.root, a.stream)
    cons = sorted({f.stem.split(f"_{a.stream}_", 1)[1].rsplit("_seed", 1)[0] for f in files})
    print(f"{len(files)} Replicant files, constructions: {', '.join(cons)}", file=sys.stderr)
    if not files:
        print("nothing to search", file=sys.stderr)
        return 1
    out_dir = a.root / "detected"
    out_dir.mkdir(parents=True, exist_ok=True)
    record = dict(stream=a.stream, root=a.root.name, constructions=cons, n_files=len(files),
                  select_seeds=select, held_out_seeds=held, started=time.strftime("%Y-%m-%d %H:%M"),
                  start_point="the stream's shipped operating point, as a search start only "
                              "(ADR 2026-12-01-c7e4: stale, not a result)",
                  detectors={})
    path = out_dir / f"search_{a.stream}.json"
    if path.exists():
        # A run over some detectors adds to the record rather than replacing it, so detectors
        # searched in separate runs (or rerun after a crash) end up in one record and one CSV.
        prev = json.loads(path.read_text())
        record["detectors"] = {k: v for k, v in prev.get("detectors", {}).items()
                               if k not in a.detectors}
        record["earlier_runs"] = prev.get("earlier_runs", []) + [
            {k: prev.get(k) for k in ("started", "n_files", "constructions")}]
    with ProcessPoolExecutor(a.jobs) as pool:
        ev = Evaluator(files, a.stream, pool, print)
        for det in a.detectors:
            t0 = time.time()
            ok, budgets = admissible_for(det, a.stream)
            last = {}

            def score(p, det=det):
                r = ev.run(det, p, select)
                last[tuple(sorted(p.items()))] = r
                return r["objective"]

            def admissible(p, det=det):
                return ok(ev.run(det, p, select))

            # Validity sees the settings the detector will actually run with: the operating point
            # under the searched values. window_mode is not an axis, so the slow and combined
            # operating points' "sliding" never reached settings_are_valid, which then let
            # detection_mode="peak" through and the detector refused it (found by WSMIP064 on
            # the slow search, 2026-12-12). This keeps coact and loco in their shipped window form.
            op = bench.OPERATING_POINTS[det].params

            def is_valid(d, p, op=op):
                return bench.settings_are_valid(d, {**op, **p})

            ch = sas.choose_settings(det, score=score, admissible=admissible, is_valid=is_valid,
                                     max_rounds=2 if a.smoke else a.max_rounds,
                                     log=lambda m: print(f"  {det}: {m}", file=sys.stderr))
            start = {k: sas.shipped_value(det, k) for k in ch.grids}
            start = {**start, **{k: v for k, v in ch.params.items() if k not in start}}
            rec = dict(chosen=ch.params, select=ev.run(det, ch.params, select),
                       held_out=ev.run(det, ch.params, held),
                       start=dict(params=start, select=ev.run(det, start, select),
                                  held_out=ev.run(det, start, held)),
                       moves=ch.moves, edges=ch.edges, n_scored=ch.n_scored,
                       n_refused=ch.n_refused, budgets=budgets,
                       budgets_note="measured on the stale bench; a first gate, Review B's call",
                       minutes=round((time.time() - t0) / 60, 1))
            record["detectors"][det] = rec
            path.write_text(json.dumps(record, indent=1, default=float))
            h = rec["held_out"]
            print(f"{det}: held-out objective {h['objective']:.3f} (start "
                  f"{rec['start']['held_out']['objective']:.3f}); null {h['null_per_hour']:.2f}/h, "
                  f"null-rate {h['null_rate_per_min']:.2f}/min; {rec['minutes']} min",
                  file=sys.stderr)
    with open(out_dir / f"detector_settings_{a.stream}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["detector", "stream", "parameter", "value"])
        for det, rec in record["detectors"].items():
            for k, v in rec["chosen"].items():
                w.writerow([det, a.stream, k, v])
    print("wrote", path, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

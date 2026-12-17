#!/usr/bin/env python3
"""A fitted replicant for every baseline recording and stream, by ADR 2026-12-04-fe4f's route.

    python tools/fit_replicants.py --dataset <role> [--seeds 3] [--write-slices ID ...]
        [--workers 6] [--out DIR]

**What it runs.** Every recording of the dataset role (``current_export.toml``), baseline window,
fast, slow and combined, read as ``make_participation_grid_real.survey`` reads it (gaps spliced
and padded, rates per imaged second). Each recording × stream × seed is fitted by
``make_ground_truth_twins.fit``: the four measures (fixed-*k* participation and events per minute
from excess pairs and triples, background = rate − λk/N, the correlogram's half-width at half
height, ``measure_jitter_correlogram.hwhm_tested`` unless ``--untested-half-width``: no peak,
and so no half-width, unless the 0-lag peak beats 99 of 100 shifted copies; the recording and
every replicant are measured alike) set the generator, ``bugarach.simulate.simulate_coordination``, and the settings are
corrected four times by the ratio of real to replicant, every iteration on that seed. Each seed is
its own fit (fe4f open point 1 flagged the single seed).

**Which recordings are not fitted.** A recording the instrument cannot read gets no setting
invented for it (064's step-1 rule, 2026-12-16); its row says what a replicant started from its
measures would plant (``would_plant_*``). The reasons, by fe4f's "where it fails":

* ``real: no excess pairs`` / ``real: negative triples`` / ``real: no fixed-k solution`` /
  ``real: under 3 ROIs``: the fixed-*k* solution has no answer on the recording itself;
* ``real: fixed k between 2 and 3``: fe4f's region where participation means nothing;
* ``real: share above 1``: the solution asks for more ROIs than the recording has;
* ``real: no half-width``: the correlogram has no peak to measure.

A fitted recording whose replicant then reads no coordination is ``replicant: no fixed-k
solution``; one whose last replicant's correlogram has no peak is ``replicant: no half-width``. A fit **converges** when all four measures land within ``TOLERANCE`` of the real ones.

**Replicant files**, in the per-recording form ``search_on_replicants.py`` reads
(``<out>/replicants/<role>/<slice>_<stream>_<construction>_seed<NN>.json``, the keys of the
2026-12-12 replicant sets), for the recordings in ``--write-slices`` (default: all):

* ``fitted-flat``: the fit's last replicant, planted events and all; fitted recordings only;
* ``fitted-null``: nothing planted, every event background at the recording's own rate and
  per-ROI spread, flat in time; every recording;
* ``fitted-null-rate``: the same with the background following the recording's own 5 min rate
  profile. Both nulls are ``assess_rate_change_tests.simulate`` with no events, as the
  explainer route's ``estimator-null`` and ``estimator-null-rate`` were.

``DONE.txt`` is written beside them when the dataset is complete.

**Tables**: ``fits_<role>.csv`` (one row per recording × stream × seed: real measures, fitted
settings, replicant measures, ratios, ``converged``, ``failure``), ``history_<role>.json`` (every
iteration, fe4f decision 1), ``results_<role>.json`` (stamp, counts; written last).

**Real values**: darkroom only. Nothing here compares groups (ADR-0017); the group is a label.
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

import assess_rate_change_tests as art
import make_drift_explainer as mde
import make_ground_truth_twins as gt
import make_participation_grid as pg
import make_participation_grid_real as gr
import measure_coordination_rates as mcr

TOLERANCE = 0.10
MEASURES = (("bg", "background (events/min/ROI)"), ("q", "participation (share of ROIs)"),
            ("e", "coordinated events per min"), ("w", "correlogram HWHM (s)"))
FIT_SEED0, FIT_STEP = 20261204, 7919           # seed s fits on FIT_SEED0 + FIT_STEP * (s - 1)
NULL_SEED0, NULL_STEP = art.SEED0, 104729      # as estimator-null: seed 1 is its first draw
FLAT, NULL, NULL_RATE = "fitted-flat", "fitted-null", "fitted-null-rate"


def fit_seed(s: int) -> int:
    return FIT_SEED0 + FIT_STEP * (s - 1)


def real_failure(rec, w=None) -> str | None:
    """Why the recording cannot be fitted, by the same instrument (``pg.participation``: same
    window, surrogates and seed); ``None`` when it can. Every reason that applies, joined by
    "; ". ``w``: the recording's correlogram half-width (s), when measured."""
    if rec["N"] < 3:
        return "real: under 3 ROIs"
    out = []
    if rec["found"]:
        k = rec["q"] * rec["N"]
        if k < 3:
            # fe4f's "region where it means nothing": under three ROIs per event, where triples
            # carry next to nothing (2 + rounding residue is how solve() reads two lone onsets)
            out.append("real: fixed k between 2 and 3")
        if rec["q"] > 1:
            out.append("real: share above 1")
    else:
        wf = int(round(pg.WINDOW_SEC / mcr.DT))
        f2, f3 = mcr.excess_cumulants(rec["trains"], rec["L"], wf, pg.N_SURR,
                                      np.random.RandomState(0))
        out.append("real: no excess pairs" if not f2 > 0 else
                   "real: negative triples" if not f3 > 0 else "real: no fixed-k solution")
    if w is not None and not np.isfinite(w):
        out.append("real: no half-width")
    return "; ".join(out) or None


def half_width_name(tested: bool) -> str:
    """The function that measured the half-width, for the run record and every flat file."""
    return "measure_jitter_correlogram.hwhm_tested" if tested else \
        "measure_jitter_correlogram.hwhm"


def replicant_failure(got) -> str:
    """Why the fit's last replicant cannot be compared with its recording; "" when it can. Every
    reason that applies, joined by "; ", as ``real_failure``. A replicant whose correlogram has no
    peak (no finite half-width) is named here rather than left as an unconverged ``off`` = w: the
    fit skips the jitter correction on any iteration where that happens, so the case is the fit
    losing its peak, not landing more than ``TOLERANCE`` away from it."""
    out = []
    if not got["found"]:
        out.append("replicant: no fixed-k solution")
    if not np.isfinite(got["w"]):
        out.append("replicant: no half-width")
    return "; ".join(out)


def commit() -> str:
    here = Path(__file__).resolve().parent
    try:
        sha = subprocess.run(["git", "-C", str(here), "rev-parse", "--short=8", "HEAD"],
                             capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(here), "status", "--porcelain", "--", "."],
                               capture_output=True, text=True).stdout.strip()
        return sha + ("-dirty" if dirty else "")
    except Exception:  # noqa: BLE001
        return "unknown"


def replicant(rec, stream, construction, seed, onsets_s, planted, settings, stamp, tool, T):
    return {"dataset": stamp, "slice": rec["slice"], "stream": stream,
            "construction": construction, "seed": int(seed), "tool": tool,
            "duration_s": round(float(T), 6), "frame_s": mcr.DT, "n_rois": len(onsets_s),
            "onsets_s": onsets_s, "planted": planted, "settings": settings}


def task(args):
    """One recording × stream × seed: the fit (fitted recordings) and the replicant files."""
    role, rec, drift, s, out_dir, stamp, tool, tested = args
    head = dict(dataset=role, slice_id=rec["slice"], stream=rec["stream"], seed=s,
                n_roi=rec["N"], imaged_sec=round(rec["T"], 1))
    want = gt.measure(rec["trains"], rec["L"], rec["T"], tested=tested)
    why = real_failure(rec, want["w"])
    files, hist = [], []
    row = dict(head)
    for m, _ in MEASURES:
        row[f"real_{m}"] = want[m]
    if why:
        row.update(failure=why, converged=False, off="not fitted", would_plant_bg=want["bg"],
                   would_plant_q=want["q"], would_plant_e=want["e"],
                   would_plant_sigma=(want["w"] / 1.665 if np.isfinite(want["w"])
                                      else float("nan")),
                   would_plant_events=int(round(want["e"] * rec["T"] / 60)))
    else:
        try:
            _, tr, Ls, gtruth, h, shape = gt.fit(rec, seed=fit_seed(s), tested=tested)
        except Exception as e:  # noqa: BLE001 - recorded, never dropped
            row.update(failure=f"error: {type(e).__name__}: {e}", converged=False, off="error")
            h = None
        if h is not None:
            p, got = h[-1]
            hist = [dict(set=dict(a), got=dict(b)) for a, b in h]
            row["rate_shape"] = shape
            for m, _ in MEASURES:
                row[f"rep_{m}"] = got[m]
                ok = np.isfinite(want[m]) and want[m] > 0 and np.isfinite(got[m])
                row[f"ratio_{m}"] = got[m] / want[m] if ok else float("nan")
            for k in ("bg", "q", "e", "sigma"):
                row[f"set_{k}"] = p[k]
            row["planted_events"] = len(gtruth.events)
            row["failure"] = replicant_failure(got)
            row["off"] = ";".join(m for m, _ in MEASURES
                                  if not (np.isfinite(row[f"ratio_{m}"])
                                          and abs(row[f"ratio_{m}"] - 1) <= TOLERANCE))
            row["converged"] = not row["failure"] and not row["off"]
            if out_dir is not None:
                settings = dict(bg_per_min=p["bg"], share=p["q"], events_per_min=p["e"],
                                sigma_s=p["sigma"], rate_shape=shape, fit_seed=fit_seed(s),
                                half_width=half_width_name(tested),
                                iterations=gt.ITERATIONS, generator="simulate_coordination",
                                fitted_to={m: want[m] for m, _ in MEASURES},
                                replicant_measures={m: got[m] for m, _ in MEASURES},
                                converged=row["converged"], failure=row["failure"])
                planted = [{"t_s": round(float(ev.time), 6), "rois": [int(r) for r in ev.rois],
                            "jitter_s": float(ev.jitter_sec),
                            "onsets_s": [round(float(o), 6) for o in ev.onsets]}
                           for ev in gtruth.events]
                ons = [[round(int(f) * mcr.DT, 6) for f in t] for t in tr]
                files.append((FLAT, replicant(rec, rec["stream"], FLAT, s, ons, planted,
                                              settings, stamp, tool, rec["T"])))
    if out_dir is not None:
        # the nulls: every recording, fitted or not (the search's two gates)
        _, prof = art.profiles(drift)
        shape = gt.rate_shape(rec["trains"])          # all events are background here
        rate = sum(map(len, rec["trains"])) / rec["N"] / (rec["T"] / 60)
        sd = NULL_SEED0 + NULL_STEP * (s - 1)
        for name, pk in ((NULL, "flat"), (NULL_RATE, "p5")):
            trains, L = art.simulate(rec["N"], drift["T_img"], rate, shape, 0.1, 0.0, 0.2,
                                     prof[pk], prof[pk], sd)
            settings = dict(bg_per_min=rate, rate_shape=shape, events_per_min=0.0,
                            background_profile="5 min" if pk == "p5" else "flat",
                            generator="assess_rate_change_tests.simulate",
                            seed_rule=f"{NULL_SEED0} + {NULL_STEP} * (seed - 1)")
            ons = [[round(int(f) * mcr.DT, 6) for f in v] for v in trains]
            files.append((name, replicant(rec, rec["stream"], name, s, ons, [], settings,
                                          stamp, tool, L * mcr.DT)))
        for name, d in files:
            (Path(out_dir) / f"{rec['slice']}_{rec['stream']}_{name}_seed{s:02d}.json"
             ).write_text(json.dumps(d, separators=(",", ":"), default=float), encoding="utf-8")
    return row, hist, [n for n, _ in files]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dataset", required=True, help="a role in current_export.toml")
    ap.add_argument("--seeds", type=int, default=3, help="seeds 1..N")
    ap.add_argument("--write-slices", nargs="*", default=None,
                    help="write replicant files for these recordings only (default: all)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=None, help="first N recording × stream (test)")
    ap.add_argument("--out", type=Path, help="default: the darkroom")
    ap.add_argument("--untested-half-width", action="store_true",
                    help="measure the half-width with mjc.hwhm, as on 2026-12-16 (default: "
                         "mjc.hwhm_tested, the peak test of 2026-12-17)")
    a = ap.parse_args(argv)
    from bugarach import dataset, paths
    from bugarach.io import load_folder

    out = a.out or paths.darkroom() / "2026-12-16-fitted-replicants"
    rep_dir = out / "replicants" / a.dataset
    rep_dir.mkdir(parents=True, exist_ok=True)
    (rep_dir / "DONE.txt").unlink(missing_ok=True)
    t0 = time.time()
    role = a.dataset
    folder = dataset.current(role)
    stamp = dataset.stamp(role)
    tool = f"tools/fit_replicants.py @ {commit()}"
    skipped = []
    recs = gr.survey(folder, skipped=skipped)
    if a.limit:
        recs = recs[:a.limit]
    drift = {}
    for st in gr.STREAMS:
        for r in mde.survey(st, folder, slices={x["slice"] for x in recs}):
            drift[(r["slice"], st)] = r
    groups = {sl.slice_id: (sl.meta or {}).get("group_id") for sl in load_folder(folder)}
    write = set(a.write_slices) if a.write_slices else None
    jobs = [(role, r, drift[(r["slice"], r["stream"])], s,
             str(rep_dir) if write is None or r["slice"] in write else None, stamp, tool,
             not a.untested_half_width)
            for r in recs for s in range(1, a.seeds + 1)]
    print(f"{role}: {len(recs)} recording × stream, {len(jobs)} fits; skipped {skipped}",
          file=sys.stderr)
    with mp.Pool(a.workers) as pool:
        res = pool.map(task, jobs, chunksize=1)
    rows, hist, n_files = [], {}, 0
    for row, h, names in res:
        row["group"] = groups.get(row["slice_id"])
        rows.append(row)
        hist[f"{row['slice_id']}|{row['stream']}|{row['seed']}"] = h
        n_files += len(names)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (out / f"fits_{role}.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    (out / f"history_{role}.json").write_text(json.dumps(hist, default=float) + "\n")
    failures = {}
    for r in rows:
        if r.get("failure"):
            failures[r["failure"]] = failures.get(r["failure"], 0) + 1
    summary = dict(fits=len(rows), converged=sum(bool(r["converged"]) for r in rows),
                   failures=failures, replicant_files=n_files)
    (rep_dir / "DONE.txt").write_text(
        f"{role}: {n_files} replicant files, seeds 1-{a.seeds}, written by {tool} "
        f"in {time.time() - t0:.0f} s\n", encoding="utf-8")
    (out / f"results_{role}.json").write_text(json.dumps(dict(
        tool=tool, adr="2026-12-04-fe4f", dataset=stamp, seeds=a.seeds,
        fit_seed_rule=f"{FIT_SEED0} + {FIT_STEP} * (seed - 1)", iterations=gt.ITERATIONS,
        tolerance=TOLERANCE, half_width=half_width_name(not a.untested_half_width),
        skipped_recordings=skipped, elapsed_sec=time.time() - t0,
        summary=summary), indent=1, default=float) + "\n")
    print(json.dumps(summary), f"{time.time() - t0:.0f} s; wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

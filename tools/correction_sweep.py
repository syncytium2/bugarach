#!/usr/bin/env python3
# instrument: verification
"""Correction sweep: how pairs-and-triples and peaks read known planted coordination, and what a
real recording's readings imply once that map is inverted.

    python tools/correction_sweep.py --targets 20261117_472:fast 20260924_423:slow [--seeds 5]

Tony, 2026-12-12: *"if we know how the pairs-triplets and peaks recovery fails, can we
overcompensate/adjust post hoc somehow? sort of like deconvolution?"*, then *"do it now"*. This is
the trial on a few recording-streams, not a correction anyone adopts.

For each target recording-stream:

1. **Read the real recording** with both instruments, through the same code the Replicants go
   through: pairs-and-triples (``make_participation_grid.participation``: share of ROIs per
   coordinated event, coordinated events per min) and peaks (ROIs with an onset in a sliding 2 s
   window, runs at or above the recording's own ADR-0008 floor from ``bench.recording_floor``,
   merged within 2 s: events per min and median size as a share). The stage-1 peaks numbers in
   ``real/`` use the window floor from 1,000 draws instead; here both sides use the Replicants'
   floor so that the map and the reading come from one instrument.
2. **Sweep** a grid of planted share and planted events per min around the pairs-and-triples
   reading, with seeds 1..n each (``assess_rate_change_tests.simulate``, the generator of the
   estimator Replicants). The ROI count, duration, per-ROI rate spread and jitter are the
   recording's own. **Each ROI's total event rate is held at the recording's**: the background is
   the observed rate minus the coordinated part (share x events per min), so the sweep only moves
   how much of the observed activity is coordinated. Points where that leaves under 10 % of the
   rate as background are skipped.
3. **Measure** every simulated recording with both instruments.
4. **Invert**: interpolate each measure's median over seeds across the grid, and score every
   planted point by how far its predicted reading sits from the real one, in units of the seeds'
   spread (z, summed in quadrature). The set of planted points within the 95 % bound
   (chi-square, 2 degrees of freedom for one instrument, 4 for both) is what the reading allows;
   its best point is the corrected estimate. Done for each instrument alone and for both jointly.

Outputs go to ``<replicants>/sweep/``: ``sweep_points.csv`` (one row per simulated recording),
``sweep_real.csv`` (the real readings), ``sweep_inversion.csv`` (per target and instrument: best
point, range allowed, whether the reading falls inside the map at all), and the page with the
figures. Real values go to the darkroom only. No group labels.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

SHARE_X = (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.15, 1.3, 1.5, 1.75, 2.0, 2.5, 3.0)
EVENTS_X = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.15, 1.3, 1.5, 2.0, 3.0)
MEASURES = {"pt": ("pt_share", "pt_events_per_min"), "peaks": ("pk_share", "pk_events_per_min")}
INSTR = {"pt": "pairs-and-triples", "peaks": "peaks"}


# ---------------------------------------------------------------- instruments
def read_both(trains_frames, L, n_rois, stream, seed, tag):
    """Both instruments on one recording given as frame-index trains at ``mcr.DT``."""
    import make_participation_grid as pg
    import measure_coordination_rates as mcr
    import search_on_replicants as sor
    from bugarach import bench, event_floor as ef
    from measure_real_intervals import events_of

    q, e, found = pg.participation(trains_frames, L)
    T = L * mcr.DT
    d = {"dataset": "", "slice": tag, "stream": stream, "construction": "sweep", "seed": int(seed),
         "duration_s": T, "frame_s": mcr.DT, "n_rois": n_rois,
         "onsets_s": [[round(int(f) * mcr.DT, 6) for f in v] for v in trains_frames], "planted": []}
    fd, tmp = tempfile.mkstemp(suffix=".json", prefix=f"{tag}_")
    os.close(fd)
    try:
        Path(tmp).write_text(json.dumps(d), encoding="utf-8")
        s, _, _ = sor.load_replicant(Path(tmp), stream)
    finally:
        os.unlink(tmp)
    f = bench.recording_floor(s, sor._module(stream).STREAM)
    dt = mcr.DT
    wf = max(1, int(round(ef.WINDOW_SEC / dt)))
    fr = [np.asarray(v, np.int64) for v in trains_frames]
    pev = events_of(ef.coactive_counts(fr, L, wf), f.floor, dt, wf, 0.0, merge_sec=ef.WINDOW_SEC)
    return dict(pt_found=bool(found), pt_share=float(q) if found else np.nan,
                pt_events_per_min=float(e) if found else 0.0, floor_cells=int(f.floor),
                pk_events_per_min=len(pev) / (T / 60),
                pk_share=float(np.median([c for _, c in pev]) / n_rois) if pev else np.nan)


# ---------------------------------------------------------------- targets
def target_setup(slice_id, stream):
    import assess_rate_change_tests as art
    import make_drift_explainer as mde
    import make_ground_truth_twins as tw

    rec = next(r for r in mde.survey(stream) if r["slice"] == slice_id)
    _, prof = art.profiles(rec)
    real = dict(N=rec["N"], T=rec["T_img"], L=rec["L"], trains=rec["trains"])
    want, _, _, _, hist, shape = tw.fit(real)
    p = hist[-1][0]
    return rec, prof, want, p, shape


def sim_one(args):
    import assess_rate_change_tests as art
    import measure_coordination_rates as mcr

    (tag, stream, N, T, rate, shape, sigma, q, e, seed, prof_name, prof) = args
    bg = rate - q * e
    trains, L = art.simulate(N, T, bg, shape, q, e, sigma * 1.665, prof, prof,
                             art.SEED0 + 7919 * (seed - 1))
    k = int(np.clip(round(q * N), 2, N))
    out = read_both(trains, L, N, stream, seed, tag)
    return dict(target=tag, stream=stream, profile=prof_name, planted_share=q, planted_k=k,
                planted_share_k=k / N, planted_events_per_min=e, background_per_min=bg, seed=seed,
                **out)


# ---------------------------------------------------------------- inversion
def invert(points, real, instruments, n_fine=121):
    """Best planted (share, events per min) and the 95 % region, for the given instruments."""
    from scipy.interpolate import RegularGridInterpolator
    from scipy.stats import chi2

    qs = sorted({p["planted_share"] for p in points})
    es = sorted({p["planted_events_per_min"] for p in points})
    cols = [m for i in instruments for m in MEASURES[i]]
    med = {m: np.full((len(qs), len(es)), np.nan) for m in cols}
    sd = {m: np.full((len(qs), len(es)), np.nan) for m in cols}
    for a, q in enumerate(qs):
        for b, e in enumerate(es):
            rows = [p for p in points if p["planted_share"] == q and p["planted_events_per_min"] == e]
            for m in cols:
                v = np.array([r[m] for r in rows], float)
                v = v[np.isfinite(v)]
                if v.size >= 2:
                    med[m][a, b] = np.median(v)
                    sd[m][a, b] = max(np.std(v, ddof=1), 1e-6)
    Q = np.linspace(qs[0], qs[-1], n_fine)
    E = np.linspace(es[0], es[-1], n_fine)
    QQ, EE = np.meshgrid(Q, E, indexing="ij")
    pts = np.stack([QQ.ravel(), EE.ravel()], 1)
    z2 = np.zeros(len(pts))
    for m in cols:
        if not np.isfinite(real.get(m, np.nan)):
            return None
        fm = RegularGridInterpolator((qs, es), med[m], bounds_error=False)(pts)
        fs = RegularGridInterpolator((qs, es), sd[m], bounds_error=False)(pts)
        z2 += ((fm - real[m]) / fs) ** 2
    z2 = np.where(np.isfinite(z2), z2, np.inf)
    bound = chi2.ppf(0.95, len(cols))
    ok = z2 <= bound
    i = int(np.argmin(z2))
    res = dict(best_share=float(pts[i, 0]), best_events_per_min=float(pts[i, 1]),
               best_z2=float(z2[i]), bound=float(bound), n_allowed=int(ok.sum()),
               grid_share=(qs[0], qs[-1]), grid_events=(es[0], es[-1]),
               edge=bool(ok.any() and (pts[ok, 0].min() <= qs[0] or pts[ok, 0].max() >= qs[-1]
                                       or pts[ok, 1].min() <= es[0] or pts[ok, 1].max() >= es[-1])))
    if ok.any():
        res.update(share_lo=float(pts[ok, 0].min()), share_hi=float(pts[ok, 0].max()),
                   events_lo=float(pts[ok, 1].min()), events_hi=float(pts[ok, 1].max()))
    res["z2_map"] = z2.reshape(QQ.shape)
    res["Q"], res["E"] = Q, E
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--targets", nargs="+", required=True, help="slice:stream")
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=32)
    ap.add_argument("--profile", choices=("flat", "p5"), default="flat")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    from bugarach import dataset, paths
    out = a.out or paths.darkroom() / "2026-12-12-replicants" / "sweep"
    out.mkdir(parents=True, exist_ok=True)
    print("dataset:", dataset.stamp()["role"], file=sys.stderr)

    jobs, reals = [], []
    for t in a.targets:
        sl, st = t.split(":")
        rec, prof, want, p, shape = target_setup(sl, st)
        tag = f"{sl}_{st}"
        rr = read_both(rec["trains"], rec["L"], rec["N"], st, 0, tag)
        rr.update(target=tag, stream=st, n_rois=rec["N"], imaged_s=rec["T_img"],
                  rate_per_roi_per_min=rec["rate"], fit_sigma_s=p["sigma"])
        reals.append(rr)
        print(f"{tag}: real pairs-and-triples share {rr['pt_share']:.3f}, "
              f"{rr['pt_events_per_min']:.2f}/min; peaks {rr['pk_events_per_min']:.2f}/min, "
              f"share {rr['pk_share']:.3f}; floor {rr['floor_cells']} cells", file=sys.stderr)
        q0 = rr["pt_share"] if np.isfinite(rr["pt_share"]) else p["q"]
        e0 = rr["pt_events_per_min"] if rr["pt_events_per_min"] > 0 else p["e"]
        for qx in SHARE_X:
            for ex in EVENTS_X:
                q, e = q0 * qx, e0 * ex
                if q > 1 or rec["rate"] - q * e < 0.1 * rec["rate"]:
                    continue
                for s in range(1, a.seeds + 1):
                    jobs.append((tag, st, rec["N"], rec["T_img"], rec["rate"], shape, p["sigma"],
                                 q, e, s, a.profile, prof[a.profile]))
    print(f"{len(jobs)} simulated recordings", file=sys.stderr)
    t0, rows = time.time(), []
    with ProcessPoolExecutor(a.jobs) as ex:
        for i, r in enumerate(ex.map(sim_one, jobs, chunksize=2), 1):
            rows.append(r)
            if i % 50 == 0:
                print(f"{i}/{len(jobs)} {time.time() - t0:.0f} s", file=sys.stderr, flush=True)
    suffix = "" if a.profile == "flat" else "_p5"
    for name, data in ((f"sweep_points{suffix}.csv", rows), (f"sweep_real{suffix}.csv", reals)):
        with open(out / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(data[0]))
            w.writeheader()
            w.writerows(data)
    inv = []
    for rr in reals:
        pts = [r for r in rows if r["target"] == rr["target"]]
        for combo in (("pt",), ("peaks",), ("pt", "peaks")):
            res = invert(pts, rr, combo)
            row = dict(target=rr["target"], instruments=" + ".join(INSTR[c] for c in combo))
            if res is None:
                row["note"] = "reading not finite: nothing to invert"
            else:
                row.update({k: v for k, v in res.items() if k not in ("z2_map", "Q", "E")})
            inv.append(row)
    keys = list(dict.fromkeys(k for r in inv for k in r))
    with open(out / f"sweep_inversion{suffix}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, keys)
        w.writeheader()
        w.writerows(inv)
    print("wrote", out, f"({time.time() - t0:.0f} s)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

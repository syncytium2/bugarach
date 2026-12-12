#!/usr/bin/env python3
"""Test 1 of ``assess_rate_change_tests``, read before truncation: is the null floor's rise residue
or noise?

    python tools/assess_null_excess.py [--out DIR] [--null-draws 500] [--jobs 24]

Test 1 reports a truncated quantity: a find or nothing, and the events per min of a find. A shared
rate profile widens the spread of both the real counts' cumulants and the shifted copies', so more
finds could come from a wider spread around an unbiased excess (noise), or from a mean excess the
copies fail to subtract (residue). This tool redraws test 1's null exactly (same generator, same
seeds, same surrogate seed as ``make_participation_grid.participation``) and keeps, per draw, the
real recording's (f2, f3), the shifted copies' mean (f2, f3), their difference (the excess the
estimator solves from), and whether it found coordination.

Per recording-stream and profile it reports the mean and standard error over draws of each, the
SD over draws, and the shift of the mean excess from the flat condition in standard errors.
Equal means with a larger SD says noise; a higher mean says residue.

Embargoed data: real values go to stderr and to the claimed darkroom folder only. Nothing here
compares groups or treatments.
"""
from __future__ import annotations

import argparse
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import assess_rate_change_tests as art
import make_drift_explainer as mde
import make_ground_truth_twins as tw
import make_participation_grid as pg
import measure_coordination_rates as mcr

CONDS = ("flat", "p5", "p1")


def draw_one(tr, L):
    wf = int(round(pg.WINDOW_SEC / mcr.DT))
    rng = np.random.RandomState(0)
    f2, f3 = mcr.population_cumulants(tr, L, wf)
    s = np.array([mcr.population_cumulants(mcr.shifted(tr, L, mcr.SURR_SPACING * wf, rng), L, wf)
                  for _ in range(pg.N_SURR)])
    s2, s3 = s[:, 0].mean(), s[:, 1].mean()
    r = mcr.solve(f2 - s2, f3 - s3, len(tr), pg.WINDOW_SEC, "fixed")
    return f2, f3, s2, s3, f2 - s2, f3 - s3, bool(np.isfinite(r["k"]))


def work(job):
    rec, stream, draws = job
    _, prof = art.profiles(rec)
    shape = tw.rate_shape(rec["trains"])
    out = {}
    for c in CONDS:
        rows = []
        for d in range(draws):
            tr, L = art.simulate(rec["N"], rec["T_img"], rec["rate"], shape, 0.1, 0.0, 0.2,
                                 prof[c], prof[c], art.SEED0 + 104729 * d)
            rows.append(draw_one(tr, L))
        out[c] = np.array(rows, float)
    return dict(slice=rec["slice"], stream=stream, N=rec["N"], cv_5min=rec.get("cv_test", np.nan),
                out=out)


def table(results):
    names = ("f2", "f3", "copies_f2", "copies_f3", "excess_f2", "excess_f3")
    rows = []
    for r in results:
        base = dict(slice=r["slice"], stream=r["stream"], N=r["N"])
        flat = r["out"]["flat"]
        for c in CONDS:
            x = r["out"][c]
            n = len(x)
            row = dict(base, profile=c, draws=n, find_rate=x[:, 6].mean())
            for i, nm in enumerate(names):
                row[f"{nm}_mean"] = x[:, i].mean()
                row[f"{nm}_se"] = x[:, i].std(ddof=1) / np.sqrt(n)
                row[f"{nm}_sd"] = x[:, i].std(ddof=1)
            for i, nm in ((4, "excess_f2"), (5, "excess_f3")):
                se = np.hypot(x[:, i].std(ddof=1), flat[:, i].std(ddof=1)) / np.sqrt(n)
                row[f"{nm}_shift_se"] = (x[:, i].mean() - flat[:, i].mean()) / se if se else np.nan
                row[f"{nm}_sd_ratio"] = x[:, i].std(ddof=1) / flat[:, i].std(ddof=1)
            rows.append(row)
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--streams", nargs="+", default=["fast", "slow", "combined"])
    ap.add_argument("--null-draws", type=int, default=500)
    ap.add_argument("--jobs", type=int, default=24)
    a = ap.parse_args(argv)
    if a.out is None:
        from bugarach import paths
        a.out = paths.darkroom() / "2026-12-11-rate-change-tests"
    a.out.mkdir(parents=True, exist_ok=True)
    from bugarach import dataset
    print("dataset:", dataset.stamp(), file=sys.stderr)
    jobs = [(rec, s, a.null_draws) for s in a.streams for rec in mde.survey(s)]
    with ProcessPoolExecutor(a.jobs) as ex:
        results = []
        for r in ex.map(work, jobs):
            print(f"done {r['stream']} {r['slice']} ({r['N']} ROIs)", file=sys.stderr)
            results.append(r)
    rows = table(results)
    with open(a.out / "test1b_null_excess.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", a.out / "test1b_null_excess.csv", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

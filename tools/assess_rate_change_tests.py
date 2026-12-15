#!/usr/bin/env python3
"""Three tests of shared rate change, run before Tony takes a position on it.

    python tools/assess_rate_change_tests.py [--out DIR] [--streams fast slow combined]
        [--null-draws 200] [--seeds 20] [--fit-reps 5] [--fit-seeds 5] [--jobs 24]

Tony, 2026-12-11: *"i don't have a current position until the tests are run"*, on whether shared
rate change becomes the twins' fifth parameter (his ruling of 2026-12-08) or must first show its
value (2026-12-10, quoted in the draft ADR 2026-12-10-923b). Every simulation here uses the
explainer's prototype generator (``make_drift_explainer.simulate``), extended so the background
and the coordinated events can follow the rate profile separately, and every measurement the
explainer's pairs-and-triples estimator (``make_ground_truth_twins.measure``). Profiles are the
recording's own rate over imaged time, smoothed over 1 min or 5 min (``make_drift_explainer``).

1. **The null floor** (923b decision 2's demonstration, first half). Nothing planted: every event
   is background, at the recording's own rate and per-ROI spread. ``--null-draws`` draws at a
   flat rate, at the 5 min profile and at the 1 min profile. The floor is the share of draws in
   which the estimator reports a find, and the coordinated events per min it reports on average
   (0 for a draw with no find). A profile *moves the floor* when its value falls outside the flat
   condition's 95% interval. The 1 min profile is built from all of the recording's events, so it
   carries some of the recording's own coordination back in; it is reported, but the 5 min
   profile is the clean test. The other half of 923b's demonstration, a flipped agreement verdict,
   needs the agreement check and r5 coordinated shares, neither of which exists yet.
2. **Which part does it** (draft ADR 2026-12-11-2d11, decision 2). The twin is fitted once as
   Figure 5 fits it, then simulated ``--seeds`` times with the profile on the whole rate, on the
   background only, and on the coordinated events only, against a flat rate.
3. **Does it move what a twin is fitted to.** The twin's four settings are fitted with several
   seeds per step (``--fit-seeds``), independently ``--fit-reps`` times, with no rate change, with
   the 5 min profile on the whole rate, and with it on the background only. A fitted setting
   *moves* when its mean over fits differs from the flat fit's by more than 2 pooled standard
   deviations of the fit-to-fit spread.

Embargoed data: real values go to stderr and to the claimed darkroom folder only. Nothing here
compares groups or treatments.
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import make_drift_explainer as mde
import make_ground_truth_twins as tw
import make_participation_grid as pg
import measure_coordination_rates as mcr
from assess_twin_rate_change import fit_to, imaged

SEED0 = 20261212
ITERATIONS = 4
MEASURES = ("bg", "q", "e", "w")
SETTINGS = (("bg", "bg"), ("q", "q"), ("e", "e"), ("sigma", "w"))
# test 2's conditions: (background profile, coordinated-event profile)
T2 = {"flat": ("flat", "flat"), "whole 5 min": ("p5", "p5"), "background 5 min": ("p5", "flat"),
      "events 5 min": ("flat", "p5"), "whole 1 min": ("p1", "p1"),
      "background 1 min": ("p1", "flat")}
T3 = {"flat": ("flat", "flat"), "whole 5 min": ("p5", "p5"), "background 5 min": ("p5", "flat")}


def simulate(N, T, bg, shape, q, e, w, prof_bg, prof_ev, seed):
    """``make_drift_explainer.simulate`` with separate profiles for the background and for the
    density of coordinated events. With both profiles equal it is that function, draw for draw."""
    rng = np.random.RandomState(seed)
    L = int(round(T / mcr.DT))
    shape = shape or 50.0
    rates = rng.gamma(shape, bg / shape, N)
    rates = rates * (bg / rates.mean()) / 60.0
    mb, me = prof_bg[:L], prof_ev[:L]
    tr = [list(np.nonzero(rng.rand(L) < rates[i] * mcr.DT * mb)[0]) for i in range(N)]
    n_ev = int(round(e * T / 60))
    k = int(np.clip(round(q * N), 2, N))
    sigma = w / 1.665 if np.isfinite(w) else 0.15
    times, tries = [], 0
    pmax = me.max()
    while len(times) < n_ev and tries < 200000:
        tries += 1
        t = rng.uniform(2, T - 2)
        if rng.rand() * pmax > me[int(t / mcr.DT)]:
            continue
        if all(abs(t - u) >= 2.0 for u in times):
            times.append(t)
    for c in times:
        for i in rng.choice(N, k, replace=False):
            f = int(round((c + rng.randn() * sigma) / mcr.DT))
            if 0 <= f < L:
                tr[i].append(f)
    return [np.unique(np.array(v, int)) for v in tr], L


def profiles(rec):
    n = int(round(rec["T_img"] / mcr.DT))
    return n, dict(flat=np.ones(n), p1=fit_to(imaged(rec["prof"], rec["L"], rec["gaps"]), n),
                   p5=fit_to(imaged(rec["prof_test"], rec["L"], rec["gaps"]), n))


def sim_p(p, rec, shape, prof, cond, seed):
    a, b = cond
    tr, L = simulate(rec["N"], rec["T_img"], p["bg"], shape, p["q"], p["e"], p["sigma"] * 1.665,
                     prof[a], prof[b], seed)
    return tw.measure(tr, L)


def test_null(rec, draws):
    _, prof = profiles(rec)
    N, T = rec["N"], rec["T_img"]
    shape = tw.rate_shape(rec["trains"])          # all events are background here
    out = {}
    for c in ("flat", "p5", "p1"):
        found, e = [], []
        for d in range(draws):
            tr, L = simulate(N, T, rec["rate"], shape, 0.1, 0.0, 0.2, prof[c], prof[c],
                             SEED0 + 104729 * d)
            q_, e_, f_ = pg.participation(tr, L)
            found.append(bool(f_))
            e.append(e_ if f_ else 0.0)
        out[c] = (np.array(found), np.array(e))
    return out


def test_cause(rec, seeds):
    _, prof = profiles(rec)
    real = dict(N=rec["N"], T=rec["T_img"], L=rec["L"], trains=rec["trains"])
    want, _, _, _, hist, shape = tw.fit(real)
    p = hist[-1][0]
    return {name: [sim_p(p, rec, shape, prof, cond, SEED0 + 7919 * k) for k in range(seeds)]
            for name, cond in T2.items()}


def fit_multi(rec, want, shape, prof, cond, rep, fit_seeds):
    p = dict(bg=want["bg"], q=want["q"], e=want["e"],
             sigma=want["w"] / 1.665 if np.isfinite(want["w"]) else 0.2)
    for it in range(ITERATIONS):
        ms = [sim_p(p, rec, shape, prof, cond, SEED0 + 1000003 * rep + 7919 * (it * fit_seeds + s))
              for s in range(fit_seeds)]
        got = {m: np.nanmean([x[m] if x["found"] or m in ("bg", "w") else np.nan for x in ms])
               for m in MEASURES}
        for key, m in SETTINGS:
            if np.isfinite(got[m]) and np.isfinite(want[m]) and got[m] > 0:
                p[key] *= float(np.clip(want[m] / got[m], 0.5, 2.0))
    return p


def test_fit(rec, reps, fit_seeds):
    _, prof = profiles(rec)
    want = tw.measure(rec["trains"], rec["L"], rec["T_img"])
    shape = tw.rate_shape(rec["trains"], want, rec["T_img"])
    return want, {name: [fit_multi(rec, want, shape, prof, cond, r, fit_seeds) for r in range(reps)]
                  for name, cond in T3.items()}


def work(args):
    rec, stream, j, a = args
    t0 = time.time()
    cv = {c: float(np.std(v) / np.mean(v)) for c, v in profiles(rec)[1].items() if c != "flat"}
    res = dict(stream=stream, j=j, slice=rec["slice"], N=rec["N"], cv=cv,
               null=test_null(rec, a.null_draws), cause=test_cause(rec, a.seeds),
               fit=test_fit(rec, a.fit_reps, a.fit_seeds))
    res["secs"] = time.time() - t0
    return res


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def boot_ci(x, rng, n=2000):
    m = [np.mean(rng.choice(x, len(x))) for _ in range(n)]
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def tables(results):
    rng = np.random.RandomState(0)
    t1, t2, t3 = [], [], []
    for r in results:
        base = dict(recording=r["j"], slice=r["slice"], stream=r["stream"], N=r["N"],
                    cv_1min=r["cv"]["p1"], cv_5min=r["cv"]["p5"])
        f0, e0 = r["null"]["flat"]
        lo, hi = wilson(f0.sum(), len(f0))
        elo, ehi = boot_ci(e0, rng)
        row = dict(base, flat_find=f0.mean(), flat_find_lo=lo, flat_find_hi=hi,
                   flat_e=e0.mean(), flat_e_lo=elo, flat_e_hi=ehi)
        for c in ("p5", "p1"):
            f, e = r["null"][c]
            row[f"{c}_find"] = f.mean()
            row[f"{c}_e"] = e.mean()
            row[f"{c}_moves_find"] = not (lo <= f.mean() <= hi)
            row[f"{c}_moves_e"] = not (elo <= e.mean() <= ehi)
        t1.append(row)
        for m in MEASURES:
            v = {c: np.array([x[m] if (x["found"] or m in ("bg", "w")) else np.nan
                              for x in r["cause"][c]], float) for c in T2}
            b = v["flat"][np.isfinite(v["flat"])]
            row = dict(base, measure=m, flat_median=np.median(b) if len(b) else np.nan)
            for c in T2:
                if c == "flat":
                    continue
                x = v[c][np.isfinite(v[c])]
                sd = np.sqrt((b.std(ddof=1) ** 2 + x.std(ddof=1) ** 2) / 2) if min(
                    len(b), len(x)) > 2 else np.nan
                row[f"{c}_pct"] = 100 * (np.median(x) / np.median(b) - 1) if len(x) and len(b) else np.nan
                row[f"{c}_shift_sd"] = (np.median(x) - np.median(b)) / sd if sd else np.nan
            t2.append(row)
        want, fits = r["fit"]
        for key, m in SETTINGS:
            v = {c: np.array([p[key] for p in fits[c]], float) for c in T3}
            row = dict(base, setting=key, real_measure=want[m], flat_mean=v["flat"].mean(),
                       flat_sd=v["flat"].std(ddof=1))
            for c in T3:
                if c == "flat":
                    continue
                sd = np.sqrt((v["flat"].var(ddof=1) + v[c].var(ddof=1)) / 2)
                row[f"{c}_mean"] = v[c].mean()
                row[f"{c}_pct"] = 100 * (v[c].mean() / v["flat"].mean() - 1)
                row[f"{c}_shift_sd"] = (v[c].mean() - v["flat"].mean()) / sd if sd > 0 else np.nan
            t3.append(row)
    return t1, t2, t3


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def draw(path, t1, t2, t3):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.size"] = 8.5
    lab = [f"{r['recording']} · {r['stream']}" for r in t1]
    n = len(lab)
    fig, ax = plt.subplots(1, 5, figsize=(17, 0.26 * n + 2.6), sharey=True, layout="constrained")
    y = np.arange(n)
    # 1: null floor, share of draws with a find
    a = ax[0]
    a.hlines(y, [r["flat_find_lo"] for r in t1], [r["flat_find_hi"] for r in t1], color="#bbb",
             lw=5)
    a.plot([r["flat_find"] for r in t1], y, "o", color="#777", ms=4, label="flat rate")
    a.plot([r["p5_find"] for r in t1], y, "^", color="#c44", ms=4, label="5 min profile")
    a.plot([r["p1_find"] for r in t1], y, "x", color="k", ms=4, label="1 min profile")
    a.set_xlabel("Test 1, nothing planted:\nshare of draws reporting a find")
    a.legend(frameon=False, loc="lower right", fontsize=7)
    a = ax[1]
    a.hlines(y, [r["flat_e_lo"] for r in t1], [r["flat_e_hi"] for r in t1], color="#bbb", lw=5)
    a.plot([r["flat_e"] for r in t1], y, "o", color="#777", ms=4)
    a.plot([r["p5_e"] for r in t1], y, "^", color="#c44", ms=4)
    a.plot([r["p1_e"] for r in t1], y, "x", color="k", ms=4)
    a.set_xscale("symlog", linthresh=0.01)
    a.set_xlabel("Test 1, nothing planted:\ncoordinated events per min reported (mean)")
    # 2: cause, events per min
    marks = {"whole 5 min": ("^", "#c44"), "background 5 min": ("s", "#36c"),
             "events 5 min": ("D", "#2a2")}
    for a, m, name in ((ax[2], "e", "coordinated events per min"), (ax[3], "q", "share of ROIs")):
        rows = [r for r in t2 if r["measure"] == m]
        a.axvspan(-2, 2, color="#eee")
        for c, (mk, col) in marks.items():
            a.plot([r[f"{c}_shift_sd"] for r in rows], y, mk, color=col, ms=4, label=c)
        a.axvline(0, color="#999", lw=0.8)
        a.set_xlabel(f"Test 2, fitted twin:\n{name}, shift from flat (SDs over seeds)")
    ax[2].legend(frameon=False, fontsize=7, loc="lower left", title="rate change on")
    # 3: fitted participation
    a = ax[4]
    rows = [r for r in t3 if r["setting"] == "q"]
    a.axvspan(-2, 2, color="#eee")
    a.plot([r["whole 5 min_shift_sd"] for r in rows], y, "^", color="#c44", ms=4,
           label="whole 5 min")
    a.plot([r["background 5 min_shift_sd"] for r in rows], y, "s", color="#36c", ms=4,
           label="background 5 min")
    a.axvline(0, color="#999", lw=0.8)
    a.set_xlabel("Test 3, multi-seed fits:\nfitted share of ROIs, shift from flat fit\n(SDs over fits)")
    a.legend(frameon=False, fontsize=7, loc="lower left")
    ax[0].set_yticks(y, lab)
    ax[0].invert_yaxis()
    ax[0].set_ylabel(f"recording · stream ({n} recording-streams)")
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Figure 1. Three tests of shared rate change on the default dataset's twins. "
                 "Gray bands: flat condition's 95% interval (test 1); ±2 SD (tests 2, 3).",
                 fontsize=9)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--streams", nargs="+", default=["fast", "slow", "combined"])
    ap.add_argument("--null-draws", type=int, default=200)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--fit-reps", type=int, default=5)
    ap.add_argument("--fit-seeds", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=24)
    ap.add_argument("--limit", type=int, help="first N recordings only (a timing check)")
    a = ap.parse_args(argv)
    if a.out is None:
        from bugarach import paths
        a.out = paths.darkroom() / "2026-12-11-rate-change-tests"
    a.out.mkdir(parents=True, exist_ok=True)
    from bugarach import dataset
    print("dataset:", dataset.stamp(), file=sys.stderr)

    jobs = []
    for stream in a.streams:
        recs = mde.survey(stream)
        for j, rec in enumerate(recs[:a.limit] if a.limit else recs, 1):
            jobs.append((rec, stream, j, a))
    order = {"fast": 0, "slow": 1, "combined": 2}
    with ProcessPoolExecutor(a.jobs) as ex:
        results = []
        for r in ex.map(work, jobs):
            print(f"done {r['j']} · {r['stream']} ({r['slice']}, {r['N']} ROIs, "
                  f"{r['secs']:.0f} s)", file=sys.stderr)
            results.append(r)
    results.sort(key=lambda r: (order.get(r["stream"], 9), r["j"]))
    t1, t2, t3 = tables(results)
    write(a.out / "test1_null_floor.csv", t1)
    write(a.out / "test2_cause.csv", t2)
    write(a.out / "test3_fitted_settings.csv", t3)
    from naming import artifact_name
    path = a.out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="png",
                                       topic="rate-change-tests", date="20261211")
    draw(path, t1, t2, t3)
    print("wrote", path, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

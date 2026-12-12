#!/usr/bin/env python3
# instrument: verification
"""Calibrated Replicants for the end-to-end run, with their planted truth.

    python tools/build_estimator_replicants.py [--out DIR] [--seeds 10] [--jobs 8]

Tony, 2026-12-12, via the coordinator of the Replicants run: *"move a bunch of slices all the
way through the workflow so we see detectors working on real data."* This tool writes the
``estimator/`` share of that run: for each of eight recordings and each stream, the twin is fitted
as Figure 5 fits it (``make_ground_truth_twins.fit``), then simulated with seeds 1-10 in five
constructions. The detectors are searched and trained on these files, so the planted truth must be
exact.

Constructions (the run's README names them):

- ``estimator-flat``: the fitted twin, no rate change.
- ``estimator-background``: the 5 min profile on the background only.
- ``estimator-events``: the 5 min profile on the density of coordinated events only.
- ``estimator-whole``: the 5 min profile on both.
- ``estimator-null``: nothing planted; every event is background at the recording's own rate and
  per-ROI spread, at a flat rate (test 1's null).
- ``estimator-null-rate``: the same, with the background following the 5 min profile (test 1's
  5 min condition). The detector search's rate-change probe.

No event widths are drawn, so the files carry no ``widths_s``; the coordinator draws them.

The simulation is ``assess_rate_change_tests.simulate`` copied draw for draw (``planted_simulate``
below; a test in ``main`` checks that the trains are identical), extended to return what was
planted. **A planted event's ROIs are the ROIs that received an onset from it**: a member whose
jittered onset fell outside the recording is left out, and the event's centre time and each
member's onset time are both recorded. Where a planted onset lands in the same frame as a
background onset of that ROI, the ROI's train holds one onset there; the count of such
coincidences is in the summary, so nobody has to guess.

Seeds follow test 2 (``SEED0 + 7919 * k``) and test 1 (``SEED0 + 104729 * k``), with k = seed - 1,
so seed 1 here is the first draw of each test.

Real values go to the darkroom folder and stderr only. Nothing here compares groups or treatments,
and no group label is written.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import assess_rate_change_tests as art
import make_drift_explainer as mde
import make_ground_truth_twins as tw
import measure_coordination_rates as mcr

SLICES = ("20261027_468", "20261117_475", "20260924_418", "20261020_439", "20261026_455",
          "20260924_423", "20261117_472", "20260917_411")
STREAMS = ("fast", "slow", "combined")
# construction: (background profile, coordinated-event profile)
FORMS = {"estimator-flat": ("flat", "flat"), "estimator-background": ("p5", "flat"),
         "estimator-events": ("flat", "p5"), "estimator-whole": ("p5", "p5")}
MEASURES = ("bg", "q", "e", "w")


def planted_simulate(N, T, bg, shape, q, e, w, prof_bg, prof_ev, seed):
    """``assess_rate_change_tests.simulate``, draw for draw, also returning the planted events:
    ``[(centre_s, [(roi, onset_frame), ...]), ...]`` with only the members that landed in range."""
    rng = np.random.RandomState(seed)
    L = int(round(T / mcr.DT))
    shape = shape or 50.0
    rates = rng.gamma(shape, bg / shape, N)
    rates = rates * (bg / rates.mean()) / 60.0
    mb, me = prof_bg[:L], prof_ev[:L]
    tr = [list(np.nonzero(rng.rand(L) < rates[i] * mcr.DT * mb)[0]) for i in range(N)]
    background = [set(int(f) for f in v) for v in tr]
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
    planted = []
    for c in times:
        members = []
        for i in rng.choice(N, k, replace=False):
            f = int(round((c + rng.randn() * sigma) / mcr.DT))
            if 0 <= f < L:
                tr[i].append(f)
                members.append((int(i), f))
        planted.append((float(c), members))
    trains = [np.unique(np.array(v, int)) for v in tr]
    return trains, L, planted, background, k


def commit():
    here = Path(__file__).resolve().parent
    try:
        sha = subprocess.run(["git", "-C", str(here), "rev-parse", "--short=8", "HEAD"],
                             capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(here), "status", "--porcelain", "--", "."],
                               capture_output=True, text=True).stdout.strip()
        return sha + ("-dirty" if dirty else "")
    except Exception:
        return "unknown"


def record(rec, stream, construction, seed, trains, L, planted, settings, stamp, tool):
    return {"dataset": stamp, "slice": rec["slice"], "stream": stream,
            "construction": construction, "seed": seed, "tool": tool,
            "duration_s": round(L * mcr.DT, 6), "frame_s": mcr.DT, "n_rois": len(trains),
            "onsets_s": [[round(int(f) * mcr.DT, 6) for f in v] for v in trains],
            "planted": [{"t_s": round(c, 6), "rois": [i for i, _ in m],
                         "onsets_s": [round(f * mcr.DT, 6) for _, f in m]} for c, m in planted],
            "settings": settings}


def work(args):
    rec, stream, seeds, out, stamp, tool = args
    t0 = time.time()
    _, prof = art.profiles(rec)
    real = dict(N=rec["N"], T=rec["T_img"], L=rec["L"], trains=rec["trains"])
    want, _, _, _, hist, shape = tw.fit(real)
    p = hist[-1][0]
    rows = []
    N, T = rec["N"], rec["T_img"]
    cv5 = float(np.std(prof["p5"]) / np.mean(prof["p5"]))
    common = dict(n_rois=N, imaged_s=round(T, 3), profile_5min_cv=round(cv5, 4))
    jobs = {name: dict(bg=p["bg"], shape=shape, q=p["q"], e=p["e"], w=p["sigma"] * 1.665,
                       profiles=cond, base=art.SEED0, step=7919) for name, cond in FORMS.items()}
    null_shape = tw.rate_shape(rec["trains"])
    jobs["estimator-null"] = dict(bg=rec["rate"], shape=null_shape, q=0.1, e=0.0, w=0.2,
                                  profiles=("flat", "flat"), base=art.SEED0, step=104729)
    jobs["estimator-null-rate"] = dict(jobs["estimator-null"], profiles=("p5", "p5"))
    for name, j in jobs.items():
        settings = dict(bg_per_min=j["bg"], rate_shape=j["shape"], share=j["q"],
                        events_per_min=j["e"], hwhm_s=j["w"],
                        sigma_s=j["w"] / 1.665 if not name.startswith("estimator-null") else None,
                        background_profile=j["profiles"][0].replace("p5", "5 min"),
                        event_profile=j["profiles"][1].replace("p5", "5 min"),
                        fitted_to=dict(bg=want["bg"], q=want["q"], e=want["e"], w=want["w"],
                                       found=bool(want["found"])) if not name.startswith("estimator-null")
                        else None,
                        seed_rule=f"SEED0 {art.SEED0} + {j['step']} * (seed - 1)")
        ms, coinc, lost, plant_n = [], 0, 0, []
        for s in range(1, seeds + 1):
            sd = j["base"] + j["step"] * (s - 1)
            a, b = j["profiles"]
            trains, L, planted, bgset, k = planted_simulate(
                N, T, j["bg"], j["shape"], j["q"], j["e"], j["w"], prof[a], prof[b], sd)
            ref, _ = art.simulate(N, T, j["bg"], j["shape"], j["q"], j["e"], j["w"],
                                  prof[a], prof[b], sd)
            assert all(np.array_equal(x, y) for x, y in zip(trains, ref)), "draws diverged"
            for c, m in planted:
                for i, f in m:
                    coinc += f in bgset[i]
                lost += k - len(m)
            plant_n.append(len(planted))
            # every planted onset must be in its ROI's train
            for c, m in planted:
                for i, f in m:
                    assert f in set(trains[i].tolist())
            d = record(rec, stream, name, s, trains, L, planted, settings, stamp, tool)
            (out / f"{rec['slice']}_{stream}_{name}_seed{s:02d}.json").write_text(
                json.dumps(d, separators=(",", ":")), encoding="utf-8")
            ms.append(tw.measure(trains, L))
        row = dict(slice=rec["slice"], stream=stream, construction=name, seeds=seeds, **common,
                   **{k: v for k, v in settings.items() if k not in ("fitted_to", "seed_rule")})
        if settings["fitted_to"]:
            row.update({f"real_{k}": v for k, v in settings["fitted_to"].items()})
        row["planted_events_median"] = float(np.median(plant_n))
        row["finds"] = sum(bool(x["found"]) for x in ms)
        for m in MEASURES:
            v = np.array([x[m] if (x["found"] or m in ("bg", "w")) else np.nan for x in ms], float)
            v = v[np.isfinite(v)]
            row[f"{m}_median"] = float(np.median(v)) if v.size else ""
            row[f"{m}_lo95"] = float(np.percentile(v, 2.5)) if v.size else ""
            row[f"{m}_hi95"] = float(np.percentile(v, 97.5)) if v.size else ""
        row["onsets_on_background_frame"] = coinc
        row["members_out_of_range"] = lost
        rows.append(row)
    return rec["slice"], stream, rows, time.time() - t0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--slices", nargs="+", default=list(SLICES))
    ap.add_argument("--streams", nargs="+", default=list(STREAMS))
    a = ap.parse_args(argv)
    if a.out is None:
        from bugarach import paths
        a.out = paths.darkroom() / "2026-12-12-replicants" / "estimator"
    a.out.mkdir(parents=True, exist_ok=True)
    from bugarach import dataset
    # the role only: the export folder's full name carries group labels, which this run may not
    stamp = dataset.stamp()["role"]
    print("dataset:", stamp, file=sys.stderr)
    tool = f"tools/build_estimator_replicants.py @ {commit()}"
    jobs = []
    for stream in a.streams:
        recs = {r["slice"]: r for r in mde.survey(stream)}
        missing = [s for s in a.slices if s not in recs]
        if missing:
            raise SystemExit(f"not in the default dataset ({stream}): {missing}")
        jobs += [(recs[s], stream, a.seeds, a.out, stamp, tool) for s in a.slices]
    rows = []
    with ProcessPoolExecutor(a.jobs) as ex:
        for sl, st, r, secs in ex.map(work, jobs):
            print(f"done {sl} {st} ({secs:.0f} s)", file=sys.stderr)
            rows += r
    order = {s: i for i, s in enumerate(a.slices)}
    rows.sort(key=lambda r: (order[r["slice"]], STREAMS.index(r["stream"]), r["construction"]))
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(a.out / "estimator_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)
    print("wrote", a.out / "estimator_summary.csv", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

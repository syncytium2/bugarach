"""Read twins_<thr>.json: tests on quantities a twin was not built from, and planted vs recovered."""
import json
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parent
KINDS = ("cumulant", "peak", "bench")


def med(xs):
    xs = [x for x in xs if x is not None and np.isfinite(x)]
    return float(np.median(xs)) if xs else float("nan")


for thr in ("4x", "3x"):
    p = R / "twins" / f"twins_{thr}.json"
    if not p.exists():
        continue
    d = json.loads(p.read_text(encoding="utf-8"))
    print("=====", thr, d["dataset"]["name"], len(d["real"]), "real", len(d["sims"]), "sims")
    sim = {}
    for x in d["sims"]:
        sim.setdefault((x["slice_id"], x["stream"], x["kind"]), []).append(x)
    for stream in ("fast", "slow"):
        real = [r for r in d["real"] if r["stream"] == stream]
        print(f"-- {stream}: twin / real per recording: median [min, max]; n = recordings readable")
        for key in ("excess", "f2", "f3", "n_events", "median_peak", "half_width", "rate_hz"):
            row = []
            for kind in KINDS:
                q = []
                for r in real:
                    t = med([x[key] for x in sim[(r["slice_id"], stream, kind)]])
                    if r[key] and r[key] > 0 and np.isfinite(t):
                        q.append(t / r[key])
                row.append(f"{kind} {np.median(q):.2f} [{min(q):.2f}, {max(q):.2f}] n={len(q)}")
            print(f"   {key:12s}", " | ".join(row))
        print("   planted vs recovered (median over recordings of recovered/planted):")
        for kind in KINDS:
            k, lam, n, pk = [], [], [], []
            for r in real:
                sp = d["specs"]["|".join((r["slice_id"], stream, kind))]
                if sp["planted_events"] < 3:
                    continue
                xs = sim[(r["slice_id"], stream, kind)]
                ks = sp["mean_participants"]
                k.append(med([x["k_cum"] for x in xs]) / ks)
                lam.append(med([x["lam_cum"] for x in xs]) * sp["duration_sec"] / sp["planted_events"])
                n.append(med([x["n_events"] for x in xs]) / sp["planted_events"])
                pk.append(med([x["median_peak"] for x in xs]) / ks)
            f = lambda v: (f"{np.nanmedian(v):.2f} [{np.nanmin(v):.2f}, {np.nanmax(v):.2f}] "
                           f"within10%: {sum(abs(x - 1) <= .1 for x in v)}/{len(v)}")
            print(f"     {kind:8s} participants(cumulant) {f(k)} | events(cumulant) {f(lam)} | "
                  f"events(floor) {f(n)} | peak ROIs {f(pk)}")
sys.exit(0)

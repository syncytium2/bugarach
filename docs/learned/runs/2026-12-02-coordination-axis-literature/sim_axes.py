"""Scratch: which candidate measures stay flat as background rises (user's sweep)."""
import sys
import numpy as np

WT = sys.argv[1]
sys.path[:0] = [WT + "/tools", WT + "/src"]
import measure_jitter_correlogram as mjc
import measure_coordination_rates as mcr
from bugarach.graph import sttc_matrix

DT = 0.1
N = 40
M = int(sys.argv[2]) if len(sys.argv) > 2 else 23
T = 1200.0
L = int(T / DT)
J = 0.131
BGS = (0.1, 0.5, 1, 2, 5, 10)
SEEDS = 12
W = 0.2  # coincidence half-window, s


def sim(b, seed, members=M, ev_per_min=1.0):
    g = np.random.RandomState(seed)
    t = [set(g.randint(0, L, g.poisson(b * T / 60)).tolist()) for _ in range(N)]
    for at in np.arange(30.0, T, 60.0 / ev_per_min):
        for r in g.permutation(N)[:members]:
            t[r].add(int(round((at + g.randn() * J) / DT)) % L)
    return [np.array(sorted(v), int) for v in t]


def gamma_pooled(tr):
    """Kistler et al. 1997 coincidence factor, mean over ordered pairs, window +-W."""
    vals = []
    k = int(round(W / DT))
    for i in range(N):
        for j in range(N):
            if i == j or len(tr[i]) == 0 or len(tr[j]) == 0:
                continue
            a, bb = tr[i], tr[j]
            idx = np.searchsorted(bb, a)
            lo = np.abs(a - bb[np.clip(idx - 1, 0, len(bb) - 1)])
            hi = np.abs(bb[np.clip(idx, 0, len(bb) - 1)] - a)
            nco = np.sum(np.minimum(lo, hi) <= k)
            nu = len(bb) / L
            exp = (2 * k + 1) * nu * len(a)
            norm = 1 - (2 * k + 1) * nu
            vals.append((nco - exp) / (0.5 * (len(a) + len(bb))) / norm)
    return np.mean(vals)


for b in BGS:
    acc = []
    for s in range(SEEDS):
        tr = sim(b, 1000 * s + int(b * 10))
        obs, exp = (np.asarray(v, float)[:3].sum() for v in mjc.pairs(tr, L))
        ratio = obs / exp - 1
        diff = (obs - exp) / (N * (N - 1) / 2) / (T / 60)
        _, sttc_mean = sttc_matrix([x * DT for x in tr], W, 0.0, T)
        gam = gamma_pooled(tr)
        f2, f3 = mcr.population_cumulants(tr, L, 10)  # 1 s windows; no drift in sim, so no surrogate
        fx = mcr.solve(f2, f3, N, 1.0, "fixed")
        acc.append((ratio, diff, sttc_mean, gam, fx["k"] / N, fx["lam"] * 60))
    a = np.array(acc)
    med = np.nanmedian(a, 0)
    lo = np.nanpercentile(a, 10, 0)
    hi = np.nanpercentile(a, 90, 0)
    print(f"bg {b:5}/min  " + "  ".join(f"{m:7.3f}[{l:.3f},{h:.3f}]" for m, l, h in zip(med, lo, hi)))
print("cols: ratio | diff per pair per min | mean STTC dt=0.2s | Kistler Gamma | participation k/N (cumulant, fixed) | moments/min (cumulant)")
print(f"truth: participation {M / N:.3f}, 1 event/min")

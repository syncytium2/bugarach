#!/usr/bin/env python3
"""How far a shared rate step throws the local-rate threshold's chance estimate off, in closed form.

    python tools/rate_step_bound.py --out <folder>

Every ROI's rate is multiplied by r, reached by a linear rise, at time 0. The local-rate threshold
estimates each ROI's rate at time τ as its mean over the context ``[τ - W, τ + W]`` (less the guard
``[τ - g, τ + g]``). The true rate at τ is the course itself. While catch probabilities are small,
the chance of k given ROIs all having an onset in the same 1 s goes as the product of their p, so
the ratio of true to estimated chance for a k-ROI coincidence is (true / estimated)^k: above 1, the
threshold under-predicts chance and false calls rise; below 1, it over-predicts and recall falls.
Grün, Diesmann & Aertsen (2002), App. B, derive the pair (k = 2) form for a step centred in the
window; this is the same arithmetic at the K values the threshold reaches (agreed in the rate-window
plan, 2026-12-14; 064 and the shared-rate session derived 2r/(1+r) per ROI at the step's centre).

**Condition.** The power-k form holds only while every p is small (well under 1 / k); past that the
Poisson-binomial tail is not a product and the ratio is smaller. Every panel says so.

Writes one figure and ``bound.csv``.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

WINDOWS = (5.0, 10.0, 15.0, 20.0, 30.0, 60.0)
RATIOS = (2.5, 4.0, 1 / 2.5)
KS = (3, 5, 10)
GUARD = 2.0
RISE = 10.0
DT = 0.05


def course(t, r, rise):
    return 1 + (r - 1) * np.clip(np.asarray(t, float) / rise, 0, 1)


def ratio(tau, W, g, r, rise):
    """True over estimated rate at each τ."""
    out = np.empty(tau.size)
    for i, t in enumerate(tau):
        x = np.arange(t - W, t + W, DT) + DT / 2
        if g > 0:
            x = x[np.abs(x - t) > g]
        out[i] = course(t, r, rise) / course(x, r, rise).mean()
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rise", type=float, default=RISE)
    a = ap.parse_args(argv)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from naming import artifact_name

    tau = np.arange(-70.0, 70.0 + 1e-9, 0.5)
    rows = []
    fig, axes = plt.subplots(len(KS), len(RATIOS), figsize=(13, 9), sharex=True)
    cmap = plt.get_cmap("viridis")
    for j, r in enumerate(RATIOS):
        for W_i, W in enumerate(WINDOWS):
            col = cmap(W_i / (len(WINDOWS) - 1))
            for g, ls in ((0.0, "-"), (GUARD, "--")):
                q = ratio(tau, W, g, r, a.rise)
                for i, k in enumerate(KS):
                    y = q ** k
                    ax = axes[i, j]
                    ax.plot(tau, y, ls, color=col, lw=1.2,
                            label=(f"±{int(W)} s" if (g == 0 and i == 0 and j == 0) else None))
                    for t, v in zip(tau, y):
                        rows.append(dict(r=r, rise_sec=a.rise, window_sec=W, guard_sec=g, k=k,
                                         tau_sec=t, true_over_estimated=v))
    for i, k in enumerate(KS):
        for j, r in enumerate(RATIOS):
            ax = axes[i, j]
            ax.set_yscale("log")
            ax.axhline(1, color="black", lw=0.6)
            ax.axvline(0, color="grey", lw=0.6)
            lab = f"{r:g}× up" if r > 1 else f"{1 / r:g}× down"
            ax.set_ylabel(f"{lab} · k = {k} ROIs\ntrue ÷ estimated chance", fontsize=8)
            ax.tick_params(labelsize=7)
            ax.set_xticks([-60, -30, 0, 30, 60], ["-1m", "-30s", "0s", "30s", "1m"])
            if i == len(KS) - 1:
                ax.set_xlabel("time since the step starts", fontsize=8)
    axes[0, 0].legend(fontsize=7, title="rate window", title_fontsize=7, loc="upper left")
    fig.suptitle(f"Figure 1. How far a shared rate step throws the chance estimate off, by window "
                 f"width (solid: no guard; dashed: ±{GUARD:g} s guard; rise {a.rise:g} s).\n"
                 "Above 1: chance under-predicted, false calls rise. Below 1: over-predicted, recall "
                 "falls. Valid only while every ROI's catch probability is small.",
                 fontsize=9, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    a.out.mkdir(parents=True, exist_ok=True)
    name = artifact_name.build(artifact_name.load_codes(), type="timecourse", ext="png",
                               source="synth", form="plot", topic="rate-step-bound")
    fig.savefig(a.out / name, dpi=150)
    with (a.out / "bound.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {a.out / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

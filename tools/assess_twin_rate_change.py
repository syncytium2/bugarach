#!/usr/bin/env python3
"""Does copying a recording's shared rate change into its tuned twin change what the twin measures?

    python tools/assess_twin_rate_change.py [--out DIR] [--streams combined] [--seeds 10]

Asked for the response to a lab reader's comments on the explainer (Tony, 2026-12-11). The twins of
Figure 5 (``make_ground_truth_twins``) copy a recording's ROI count, duration and spread of
background rates, and tune four settings so the twin measures like the recording; they carry no
shared rate change. The prototypes of Figure 6 (``make_drift_explainer``) copy the rate over time
but are not tuned. This tool puts the two together and asks whether the rate change moves the four
measures (background, share of ROIs, coordinated events per min, correlogram half-width) by more
than the spread across seeds.

For each recording the twin is fitted once, exactly as Figure 5 fits it (one seed, four rounds).
Its fitted settings are then simulated ``--seeds`` times under four conditions:

- **A, the twin as drawn**: ``bugarach.simulate`` through ``make_ground_truth_twins.simulate``.
- **B, flat**: the Figure 6 prototype generator with a flat rate. The generator control: A and B
  differ only in the generator, B and C only in the rate change.
- **C, rate change at 1 min**: the prototype with the recording's rate over time smoothed over
  1 min, as Figure 6 draws it. It scales background and coordinated-event density alike, and at
  this smoothing it carries some of the recording's own coordinated events back in.
- **D, rate change at 5 min**: the same profile smoothed over 5 min, as Table 2's drift test.

The profile is built on imaged time and the gaps are cut out of it, so it lines up with a twin
whose duration is the imaged seconds.

Embargoed data (Tony, 2026-12-04): real values go to stderr and to the claimed darkroom folder
only. Recordings are numbered, not named, in the figure. Nothing here compares groups or
treatments.
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np

import make_drift_explainer as mde
import make_ground_truth_twins as tw
import measure_coordination_rates as mcr

MEASURES = (("bg", "background (events per min per ROI)"), ("q", "share of ROIs"),
            ("e", "coordinated events per min"), ("w", "correlogram half-width (s)"))
CONDITIONS = ("A", "B", "C", "D")
SEED0 = 20261211


def imaged(prof, L, gaps):
    """``prof`` (per frame over the padded window) with the gap frames cut out, mean 1."""
    keep = np.ones(L, bool)
    for lo, hi in gaps:
        keep[max(int(lo), 0):min(int(np.ceil(hi)), L)] = False
    out = prof[:L][keep]
    return out / out.mean()


def fit_to(prof, n):
    """``prof`` stretched or trimmed to ``n`` frames."""
    if len(prof) >= n:
        return prof[:n]
    return np.concatenate([prof, np.full(n - len(prof), prof[-1])])


def run(rec, seeds):
    real = dict(N=rec["N"], T=rec["T_img"], L=rec["L"], trains=rec["trains"])
    want, _, _, _, hist, shape = tw.fit(real)
    p = hist[-1][0]
    N, T = rec["N"], rec["T_img"]
    n = int(round(T / mcr.DT))
    profs = dict(B=np.ones(n),
                 C=fit_to(imaged(rec["prof"], rec["L"], rec["gaps"]), n),
                 D=fit_to(imaged(rec["prof_test"], rec["L"], rec["gaps"]), n))
    w = p["sigma"] * 1.665            # the prototype converts back by the same factor
    out = {c: [] for c in CONDITIONS}
    for k in range(seeds):
        s = SEED0 + 7919 * k
        tr, Ls, _ = tw.simulate(p, N, T, shape, seed=s)
        out["A"].append(tw.measure(tr, Ls))
        for c in "BCD":
            tr, Ls, _, _ = mde.simulate(N, T, p["bg"], shape, p["q"], p["e"], w, profs[c], s)
            out[c].append(tw.measure(tr, Ls))
    cv = {c: float(np.std(profs[c]) / np.mean(profs[c])) for c in "BCD"}   # the profile's own
    return want, p, out, cv


def summarize(out, key):
    v = {c: np.array([m[key] for m in out[c]], float) for c in CONDITIONS}
    return v


def draw(path, rows):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.size"] = 8.5
    fig, axes = plt.subplots(1, 4, figsize=(13, 0.32 * len(rows) + 2.2), sharey=True,
                             layout="constrained")
    marks = dict(A=("s", "#888", "A, twin as drawn"), C=("o", "k", "C, rate change at 1 min"),
                 D=("^", "#c44", "D, rate change at 5 min"))
    for ax, (key, label) in zip(axes, MEASURES):
        for i, r in enumerate(rows):
            v = r["v"][key]
            b = v["B"][np.isfinite(v["B"])]
            mb = np.median(b) if len(b) else np.nan
            ax.plot([-2, 2], [i, i], color="#ddd", lw=6, solid_capstyle="butt", zorder=1)
            for c, (mk, col, _) in marks.items():
                x = v[c][np.isfinite(v[c])]
                sd = np.sqrt((b.std(ddof=1) ** 2 + x.std(ddof=1) ** 2) / 2) if min(
                    len(b), len(x)) > 2 else np.nan
                if len(x) and np.isfinite(sd) and sd > 0:
                    ax.plot((np.median(x) - mb) / sd, i, mk, color=col, ms=5, mfc=col
                            if c != "A" else "white", zorder=3)
        ax.axvline(0, color="#999", lw=0.8)
        ax.set_xlabel(f"{label}\nshift from B, in SDs across seeds")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(range(len(rows)), [r["label"] for r in rows])
    axes[0].set_ylabel(f"recording · stream ({len(rows)} recordings)")
    axes[0].invert_yaxis()
    h = [plt.Line2D([], [], marker=mk, color=col, ls="", mfc=col if c != "A" else "white")
         for c, (mk, col, _) in marks.items()]
    fig.legend(h, [lab for _, _, lab in marks.values()], loc="outside upper center", ncol=3,
               frameon=False, title="Figure 1. Twin measures with and without the recording's "
               "rate change; grey band: ±2 SD across seeds (pooled with B, the flat twin)")
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="directory (default: the claimed darkroom folder)")
    ap.add_argument("--streams", nargs="+", default=["combined"])
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--limit", type=int, help="first N recordings only (a timing check)")
    a = ap.parse_args(argv)
    if a.out is None:
        from bugarach import paths
        a.out = paths.darkroom() / "2026-12-11-twin-rate-change"
    a.out.mkdir(parents=True, exist_ok=True)
    from bugarach import dataset
    print("dataset:", dataset.stamp(), file=sys.stderr)

    rows, table = [], []
    for stream in a.streams:
        recs = mde.survey(stream)
        if a.limit:
            recs = recs[:a.limit]
        for j, rec in enumerate(recs, 1):
            t0 = time.time()
            want, p, out, cv = run(rec, a.seeds)
            label = f"{j} · {stream}"
            v = {key: summarize(out, key) for key, _ in MEASURES}
            rows.append(dict(label=label, v=v))
            print(f"{label} ({rec['slice']}, {rec['N']} ROIs, profile CV 1 min {cv['C']:.2f}, "
                  f"5 min {cv['D']:.2f}; {time.time() - t0:.0f} s)", file=sys.stderr)
            for key, _ in MEASURES:
                b = v[key]["B"]
                row = dict(recording=j, slice=rec["slice"], stream=stream, N=rec["N"],
                           measure=key, real=want[key], cv_1min=cv["C"], cv_5min=cv["D"])
                for c in CONDITIONS:
                    x = v[key][c][np.isfinite(v[key][c])]
                    row[f"{c}_median"] = float(np.median(x)) if len(x) else np.nan
                    row[f"{c}_sd"] = float(x.std(ddof=1)) if len(x) > 2 else np.nan
                    row[f"{c}_n"] = len(x)
                for c in "ACD":   # shift in SDs pooled across the two conditions' seeds
                    sd = np.sqrt((row["B_sd"] ** 2 + row[f"{c}_sd"] ** 2) / 2)
                    row[f"{c}_shift_sd"] = ((row[f"{c}_median"] - row["B_median"]) / sd
                                            if sd and np.isfinite(sd) else np.nan)
                    x = v[key][c][np.isfinite(v[key][c])]
                    bb = b[np.isfinite(b)]
                    row[f"{c}_outside_B_range"] = bool(len(x) and len(bb) and (
                        np.median(x) > bb.max() or np.median(x) < bb.min()))
                table.append(row)
                print(f"   {key:>2} real {want[key]:.3f} | " + "  ".join(
                    f"{c} {row[f'{c}_median']:.3f}±{row[f'{c}_sd']:.3f}" for c in CONDITIONS)
                    + "  | shift/SD_B " + " ".join(f"{c} {row[f'{c}_shift_sd']:+.1f}"
                                                   for c in "ACD"), file=sys.stderr)

    with open(a.out / "twin_rate_change_results.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(table[0]))
        wr.writeheader()
        wr.writerows(table)
    from naming import artifact_name
    path = a.out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="png",
                                       topic="twin-rate-change", date="20261211")
    draw(path, rows)
    print("wrote", path, "and", a.out / "twin_rate_change_results.csv", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

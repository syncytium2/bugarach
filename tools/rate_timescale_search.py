#!/usr/bin/env python3
"""The timescale of each recording's rate change, by Nawrot, Aertsen & Rotter's (1999) unsupervised
kernel-width search, on the slice-summed onset rate. Descriptive only.

    python tools/rate_timescale_search.py --calls <detect_with_floors run>/calls.csv --out <folder>
        [--detector count_local --variant unfloored]

Agreed in the rate-window plan (2026-12-14) as step 5. For each recording, stream and analysis
window of ``dataset.default()`` (treatment windows only under ADR 2026-12-13-93c3, as an instrument
check): every ROI's onsets pooled into one train, the onsets inside a call of ``--detector`` removed
(so the search does not tune to the coordinated events; the rate-window sweep's reviewers flagged
that), then the rate estimated with a triangular kernel at standard widths σ on a log grid, and
the integrated square difference between successive estimates (Nawrot et al. 1999, Fig. 8). The
σ at its minimum is the width the rate's own changes call for. Nawrot's rule 1: a stationary rate
has no minimum (wider is always better), so a window whose curve keeps falling to the widest σ is
reported as ``no_minimum``.

It is not used to choose the threshold's width: the search optimises rate accuracy, not the false
call rate, and is run here to say whether the bench's rate courses are as fast as the real ones.

Writes ``timescale.csv`` and one figure.
"""
from __future__ import annotations

import argparse
import csv
import sys
import warnings
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

SIGMAS = np.geomspace(0.5, 300.0, 40)
DT = 0.25


def rate(train, lo, hi, sigma):
    """Triangular-kernel rate (onsets per second), standard width ``sigma`` (half-support √6 σ)."""
    t = np.arange(lo, hi, DT) + DT / 2
    h = np.sqrt(6.0) * sigma
    x = np.arange(-h, h + DT, DT)
    k = np.clip(1 - np.abs(x) / h, 0, None)
    k /= k.sum() * DT
    counts, _ = np.histogram(train, bins=np.append(t - DT / 2, t[-1] + DT / 2))
    m = (k.size - 1) // 2                    # np.convolve "same" returns the kernel's length when
    full = np.convolve(counts, k)[m:m + counts.size]          # it is longer than the window
    mass = np.convolve(np.ones(counts.size), k)[m:m + counts.size] * DT
    return full / mass                       # edge-corrected: the kernel's mass inside the window


def search(train, lo, hi):
    est = [rate(train, lo, hi, s) for s in SIGMAS]
    ise = np.array([np.sum((est[i + 1] - est[i]) ** 2) * DT for i in range(len(est) - 1)])
    sig = np.sqrt(SIGMAS[1:] * SIGMAS[:-1])
    i = int(np.argmin(ise))
    interior = 0 < i < len(ise) - 1
    return sig, ise, (float(sig[i]) if interior else None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--calls", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--detector", default="count_local")
    ap.add_argument("--variant", default="unfloored")
    a = ap.parse_args(argv)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    from bugarach import dataset
    from bugarach.detect_folder import folder_analysis_windows
    from bugarach.detectors.rate import stream_trains
    from bugarach.io import load_folder
    from naming import artifact_name

    calls = pd.read_csv(a.calls)
    calls = calls[(calls.detector == a.detector) & (calls.variant == a.variant)]
    if "floor_null" in calls:
        calls = calls[calls.floor_null == calls.floor_null.iloc[0]]
    folder = dataset.default()
    rows, curves = [], {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        recs = load_folder(Path(folder))
    for s in recs:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            s, wins = folder_analysis_windows(s)
        for w in wins:
            label = (w.label or "").strip()
            if label.lower() not in ("baseline", "senktide", "ttx", "apv-cnqx", "apv+cnqx"):
                continue
            lo, hi = float(w.win_start), float(w.win_end)
            for st in s.streams:
                tr = [np.asarray(t, float) for t in stream_trains(s.streams[st], (lo, hi))]
                pooled = np.sort(np.concatenate(tr)) if tr else np.empty(0)
                c = calls[(calls.slice_id == s.slice_id) & (calls.stream == st)
                          & (calls.label == label)]
                keep = np.ones(pooled.size, bool)
                for on, wd in zip(c.onset_sec, c.width_sec):
                    keep &= ~((pooled >= on - 1.0) & (pooled <= on + wd + 1.0))
                pooled = pooled[keep]
                if pooled.size < 20:
                    continue
                sig, ise, best = search(pooled, lo, hi)
                curves.setdefault((label, st), []).append(ise / ise.max())
                rows.append(dict(slice_id=s.slice_id, stream=st, window=label,
                                 onsets=int(pooled.size), removed_in_calls=int((~keep).sum()),
                                 best_sigma_sec=best if best is not None else "no_minimum"))
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / "timescale.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    labels = sorted({k[0] for k in curves}, key=lambda x: (x.lower() != "baseline", x))
    streams = [s for s in ("fast", "slow", "combined") if any(k[1] == s for k in curves)]
    sig = np.sqrt(SIGMAS[1:] * SIGMAS[:-1])
    treat = "+".join(sorted({lb.lower() for lb in labels if lb.lower() != "baseline"}))
    for n_fig, st in enumerate(streams, start=1):
        fig, axes = plt.subplots(1, len(labels), figsize=(4 * len(labels), 3.2), squeeze=False)
        for j, lb in enumerate(labels):
            ax = axes[0, j]
            cs = curves.get((lb, st), [])
            for cv in cs:
                ax.plot(sig, cv, color="0.6", lw=0.6)
            if cs:
                ax.plot(sig, np.median(np.vstack(cs), axis=0), color="black", lw=1.6)
            b = [r["best_sigma_sec"] for r in rows if r["stream"] == st and r["window"] == lb]
            nm = sum(1 for x in b if x == "no_minimum")
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_ylabel(f"{st} · {lb} · {len(cs)} recordings ({nm} with no minimum)\n"
                          "difference between successive estimates", fontsize=7)
            ax.tick_params(labelsize=7)
            ax.set_xticks([1, 5, 15, 60, 300], ["1s", "5s", "15s", "1m", "5m"])
            ax.set_xlabel("kernel standard width σ", fontsize=8)
        fig.suptitle(f"Figure {n_fig}. Nawrot's width search on each recording's summed onset rate "
                     "(call onsets removed), " + st + " stream: grey, one recording; black, median. "
                     "A minimum marks the timescale of the rate's change.\nPROVISIONAL export, "
                     "instrument check (ADR 2026-12-13-93c3); descriptive, not used to choose a "
                     "width.", fontsize=8, x=0.01, ha="left")
        fig.tight_layout(rect=(0, 0, 1, 0.88))
        name = artifact_name.build(artifact_name.load_codes(), type="timecourse", ext="png",
                                   signal="roi", stream=st, treatment=treat,
                                   groups="di-ovx-male-orx", win="win20min", thr="thr4x")
        fig.savefig(a.out / name, dpi=150)
        plt.close(fig)
    print(f"{len(rows)} windows; wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

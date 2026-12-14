"""Summarize the shared-rate-change comparison: one row per arm, config and stream.

The comparison asks what ignoring a slice's own slow rate change costs. Each arm pairs the
replicants a threshold was calibrated on with the replicants it was scored on:

    flat->flat   calibrated and scored on flat-background replicants
    flat->own    calibrated flat, scored on replicants carrying the slice's own rate profile
                 (what the pipeline does today: the shared rate change is ignored)
    own->own     calibrated and scored on the own-profile replicants

Two own-profile sets bracket the truth: the profile smoothed with the detector's calls removed
(lower) and with them kept (upper).

Reads the folder `rate_window_sweep.py` and `real_rate_dither.py` wrote; writes
`summary_shared_rate.csv` and `summary_shared_rate_real.csv` beside them. Real values stay in
the darkroom: this tool prints nothing but row counts.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

STREAMS = ("fast", "slow", "combined")
FLAT = "Cfloor"
OWNS = {"Cfloor_own5min": "own5min, calls removed (lower bracket)",
        "Cfloor_own5min_callskept": "own5min, calls kept (upper bracket)"}


def arms():
    yield "flat->flat", FLAT, FLAT, "flat"
    for own, note in OWNS.items():
        yield "flat->own", own, FLAT, note
        yield "own->own", own, own, note


def ratio(a, b):
    return float(a) / float(b) if b else np.nan


def score_rows(root: Path, arm, scored, calibrated, note):
    out = []
    for st in STREAMS:
        folder = root / f"score_{calibrated}__on__{scored}"
        csv = folder / f"scores_{st}.csv"
        if not csv.exists():
            continue
        d = pd.read_csv(csv)
        meta = json.loads((folder / f"results_scores_{st}.json").read_text())
        cal = root / f"cal_{calibrated}" / f"calibration_{st}.json"
        cal_sec = json.loads(cal.read_text()).get("elapsed_sec", np.nan) if cal.exists() else np.nan
        for cfg, g in d.groupby("config", sort=False):
            none, base = g[g.cond == "none"], g[g.cond == "base"]
            km = none.k_median.dropna()
            out.append(dict(
                arm=arm, scored_on=scored, calibrated_on=calibrated, bracket=note, stream=st,
                config=cfg, pctile=g.pctile.iloc[0],
                false_per_h=ratio(none.false_calls.sum(), none.hours.sum()),
                recall=ratio(base.recalled.sum(), base.planted.sum()),
                participation=ratio(base.k_measured_recalled.sum(), base.k_planted_recalled.sum()),
                k_median=float(km.median()) if len(km) else np.nan,
                k_median_base=float(base.k_median.dropna().median()) if base.k_median.notna().any() else np.nan,
                replicants=none.recording.nunique(), seeds=none.seed.nunique(),
                hours_scored=none.hours.sum(), planted=int(base.planted.sum()),
                score_sec=meta.get("elapsed_sec", np.nan),
                calibrate_sec=cal_sec if arm == "own->own" else 0.0,
                score_errors=len(meta.get("errors", [])),
            ))
    return out


def real_rows(root: Path):
    out = []
    for cal in (FLAT, *OWNS):
        csv = root / f"real_{cal}" / "dither.csv"
        if not csv.exists():
            continue
        meta = json.loads((root / f"real_{cal}" / "results.json").read_text())
        d = pd.read_csv(csv)
        d = d[(d.bin == "all") & (d.dither_sec == 0)]
        for (st, cfg), g in d.groupby(["stream", "config"], sort=False):
            b = g[g.window == "baseline"]
            row = dict(calibrated_on=cal, stream=st, config=cfg, pctile=g.pctile.iloc[0],
                       baseline_per_h=ratio(b.calls.sum(), b.hours.sum()),
                       baseline_k_median=float(b.k_median.dropna().median()),
                       anchor_sec=meta.get("elapsed_sec", np.nan))
            for lab in ("senktide", "TTX"):
                t = g[(g.window == "treat1") & (g.label == lab)]
                rb = b[b.recording.isin(t.recording)]
                row[f"{lab}_per_h"] = ratio(t.calls.sum(), t.hours.sum())
                row[f"{lab}_ratio"] = ratio(row[f"{lab}_per_h"], ratio(rb.calls.sum(), rb.hours.sum()))
                row[f"{lab}_k_median"] = float(t.k_median.dropna().median())
                row[f"{lab}_recordings"] = t.recording.nunique()
            out.append(row)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path, help="the shared-rate folder")
    a = ap.parse_args(argv)
    s = pd.DataFrame([r for arm in arms() for r in score_rows(a.root, *arm)])
    r = pd.DataFrame(real_rows(a.root))
    s.to_csv(a.root / "summary_shared_rate.csv", index=False)
    r.to_csv(a.root / "summary_shared_rate_real.csv", index=False)
    print(f"{len(s)} replicant rows, {len(r)} real rows -> {a.root}")


if __name__ == "__main__":
    main()

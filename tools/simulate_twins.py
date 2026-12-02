#!/usr/bin/env python3
"""Paired simulations: every baseline recording beside simulated copies built from its own values.

    python tools/simulate_twins.py --thr 4x --role apv-cnqx-then-gz_4x_20261130 --stage1 <run> --sets <folder> --out <run>

Display and description only. Nothing is adopted, no detector runs, and no simulation is told a
group (the twin carries its recording's identifier and measured values). Baseline analysis windows
only, fast and slow streams; combined is a separate decision (ADR 2026-11-24-1063, open point 4).

**Three constructions per recording**, because the instruments for participation disagree and
none has yet passed a planted-against-recovered check:

* ``cumulant``: participants per event and event rate from the pair and triple counts
  (``measure_coordination_rates.solve``, adopted model, 1 s window). Events are placed at random.
* ``peak``: one planted event per event in the stage 1 intervals record, with that event's peak
  ROI count less the count chance puts in the 2 s window. Gaps are the recording's own when it
  has at least 10, otherwise the stream's pooled gaps.

* ``bench``: the ``peak`` twin's event count and gaps at the bench set's participation (the
  clustering measurement), which is what the present benches plant. It tests whether that
  participation is why the benches look less coordinated than the recordings.

All are marked CHOSEN, not measured, until that check exists. Background is the recording's total
onset rate less what the construction plants, so the total rate is preserved by design and
agreement on it says nothing. Jitter is the recording's own correlogram half-width read through the
stage 1 calibration curve, or the stream's pooled jitter where its own cannot be read. The spread
of rates across ROIs is fitted per recording; the clumping over time is the stream's pooled value.
Every fallback is named in the record.

**What is compared**: the onset-pair excess at lag 0 to 0.3 s, the correlogram half-width, the 1 s
pair and triple excess, and the events the floor finds (count and median peak ROIs, each recording
and twin at its own floor). A quantity that set a twin is expected to agree there and is not
evidence: pairs and triples, and so nearly the short-lag excess, for ``cumulant``; event count and
peak for ``peak``; event count for ``bench``.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

STREAMS = ("fast", "slow")
KINDS = ("cumulant", "peak", "bench")
SEEDS = tuple(range(1, 9))
DT = 0.1
MIN_PAIRS = 5.0        # below this a recording's own correlogram width is not read
MIN_GAPS = 10
WINDOW_SEC = 2.0       # the intervals tool's co-activity window
LAGS = slice(0, 4)     # 0 to 0.3 s


def stats(trains, L, seed):
    import measure_coordination_rates as mcr
    import measure_jitter_correlogram as mjc
    import measure_real_intervals as mri
    from bugarach import event_floor as ef

    o, e = mjc.pairs(trains, L)
    o, e = np.asarray(o, float), np.asarray(e, float)
    f2, f3 = mcr.excess_cumulants(trains, L, 10, mcr.N_SURR, np.random.RandomState(seed))
    n = sum(len(t) for t in trains)
    h = mjc.hwhm(o, e)
    sol = mcr.solve(f2, f3, len(trains), 1.0, mcr.ADOPTED_MODEL)
    uniq = [np.unique(t) for t in trains]
    wf = int(round(WINDOW_SEC / DT))
    fl = ef.window_floor(uniq, L, DT, key=("twins-2026-12-01", seed, n, len(trains)), draws=1000)
    peaks = [c for _, c in mri.events_of(ef.coactive_counts(uniq, L, wf), fl.floor, DT, wf, 0.0)]
    return dict(rate_hz=n / (len(trains) * L * DT), f2=float(f2), f3=float(f3), n_onsets=n,
                k_cum=sol["k"], lam_cum=sol["lam"], floor=int(fl.floor), n_events=len(peaks),
                median_peak=float(np.median(peaks)) if peaks else None,
                excess=float(o[LAGS].sum() / e[LAGS].sum() - 1) if e[LAGS].sum() > 0 else None,
                half_width=float(h) if np.isfinite(h) else None, expected_pairs=float(e[0]))


def real_one(args):
    folder, i, stream, seed = args
    import fit_background_shape as fb
    import measure_coordination_rates as mcr
    from bugarach.assess_folder import generation_window
    from bugarach.io import load_folder

    s = load_folder(Path(folder))[i]
    (lo, hi), _ = generation_window(s)
    label = next((r.name for r in s.regions if r.start_sec <= lo and hi <= r.end_sec), None)
    if label is None or label.lower() != "baseline":
        raise SystemExit(f"{s.slice_id}: window is not inside the baseline")
    st = s.streams[stream]
    L = int(round((hi - lo) / DT))
    trains = [mcr._frames(v, lo, hi) for v in (st.t50rise or st.locs)]
    trains = [np.minimum(t, L - 1) for t in trains]
    out = dict(slice_id=s.slice_id, stream=stream, n_roi=len(trains), L=L,
               **stats(trains, L, seed + i))
    out["shape_usable"] = mcr.shape_usable(len(trains), out["n_onsets"], L * DT)
    out["rate_shape"] = (float(fb.fit([np.array([len(t) for t in trains], float)]))
                         if out["shape_usable"] else None)
    out["trains_sec"] = [(np.asarray(t) * DT).round(1).tolist() for t in trains]
    return out


def spec(r, kind, events, gaps, pooled_gaps, jit, set_rec):
    """One twin's generator inputs, with every fallback named."""
    import measure_coordination_rates as mcr

    N, T, notes = r["n_roi"], r["L"] * DT, []
    v = set_rec["values"]
    total = r["rate_hz"]
    cal = sorted((float(w), float(s)) for s, w in jit["hwhm"]["calibration_sec"].items())
    w, hw = np.array([c[0] for c in cal]), r["half_width"]
    if hw is not None and r["expected_pairs"] >= MIN_PAIRS and w[0] <= hw <= w[-1]:
        sigma = float(np.interp(hw, w, [c[1] for c in cal]))
    else:
        sigma = float(jit["hwhm"]["jitter_sec"])
        notes.append("jitter: pooled")
    if not np.isfinite(sigma):
        sigma = float(v["jitter_sec"]["measured"])
    if kind == "cumulant":
        sol = mcr.solve(r["f2"], r["f3"], N, 1.0, mcr.ADOPTED_MODEL)
        if np.isfinite(sol["k"]) and sol["k"] >= 2:
            k = [int(round(min(sol["k"], N)))] * int(round(sol["lam"] * T))
        else:
            k = []
            notes.append("cumulants give no events: nothing planted")
        gap = None
    else:
        own = [int(round(min(N, max(2.0, c - N * total * WINDOW_SEC)))) for c in events]
        k = own if kind == "peak" else [max(2, int(round(float(v["participation"]["measured"]) * N)))] * len(own)
        if len(gaps) >= MIN_GAPS:
            gap = gaps
        else:
            gap = pooled_gaps
            notes.append("gaps: pooled")
    bg = total - sum(k) / (N * T)
    if bg < 0:
        notes.append(f"planted rate exceeds the recording's total by {-bg:.4f} Hz: background 0")
        bg = 0.0
    shape = r["rate_shape"]
    if shape is None or not np.isfinite(shape) or shape <= 0:
        shape = float(v["rate_shape"]["measured"])
        notes.append("rate shape: pooled")
    ks, n = np.unique(k, return_counts=True)
    return dict(n_roi=N, duration_sec=T, bg_rate_hz=float(bg), bg_rate_shape=float(shape),
                bg_burst_shape=[float(v["burst_shape_300s"]["measured"]),
                                float(v["burst_shape_60s"]["measured"])],
                bg_burst_bin_sec=[300.0, 60.0], participation=[float(x) / N for x in ks],
                n_per_level=[int(x) for x in n], jitter_sec=sigma, gaps=gap,
                planted_events=len(k), mean_participants=float(np.mean(k)) if k else None,
                notes=notes)


def sim_one(args):
    sid, stream, kind, sp, seed = args
    from bugarach.simulate import simulate_coordination

    kw = {k: sp[k] for k in ("n_roi", "duration_sec", "bg_rate_hz", "bg_rate_shape",
                             "bg_burst_shape", "bg_burst_bin_sec", "participation",
                             "n_per_level", "jitter_sec")}
    base = dict(kw, seed=seed, min_sep_sec=0.1, interval_cv=1.0, margin_sec=2.0)
    fallback = False
    if sp["gaps"] and sp["planted_events"] > 1:
        try:
            s, _ = simulate_coordination(**base, gap_source=sp["gaps"], gap_mix=0.0)
        except ValueError as e:
            if "could not fit" not in str(e):
                raise
            fallback = True
    if fallback or not (sp["gaps"] and sp["planted_events"] > 1):
        s, _ = simulate_coordination(**base)
    L = int(round(sp["duration_sec"] / DT))
    tr = [np.clip(np.round(np.sort(np.asarray(t, float)) / DT).astype(int), 0, L - 1)
          for t in s.streams["events"].t50rise]
    out = dict(slice_id=sid, stream=stream, kind=kind, seed=seed, gaps_did_not_fit=fallback,
               **stats(tr, L, seed))
    if seed == SEEDS[0]:
        out["trains_sec"] = [(t * DT).round(1).tolist() for t in tr]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--role", required=True, help="dataset role, read by name")
    ap.add_argument("--thr", required=True, choices=("4x", "3x"))
    ap.add_argument("--stage1", type=Path, required=True)
    ap.add_argument("--sets", type=Path, required=True, help="folder of measured bench-set records")
    ap.add_argument("--suffix", default="", help="the bench-set suffix, e.g. _rev or _rev_3x")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--jobs", type=int, default=16)
    a = ap.parse_args(argv)
    from bugarach import dataset
    from bugarach.io import load_folder

    folder = dataset.current(a.role)
    stamp = dataset.stamp(a.role)
    jit = json.loads((a.stage1 / "jitter/jitter_correlogram.json").read_text(encoding="utf-8"))
    summ = json.loads((a.stage1 / "intervals/summary.json").read_text(encoding="utf-8"))
    for what, rec in (("jitter", jit), ("intervals", summ)):
        if rec["dataset"]["name"] != stamp["name"]:
            raise SystemExit(f"{what} record is from {rec['dataset']['name']}, not {stamp['name']}")
    ev, gp = {}, {}
    for name, out, col in (("events", ev, "peak_count"), ("gaps", gp, "gap_sec")):
        with (a.stage1 / "intervals" / f"{name}.csv").open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                out.setdefault((row["slice_id"], row["stream"]), []).append(float(row[col]))
    sets = {}
    for s in STREAMS:
        sets[s] = json.loads((a.sets / f"{s}_all{a.suffix}.json").read_text(encoding="utf-8"))
        if sets[s]["dataset"]["name"] != stamp["name"]:
            raise SystemExit(f"{s} bench set is from {sets[s]['dataset']['name']}")
    pooled = {s: [g for (_, st), v in gp.items() if st == s for g in v] for s in STREAMS}

    n = len(load_folder(folder))
    with ProcessPoolExecutor(a.jobs) as ex:
        real = list(ex.map(real_one, [(str(folder), i, s, 20261201)
                                      for s in STREAMS for i in range(n)]))
        specs, tasks = {}, []
        for r in real:
            key = (r["slice_id"], r["stream"])
            for kind in KINDS:
                sp = spec(r, kind, ev.get(key, []), gp.get(key, []), pooled[r["stream"]],
                          jit["streams"][r["stream"]], sets[r["stream"]])
                specs["|".join((*key, kind))] = sp
                tasks += [(*key, kind, sp, seed) for seed in SEEDS]
        sims = list(ex.map(sim_one, tasks, chunksize=2))
    a.out.mkdir(parents=True, exist_ok=True)
    doc = dict(dataset=stamp, threshold=a.thr, seeds=list(SEEDS), specs=specs, real=real, sims=sims)
    (a.out / f"twins_{a.thr}.json").write_text(json.dumps(doc) + "\n", encoding="utf-8")

    fmt = lambda x: "  --  " if x is None else f"{x:6.2f}"      # noqa: E731
    print("excess at lag 0-0.3 s: real | median over seeds, cumulant twin | peak twin")
    for r in real:
        row = []
        for kind in KINDS:
            xs = [x["excess"] for x in sims if (x["slice_id"], x["stream"], x["kind"]) ==
                  (r["slice_id"], r["stream"], kind) and x["excess"] is not None]
            sp = specs["|".join((r["slice_id"], r["stream"], kind))]
            row.append(f"{fmt(float(np.median(xs)) if xs else None)} (events {sp['planted_events']}, "
                       f"mean ROIs {fmt(sp['mean_participants'])}; {', '.join(sp['notes']) or '-'})")
        print(f"{r['stream']:5s} {r['slice_id']} {fmt(r['excess'])} | " + " | ".join(row))
    bad = [x for x in sims if x["gaps_did_not_fit"]]
    print(f"{len(sims)} simulations; gaps did not fit in {len(bad)}, which used random placement")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

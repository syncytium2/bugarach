#!/usr/bin/env python3
"""Write twin records out as Replicant files, the per-recording form ``search_on_replicants.py`` reads.

    python tools/replicants_from_twins.py --twins <darkroom>/bugarach/2026-12-14-senk-ttx-stage2/twins \\
        --out <claimed folder> --stream fast --seeds 1 2 3 [--jobs 6]

**Why.** Stage 2 on the senk/TTX export (064, 2026-12-14) wrote its replicants as
``bugarach.twins`` records: one entry per recording, made into a recording by
:func:`bugarach.twins.make_twin` and a seed. The settings search (stage 5) was written for the
APV-CNQX→GZ walk, whose replicants were files, one per recording, construction and seed. This
tool makes the second form from the first, and changes nothing about the twins.

**Three constructions, named the way the search reads them** (``peaks-<form>``):

* ``peaks-flat``: the ``Cfloor`` entry as built, planted coordination at each recording's floor,
  no shared rate change;
* ``peaks-null``: the same entry with nothing planted (``n_per_level`` all 0), the search's
  false-call gate in calls per hour;
* ``peaks-null-rate``: the ``Cfloor_own5min_none`` entry, nothing planted, its background put
  through the recording's own 5 min shared profile ``bg_profile`` (onsets near stage-1 calls
  removed before smoothing). Plain ``make_twin`` ignores that field, so it is applied here as
  ``rate_window_sweep.with_profile`` applies it (``feat/local-rate-threshold`` 6561f1af): each
  onset kept with probability min(m, 1), topped up by a Poisson process at the ROI's own rate
  times max(m - 1, 0). The search's second gate, calls per minute, is read on these.

Widths are each simulated onset's own width from ``make_twin`` (the twin's measured width table).
Writes ``<out>/peaks/<recording>_<stream>_peaks-<form>_seed<NN>.json``. Real-derived values: the
output belongs in the darkroom.
"""
from __future__ import annotations

import argparse
import json
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

FORMS = {"flat": "Cfloor", "null": "Cfloor", "null-rate": "Cfloor_own5min_none"}


def profile_at(t, prof):
    m = np.asarray(prof["m"], float)
    b = float(prof["bin_sec"])
    i = np.floor(np.mod(np.asarray(t, float), b * m.size) / b).astype(int)
    return m[np.clip(i, 0, m.size - 1)]


def with_profile(locs, widths, prof, dur, rng):
    """Background onsets (and their widths) through ``m(t)``; a topped-up onset takes a width
    drawn from the ROI's own widths, or the recording's when the ROI has none."""
    mmax = float(np.max(prof["m"]))
    allw = np.concatenate([np.asarray(w, float) for w in widths]) if widths else np.array([])
    out_t, out_w = [], []
    for t, w in zip(locs, widths):
        t, w = np.asarray(t, float), np.asarray(w, float)
        r = t.size / dur
        keep = rng.random(t.size) < np.minimum(profile_at(t, prof), 1.0)
        t, w = t[keep], w[keep]
        if mmax > 1 and r > 0:
            n = rng.poisson(r * (mmax - 1) * dur)
            c = rng.uniform(0.0, dur, n)
            c = c[rng.random(n) < np.maximum(profile_at(c, prof) - 1.0, 0.0) / (mmax - 1)]
            pool = w if w.size else allw
            cw = rng.choice(pool, c.size) if pool.size else np.full(c.size, 0.5)
            t, w = np.concatenate([t, c]), np.concatenate([w, cw])
        o = np.argsort(t)
        out_t.append(t[o])
        out_w.append(w[o])
    return out_t, out_w


def make_twin_or_region(e, seed):
    """``twins.make_twin``, except that a twin too sparse to give an extent from its onsets is
    rebuilt with one region over its duration: the fallback stage 2 used (its README; the open
    todo 2026-12-14-a-near-silent-twin-has-no-extent, option "fall back only when needed").
    Every other twin is exactly ``make_twin``'s. Returns ``(slice, truth, fell_back)``."""
    from bugarach.bench import STREAM, with_floor
    from bugarach.real_intervals import GapDistribution
    from bugarach.simulate import simulate_coordination
    from bugarach.store import Region
    from bugarach.twins import make_twin

    try:
        s, gt = make_twin(e, seed=seed)
        return s, gt, False
    except ValueError as err:
        # LOCAL, UNCOMMITTED (064, explainer route, 2026-12-16): also an extent too short for the
        # floor's null, the second case stage 2 on the FINAL export met (twins_local_fallback.diff).
        if "extent" not in str(err) and "too short" not in str(err):
            raise
    p = dict(e["params"])
    for k in ("participation", "n_per_level", "width_quantiles"):
        p[k] = tuple(p[k])
    for k in ("bg_burst_shape", "bg_burst_bin_sec"):
        if isinstance(p[k], list):
            p[k] = tuple(p[k])
    if sum(p["n_per_level"]) > 0:
        p["gap_source"] = GapDistribution(e["stream"], f"twin {e['recording']}",
                                          tuple(e["gaps_sec"]), "twin entry")
        p["gap_mix"] = 0.0
    s, gt = simulate_coordination(seed=seed, slice_id=f"twin_{e['recording']}", **p)
    s.regions.append(Region(None, None, 0.0, float(p["duration_sec"])))
    s, gt = with_floor((s, gt), STREAM)
    return s, gt, True


def one(job):
    entry, stream, form, seed, dataset, out = job
    e = json.loads(json.dumps(entry))
    if form != "flat":
        e["params"]["n_per_level"] = [0] * len(e["params"]["n_per_level"])
    s, gt, fell_back = make_twin_or_region(e, seed)
    st = s.streams[next(iter(s.streams))]
    dt = float(s.dt)
    dur = float(e["params"]["duration_sec"])
    locs = [np.asarray(x, float) for x in st.locs]
    widths = [np.asarray(x, float) for x in st.width]
    note = None
    if form == "null-rate":
        rng = np.random.default_rng([seed, zlib.crc32(
            f"replicants-from-twins|{e['recording']}|{stream}".encode())])
        locs, widths = with_profile(locs, widths, e["bg_profile"], dur, rng)
        locs = [np.round(t / dt) * dt for t in locs]
        note = "bg_profile applied: kept with min(m,1), topped up at rate x max(m-1,0)"
    rec = dict(dataset=dataset, slice=e["recording"], stream=stream,
               construction=f"peaks-{form}", seed=int(seed),
               tool="replicants_from_twins.py on bugarach.twins.make_twin",
               twin_set=FORMS[form], duration_s=dur, frame_s=dt, n_rois=len(locs),
               onsets_s=[[round(float(x), 4) for x in t] for t in locs],
               widths_s=[[round(float(x), 4) for x in w] for w in widths],
               width_def="twin:width_quantiles",
               planted=[dict(t_s=float(ev.time), rois=[int(r) for r in ev.rois],
                             jitter_s=float(ev.jitter_sec),
                             onsets_s=[float(x) for x in ev.onsets]) for ev in gt.events],
               event_floor=gt.params.get("event_floor"), profile_note=note,
               region_fallback=fell_back)
    name = f"{e['recording']}_{stream}_peaks-{form}_seed{seed:02d}.json"
    (Path(out) / name).write_text(json.dumps(rec))
    return name + (" FALLBACK" if fell_back else "")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--twins", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--stream", required=True, choices=("fast", "slow", "combined"))
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--forms", nargs="+", default=list(FORMS), choices=list(FORMS))
    ap.add_argument("--recordings", nargs="*", help="only these (a smoke test)")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args(argv)
    out = a.out / "peaks"
    out.mkdir(parents=True, exist_ok=True)
    jobs = []
    for form in a.forms:
        d = json.loads((a.twins / FORMS[form] / f"{a.stream}_peaks.json").read_text())
        for e in d["twins"]:
            if a.recordings and e["recording"] not in a.recordings:
                continue
            for seed in a.seeds:
                jobs.append((e, a.stream, form, seed, d["dataset"], str(out)))
    print(f"{len(jobs)} replicants to write", file=sys.stderr)
    with ProcessPoolExecutor(a.jobs) as pool:
        for i, name in enumerate(pool.map(one, jobs, chunksize=2), 1):
            if name.endswith("FALLBACK"):
                print(f"  FALLBACK (one region over the duration): {name}", file=sys.stderr)
            if i % 50 == 0 or i == len(jobs):
                print(f"  {i}/{len(jobs)} {name}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

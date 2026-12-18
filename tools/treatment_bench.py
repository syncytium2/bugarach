#!/usr/bin/env python3
"""The treatment bench (ADR-0013): thresholds scored where the background rate surges and settles.

    python tools/treatment_bench.py --twins <folder with fast_*.json, slow_*.json, combined_*.json> \
        --out <run folder> [--seeds 3] [--draws 1000] [--workers 6] [--p30 99.99] [--p60 99.995]

**Why.** ADR-0013 decision 6: no floor or call rule is adopted without being scored on recordings
whose background rate changes the way a treatment's does, with coordination planted through it and a
null twin beside it. None existed until this tool (checked 2026-12-13). It is the minimal form of
that bench: every number it reports is read per segment and per rate level, never pooled.

**A recording** is one twin (``bugarach.twins``: one real baseline recording's own ROI count,
background rate and its spread, jitter, participation and gaps; FOUNDATIONS §9, baseline only)
made 40 minutes long:

* 0–20 min, **baseline**, the twin as measured;
* 20–22 min, **wash-in**, still at baseline rates (the solution delay; not analysed, as in real
  windows, which start 2 min after the period does);
* 22–40 min, **treatment**: every ROI's background rate multiplied by a course *m(t)*: a 30 s ramp
  to a peak, a 60 s hold (the whole-population burst), then an exponential decay (τ = 150 s) to a
  steady level. Each ROI keeps its own rate, so the busy ROIs get busier and the silent stay
  silent. The **levels** (ADR-0013 decision 2, amended: multiples of baseline, never a group) are
  ``flat`` (1×, a control), ``mid`` (peak 4×, steady 2×), ``high`` (peak 15×, steady 4×), ``burst`` (peak 40×, steady 6×: beyond the
  window medians, for the whole-population burst at onset; ADR 1063 puts one level past each end) and
  ``down`` (0.5× from the ramp on, a rate fall) and ``down02`` (0.2×, the APV+CNQX-sized fall:
  median 0.16–0.20× in the first treatment window, 14 slices, 2026-12-18).

**Coordination** (ADR-0013 decision 3) is planted at the twin's own values in baseline, and in the
treatment segment at those values (``base``), at half the intervals (``int05``) or at half the
participation (``part05``). ``none`` plants nothing: every call on it is a false alarm. An event is
``k`` ROIs (the twin's participation levels in turn, times the factor) with onsets jittered by the
twin's jitter around one time; gaps are the twin's own measured gaps, resampled.

**Thresholds** scored, all on ``count_sliding`` at the setting the pipeline runs (1 s window,
1 s merge gap, k 0), so only the threshold differs:

* ``own``: the window's ADR-0008 floor (rigid ±20 s, 2 s co-activity, 1 per hour);
* ``baseline``: the baseline window's floor carried over (ADR-0008 decision 4);
* ``own_rigid5``, ``own_jitter5``: the window's floor under the other two nulls of ADR c4e1;
* ``block5``: ADR-0008's floor per 5-minute block (ADR-0013's "floor per fixed time block");
* ``block2_rigid5``: per 2-minute block under the ±5 s shift;
* ``local30``, ``local60``: count (sliding)'s local-rate threshold (PR #856) at ±30 s and ±60 s,
  at the levels ``tools/calibrate_local_rate.py`` chose on real baselines;
* ``local30_base``: the local-rate threshold never below the baseline floor (``local_keep_floor``).

**Scores**, per threshold, level, condition, stream and segment (baseline; ``surge``, the first
6.5 min of the treatment window: ramp, hold and two decay constants; ``steady1``, the next 5 min,
where masking after the surge would show; ``steady2``, the rest): planted events, events recalled
(a call whose span ±1 s holds the event's time), calls, false calls (matching no planted event),
hours, and whether the threshold could be met at all (``unmeasurable``: a floor at or above the
ROI count, ADR-0013 decision 5). Writes ``scores.csv`` and ``results.json``.
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import sys
import time
import zlib
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

DT = 0.1
BASE = (0.0, 1200.0)
WASH_END = 1320.0
TREAT = (WASH_END, 2400.0)
DUR = 2400.0
RAMP, HOLD, TAU = 30.0, 60.0, 150.0
LEVELS = {"flat": (1.0, 1.0), "mid": (4.0, 2.0), "high": (15.0, 4.0), "burst": (40.0, 6.0),
          "down": (0.5, 0.5), "down02": (0.2, 0.2)}
CONDS = {"none": None, "base": (1.0, 1.0), "int05": (0.5, 1.0), "part05": (1.0, 0.5),
         "part15": (1.0, 1.5)}
SEGMENTS = {"baseline": BASE,
            "surge": (WASH_END, WASH_END + RAMP + HOLD + 2 * TAU),
            "steady1": (WASH_END + RAMP + HOLD + 2 * TAU, WASH_END + RAMP + HOLD + 2 * TAU + 300),
            "steady2": (WASH_END + RAMP + HOLD + 2 * TAU + 300, TREAT[1])}
WIN_SEC, MERGE_SEC = 1.0, 1.0
MATCH_PAD = 1.0
PARTICIPANT_PAD_SEC = 1.0                   # detect_with_floors.PARTICIPANT_PAD_SEC
CANDIDATES = ("own", "baseline", "own_rigid5", "own_jitter5", "block5", "block2_rigid5",
              "local30", "local60", "local30_base")


def course(t, level):
    """The background multiplier m(t) of a level, 1 outside the treatment segment."""
    peak, steady = LEVELS[level]
    t = np.asarray(t, float)
    m = np.ones_like(t)
    a = WASH_END
    if peak == steady:                                   # flat or a plain step (down)
        m = np.where(t >= a, 1 + (peak - 1) * np.clip((t - a) / RAMP, 0, 1), 1.0)
        return m
    up = (t >= a) & (t < a + RAMP)
    m[up] = 1 + (peak - 1) * (t[up] - a) / RAMP
    hold = (t >= a + RAMP) & (t < a + RAMP + HOLD)
    m[hold] = peak
    dec = t >= a + RAMP + HOLD
    m[dec] = steady + (peak - steady) * np.exp(-(t[dec] - a - RAMP - HOLD) / TAU)
    return m


def q(t):
    return np.round(np.asarray(t, float) / DT) * DT


def with_course(trains, level, rng):
    """Each ROI's background through the level's course: thinned where m < 1, and where m > 1
    topped up by an inhomogeneous Poisson process at the ROI's own rate times (m - 1)."""
    peak, steady = LEVELS[level]
    mmax = max(peak, steady, 1.0)
    out = []
    for t in trains:
        t = np.asarray(t, float)
        r = t.size / DUR
        if min(peak, steady) < 1:
            keep = rng.random(t.size) < course(t, level)
            t = t[keep]
        if mmax > 1 and r > 0:
            n = rng.poisson(r * (mmax - 1) * (TREAT[1] - WASH_END))
            c = rng.uniform(WASH_END, TREAT[1], n)
            c = c[rng.random(n) < (course(c, level) - 1) / (mmax - 1)]
            t = np.concatenate([t, c])
        out.append(np.unique(q(t[(t >= 0) & (t < DUR)])))
    return out


def plant(trains, entry, cond, rng):
    """Planted events: times from the twin's own gaps (resampled), size from its participation
    levels in turn; the treatment segment's gaps and sizes scaled by the condition. Returns the
    trains with the onsets added, the event times and each event's size (ROIs given an onset)."""
    if CONDS[cond] is None:
        return trains, np.empty(0), np.empty(0, int)
    gfac, pfac = CONDS[cond]
    p = entry["params"]
    n = len(trains)
    gaps = np.asarray(entry.get("gaps_sec") or [60.0], float)
    gaps = gaps[gaps > 0] if np.any(gaps > 0) else np.array([60.0])
    parts = list(p["participation"])
    jit = float(p.get("jitter_sec") or 0.1)
    times, sizes = [], []
    for (lo, hi), g, f in ((BASE, 1.0, 1.0), (TREAT, gfac, pfac)):
        t = lo + 5.0 + rng.choice(gaps) * g * rng.random()
        while t < hi - 5.0:
            times.append(t)
            sizes.append(max(2, int(round(parts[len(times) % len(parts)] * f * n))))
            t += max(3.0, rng.choice(gaps) * g)
    out = [list(x) for x in trains]
    sizes = [min(k, n) for k in sizes]
    for te, k in zip(times, sizes):
        for r in rng.choice(n, size=k, replace=False):
            out[r].append(te + rng.normal(0.0, jit))
    out = [np.unique(q(np.clip(np.asarray(x, float), 0, DUR - DT))) for x in out]
    return out, np.asarray(times), np.asarray(sizes, int)


def in_range(trains, lo, hi):
    return [t[(t >= lo) & (t < hi)] for t in trains]


def frames(trains, lo):
    return [np.unique(np.floor((t - lo) / DT + 1e-9).astype(np.int64)) for t in trains]


def floor_of(trains, lo, hi, key, draws, null="rigid20"):
    from bugarach import event_floor as ef
    try:
        return ef.window_floor(frames(in_range(trains, lo, hi), lo), int(round((hi - lo) / DT)),
                               DT, key=key, draws=draws, null=null).floor
    except ValueError:
        return None


def calls_at(trains, lo, hi, **kw):
    from bugarach.detectors.count import count_sliding_detect
    d = count_sliding_detect(in_range(trains, lo, hi), (lo, hi), win_sec=WIN_SEC,
                             merge_gap_sec=MERGE_SEC, k_offset=0, **kw)
    return np.asarray(d.onset_sec, float), np.asarray(d.width_sec, float)


def blocks(lo, hi, length):
    edges = list(np.arange(lo, hi, length)) + [hi]
    if len(edges) > 2 and edges[-1] - edges[-2] < length / 2:
        edges.pop(-2)
    return list(zip(edges[:-1], edges[1:]))


def run_candidates(trains, lo, hi, base_floor, key, draws, p30, p60, n_roi):
    """``{candidate: (onsets, widths, unmeasurable_seconds)}`` for one window."""
    out = {}
    own = floor_of(trains, lo, hi, key + ("own",), draws)
    for name, k in (("own", own), ("baseline", base_floor)):
        if k is None or k > n_roi:
            out[name] = (np.empty(0), np.empty(0), hi - lo)
        else:
            on, wd = calls_at(trains, lo, hi, min_rois=k)
            out[name] = (on, wd, (hi - lo) if k >= n_roi else 0.0)
    for name, null in (("own_rigid5", "rigid5"), ("own_jitter5", "jitter5")):
        k = floor_of(trains, lo, hi, key + (name,), draws, null)
        if k is None or k > n_roi:
            out[name] = (np.empty(0), np.empty(0), hi - lo)
        else:
            on, wd = calls_at(trains, lo, hi, min_rois=k)
            out[name] = (on, wd, (hi - lo) if k >= n_roi else 0.0)
    for name, length, null in (("block5", 300.0, "rigid20"), ("block2_rigid5", 120.0, "rigid5")):
        ons, wds, dead = [], [], 0.0
        for a, b in blocks(lo, hi, length):
            k = floor_of(trains, a, b, key + (name, a), draws, null)
            if k is None or k >= n_roi:
                dead += b - a
            if k is None or k > n_roi:
                continue
            on, wd = calls_at(trains, a, b, min_rois=k)
            ons.append(on)
            wds.append(wd)
        out[name] = (np.concatenate(ons) if ons else np.empty(0),
                     np.concatenate(wds) if wds else np.empty(0), dead)
    for name, T, p, keep in (("local30", 30.0, p30, False), ("local60", 60.0, p60, False),
                             ("local30_base", 30.0, p30, True)):
        from bugarach.detectors.count import count_sliding_detect
        mr = base_floor if (keep and base_floor is not None) else 3
        d = count_sliding_detect(in_range(trains, lo, hi), (lo, hi), win_sec=WIN_SEC,
                                 merge_gap_sec=MERGE_SEC, k_offset=0, min_rois=mr,
                                 local_rate_sec=T, local_pctile=p, local_keep_floor=keep)
        ref = np.asarray(d.signal.ref, float)
        t = np.asarray(d.signal.t, float)
        # Unmeasurable time: where the threshold asks for more ROIs than the recording has. Pieces
        # whose count never reached 3 carry an infinite threshold by construction; they are not it.
        fin = np.isfinite(ref)
        dead = 0.0
        if t.size > 1 and np.any(fin):
            dur = np.diff(np.append(t, hi))
            dead = float(dur[fin & (ref > n_roi)].sum())
        out[name] = (np.asarray(d.onset_sec, float), np.asarray(d.width_sec, float), dead)
    return out


def participants(trains, onset, width, pad=PARTICIPANT_PAD_SEC):
    """ROIs with an onset in ``[onset - pad, onset + width + pad]``: the export's rule
    (``detect_with_floors.participants``), so the bench measures what the export reports."""
    lo, hi = onset - pad, onset + max(0.0, float(width)) + pad
    return int(sum(np.any((t >= lo) & (t <= hi)) for t in trains))


def peak_and_expected(trains, onset, width, index, lo, hi, context=30.0):
    """The call's peak (most distinct ROIs with an onset in any 1 s window inside its span) and the
    count chance gives a random 1 s window there: each ROI's probability of an onset in it from its
    own onsets within ``±context`` of the call's centre (``EventIndex.catch_probabilities``, the
    local-rate threshold's own null), summed. Peak minus expected is participation above chance."""
    a, b = onset - WIN_SEC, onset + max(0.0, float(width)) + WIN_SEC
    ids, ts = [], []
    for i, t in enumerate(trains):
        x = t[(t >= a) & (t <= b)]
        ids.extend([i] * x.size)
        ts.extend(x.tolist())
    peak = 0
    if ts:
        ts, ids = np.asarray(ts), np.asarray(ids)
        for t0 in ts:
            peak = max(peak, np.unique(ids[(ts >= t0) & (ts < t0 + WIN_SEC)]).size)
    c = onset + max(0.0, float(width)) / 2
    pr = index.catch_probabilities(max(lo, c - context), min(hi, c + context), WIN_SEC)
    return int(peak), float(np.sum(pr))


def score(on, wd, ev, size, lo, hi, trains, win=None):
    """For ``[lo, hi)``: events planted, recalled, calls, false calls (a call placed by its
    onset), and for participation (ADR-0013 open point 7): the summed size of every planted event,
    and over recalled events the summed planted size and the summed participants of the call that
    recalled it, counted by the export's rule. Mean measured over mean planted, on recalled events,
    is the inflation; mean planted on recalled events over mean planted on all, the selection."""
    from bugarach.detectors import sliding as sl

    hit = np.zeros(ev.size, bool)
    measured = np.zeros(ev.size)
    peak = np.zeros(ev.size)
    expected = np.zeros(ev.size)
    index = sl.EventIndex(trains)
    wlo, whi = win if win else (lo, hi)
    false = 0
    n = 0
    for a, w in zip(on, wd):
        m = (ev >= a - MATCH_PAD) & (ev <= a + w + MATCH_PAD) & ~hit
        if m.any() and np.any(m & (ev >= lo) & (ev < hi)):
            measured[m] = participants(trains, a, w)
            peak[m], expected[m] = peak_and_expected(trains, a, w, index, wlo, whi)
        hit |= m
        if lo <= a < hi:
            n += 1
            false += int(not ((ev >= a - MATCH_PAD) & (ev <= a + w + MATCH_PAD)).any())
    inside = (ev >= lo) & (ev < hi)
    rec = hit & inside
    return dict(planted=int(inside.sum()), recalled=int(rec.sum()), calls=n, false_calls=false,
                k_planted_all=int(size[inside].sum()), k_planted_recalled=int(size[rec].sum()),
                k_measured_recalled=int(measured[rec].sum()), k_peak_recalled=int(peak[rec].sum()),
                k_expected_recalled=float(expected[rec].sum()))


def task(args):
    entry, stream, level, cond, seed, draws, p30, p60 = args
    from bugarach.detectors.rate import stream_trains
    from bugarach.twins import make_twin

    e = json.loads(json.dumps(entry))
    p = e["params"]
    p["duration_sec"] = DUR
    p["n_per_level"] = [0] * len(p["participation"])
    e["gaps_sec"] = entry.get("gaps_sec")
    rng = np.random.default_rng([seed, zlib.crc32("|".join((entry["recording"], stream, level, cond)).encode())])
    try:
        s, _ = make_twin(e, seed=seed)
        name = next(iter(s.streams))
        bg = [np.asarray(t, float) for t in stream_trains(s.streams[name], (0.0, DUR))]
        trains = with_course(bg, level, rng)
        trains, ev, size = plant(trains, entry, cond, rng)
    except Exception as ex:  # noqa: BLE001 - recorded, not hidden
        return [dict(recording=entry["recording"], stream=stream, level=level, cond=cond,
                     seed=seed, error=repr(ex))]
    n_roi = len(trains)
    key = ("treatment-bench", entry["recording"], stream, level, cond, seed)
    base_floor = floor_of(trains, *BASE, key + ("base",), draws)
    rows = []
    for wname, (lo, hi) in (("baseline", BASE), ("treatment", TREAT)):
        res = run_candidates(trains, lo, hi, base_floor, key + (wname,), draws, p30, p60, n_roi)
        for cand, (on, wd, dead) in res.items():
            for seg, (a, b) in SEGMENTS.items():
                if not (lo <= a and b <= hi):
                    continue
                sc = score(on, wd, ev, size, a, b, in_range(trains, lo, hi), (lo, hi))
                rows.append(dict(recording=entry["recording"], stream=stream, level=level,
                                 cond=cond, seed=seed, n_roi=n_roi, base_floor=base_floor,
                                 candidate=cand, segment=seg, hours=(b - a) / 3600.0, **sc,
                                 unmeasurable_sec=float(dead) * (b - a) / (hi - lo)))
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--twins", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--p30", type=float, default=99.99)
    ap.add_argument("--p60", type=float, default=99.995)
    ap.add_argument("--limit", type=int, default=None, help="twins per stream (smoke runs)")
    ap.add_argument("--levels", nargs="+", default=list(LEVELS))
    ap.add_argument("--conds", nargs="+", default=list(CONDS))
    ap.add_argument("--streams", nargs="+", default=["fast", "slow", "combined"])
    a = ap.parse_args(argv)
    tasks, sources = [], {}
    for stream in a.streams:
        f = sorted(a.twins.glob(f"{stream}_*.json"))
        if not f:
            ap.error(f"no {stream}_*.json in {a.twins}")
        rec = json.loads(f[0].read_text(encoding="utf-8"))
        ds = rec.get("dataset") or {}
        # The dataset's role only: its folder name carries group codes, and nothing on the bench
        # carries a group (ADR 1063, "no group").
        sources[stream] = dict(file=f[0].name,
                               dataset_role=ds.get("role") if isinstance(ds, dict) else None,
                               instrument=rec.get("participation_instrument"))
        twins = rec["twins"][: a.limit] if a.limit else rec["twins"]
        for entry in twins:
            for level in a.levels:
                for cond in a.conds:
                    for seed in range(1, a.seeds + 1):
                        tasks.append((entry, stream, level, cond, seed, a.draws, a.p30, a.p60))
    t0 = time.time()
    with mp.Pool(a.workers) as pool:
        rows = [r for part in pool.imap_unordered(task, tasks, chunksize=1) for r in part]
    a.out.mkdir(parents=True, exist_ok=True)
    errors = [r for r in rows if "error" in r]
    rows = [r for r in rows if "error" not in r]
    fields = ["recording", "stream", "level", "cond", "seed", "n_roi", "base_floor", "candidate",
              "segment", "hours", "planted", "recalled", "calls", "false_calls", "k_planted_all",
              "k_planted_recalled", "k_measured_recalled", "k_peak_recalled",
              "k_expected_recalled",
              "unmeasurable_sec"]
    with (a.out / "scores.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    res = dict(tool="tools/treatment_bench.py", adr="0013", sources=sources, seeds=a.seeds,
               draws=a.draws, p30=a.p30, p60=a.p60, levels={k: LEVELS[k] for k in a.levels},
               conds={k: CONDS[k] for k in a.conds}, segments=SEGMENTS, candidates=CANDIDATES,
               ramp_sec=RAMP, hold_sec=HOLD, tau_sec=TAU, win_sec=WIN_SEC,
               merge_gap_sec=MERGE_SEC, match_pad_sec=MATCH_PAD, recordings=len(tasks),
               errors=errors, elapsed_sec=time.time() - t0)
    (a.out / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"{len(tasks)} recordings, {len(errors)} failed, {len(rows)} rows, "
          f"{time.time() - t0:.0f} s; wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

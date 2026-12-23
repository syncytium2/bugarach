#!/usr/bin/env python3
"""The rate-window sweep: the local-rate threshold at every window width and guard, calibrated on
half the recordings and scored on the other half, on rate courses and on shared rate steps.

    python tools/rate_window_sweep.py calibrate --twins <folder> --out <run> --streams fast
    python tools/rate_window_sweep.py score     --twins <folder> --out <run> --streams fast
    python tools/rate_window_sweep.py dither    --twins <folder> --out <run> --streams fast

**Why.** The local-rate threshold (count (sliding) with ``local_rate_sec``) estimates each ROI's
rate from its own onsets within ±W of the moment tested. W was 30 s because it came first. Tony,
2026-12-14: *"The standard is to show the consequences of the decision. If they are not known then
run a range of options for the human to decide."* This runs the range. The plan was agreed by four
sessions after reading Grün, Diesmann & Aertsen 2002 (moving-window unitary events) and Nawrot,
Aertsen & Rotter 1999 (single-trial kernel rates); the review README in the darkroom
(``065/threshold-review/README.md``, "Agreed plan for the rate window") has it.

**Configurations.** W = ±5, 10, 15, 20, 30, 60 s and the whole window (``whole``: one threshold per
window, near ADR-0008's own-window floor), each with a guard factor:

* ``none``: the moment under test is in its own context (what local30 did);
* ``g2``: ±2 s around it left out (the count window plus the merge gap, CFAR's guard cells);
* ``twopass``: the threshold set again from the onsets outside the first pass's calls.

``whole`` with ``g2`` is not run: a ±2 s hole in a 20-minute context changes nothing.

**Calibration** (``calibrate``): twins of the calibration half of the recordings (split by recording,
never by twin, so no recording's structure is in both halves), flat rate, nothing planted, both
windows; every call is a chance call. For each configuration and stream, chance calls per hour at
every level of the grid, and the smallest level at or under 1 per hour.

**Scoring** (``score``): twins of the other half, at the calibrated level (a configuration that
reaches the budget at no level of the grid is scored at the strictest and listed in
``over_budget``), on

* the treatment bench's rate courses (``tools/treatment_bench.py``: flat, down, mid, high, burst),
  whose change starts at the treatment window's first second, as before; and
* **shared rate steps**: every ROI's rate multiplied by r (1.5, 2.5, 4 up; 1/1.5, 1/2.5, 1/4 down),
  reached by a linear rise of 5, 10, 20 or 40 s that starts **2 minutes into** the treatment window,
  so a ±W context straddles it (Grün 2002 App. B: averaging a stepped rate under-predicts chance
  just after an up-step and over-predicts it just before);

with nothing planted (``none``), coordination at the twin's own values (``base``) and at 1.5×
participation (``part15``). Every number is per time bin since the change: ``baseline`` (the
baseline window), ``pre`` (treatment window before a step), then 0–10, 10–20, 20–30, 30–60, 60–120,
120–300, 300–600 and 600+ s. Per bin: planted events, recalled, calls, false calls, participation
(the export's ±1 s rule, the call's peak, and the chance count expected there from the
configuration's own rate estimate), seconds the threshold sat at its minimum of 3 ROIs, seconds it
was finite, seconds it asked for more ROIs than the recording has.

**Dither** (``dither``): on a subset (flat, high, and 2.5× up-steps rising in 10 or 40 s; ``none``
and ``base``), every ROI's whole train shifted by its own offset, uniform in ±d s, d = 1, 2, 5, 10,
and the calls counted again by bin. Calls that survive a dither of d come from structure slower
than d. Run on the bench, where the truth is known, before any real recording is dithered.

**Design A** (ADR 2026-12-18-56bd, ``--coact-settings``): CoactDetect in sliding mode (the same
distinct-ROI count and the same exact local null, a Gaussian-tail z-test at α over a context centred
on the moment) with the event floor inside it as ``min_rois``. The floor is ADR-0008's, under each of
ADR c4e1's three nulls (``rigid20``, ``rigid5``, ``jitter5``), either the window's own (``A_own_*``)
or the baseline window's carried over (``A_base_*``). α is calibrated to the same budget on the same
half as B (the largest α of ``ALPHAS`` at or under 1 chance call per hour), and every A configuration
is also scored at the stream's tuned α (``A_*_tuned``). The settings file is the search's
``candidates_*.json`` (``benches[stream].detectors.coact.proposal.params``).

Writes ``calibration.json``, ``scores.csv`` / ``dither.csv`` and ``results.json``.
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import os
import sys
import time
import zlib
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import treatment_bench as tb  # noqa: E402

WINDOWS = (5.0, 10.0, 15.0, 20.0, 30.0, 60.0, np.inf)
GUARDS = ("none", "g2", "twopass")
GUARD_SEC = tb.WIN_SEC + tb.MERGE_SEC
PCT = (99.9, 99.95, 99.99, 99.995, 99.999, 99.9995, 99.9999, 99.99995, 99.99999)
BUDGET = 1.0
STEP_AT = tb.WASH_END + 120.0
STEP_R = (1.5, 2.5, 4.0, 1 / 1.5, 1 / 2.5, 1 / 4.0)
RISES = (5.0, 10.0, 20.0, 40.0)
BINS = ((0, 10), (10, 20), (20, 30), (30, 60), (60, 120), (120, 300), (300, 600), (600, 1e9))
DITHERS = (1.0, 2.0, 5.0, 10.0)
WINDOWS_ANALYSED = {"baseline": tb.BASE, "treatment": tb.TREAT}


def wname(W):
    return "whole" if not np.isfinite(W) else f"w{int(W)}"


FLOOR = "floor_rigid20"
NULLS = ("rigid20", "rigid5", "jitter5")
ALPHAS = (1.0, 1e-1, 1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8, 1e-9, 1e-10, 1e-12)
A_CONFIGS = {f"A_{src}_{null}": (src, null) for src in ("own", "base") for null in NULLS}


def coact_params(stream):
    """Design A's tuned CoactDetect settings for a stream, from ``RWS_COACT`` (set by
    ``--coact-settings``); ``None`` when design A is not run."""
    raw = os.environ.get("RWS_COACT")
    return json.loads(raw).get(stream) if raw else None


def a_configs():
    """Design A's configurations: ``(name, floor source, null, tuned?)``. Each is scored at its
    calibrated α (``A_*``) and at the stream's tuned α (``A_*_tuned``)."""
    if not os.environ.get("RWS_COACT"):
        return
    sel = os.environ.get("RWS_CONFIGS")
    sel = set(sel.split(",")) if sel else None
    for c, (src, null) in A_CONFIGS.items():
        for name, tuned in ((c, False), (c + "_tuned", True)):
            if sel is None or name in sel or c in sel:
                yield name, src, null, tuned


def coact_pvals(ev, lo, hi, stream):
    """CoactDetect's p per piece of the sliding count (NaN below 3 ROIs), at the stream's tuned
    settings. The pieces are ``sliding.pieces``' own, so they line up with the sweep's."""
    from bugarach.detectors.coact import coact_detect

    prm = coact_params(stream)
    if float(prm["int_win_sec"]) != tb.WIN_SEC:
        raise ValueError("design A's count window must be the bench's")
    d = coact_detect(ev, (lo, hi), int_win_sec=tb.WIN_SEC,
                     context_win_sec=float(prm["context_win_sec"]), min_rois=3, alpha=1.0,
                     merge_gap_sec=tb.MERGE_SEC, guard_sec=float(prm.get("guard_sec", 0.0)),
                     guard_norm=prm.get("guard_norm", "compact"), window_mode="sliding")
    return np.asarray(d.pval_prof, float)


def a_threshold(pval, floor, alpha):
    """Design A as a threshold per piece: the floor where the local test passes at α, else inf."""
    k = np.inf if floor is None else float(floor)
    with np.errstate(invalid="ignore"):
        return np.where(pval <= alpha, k, np.inf)


FA_GRID = (1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0, 500.0, 1000.0)
"""Design A with a calibrated floor: the floor's chance rate (calls per hour the null may make at
the floor), searched for the loosest that keeps the bench within budget."""
AF_CONFIGS = {f"Af_own_{null}": null for null in NULLS}


def af_configs():
    """Design A with its floor calibrated (``--af``): ``(name, null, tuned?)``. The floor is the
    window's own, measured at the detector's own count window (``tb.WIN_SEC``, not ADR-0008's 2 s),
    at the chance rate the calibration picks. ``Af_*`` is the floor alone (α = 1); ``Af_*_tuned``
    adds CoactDetect's local test at the stream's tuned α, calibrated separately."""
    if not os.environ.get("RWS_AF"):
        return
    sel = os.environ.get("RWS_CONFIGS")
    sel = set(sel.split(",")) if sel else None
    for c, null in AF_CONFIGS.items():
        for name, tuned in ((c, False), (c + "_tuned", True)):
            if sel is None or name in sel or c in sel:
                yield name, null, tuned


def window_null_rates(ev, lo, hi, key):
    """Each null's chance calls per hour at every K, at the detector's count window: ``{null:
    per_hour}``, or ``{null: None}`` where the window is too short for the null."""
    from bugarach import event_floor as ef

    draws = int(os.environ.get("RWS_FLOOR_DRAWS", "1000"))
    fr = tb.frames(tb.in_range(ev, lo, hi), lo)
    n_frames = int(round((hi - lo) / tb.DT))
    out = {}
    for null in NULLS:
        kind, sec = ef.NULLS[null]
        try:
            runs, _, hours, _, _, _ = ef.null_curve(fr, n_frames, tb.DT, key=key + (null, "af"),
                                                    draws=draws, window_sec=tb.WIN_SEC,
                                                    j_sec=sec, kind=kind)
            out[null] = runs.sum(axis=0) / (draws * hours)
        except ValueError:
            out[null] = None
    return out


def af_floor(per_hour, fa):
    """The floor at chance rate ``fa`` from :func:`window_null_rates` (ADR-0008's minimum of 3)."""
    from bugarach import event_floor as ef

    if per_hour is None:
        return None
    return max(ef.MINIMUM_ROIS, ef.floor_of(per_hour, fa))


def window_floors(ev, lo, hi, key):
    """ADR-0008's floor of one window under each null (None where none can be set)."""
    draws = int(os.environ.get("RWS_FLOOR_DRAWS", "1000"))
    return {n: tb.floor_of(ev, lo, hi, key + (n,), draws, n) for n in NULLS}


def configs():
    """Every configuration, or those named in ``RWS_CONFIGS`` (comma-separated; set by
    ``--configs``, read from the environment so spawned workers see it too). ``floor_rigid20`` is
    ADR-0008's event floor (``bugarach.event_floor.window_floor``, rigid ±20 s null), set per window
    from its own events as ``tools/detect_with_floors.py`` sets count_sliding's ``min_rois``; it
    needs no calibration and runs only when named."""
    sel = os.environ.get("RWS_CONFIGS")
    sel = set(sel.split(",")) if sel else None
    for W in WINDOWS:
        for g in GUARDS:
            if not np.isfinite(W) and g == "g2":
                continue
            c = f"{wname(W)}_{g}"
            if sel is None or c in sel:
                yield c, W, g
    if sel is not None and FLOOR in sel:
        yield FLOOR, np.inf, "floor"


def floor_threshold(ev, starts, lo, hi, key):
    """The event floor as a threshold for every piece: inf when no floor can be set or it asks
    for more ROIs than the recording has."""
    draws = int(os.environ.get("RWS_FLOOR_DRAWS", "1000"))
    k = tb.floor_of(ev, lo, hi, key, draws)
    k = np.inf if k is None or k > len(ev) else float(k)
    return np.full(len(starts), k)


def half_of(recording: str) -> str:
    return "cal" if zlib.crc32(recording.encode()) % 2 == 0 else "test"


def step_levels():
    out = {}
    for r in STEP_R:
        for rise in RISES:
            d = "up" if r > 1 else "down"
            out[f"step_{d}{(r if r > 1 else 1 / r):g}x_rise{int(rise)}"] = (r, rise)
    return out


STEPS = step_levels()


def onset_of(level):
    return STEP_AT if level in STEPS else tb.WASH_END


def step_course(t, level):
    r, rise = STEPS[level]
    t = np.asarray(t, float)
    return 1 + (r - 1) * np.clip((t - STEP_AT) / rise, 0, 1)


def with_step(trains, level, rng):
    """Each ROI's background multiplied by the step: thinned after a down-step, topped up by an
    inhomogeneous Poisson process at the ROI's own rate after an up-step."""
    r, _ = STEPS[level]
    out = []
    for t in trains:
        t = np.asarray(t, float)
        rate = t.size / tb.DUR
        if r < 1:
            t = t[rng.random(t.size) < step_course(t, level)]
        elif rate > 0:
            n = rng.poisson(rate * (r - 1) * (tb.DUR - STEP_AT))
            c = rng.uniform(STEP_AT, tb.DUR, n)
            c = c[rng.random(n) < (step_course(c, level) - 1) / (r - 1)]
            t = np.concatenate([t, c])
        out.append(np.unique(tb.q(t[(t >= 0) & (t < tb.DUR)])))
    return out


def profile_at(t, prof):
    """The recording's own background multiplier m(t) (mean 1 over its length), repeated end to
    end where the bench runs longer than the profile."""
    m = np.asarray(prof["m"], float)
    b = float(prof["bin_sec"])
    i = (np.floor(np.mod(np.asarray(t, float), b * m.size) / b)).astype(int)
    return m[np.clip(i, 0, m.size - 1)]


def with_profile(trains, prof, rng):
    """Each ROI's background through the recording's own shared profile (``bg_profile`` in an
    own-profile replicant): kept with probability min(m, 1), and topped up by a Poisson process
    at the ROI's own rate times max(m - 1, 0), as ``treatment_bench.with_course`` does for a
    course. The bench's courses and steps then multiply on top of it."""
    mmax = float(np.max(prof["m"]))
    out = []
    for t in trains:
        t = np.asarray(t, float)
        r = t.size / tb.DUR
        t = t[rng.random(t.size) < np.minimum(profile_at(t, prof), 1.0)]
        if mmax > 1 and r > 0:
            n = rng.poisson(r * (mmax - 1) * tb.DUR)
            c = rng.uniform(0.0, tb.DUR, n)
            c = c[rng.random(n) < np.maximum(profile_at(c, prof) - 1.0, 0.0) / (mmax - 1)]
            t = np.concatenate([t, c])
        out.append(np.unique(tb.q(t[(t >= 0) & (t < tb.DUR)])))
    return out


def build(entry, level, cond, seed, stream):
    from bugarach.detectors.rate import stream_trains
    from bugarach.twins import make_twin

    e = json.loads(json.dumps(entry))
    p = e["params"]
    p["duration_sec"] = tb.DUR
    p["n_per_level"] = [0] * len(p["participation"])
    rng = np.random.default_rng([seed, zlib.crc32(
        "|".join(("rate-window-sweep", entry["recording"], stream, level, cond)).encode())])
    s, _ = make_twin(e, seed=seed)
    name = next(iter(s.streams))
    bg = [np.asarray(t, float) for t in stream_trains(s.streams[name], (0.0, tb.DUR))]
    if "bg_profile" in entry:
        bg = with_profile(bg, entry["bg_profile"], rng)
    trains = with_step(bg, level, rng) if level in STEPS else tb.with_course(bg, level, rng)
    trains, ev, size = tb.plant(trains, entry, cond, rng)
    return trains, ev, size, rng


def thresholds(ev, starts, ends, S, lo, hi, W, guard, pctiles):
    """``({pctile: K per piece}, {pctile: rate events})`` for one configuration."""
    from bugarach.detectors.count import called_onsets_removed, local_thresholds

    g = GUARD_SEC if guard == "g2" else 0.0
    K = local_thresholds(ev, starts, S, tb.WIN_SEC, (lo, hi), W, pctiles, guard_sec=g)
    rate_ev = {p: ev for p in pctiles}
    if guard == "twopass":
        for p in pctiles:
            rest = called_onsets_removed(ev, starts, ends, S, K[p], tb.WIN_SEC)
            K[p] = local_thresholds(ev, starts, S, tb.WIN_SEC, (lo, hi), W, (p,),
                                    rate_events=rest)[p]
            rate_ev[p] = rest
    return K, rate_ev


def merged(ev, starts, ends, sig, stream, spans=None):
    """The runs of called pieces ``sig``, joined across at most the stream's gap of silence
    between events (ADR 2026-12-22-7242). ``spans`` is ``sliding.piece_event_spans`` of all the
    window's pieces, computed once when many thresholds are merged."""
    from bugarach.detectors import sliding as sl

    first, last = spans if spans is not None else sl.piece_event_spans(ev, starts, ends, tb.WIN_SEC)
    return sl.merge_runs_by_events(ev, starts[sig], ends[sig], tb.WIN_SEC,
                                   sl.MERGE_GAP_SEC[stream], first=first[sig], last_ev=last[sig])


def calls_from(starts, ends, S, K, ev, stream=None, spans=None):
    """Calls at threshold ``K``. With ``stream``, merged as ADR 2026-12-22-7242 says; without it,
    the window merge this sweep used before 2026-12-22 (kept for the tools that reproduce it)."""
    from bugarach.detectors import sliding as sl

    sig = np.flatnonzero(S >= K)
    runs = (merged(ev, starts, ends, sig, stream, spans) if stream is not None
            else sl.merge_runs(starts[sig], ends[sig], tb.MERGE_SEC))
    on, wd = [], []
    for a, b in runs:
        idx = sig[a:b + 1]
        tf, tl, _ = sl.span_of(ev, starts[idx[0]] - tb.WIN_SEC, ends[idx[-1]])
        on.append(tf)
        wd.append(tl - tf)
    return np.asarray(on, float), np.asarray(wd, float)


def bins_for(wkey, level):
    lo, hi = WINDOWS_ANALYSED[wkey]
    if wkey == "baseline":
        return [("baseline", lo, hi)]
    t_on = onset_of(level)
    out = [("pre", lo, t_on)] if t_on > lo else []
    for a, b in BINS:
        A, B = t_on + a, min(hi, t_on + b)
        if A < hi:
            out.append((f"{a}-{b if b < 1e9 else 'end'}", A, B))
    return out


def expected_at(index, W, guard, lo, hi, c):
    g = (c - GUARD_SEC, c + GUARD_SEC) if guard == "g2" else None
    return float(np.sum(index.catch_probabilities(max(lo, c - W), min(hi, c + W), tb.WIN_SEC,
                                                  guard=g)))


def score_bins(on, wd, ev_t, size, bins, trains, index, W, guard, lo, hi):
    """Per bin: the treatment bench's counts, with the chance count from this configuration's own
    rate estimate."""
    hit = np.zeros(ev_t.size, bool)
    measured, peak, expected = (np.zeros(ev_t.size) for _ in range(3))
    for a, w in zip(on, wd):
        m = (ev_t >= a - tb.MATCH_PAD) & (ev_t <= a + w + tb.MATCH_PAD) & ~hit
        if m.any():
            measured[m] = tb.participants(trains, a, w)
            pk, _ = tb.peak_and_expected(trains, a, w, index, lo, hi)
            peak[m] = pk
            expected[m] = expected_at(index, W, guard, lo, hi, a + max(0.0, w) / 2)
        hit |= m
    out = {}
    for name, A, B in bins:
        inside = (ev_t >= A) & (ev_t < B)
        rec = hit & inside
        sel = (on >= A) & (on < B)
        false = 0
        for a, w in zip(on[sel], wd[sel]):
            false += int(not ((ev_t >= a - tb.MATCH_PAD) & (ev_t <= a + w + tb.MATCH_PAD)).any())
        out[name] = dict(hours=(B - A) / 3600.0, planted=int(inside.sum()), recalled=int(rec.sum()),
                         calls=int(sel.sum()), false_calls=false,
                         k_planted_all=int(size[inside].sum()),
                         k_planted_recalled=int(size[rec].sum()),
                         k_measured_recalled=int(measured[rec].sum()),
                         k_peak_recalled=int(peak[rec].sum()),
                         k_expected_recalled=float(expected[rec].sum()))
    return out


def weighted_median(x, w):
    """The threshold in force for half the time: median of ``x`` weighted by duration."""
    if not len(x) or not np.sum(w) > 0:
        return float("nan")
    o = np.argsort(x)
    c = np.cumsum(np.asarray(w, float)[o])
    return float(np.asarray(x, float)[o][np.searchsorted(c, c[-1] / 2.0)])


def threshold_time(starts, ends, K, n_roi, bins):
    dur = ends - starts
    fin = np.isfinite(K)
    out = {}
    for name, A, B in bins:
        m = (starts >= A) & (starts < B)
        out[name] = dict(k3_sec=float(dur[m & fin & (K <= 3)].sum()),
                         finite_sec=float(dur[m & fin].sum()),
                         unmeasurable_sec=float(dur[m & fin & (K > n_roi)].sum()),
                         k_median=weighted_median(K[m & fin], dur[m & fin]))
    return out


# ------------------------------------------------------------------------------------- calibrate

def cal_task(args):
    entry, stream, seed = args
    from bugarach.detectors import sliding as sl
    from bugarach.detectors.count import clip_sorted

    try:
        trains, _, _, _ = build(entry, "flat", "none", seed, stream)
    except Exception as ex:  # noqa: BLE001 - recorded, not hidden
        return dict(recording=entry["recording"], stream=stream, seed=seed, error=repr(ex))
    calls = {c: {str(p): 0 for p in PCT} for c, _, g in configs() if g != "floor"}
    acfg = [(c, src, null) for c, src, null, tuned in a_configs() if not tuned]
    for c, _, _ in acfg:
        calls[c] = {str(al): 0 for al in ALPHAS}
    fcfg = list(af_configs())
    for c, _, _ in fcfg:
        calls[c] = {str(fa): 0 for fa in FA_GRID}
    n_roi = len(trains)
    hours = 0.0
    base_floors = None
    key = ("rate-window-sweep-cal", entry["recording"], stream, seed)
    for wkey, (lo, hi) in WINDOWS_ANALYSED.items():
        ev = clip_sorted(trains, lo, hi)
        starts, ends, S = sl.pieces(ev, tb.WIN_SEC, lo, hi)
        spans = sl.piece_event_spans(ev, starts, ends, tb.WIN_SEC)
        hours += (hi - lo) / 3600.0
        for c, W, g in configs():
            if g == "floor":
                continue
            K, _ = thresholds(ev, starts, ends, S, lo, hi, W, g, PCT)
            for p in PCT:
                sig = np.flatnonzero(S >= K[p])
                calls[c][str(p)] += len(merged(ev, starts, ends, sig, stream, spans))
        if acfg:
            pv = coact_pvals(ev, lo, hi, stream)
            own = window_floors(ev, lo, hi, key + (wkey,))
            if wkey == "baseline":
                base_floors = own
            for c, src, null in acfg:
                k = (own if src == "own" else base_floors)[null]
                if k is None or k > n_roi:
                    continue
                for al in ALPHAS:
                    sig = np.flatnonzero(S >= a_threshold(pv, k, al))
                    calls[c][str(al)] += len(merged(ev, starts, ends, sig, stream, spans))
        if fcfg:
            pv = coact_pvals(ev, lo, hi, stream) if any(t for _, _, t in fcfg) else None
            ph = window_null_rates(ev, lo, hi, key + (wkey,))
            al_t = float(coact_params(stream)["alpha"])
            for c, null, tuned in fcfg:
                for fa in FA_GRID:
                    k = af_floor(ph[null], fa)
                    if k is None or k > n_roi:
                        continue
                    K = a_threshold(pv, k, al_t) if tuned else np.full(S.size, float(k))
                    sig = np.flatnonzero(S >= K)
                    calls[c][str(fa)] += len(merged(ev, starts, ends, sig, stream, spans))
    return dict(recording=entry["recording"], stream=stream, seed=seed, hours=hours, calls=calls)


def calibrate(a, entries):
    tasks = [(e, st, seed) for st, es in entries.items() for e in es
             if half_of(e["recording"]) == "cal" for seed in range(1, a.seeds + 1)]
    t0 = time.time()
    with mp.Pool(a.workers) as pool:
        rows = list(pool.imap_unordered(cal_task, tasks, chunksize=1))
    errors = [r for r in rows if "error" in r]
    rows = [r for r in rows if "error" not in r]
    res, chosen, over_budget = {}, {}, {}
    for st in entries:
        R = [r for r in rows if r["stream"] == st]
        h = sum(r["hours"] for r in R)
        for c, _, g in configs():
            if g == "floor":
                continue
            rates = {p: sum(r["calls"][c][p] for r in R) / h for p in map(str, PCT)} if h else {}
            res.setdefault(st, {})[c] = dict(rates, null_hours=h)
            ok = [float(p) for p, v in rates.items() if v <= BUDGET]
            # A configuration that never reaches the budget is still scored, at the strictest level,
            # and flagged: its consequence is part of what Tony decides from.
            chosen.setdefault(st, {})[c] = min(ok) if ok else max(PCT)
            if not ok:
                over_budget.setdefault(st, []).append(c)
        for c, _, _, tuned in a_configs():
            if tuned:
                continue
            # α runs the other way from a percentile: the largest α within budget is the least
            # strict, as the smallest percentile is for B.
            rates = {al: sum(r["calls"][c][al] for r in R) / h for al in map(str, ALPHAS)} if h else {}
            res.setdefault(st, {})[c] = dict(rates, null_hours=h)
            ok = [float(al) for al, v in rates.items() if v <= BUDGET]
            chosen.setdefault(st, {})[c] = max(ok) if ok else min(ALPHAS)
            if not ok:
                over_budget.setdefault(st, []).append(c)
        for c, _, _ in af_configs():
            # The floor's chance rate: the largest within budget is the loosest floor.
            rates = {fa: sum(r["calls"][c][fa] for r in R) / h for fa in map(str, FA_GRID)} if h else {}
            res.setdefault(st, {})[c] = dict(rates, null_hours=h)
            ok = [float(fa) for fa, v in rates.items() if v <= BUDGET]
            chosen.setdefault(st, {})[c] = max(ok) if ok else min(FA_GRID)
            if not ok:
                over_budget.setdefault(st, []).append(c)
    rec = dict(tool="tools/rate_window_sweep.py calibrate", dataset=a.dataset, twins=str(a.twins),
               budget_per_hour=BUDGET, pctiles=PCT,
               alphas=ALPHAS, fa_grid=FA_GRID if os.environ.get("RWS_AF") else None, coact=json.loads(os.environ.get("RWS_COACT", "null")),
               excluded=list(a.exclude),
               seeds=a.seeds, recordings={st: sorted({r["recording"] for r in rows
                                                      if r["stream"] == st}) for st in entries},
               chance_calls_per_hour=res, chosen=chosen, over_budget=over_budget, errors=errors,
               elapsed_sec=time.time() - t0)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"calibration_{'+'.join(entries)}.json").write_text(json.dumps(rec, indent=1),
                                                                encoding="utf-8")
    print(json.dumps(dict(chosen=chosen, over_budget=over_budget, errors=len(errors)), indent=1))


# ----------------------------------------------------------------------------------------- score

FIELDS = ["recording", "stream", "level", "cond", "seed", "n_roi", "config", "window_sec", "guard",
          "pctile", "dither_sec", "bin", "hours", "planted", "recalled", "calls", "false_calls",
          "k_planted_all", "k_planted_recalled", "k_measured_recalled", "k_peak_recalled",
          "k_expected_recalled", "k3_sec", "finite_sec", "unmeasurable_sec", "k_median"]


def rigid_dither(trains, d, rng, lo, hi):
    out = []
    for t in trains:
        u = t + rng.uniform(-d, d)
        out.append(np.sort(u[(u >= lo) & (u < hi)]))
    return out


def score_task(args):
    entry, stream, level, cond, seed, chosen, dithers = args
    from bugarach.detectors import sliding as sl
    from bugarach.detectors.count import clip_sorted

    try:
        trains, ev_t, size, rng = build(entry, level, cond, seed, stream)
    except Exception as ex:  # noqa: BLE001
        return [dict(recording=entry["recording"], stream=stream, level=level, cond=cond,
                     seed=seed, error=repr(ex))]
    n_roi = len(trains)
    rows = []
    acfg = list(a_configs())
    base_floors = {}
    for wkey, (lo, hi) in WINDOWS_ANALYSED.items():
        bins = bins_for(wkey, level)
        base = clip_sorted(trains, lo, hi)
        for d in (0.0,) + tuple(dithers):
            ev = base if d == 0 else rigid_dither(base, d, rng, lo, hi)
            starts, ends, S = sl.pieces(ev, tb.WIN_SEC, lo, hi)
            spans = sl.piece_event_spans(ev, starts, ends, tb.WIN_SEC)
            if acfg:
                pv = coact_pvals(ev, lo, hi, stream)
                key = ("rate-window-sweep", entry["recording"], stream, level, cond, seed, wkey, d)
                own = window_floors(ev, lo, hi, key)
                if wkey == "baseline":
                    base_floors[d] = own
                prm = coact_params(stream)
                Wa = float(prm["context_win_sec"]) / 2
                for c, src, null, tuned in acfg:
                    al = float(prm["alpha"]) if tuned else chosen.get(c)
                    if al is None:
                        continue
                    k = (own if src == "own" else base_floors[d])[null]
                    if k is not None and k > n_roi:
                        k = None
                    Kc = a_threshold(pv, k, al)
                    on, wd = calls_from(starts, ends, S, Kc, ev, stream, spans)
                    index = sl.EventIndex(ev)
                    sc = score_bins(on, wd, ev_t, size, bins, ev, index, Wa, "none", lo, hi)
                    Kf = np.full(starts.size, np.inf if k is None else float(k))
                    tt = threshold_time(starts, ends, Kf, n_roi, bins)
                    for b, _, _ in bins:
                        rows.append(dict(recording=entry["recording"], stream=stream, level=level,
                                         cond=cond, seed=seed, n_roi=n_roi, config=c,
                                         window_sec=2 * Wa, guard=f"A:{src}:{null}",
                                         pctile=al, dither_sec=d, bin=b, **sc[b], **tt[b]))
            fcfg = list(af_configs())
            if fcfg:
                prm = coact_params(stream)
                Wa = float(prm["context_win_sec"]) / 2
                pv = coact_pvals(ev, lo, hi, stream) if any(t for _, _, t in fcfg) else None
                key = ("rate-window-sweep", entry["recording"], stream, level, cond, seed, wkey, d)
                ph = window_null_rates(ev, lo, hi, key)
                index = sl.EventIndex(ev)
                for c, null, tuned in fcfg:
                    fa = chosen.get(c)
                    if fa is None:
                        continue
                    k = af_floor(ph[null], fa)
                    if k is not None and k > n_roi:
                        k = None
                    Kf = np.full(starts.size, np.inf if k is None else float(k))
                    Kc = a_threshold(pv, k, float(prm["alpha"])) if tuned else Kf
                    on, wd = calls_from(starts, ends, S, Kc, ev, stream, spans)
                    sc = score_bins(on, wd, ev_t, size, bins, ev, index, Wa, "none", lo, hi)
                    tt = threshold_time(starts, ends, Kf, n_roi, bins)
                    for b, _, _ in bins:
                        rows.append(dict(recording=entry["recording"], stream=stream, level=level,
                                         cond=cond, seed=seed, n_roi=n_roi, config=c,
                                         window_sec=2 * Wa if tuned else tb.WIN_SEC,
                                         guard=f"Af:{null}:fa{fa:g}", pctile=fa, dither_sec=d,
                                         bin=b, **sc[b], **tt[b]))
            for c, W, g in configs():
                if g == "floor":
                    p = "rigid20"
                    key = ("rate-window-sweep", entry["recording"], stream, level, cond, seed,
                           wkey, d)
                    K, rate_ev = {p: floor_threshold(ev, starts, lo, hi, key)}, {p: ev}
                    g_rate = "none"
                else:
                    p = chosen.get(c)
                    if p is None:
                        continue
                    K, rate_ev = thresholds(ev, starts, ends, S, lo, hi, W, g, (p,))
                    g_rate = g
                on, wd = calls_from(starts, ends, S, K[p], ev, stream, spans)
                index = sl.EventIndex(rate_ev[p])
                sc = score_bins(on, wd, ev_t, size, bins, ev, index, W, g_rate, lo, hi)
                tt = threshold_time(starts, ends, K[p], n_roi, bins)
                for b, _, _ in bins:
                    rows.append(dict(recording=entry["recording"], stream=stream, level=level,
                                     cond=cond, seed=seed, n_roi=n_roi, config=c,
                                     window_sec=W if np.isfinite(W) else "whole", guard=g,
                                     pctile=p, dither_sec=d, bin=b, **sc[b], **tt[b]))
    return rows


def _resume_rows(path: Path):
    """Keep a stopped run's finished tasks: ``(task keys, rows kept)``.

    Each task's rows are written together and flushed, so only the last task in the file can be
    partial. The file is rewritten without a torn last line and without the last task's rows; that
    task runs again with the rest.
    """
    raw = path.read_bytes()
    if not raw.endswith(b"\n"):
        raw = raw[: raw.rfind(b"\n") + 1]
    lines = raw.decode("utf-8").splitlines(keepends=True)
    header, body = lines[0], lines[1:]
    rd = csv.DictReader([header] + body)
    rows = list(rd)
    if rows:
        k = lambda r: (r["recording"], r["stream"], r["level"], r["cond"], r["seed"])  # noqa: E731
        last = k(rows[-1])
        keep = [i for i, r in enumerate(rows) if k(r) != last]
        body = [body[i] for i in keep]
        kept = {k(rows[i]) for i in keep}
    else:
        kept = set()
    path.write_text(header + "".join(body), encoding="utf-8", newline="")
    return kept, len(body)


def score(a, entries, mode):
    cal = json.loads(Path(a.calibration).read_text(encoding="utf-8"))
    if mode == "score":
        levels = list(tb.LEVELS) + list(STEPS)
        conds, dithers = ("none", "base", "part15"), ()
    else:
        levels = ["flat", "high", "step_up2.5x_rise10", "step_up2.5x_rise40"]
        conds, dithers = ("none", "base"), DITHERS
    if a.levels:
        levels = a.levels
    if getattr(a, "conds", None):
        conds = tuple(a.conds)
    tasks = []
    for st, es in entries.items():
        chosen = cal["chosen"][st]
        for e in es:
            if half_of(e["recording"]) != "test":
                continue
            for lv in levels:
                for cd in conds:
                    for seed in range(1, a.seeds + 1):
                        tasks.append((e, st, lv, cd, seed, chosen, dithers))
    t0 = time.time()
    a.out.mkdir(parents=True, exist_ok=True)
    name = "scores" if mode == "score" else "dither"
    errors, n = [], 0
    path = a.out / f"{name}_{'+'.join(entries)}.csv"
    resumed = 0
    if getattr(a, "resume", False) and path.exists():
        kept, n = _resume_rows(path)
        tasks = [t for t in tasks
                 if (t[0]["recording"], t[1], t[2], t[3], str(t[4])) not in kept]
        resumed = len(kept)
        print(f"resuming: {resumed} tasks kept ({n} rows), {len(tasks)} to run", flush=True)
    with path.open("a" if resumed else "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if not resumed:
            w.writeheader()
        with mp.Pool(a.workers) as pool:
            for part in pool.imap_unordered(score_task, tasks, chunksize=1):
                for r in part:
                    if "error" in r:
                        errors.append(r)
                    else:
                        w.writerow(r)
                        n += 1
                fh.flush()
    res = dict(tool=f"tools/rate_window_sweep.py {mode}", dataset=a.dataset, twins=str(a.twins),
               calibration=str(a.calibration),
               coact=json.loads(os.environ.get("RWS_COACT", "null")), excluded=list(a.exclude),
               a_configs=[c for c, _, _, _ in a_configs()],
               af_configs=[c for c, _, _ in af_configs()],
               levels=levels, conds=conds, dithers=dithers, seeds=a.seeds,
               configs=[c for c, _, _ in configs()], guard_sec=GUARD_SEC, step_at_sec=STEP_AT,
               steps={k: list(v) for k, v in STEPS.items()}, bins=BINS,
               recordings=len(tasks) + resumed, resumed_tasks=resumed,
               rows=n, errors=errors, elapsed_sec=time.time() - t0)
    (a.out / f"results_{name}_{'+'.join(entries)}.json").write_text(json.dumps(res, indent=1),
                                                                    encoding="utf-8")
    print(f"{len(tasks)} recordings, {len(errors)} failed, {n} rows, "
          f"{time.time() - t0:.0f} s; wrote {a.out}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("phase", choices=("calibrate", "score", "dither"))
    ap.add_argument("--twins", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--streams", nargs="+", default=["fast"])
    ap.add_argument("--seeds", type=int, default=None,
                    help="seeds per twin (default 20 to calibrate, 3 to score or dither)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--calibration", type=Path, help="calibration_*.json (score and dither)")
    ap.add_argument("--limit", type=int, default=None, help="twins per stream (smoke runs)")
    ap.add_argument("--levels", nargs="+", default=None)
    ap.add_argument("--resume", action="store_true",
                    help="score/dither: keep a stopped run's finished tasks and run the rest")
    ap.add_argument("--conds", nargs="+", default=None, help="score/dither: these conditions only")
    ap.add_argument("--configs", nargs="+", default=None,
                    help=f"these configurations only; {FLOOR} adds ADR-0008's event floor")
    ap.add_argument("--floor-draws", type=int, default=1000,
                    help=f"null draws for {FLOOR} and design A's floors (ADR-0008 uses 1000)")
    ap.add_argument("--coact-settings", type=Path, default=None,
                    help="candidates_*.json with CoactDetect's tuned settings: adds design A")
    ap.add_argument("--exclude", nargs="+", default=(),
                    help="recordings whose twins are left out (e.g. built from ROIs since withdrawn)")
    ap.add_argument("--af", action="store_true",
                    help="add design A with its floor calibrated (needs --coact-settings)")
    a = ap.parse_args(argv)
    if a.af:
        if not a.coact_settings:
            ap.error("--af needs --coact-settings (the tuned α and context)")
        os.environ["RWS_AF"] = "1"
    if a.configs:
        os.environ["RWS_CONFIGS"] = ",".join(a.configs)
    if a.coact_settings:
        cs = json.loads(a.coact_settings.read_text(encoding="utf-8"))
        os.environ["RWS_COACT"] = json.dumps(
            {st: b["detectors"]["coact"]["proposal"]["params"] for st, b in cs["benches"].items()})
    os.environ["RWS_FLOOR_DRAWS"] = str(a.floor_draws)
    if a.seeds is None:
        a.seeds = 20 if a.phase == "calibrate" else 3
    entries = {}
    stamps = {}
    for st in a.streams:
        f = sorted(a.twins.glob(f"{st}_*.json"))
        if not f:
            ap.error(f"no {st}_*.json in {a.twins}")
        twin_rec = json.loads(f[0].read_text(encoding="utf-8"))
        # The twins carry the stamp of the export they were measured on; every record this run
        # writes carries it on, so a result can show which data it rests on.
        stamps[st] = twin_rec.get("dataset")
        tw = twin_rec["twins"]
        tw = [e for e in tw if e["recording"] not in set(a.exclude)]
        if a.limit:
            keep = []
            for h in ("cal", "test"):
                keep += [e for e in tw if half_of(e["recording"]) == h][: a.limit]
            tw = keep
        entries[st] = tw
    if len({json.dumps(v, sort_keys=True) for v in stamps.values()}) != 1:
        ap.error(f"the streams' twins were built on different datasets: {stamps}")
    a.dataset = next(iter(stamps.values()))
    print(f"dataset (from the twins): {a.dataset}", file=sys.stderr)
    if a.phase == "calibrate":
        calibrate(a, entries)
    else:
        if a.calibration is None:
            ap.error("score and dither need --calibration")
        score(a, entries, a.phase)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Shared drift in background rate: real recordings, then simulated ones, each with its five measures.

    python tools/make_drift_explainer.py [--out DIR] [--stream combined] [--survey]

Tony, 2026-12-08: *"i need to see real data with the change in background frequency. the
parameters as measured. then the simulated data, maybe four rasters with their measurements"*.
He ruled the same day that the shared rise and fall of background rate ("slow co-modulation") is
a feature of the network, not focus or bleaching, and that it becomes the twin's fifth parameter.

**How drift is measured.** The rate of all events in 2 min bins over the imaged time; drift is
its coefficient of variation (CV: standard deviation over mean). Bins in a gap (blanked or not
imaged; ADR 2026-12-06-da74) are left out.

A first proposal read drift off the shoulder of the correlogram between ROIs (``shoulder``,
printed to stderr and kept for the record). It failed its round trip on these data: the real drift
runs as long as the 20 min window, so the shoulder does not decay within it, and coordinated
events rise and fall with the background, which the shoulder's correction assumed they did not.

**The simulations are a prototype, not ``bugarach.simulate``**, which has no shared drift yet.
Each copies one real recording's ROI count, duration, spread of rates across ROIs and **its rate
over time** (all events, smoothed over 1 min, mean 1). That profile scales every ROI's background
and the density of coordinated events alike, because in these recordings both rise and fall
together. Background, share and events per min are planted as measured and jitter as a normal
spread of SD half-width ÷ 1.665. They are **not fitted**, unlike the twins of ADR 2026-12-04-fe4f,
so each simulation measures somewhat differently from its recording; the table shows planted
against measured.

Three more simulations per recording go in the second table only, each drawn ``N_DRAWS`` times
and reported as median and range (murderboard 2026-12-09, round 3: one draw of each could not tell
drift from chance, and the drift-only profile, smoothed over 1 min, carried the recording's own
coordinated events back in as minute-long shared bumps; Tony chose to rebuild the test).

- **Drift only** plants the recording's rate of all events as background, on its rate over time
  smoothed over ``DRIFT_TEST_SMOOTH_S`` (5 min, well past the shuffle's span of 2 s × the number of
  ROIs), with no coordinated events: what it measures as share and events per min is what slow
  drift alone reads as coordination.
- **Rate control** (the no-drift control until round 6) runs the same path on a recording with no drift: the simulation's own plant
  on a flat rate, whose rate over time is then smoothed and used for a drift-only run. What it reads
  is what building the profile from a recording with coordinated events leaks back in by itself.
  The control's own rate CV is the floor of the CV with no drift, from counting noise and
  coordinated events alone.
- **Chance only** plants the drift-only events on a flat rate: what coincidence alone reads.

Embargoed data (Tony, 2026-12-04): the real figure goes to the darkroom only, real values print to
stderr, and recordings are numbered, not named, in the figure.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

import make_ground_truth_twins as tw
import measure_coordination_rates as mcr
import measure_jitter_correlogram as mjc
import page_style as ps

SEED = 20261208
BIN_S = 1.0                       # s, correlogram bins for the shoulder
SIZE_BAND = (5, 40)               # s
DECAY_BANDS = ((5, 10), (10, 20), (20, 40), (40, 80), (80, 160), (160, 320))
MAX_LAG_S = 300
RATE_BIN_S = 30.0
CV_BIN_S = 120.0
PROFILE_SMOOTH_S = 60.0           # the drawn simulation copies the rate at this smoothing
DRIFT_TEST_SMOOTH_S = 300.0       # the drift test's profile: past the shuffle's span (2 s × N)
PAD_S = max(max(mcr.WINDOWS), mjc.MAX_LAG * mjc.DT)  # s, as Figure 4's survey pads gaps
N_DRAWS = 20                      # draws of each drift-test simulation


# ---------------------------------------------------------------- measurement
def _xc(a, b, n):
    f, g = np.fft.rfft(a, 2 * n), np.fft.rfft(b, 2 * n)
    return np.fft.irfft(np.conj(f) * g, 2 * n)[:n]


def shoulder(trains, L, gaps=()):
    """(lags in s, excess coincidence between different ROIs) in 1 s bins, imaged time only."""
    b = int(round(BIN_S / mcr.DT))
    n = L // b
    valid = np.ones(n)
    for lo, hi in gaps:                                   # frames
        valid[max(int(lo // b), 0):min(int(np.ceil(hi / b)), n)] = 0
    C = np.array([np.bincount(t[t < n * b] // b, minlength=n) for t in trains], float) * valid
    S = C.sum(0)
    obs = _xc(S, S, n) - sum(_xc(c, c, n) for c in C)
    tot = C.sum(1)
    nv = valid.sum()
    exp = (tot.sum() ** 2 - (tot ** 2).sum()) / nv ** 2 * _xc(valid, valid, n)
    m = min(int(MAX_LAG_S / BIN_S), n - 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        x = obs[:m + 1] / exp[:m + 1] - 1
    return np.arange(m + 1) * BIN_S, x


def band(lag, x, lo, hi):
    sel = (lag >= lo) & (lag < hi)
    return float(np.nanmean(x[sel])) if sel.any() else float("nan")


def drift(lag, x, bg_share):
    size = band(lag, x, *SIZE_BAND) / max(bg_share, 1e-3) ** 2
    vals = [band(lag, x, *bd) for bd in DECAY_BANDS]
    mids = [np.sqrt(a * b) for a, b in DECAY_BANDS]
    half = float("nan")
    if vals[0] > 0:
        for i in range(1, len(vals)):
            if vals[i] < vals[0] / 2:                     # log-lag interpolation
                f = (vals[i - 1] - vals[0] / 2) / (vals[i - 1] - vals[i])
                half = float(np.exp(np.log(mids[i - 1]) + f * np.log(mids[i] / mids[i - 1])))
                break
        else:
            half = float("inf")
    return size, half


def _valid_bins(L, b, gaps):
    n = L // b
    cover = np.ones(n)
    for lo, hi in gaps:                                   # frames
        for j in range(max(int(lo // b), 0), min(int(np.ceil(hi / b)), n)):
            cover[j] -= (min(hi, (j + 1) * b) - max(lo, j * b)) / b
    return np.clip(cover, 0, 1)


def rate_cv(trains, L, gaps=()):
    """Coefficient of variation of the rate in 2 min bins, imaged time only: the drift number."""
    b = int(round(CV_BIN_S / mcr.DT))
    n = L // b
    cover = _valid_bins(L, b, gaps)
    cnt = np.bincount(np.concatenate(trains) // b, minlength=n)[:n].astype(float)
    ok = cover > 0.5
    r = cnt[ok] / cover[ok]
    return float(r.std() / r.mean()) if r.mean() > 0 else float("nan")


def profile(trains, L, gaps=(), smooth_s=PROFILE_SMOOTH_S):
    """The recording's rate over time, smoothed over ``smooth_s`` (1 min unless given), mean 1 over
    imaged time, per frame."""
    b = int(round(1.0 / mcr.DT))
    n = L // b
    cover = _valid_bins(L, b, gaps)
    cnt = np.bincount(np.concatenate(trains) // b, minlength=n)[:n].astype(float)
    k = np.ones(int(smooth_s))
    num, den = np.convolve(cnt, k, "same"), np.convolve(cover, k, "same")
    with np.errstate(invalid="ignore", divide="ignore"):
        prof = np.where(den > 5, num / den, np.nan)
    prof = np.interp(np.arange(n), np.nonzero(np.isfinite(prof))[0], prof[np.isfinite(prof)])
    prof /= np.average(prof, weights=np.maximum(cover, 1e-9))
    out = np.repeat(prof, b)
    return np.concatenate([out, np.full(L - len(out), out[-1])])[:L]


def measure_all(trains, L, gaps=(), T=None):
    """``T``: imaged seconds, when ``L`` holds pads (a spliced recording)."""
    m = tw.measure(trains, L, T)
    m["cv"] = rate_cv(trains, L, gaps)
    rate = sum(map(len, trains)) / len(trains) / ((T or L * mcr.DT) / 60)
    lag, x = shoulder(trains, L, gaps)
    m["rate"] = rate
    m["size"], m["half"] = drift(lag, x, m["bg"] / rate)
    m["lag"], m["x"] = lag, x
    return m


# ---------------------------------------------------------------- real recordings
def survey(stream, folder=None, slices=None):
    """Every recording of ``folder`` (default: the default dataset) on ``stream``; ``slices``:
    only these slice ids."""
    from bugarach import dataset
    from bugarach.assess_folder import generation_window
    from bugarach.imaging import for_measurement, imaged_seconds
    from bugarach.io import load_folder

    out = []
    for sl in load_folder(folder if folder is not None else dataset.default()):
        if slices is not None and sl.slice_id not in slices:
            continue
        # As production and Figure 4 read a recording (murderboard 2026-12-09, round 4, roles 1
        # and 7): gaps spliced out and padded, frames clamped, rates per imaged second. The pads
        # were never imaged, so the rate CV and the profile leave them out as gaps.
        sl, sp = for_measurement(sl, pad_sec=PAD_S)
        (lo, hi), _ = generation_window(sl)
        L = int(round((hi - lo) / mcr.DT))
        st = sl.streams[stream]
        tr = [np.minimum(mcr._frames(v, lo, hi), L - 1) for v in (st.t50rise or st.locs)]
        if sp is None:
            stretches = [(lo, hi)]
        else:
            a = sp.spliced_starts
            stretches = [(max(x, lo), min(x + d, hi)) for x, d in zip(a, sp.durations)
                         if x + d > lo and x < hi]
        edges = [lo] + [v for s in stretches for v in s] + [hi]
        gaps = [((edges[i] - lo) / mcr.DT, (edges[i + 1] - lo) / mcr.DT)
                for i in range(0, len(edges), 2) if edges[i + 1] - edges[i] > 1e-6]
        T_img = imaged_seconds(sp, lo, hi)
        m = measure_all(tr, L, gaps, T_img)
        out.append(dict(slice=sl.slice_id, N=len(tr), T=L * mcr.DT, T_img=T_img, L=L, trains=tr,
                        gaps=gaps,
                        shape=tw.rate_shape(tr, m, L * mcr.DT), prof=profile(tr, L, gaps),
                        prof_test=profile(tr, L, gaps, DRIFT_TEST_SMOOTH_S), **m))
        print(f"{sl.slice_id:>14} {stream} N {len(tr):3d}  rate {m['rate']:5.2f}  bg {m['bg']:5.2f}  "
              f"share {m['q']:.2f}  ev/min {m['e']:5.2f}  hwhm {m['w']:.3f} s  drift size "
              f"{m['size']:.3f}  rate CV {m['cv']:.2f}  half-decay {m['half']:.0f} s  gaps {sum(b - a for a, b in gaps) * mcr.DT:.0f} s",
              file=sys.stderr)
    return out


def choose(recs, k=4):
    """The three with the most drift (rate CV), and the one with the least."""
    ok = [r for r in recs if np.isfinite(r["cv"])]
    order = sorted(ok, key=lambda r: -r["cv"])
    return order[:k - 1] + order[-1:]


# ---------------------------------------------------------------- simulation (prototype)
def simulate(N, T, bg, shape, q, e, w, prof, seed):
    """Frame trains and the planted event times (s) of one prototype recording.

    ``prof`` (mean 1, per frame) is the recording's own rate over time, copied: it scales every
    ROI's background and the density of coordinated events alike. The ROIs' rates are drawn from
    a Gamma distribution and then scaled to average ``bg`` exactly, so the background a table
    calls planted is the one drawn (murderboard 2026-12-09, round 2: unscaled, one draw put
    9 to 31% more events in the drift-only runs than the recording they copy). ``bugarach.simulate``
    does not rescale; this prototype does, because its table sets planted against measured."""
    rng = np.random.RandomState(seed)
    L = int(round(T / mcr.DT))
    shape = shape or 50.0
    rates = rng.gamma(shape, bg / shape, N)
    rates = rates * (bg / rates.mean()) / 60.0                           # per s, mean bg per min
    mult = prof[:L]
    tr = [list(np.nonzero(rng.rand(L) < rates[i] * mcr.DT * mult)[0]) for i in range(N)]
    n_ev = int(round(e * T / 60))
    k = int(np.clip(round(q * N), 2, N))
    sigma = w / 1.665 if np.isfinite(w) else 0.15
    times, tries = [], 0
    pmax = mult.max()
    while len(times) < n_ev and tries < 200000:
        tries += 1
        t = rng.uniform(2, T - 2)
        if rng.rand() * pmax > mult[int(t / mcr.DT)]:   # density follows the profile
            continue
        if all(abs(t - u) >= 2.0 for u in times):
            times.append(t)
    for c in times:
        for i in rng.choice(N, k, replace=False):
            f = int(round((c + rng.randn() * sigma) / mcr.DT))
            if 0 <= f < L:
                tr[i].append(f)
    return [np.unique(np.array(v, int)) for v in tr], L, np.sort(times), mult


# ---------------------------------------------------------------- drawing
def _mm(v, _=None):
    m = int(round(v / 60))
    return "0" if m == 0 else f"{m}m"


def _f(v, fmt):
    return "—" if not np.isfinite(v) else format(v, fmt)


def header(r, i, sim):
    if not sim:
        return (f"Recording {i}: {r['N']} ROIs; background {_f(r['bg'], '.2f')} per min per ROI; "
                f"share of ROIs {_f(r['q'], '.2f')}",
                f"{_f(r['e'], '.2f')} coordinated events per min; half-width {_f(r['w'], '.2f')} s; "
                f"drift (rate CV) {_f(r['cv'], '.2f')}")
    p = r["planted_vals"]
    return (f"Simulation {i}, planted → measured: background {p['bg']:.2f} → {_f(r['bg'], '.2f')}; "
            f"share {p['q']:.2f} → {_f(r['q'], '.2f')}",
            f"events per min {p['e']:.2f} → {_f(r['e'], '.2f')}; half-width {p['w']:.2f} → "
            f"{_f(r['w'], '.2f')} s; drift (rate CV) {p['cv']:.2f} → {_f(r['cv'], '.2f')}")


def draw(rows, path_stem, sim=False):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec
    from matplotlib.ticker import FuncFormatter, MultipleLocator

    ps.setup()
    n = len(rows)
    hr = []
    for _ in rows:
        hr += [0.55, 0.62, 0.22 if sim else 0.02, 1.3]       # header, rate, lane, raster
    fig = plt.figure(figsize=(ps.PAGE_W, 0.25 + n * (2.0 + (0.15 if sim else 0))))
    gs = GridSpec(4 * n, 1, figure=fig, height_ratios=hr, hspace=0.06,
                  left=0.12, right=0.98, top=0.995, bottom=0.06)
    for i, r in enumerate(rows):
        T = r["T"]
        hd = fig.add_subplot(gs[4 * i + 0])
        hd.axis("off")
        l1, l2 = header(r, i + 1, sim)
        hd.text(-0.1, 0.0, l1 + "\n" + l2, transform=hd.transAxes, ha="left", va="bottom",
                fontsize=ps.MIN_PT)
        rate_ax = fig.add_subplot(gs[4 * i + 1])
        lane = fig.add_subplot(gs[4 * i + 2], sharex=rate_ax)
        rast = fig.add_subplot(gs[4 * i + 3], sharex=rate_ax)
        b = int(round(RATE_BIN_S / mcr.DT))
        nb = r["L"] // b
        cover = _valid_bins(r["L"], b, r.get("gaps", ()))
        cnt = np.bincount(np.concatenate(r["trains"]) // b, minlength=nb)[:nb].astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            y = np.where(cover > 0.2, cnt / (cover * RATE_BIN_S / 60) / r["N"], np.nan)
        rate_ax.step((np.arange(nb) + 0.5) * RATE_BIN_S, y, where="mid", color="k", lw=1.0)
        for lo, hi in r.get("gaps", ()):
            if hi - lo > 5 / mcr.DT:
                rate_ax.axvspan(lo * mcr.DT, hi * mcr.DT, color="0.85", lw=0)
        top = np.nanmax(y) if np.isfinite(np.nanmax(y)) else 1.0
        rate_ax.set_ylim(0, top * 1.12)
        rate_ax.yaxis.set_major_locator(MultipleLocator(5 if top > 8 else (2 if top > 3 else 1)))
        rate_ax.set_ylabel("per min\nper ROI", fontsize=ps.MIN_PT)
        rate_ax.tick_params(labelbottom=False)
        lane.axis("off")
        if sim:
            lane.plot(r["planted"], np.zeros(len(r["planted"])), "v", color="k", ms=3.5, mew=0,
                      clip_on=False)
            lane.set_ylim(-1, 1)
        for j, t in enumerate(r["trains"]):
            rast.vlines(t * mcr.DT, j + 0.1, j + 0.9, color="k", lw=0.35)
        rast.set_ylim(0, r["N"])
        rast.set_yticks([])
        rast.set_ylabel("ROIs", fontsize=ps.MIN_PT)
        rast.spines["left"].set_visible(False)
        rast.set_xlim(0, T)
        rast.xaxis.set_major_locator(MultipleLocator(300))
        rast.xaxis.set_major_formatter(FuncFormatter(_mm))
        if i == n - 1:
            rast.set_xlabel("time in the 20 min baseline window")
        else:
            rast.tick_params(labelbottom=False)
    problems = ps.check(fig)
    if problems:
        print("page rules:", *problems, sep="\n  ", file=sys.stderr)
    out = []
    for ext in ("png", "svg"):
        p = path_stem.with_suffix("." + ext)
        fig.savefig(p, dpi=200)
        out.append(p)
    plt.close(fig)
    return out


def recordings_and_simulations(stream="combined", recs=None):
    """The four recordings ``choose`` picks and a prototype simulation of each, as ``main`` draws
    them. Real values go to stderr only."""
    if recs is None:
        from bugarach import dataset

        print(f"dataset: {dataset.stamp()['name']}", file=sys.stderr)
        recs = survey(stream)
    picks = choose(recs)
    sims = []
    for i, r in enumerate(picks):
        print(f"Recording {i + 1} = {r['slice']}", file=sys.stderr)
        p = dict(bg=r["bg"], q=r["q"], e=r["e"], w=r["w"], cv=r["cv"])
        tr, L, planted, _ = simulate(r["N"], r["T"], p["bg"], r["shape"], p["q"], p["e"], p["w"],
                                     r["prof"], SEED + i)
        sims.append(dict(N=r["N"], T=r["T"], L=L, trains=tr, planted=planted, planted_vals=p,
                         **measure_all(tr, L)))
        m = sims[-1]
        print(f"   simulation: bg {m['bg']:.2f} share {m['q']:.2f} ev/min {m['e']:.2f} hwhm "
              f"{m['w']:.3f} rate CV {m['cv']:.2f}", file=sys.stderr)
        m.update(drift_tests(r, p, i))
        for name in ("drift_only", "control", "chance_only"):
            d = m[name]
            print(f"   {name}: median share {_med(d, 'q'):.2f} ev/min {_med(d, 'e'):.2f} "
                  f"(range {_lo(d, 'e'):.2f} to {_hi(d, 'e'):.2f}), found in {_n_found(d)} of "
                  f"{N_DRAWS}; rate CV {_med(d, 'cv'):.2f}", file=sys.stderr)
    return picks, sims


def _light(tr, L):
    """The measures the drift test reports: share, events per min and rate CV (no correlogram)."""
    m = tw.measure(tr, L)
    return dict(q=m["q"] or 0.0, e=m["e"] or 0.0, bg=m["bg"], cv=rate_cv(tr, L))


def drift_tests(r, p, i):
    """The drift test, ``N_DRAWS`` draws of each of its three simulations (module docstring)."""
    out = dict(drift_only=[], control=[], chance_only=[], planted_bg=r["rate"])
    flat = np.ones_like(r["prof"])
    for k in range(N_DRAWS):
        seed = SEED + 1000 * (i + 1) + 10 * k
        tr, L, _, _ = simulate(r["N"], r["T"], r["rate"], r["shape"], 0.0, 0.0, p["w"],
                               r["prof_test"], seed + 1)
        out["drift_only"].append(_light(tr, L))
        tr, L, _, _ = simulate(r["N"], r["T"], p["bg"], r["shape"], p["q"], p["e"], p["w"],
                               flat, seed + 2)
        floor_cv = rate_cv(tr, L)
        rate = sum(map(len, tr)) / len(tr) / (L * mcr.DT / 60)
        prof = profile(tr, L, (), DRIFT_TEST_SMOOTH_S)
        tr, L, _, _ = simulate(r["N"], r["T"], rate, r["shape"], 0.0, 0.0, p["w"], prof, seed + 3)
        out["control"].append(dict(_light(tr, L), floor_cv=floor_cv))
        tr, L, _, _ = simulate(r["N"], r["T"], r["rate"], r["shape"], 0.0, 0.0, p["w"], flat,
                               seed + 4)
        out["chance_only"].append(_light(tr, L))
    return out


def _vals(d, key):
    return np.array([x[key] for x in d], float)


def _med(d, key):
    return float(np.median(_vals(d, key)))


def _lo(d, key):
    return float(_vals(d, key).min())


def _hi(d, key):
    return float(_vals(d, key).max())


def _n_found(d):
    return int(sum(1 for x in d if x["q"] or x["e"]))


# The slide builder puts a figure's panels on slides in these groups: one recording per slide.
PAGE_SLIDES = ("A", "B", "C", "D")
TABLE_HEAD = ("", "ROIs", "background\n(events per min\nper ROI)", "share of ROIs",
              "coordinated events\nper min", "half-width at\nhalf height (s)", "rate change\n(rate CV)",
              "rate CV with no\nrate change")
TEST_HEAD = ("", "Recording 1", "Recording 2", "Recording 3", "Recording 4", "all four")


def _reach(r, d):
    """Draws whose coordinated events per min reach the recording's own."""
    return int(sum(1 for x in d if x["e"] and x["e"] >= r["e"]))


def _find_k(r, d):
    """ROIs per coordinated event (share × ROIs) in the draws that found coordination."""
    return np.array([x["q"] * r["N"] for x in d if x["q"] or x["e"]], float)


def _top(r, d):
    """(coordinated events per min, ROIs per event) of the draw with the highest per min."""
    x = max(d, key=lambda x: x["e"] or 0)
    return (float(x["e"] or 0), float(x["q"] * r["N"]))


def _top_cell(t):
    return f"{t[0]:.2f} ({t[1]:.0f})" if t[0] else "none found"


def _k_cell(k):
    if not len(k):
        return "none found"
    return f"{np.median(k):.0f} ({k.min():.0f} to {k.max():.0f})"


def test_table(picks, sims):
    """Table 2 as conditions by recordings (murderboard 2026-12-09, round 4; Tony: "Find rates vs
    chance"): for each condition, the draws in which the estimate found any coordination, set
    against chance only, and the most it read; then how many drift-only draws reach the
    recording's own value. A median of "none found" cannot fail while chance alone finds
    some in a fifth of the draws, so it is not the headline."""
    n = N_DRAWS * len(sims)
    own_k = [r["q"] * r["N"] for r in picks]
    rows = [("Recording: coordinated events per min",
             *[_f(r["e"], ".2f") for r in picks],
             f"{min(r['e'] for r in picks):.2f} to {max(r['e'] for r in picks):.2f}"),
            ("Recording: ROIs per coordinated event", *[f"{k:.0f}" for k in own_k],
             f"{min(own_k):.0f} to {max(own_k):.0f}")]
    # Each condition is reported the same four ways, so no row stands without its comparison
    # (murderboard 2026-12-09, round 5, roles 3, 4, 6 and 8: "at or above the recording's own"
    # was given for drift only, while one control draw passed it; and a find whose triples
    # barely exceed chance reads k near 2 and many small events, so the most per min is
    # reported beside the ROIs per event of the finds).
    # "drift" became "shared rate change" (GLOSSARY, 2026-12-10); runs are what were draws
    for name, key in (("Rate change only", "drift_only"), ("Rate control", "control"),
                      ("Chance only", "chance_only")):
        tot = sum(_n_found(s[key]) for s in sims)
        rows.append((f"{name}: runs finding coordination",
                     *[f"{_n_found(s[key])} of {N_DRAWS}" for s in sims], f"{tot} of {n}"))
        # the highest per min with the size of that same draw (round 6, role 4: the two were
        # reported apart, so a high reading could not be told from a k-near-2 artefact)
        tops = [_top(r, s[key]) for r, s in zip(picks, sims)]
        rows.append((f"{name}: highest coordinated events per min (that run's ROIs per event)",
                     *[_top_cell(t) for t in tops], _top_cell(max(tops))))
        ks = [_find_k(r, s[key]) for r, s in zip(picks, sims)]
        rows.append((f"{name}: ROIs per event in the finds, median (range)",
                     *[_k_cell(k) for k in ks], _k_cell(np.concatenate(ks))))
        reach = [_reach(r, s[key]) for r, s in zip(picks, sims)]
        rows.append((f"{name}: runs reaching the recording's coordinated events per min",
                     *[f"{v} of {N_DRAWS}" for v in reach], f"{sum(reach)} of {n}"))
    rows.append(("Rate change (rate CV): recording → rate change only, median",
                 *[f"{_f(r['cv'], '.2f')} → {_med(s['drift_only'], 'cv'):.2f}"
                   for r, s in zip(picks, sims)], ""))
    return rows


def _rate(r, b):
    nb = r["L"] // b
    cover = _valid_bins(r["L"], b, r.get("gaps", ()))
    cnt = np.bincount(np.concatenate(r["trains"]) // b, minlength=nb)[:nb].astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        y = np.where(cover > 0.2, cnt / (cover * RATE_BIN_S / 60) / r["N"], np.nan)
    return (np.arange(nb) + 0.5) * RATE_BIN_S, y


def page_figure(stream="combined"):
    """The drift figure redrawn for the page (Tony, 2026-12-09: *"Run the full redesign"*).

    One panel per recording, A to D, each the recording above its simulation: their rates over
    time on one axis and one y scale (the recording black, the simulation orange), then the
    recording's raster, then the simulation's, with its planted events in a lane above it. No text
    on the figure but axis labels (Tony's rule): the five measures that the first version printed
    over each raster leave the figure for two tables, ``fig._page_tables``, which the slide builder
    puts on the slide after it. The table holds real values, so it is made when the deck is built and never
    written into the repo."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, MaxNLocator, MultipleLocator

    picks, sims = recordings_and_simulations(stream)
    ps.setup()
    n = len(picks)
    fig = plt.figure(figsize=(ps.PAGE_W, 9.3), layout="constrained")
    fig.get_layout_engine().set(h_pad=0.04, w_pad=0.02, hspace=0.05)
    blocks = fig.subfigures(n, 1)
    b = int(round(RATE_BIN_S / mcr.DT))
    rows = []
    rate_axes = []
    for i, (r, s) in enumerate(zip(picks, sims)):
        rate_ax, rast, lane, srast = blocks[i].subplots(
            4, 1, sharex=True, height_ratios=[1.45, 1.0, 0.12, 1.0], gridspec_kw=dict(hspace=0.08))
        for who, col in ((r, "k"), (s, OVERLAY)):
            x, y = _rate(who, b)
            rate_ax.step(x, y, where="mid", color=col, lw=1.1)
        for lo, hi in r.get("gaps", ()):
            if hi - lo > 5 / mcr.DT:
                rate_ax.axvspan(lo * mcr.DT, hi * mcr.DT, color="0.85", lw=0)
        rate_axes.append(rate_ax)
        rate_ax.yaxis.set_major_locator(MaxNLocator(2, integer=True))
        rate_ax.set_ylabel("events\nper min\nper ROI", rotation=0, ha="right", va="center",
                           labelpad=10)
        for ax, who, lab in ((rast, r, f"recording {i + 1}"), (srast, s, f"simulation {i + 1}")):
            for j, t in enumerate(who["trains"]):
                ax.vlines(t * mcr.DT, j + 0.1, j + 0.9, color="k", lw=0.5)
            ax.set_ylim(0, who["N"])
            ax.set_yticks([])
            # horizontal: a raster is shorter than its name would be on its side
            ax.set_ylabel(lab, rotation=0, ha="right", va="center")
            ax.spines["left"].set_visible(False)
        lane.plot(s["planted"], np.zeros(len(s["planted"])), "v", color="k", ms=3.5, mew=0,
                  clip_on=False)
        lane.set_ylim(-1, 1)
        # the lane named as in Figures 0 and 5 (murderboard 2026-12-09, round 4, role 10)
        lane.set_yticks([])
        lane.tick_params(bottom=False)
        for side in ("left", "bottom", "top", "right"):
            lane.spines[side].set_visible(False)
        lane.set_ylabel("planted", rotation=0, ha="right", va="center")
        srast.set_xlim(0, r["T"])
        srast.xaxis.set_major_locator(MultipleLocator(300))
        srast.xaxis.set_major_formatter(FuncFormatter(_mm))
        for ax in (rate_ax, rast, lane):
            ax.tick_params(labelbottom=False)
        srast.set_xlabel("time in the 20 min baseline window")
        letter = "ABCD"[i]
        ps.letter(rate_ax, letter, x=-0.14, y=1.3)
        ps.tag(letter, rate_ax, rast, lane, srast)
        p = s["planted_vals"]
        # the share as planted: whole ROIs, round(q N), at least 2 (``simulate``)
        k_planted = int(np.clip(round(p["q"] * s["N"]), 2, s["N"])) / s["N"]
        rows.append((f"Recording {i + 1}", str(r["N"]), _f(r["bg"], ".2f"), _f(r["q"], ".2f"),
                     _f(r["e"], ".2f"), _f(r["w"], ".2f"), _f(r["cv"], ".2f"), ""))
        floor = float(np.median([c["floor_cv"] for c in s["control"]]))
        rows.append((f"Simulation {i + 1}", str(s["N"]),
                     f"{p['bg']:.2f} → {_f(s['bg'], '.2f')}",
                     f"{k_planted:.2f} → {_found(s, 'q')}", f"{p['e']:.2f} → {_found(s, 'e')}",
                     f"{p['w']:.2f} → {_f(s['w'], '.2f')}",
                     f"{p['cv']:.2f} → {_f(s['cv'], '.2f')}", f"{floor:.2f}"))
    top = max(ax.get_ylim()[1] for ax in rate_axes)
    for ax in rate_axes:                  # one y scale across A to D
        ax.set_ylim(0, top)
    # two tables after the rows (round 3: twenty rows do not fit one slide): the measures, then
    # the drift test; the second's caption opens with what its values add up to
    fig._page_tables = [dict(legend="table", head=TABLE_HEAD, rows=rows, note=""),
                        dict(legend="table2", head=TEST_HEAD, rows=test_table(picks, sims),
                             note=_table_note(picks, sims),
                             widths=(2.45, 0.83, 0.83, 0.83, 0.83, 0.98))]
    return fig


def _found(m, key):
    """A measured share or rate, or 'none found' where the estimate found no coordination."""
    return "none found" if not (m["q"] or m["e"]) else _f(m[key], ".2f")


def _table_note(picks, sims):
    """What the drift test adds up to, in words, to open the second table's caption. Made from the
    values when the deck is built, like the table, so no real value reaches the repository
    (murderboard 2026-12-09, rounds 2 and 3: the result was left unstated, then buried)."""
    def found(name):
        return sum(_n_found(s[name]) for s in sims)

    def most(name):
        return max(_hi(s[name], "e") for s in sims)

    def reach(name):
        return sum(_reach(r, s[name]) for r, s in zip(picks, sims))

    n = N_DRAWS * len(sims)
    k = np.concatenate([_find_k(r, s["drift_only"]) for r, s in zip(picks, sims)])
    own = [r["q"] * r["N"] for r in picks]
    # per recording, not pooled (round 6, roles 1 and 4: one drift-only find read 24 ROIs per
    # event, and drift's highest per min came within about 4/5 of a recording's own)
    frac = max(_hi(s["drift_only"], "e") / r["e"] for r, s in zip(picks, sims) if r["e"])
    return (f"Result: shared rate change slower than 5 min, alone, found some coordination in "
            f"{found('drift_only')} of {n} runs, against {found('chance_only')} of {n} for chance "
            f"alone (the difference is not tested). Its finds were mostly small, a median of "
            f"{np.median(k):.0f} ROIs per event (largest {k.max():.0f}) against {min(own):.0f} to "
            f"{max(own):.0f} in the recordings, but its highest per-min reading came to "
            f"{100 * frac:.0f}% of its recording's own. Runs reaching their recording's own "
            f"coordinated events per min: rate change only {reach('drift_only')}, rate control "
            f"{reach('control')}, chance only {reach('chance_only')}, each of {n}; that count "
            f"does not separate rate change from chance.")


OVERLAY = "#e07b00"      # the simulation's rate over the recording's: the same colour as Figure 5's


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="directory (default: the darkroom folder)")
    ap.add_argument("--stream", default="combined", choices=("fast", "slow", "combined"))
    ap.add_argument("--survey", action="store_true", help="measure every recording and stop")
    a = ap.parse_args(argv)
    from bugarach import dataset
    from naming import artifact_name

    print(f"dataset: {dataset.stamp()['name']}", file=sys.stderr)
    recs = survey(a.stream)
    if a.survey:
        return 0
    picks, sims = recordings_and_simulations(a.stream, recs)
    if a.out is None:
        from bugarach import paths
        a.out = paths.darkroom() / "2026-12-01-lag-explainer"
    a.out.mkdir(parents=True, exist_ok=True)
    codes = artifact_name.load_codes()
    for topic, rows, sim in ((f"drift-real-{a.stream}", picks, False),
                             (f"drift-simulated-{a.stream}", sims, True)):
        name = artifact_name.build(codes, type="explainer", ext="png", topic=topic,
                                   date="20261208")
        for p in draw(rows, (a.out / name).with_suffix(""), sim=sim):
            print("wrote", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

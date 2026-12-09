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

Two more simulations per recording go in the table only. **Drift only** plants the recording's
rate of all events as background, the same rate over time, and no coordinated events: what it
measures as share and events per min is what drift alone reads as coordination. **No drift**
plants everything the simulation does on a flat rate over time: its rate CV is the floor the CV
shows with no drift at all, from counting noise and coordinated events alone.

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
import page_style as ps

SEED = 20261208
BIN_S = 1.0                       # s, correlogram bins for the shoulder
SIZE_BAND = (5, 40)               # s
DECAY_BANDS = ((5, 10), (10, 20), (20, 40), (40, 80), (80, 160), (160, 320))
MAX_LAG_S = 300
RATE_BIN_S = 30.0
CV_BIN_S = 120.0
PROFILE_SMOOTH_S = 60.0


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


def profile(trains, L, gaps=()):
    """The recording's rate over time, smoothed over 1 min, mean 1 over imaged time, per frame."""
    b = int(round(1.0 / mcr.DT))
    n = L // b
    cover = _valid_bins(L, b, gaps)
    cnt = np.bincount(np.concatenate(trains) // b, minlength=n)[:n].astype(float)
    k = np.ones(int(PROFILE_SMOOTH_S))
    num, den = np.convolve(cnt, k, "same"), np.convolve(cover, k, "same")
    with np.errstate(invalid="ignore", divide="ignore"):
        prof = np.where(den > 5, num / den, np.nan)
    prof = np.interp(np.arange(n), np.nonzero(np.isfinite(prof))[0], prof[np.isfinite(prof)])
    prof /= np.average(prof, weights=np.maximum(cover, 1e-9))
    out = np.repeat(prof, b)
    return np.concatenate([out, np.full(L - len(out), out[-1])])[:L]


def measure_all(trains, L, gaps=()):
    m = tw.measure(trains, L)
    m["cv"] = rate_cv(trains, L, gaps)
    rate = sum(map(len, trains)) / len(trains) / (L * mcr.DT / 60)
    lag, x = shoulder(trains, L, gaps)
    m["rate"] = rate
    m["size"], m["half"] = drift(lag, x, m["bg"] / rate)
    m["lag"], m["x"] = lag, x
    return m


# ---------------------------------------------------------------- real recordings
def survey(stream):
    from bugarach import dataset
    from bugarach.assess_folder import generation_window
    from bugarach.io import load_folder

    out = []
    for sl in load_folder(dataset.default()):
        (lo, hi), _ = generation_window(sl)
        L = int(round((hi - lo) / mcr.DT))
        st = sl.streams[stream]
        tr = [mcr._frames(v, lo, hi) for v in (st.t50rise or st.locs)]
        stretches = [(max(a, lo), min(b, hi)) for a, b in (sl.imaging or [(lo, hi)])
                     if b > lo and a < hi]
        edges = [lo] + [v for s in stretches for v in s] + [hi]
        gaps = [((edges[i] - lo) / mcr.DT, (edges[i + 1] - lo) / mcr.DT)
                for i in range(0, len(edges), 2) if edges[i + 1] - edges[i] > 1e-6]
        m = measure_all(tr, L, gaps)
        out.append(dict(slice=sl.slice_id, N=len(tr), T=L * mcr.DT, L=L, trains=tr, gaps=gaps,
                        shape=tw.rate_shape(tr, m, L * mcr.DT), prof=profile(tr, L, gaps),
                        **m))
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
        # drift only: every event background, on the recording's own rate over time
        tr, L, _, _ = simulate(r["N"], r["T"], r["rate"], r["shape"], 0.0, 0.0, p["w"],
                               r["prof"], SEED + 100 + i)
        m["drift_only"] = dict(planted_bg=r["rate"], **measure_all(tr, L))
        # no drift: the simulation's own plant on a flat rate over time
        tr, L, _, _ = simulate(r["N"], r["T"], p["bg"], r["shape"], p["q"], p["e"], p["w"],
                               np.ones_like(r["prof"]), SEED + 200 + i)
        m["no_drift_cv"] = measure_all(tr, L)["cv"]
        # chance only: the drift-only plant on a flat rate, what coincidence alone reads as
        tr, L, _, _ = simulate(r["N"], r["T"], r["rate"], r["shape"], 0.0, 0.0, p["w"],
                               np.ones_like(r["prof"]), SEED + 300 + i)
        m["chance_only"] = dict(planted_bg=r["rate"], **measure_all(tr, L))
        d = m["drift_only"]
        print(f"   drift only: bg {d['bg']:.2f} share {d['q']:.2f} ev/min {d['e']:.2f} rate CV "
              f"{d['cv']:.2f}; no-drift rate CV {m['no_drift_cv']:.2f}", file=sys.stderr)
    return picks, sims


# The slide builder puts a figure's panels on slides in these groups: one recording per slide.
PAGE_SLIDES = ("A", "B", "C", "D")
TABLE_HEAD = ("", "ROIs", "background\n(events per min\nper ROI)", "share of ROIs",
              "coordinated events\nper min", "half-width at\nhalf height (s)", "drift\n(rate CV)",
              "rate CV\nwith no drift")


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
    over each raster leave the figure for a table, ``fig._page_table``, which the slide builder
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
        lane.axis("off")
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
        rows.append((f"Simulation {i + 1}, planted → measured", str(s["N"]),
                     f"{p['bg']:.2f} → {_f(s['bg'], '.2f')}",
                     f"{k_planted:.2f} → {_found(s, 'q')}", f"{p['e']:.2f} → {_found(s, 'e')}",
                     f"{p['w']:.2f} → {_f(s['w'], '.2f')}",
                     f"{p['cv']:.2f} → {_f(s['cv'], '.2f')}", _f(s["no_drift_cv"], ".2f")))
        for name, d, cv in (("Drift only", s["drift_only"], p["cv"]),
                            ("Chance only", s["chance_only"], None)):
            rows.append((f"{name} {i + 1}, planted → measured", str(s["N"]),
                         f"{d['planted_bg']:.2f} → {_f(d['bg'], '.2f')}", f"0 → {_found(d, 'q')}",
                         f"0 → {_found(d, 'e')}", "—",
                         (f"{cv:.2f} → " if cv is not None else "flat → ") + _f(d["cv"], ".2f"),
                         ""))
    top = max(ax.get_ylim()[1] for ax in rate_axes)
    for ax in rate_axes:                  # one y scale across A to D
        ax.set_ylim(0, top)
    fig._page_table = (TABLE_HEAD, rows)
    fig._page_table_note = _table_note(picks, sims)
    return fig


def _found(m, key):
    """A measured share or rate, or 'none found' where the estimate found no coordination."""
    return "none found" if not (m["q"] or m["e"]) else _f(m[key], ".2f")


def _table_note(picks, sims):
    """What the drift-only and chance-only rows add up to, in words, for the table's caption.
    Made from the values when the deck is built, like the table, so no real value reaches the
    repository (murderboard 2026-12-09, round 2: the table's main result was left unstated)."""
    drift = [s["drift_only"]["e"] for s in sims]
    chance = [s["chance_only"]["e"] for s in sims]
    j = int(np.argmax([d / r["e"] if r["e"] else 0 for d, r in zip(drift, picks)]))
    out = (f"Here, drift alone read as {min(drift):.2f} to {max(drift):.2f} coordinated events "
           f"per min; the most, against its recording, in Recording {j + 1}: {drift[j]:.2f} of "
           f"the {picks[j]['e']:.2f} that recording measures. Chance alone, on a flat rate, read "
           f"as {min(chance):.2f} to {max(chance):.2f}. Each row is one draw.")
    return out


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

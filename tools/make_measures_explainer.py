#!/usr/bin/env python3
"""Figure 0: how the four measures come out of a raster, on one simulated recording.

    python tools/make_measures_explainer.py [--out DIR] [--also DIR]

ADR 2026-12-04-fe4f decision 4 asks for this figure before the twins are used. It follows one
simulated recording (40 ROIs, 20 min, background 1 event per min per ROI with ROIs differing in
rate, 2 coordinated events per min each joined by half the ROIs, jitter SD 0.131 s) through the
steps that turn its raster into the four numbers. Simulation only, so it is not embargoed and a
repo copy is allowed. Panels are lettered in the order of the steps (Tony, 2026-12-04: letters,
since this is a standard figure):

A. **The whole recording**, 20 min, with the planted events in a lane above (down-pointing
   triangles; nothing is drawn on the raster). A grey bar under its time axis marks the minute B
   shows.
B. **That minute**, with the population count under it: events in all ROIs in each fixed,
   non-overlapping 1 s bin (the minute starts on the same 1 s grid D counts on).
C. **A shuffled copy** of the same minute, with its count: each ROI's whole train moved in time
   by its own amount, every two ROIs at least 2 s apart (``measure_coordination_rates.shifted``).
   Shuffling keeps each ROI's events and their spacing and destroys only the alignment between
   ROIs.
D. **How often each count occurs** over the whole 20 min, recording (bars) against the mean of
   20 shuffled copies (dashed, arrowed "shuffled" at Tony's request). Coordinated events are the
   separate cluster of busy bins.
E. **From counts to pairs**: a bin of *n* events holds *n*(*n*−1)/2 pairs; adding D's bins up
   from the quietest, the line climbs to the mean pairs per bin, for the recording (black) and the
   shuffles (dashed). The double arrow is the excess. The worked account, with this recording's
   numbers, is in the darkroom beside the figure: ``explainer_from-counts-to-pairs_20261204.md``.
F. **Excess pairs and triples**: the mean number of pairs, and of triples, of events sharing a bin
   beyond what a count of the same mean would hold by chance (the second and third factorial
   cumulants divided by 2 and by 6), for the recording (black) and each shuffled copy (grey). The
   recording minus the shuffles' mean is the excess. The count is taken on two grids half a bin
   apart and averaged, as the estimator does.
G. **From pairs and triples to participation.** If every coordinated event recruits the same
   number *k* of ROIs, each one adds *k*(*k*−1)/2 pairs and *k*(*k*−1)(*k*−2)/6 triples, so
   3 × triples ÷ pairs = *k* − 2. Participation is *k*/*N*; coordinated events per minute is the
   excess pairs per second ÷ *k*(*k*−1)/2, times 60 (``measure_coordination_rates.solve``, fixed-k).
H. **Background**: each ROI's mean event rate minus the coordinated share, λ*k*/*N*.
I. **The correlogram**: intervals between events in two different ROIs, counted in 0.1 s bins
   (black), against what each ROI's event count alone predicts (dashed). Its width is the
   half-width at half height of the peak above chance (``measure_jitter_correlogram.hwhm``).
J. **Planted against measured** for each of the four. For the width, "planted" is 1.665 × the
   jitter SD, the half-width of the peak Gaussian jitter would give before binning.

No text on the figure but axis labels, panel letters and the two "shuffled" arrows (Tony). An event's time is its onset (the
time its signal reaches half its rise); the figure says "events" (Tony, 2026-12-04). Nothing is
validated (FOUNDATIONS §0) and nothing is compared between groups.
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import numpy as np

import make_participation_grid as pg
import make_participation_grid_real as gr
import measure_coordination_rates as mcr
import measure_jitter_correlogram as mjc

N_ROI = 40
T_SEC = 1200.0
BG_PER_MIN = 1.0
BG_SHAPE = 2.0          # ROIs differ in rate, as real ones do
SHARE = 0.5
EVENTS_PER_MIN = 2.0
JITTER = 0.131
SEED = 20261204
HWHM_PER_SD = 1.665     # Gaussian: sqrt(2 ln 2) x sqrt(2) x SD for the difference of two onsets


def simulate():
    from bugarach.simulate import simulate_coordination

    sl, gt = simulate_coordination(
        duration_sec=T_SEC, n_roi=N_ROI, bg_rate_hz=BG_PER_MIN / 60, bg_rate_shape=BG_SHAPE,
        participation=(SHARE,), n_per_level=(int(EVENTS_PER_MIN * T_SEC / 60),),
        jitter_sec=JITTER, min_sep_sec=2.0, seed=SEED)
    st = sl.streams["events"]
    L = int(round(T_SEC / mcr.DT))
    return [mcr._frames(v, 0.0, T_SEC) for v in (st.t50rise or st.locs)], L, gt


def counts(trains, L, wf, off=0):
    allf = np.concatenate(trains)
    n = (L - off) // wf
    f = allf[(allf >= off) & (allf < off + n * wf)] - off
    return np.bincount(f // wf, minlength=n)[:n]


def pair_triple(trains, L, wf):
    """(excess pairs, excess triples) per bin: the second and third factorial cumulants of the
    count, divided by 2 and by 6. Pairs are those beyond a Poisson count of the same mean; triples,
    those beyond what a Poisson count and the excess pairs together would hold (murderboard
    2026-12-09, round 4, roles 2 and 6: "beyond Poisson" alone is wrong for triples)."""
    f2, f3 = mcr.population_cumulants(trains, L, wf)
    return f2 / 2, f3 / 6


def analyse():
    trains, L, gt = simulate()
    wf = int(round(pg.WINDOW_SEC / mcr.DT))
    rng = np.random.RandomState(0)          # the same draw as pg.participation(seed=0)
    shuffles = [mcr.shifted(trains, L, mcr.SURR_SPACING * wf, rng) for _ in range(pg.N_SURR)]
    real_pt = pair_triple(trains, L, wf)
    surr_pt = np.array([pair_triple(s, L, wf) for s in shuffles])
    P, T = real_pt[0] - surr_pt[:, 0].mean(), real_pt[1] - surr_pt[:, 1].mean()
    r = mcr.solve(2 * P, 6 * T, N_ROI, pg.WINDOW_SEC, "fixed")
    q, e, found = pg.participation(trains, L)       # must agree with r: the same computation
    assert found and np.isclose(q, r["k"] / N_ROI) and np.isclose(e, r["lam"] * 60), (q, e, r)
    rate = sum(map(len, trains)) / N_ROI / (T_SEC / 60)
    obs, exp = mjc.pairs(trains, L)
    planted = dict(q=float(np.mean(gt.frac)), e=len(gt.events) / (T_SEC / 60),
                   bg=sum(len(t) for t in trains) / N_ROI / (T_SEC / 60)
                   - float(np.sum(gt.frac)) / (T_SEC / 60),
                   w=HWHM_PER_SD * JITTER)
    measured = dict(q=q, e=e, bg=rate - e * q, w=mjc.hwhm(obs, exp))
    return dict(trains=trains, L=L, gt=gt, wf=wf, shuffles=shuffles, real_pt=real_pt,
                surr_pt=surr_pt, P=P, T=T, k=r["k"], rate=rate, planted=planted,
                measured=measured)


def draw(path, a):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec

    plt.rcParams["font.size"] = 8.5
    fig = plt.figure(figsize=(13, 19))
    gs = GridSpec(5, 1, figure=fig, height_ratios=[0.8, 1.45, 0.9, 0.9, 0.75], hspace=0.42)
    trains, L, wf = a["trains"], a["L"], a["wf"]
    _, t0 = gr.excerpt(trains, L)
    a_frame = int(round(t0 / mcr.DT)) // wf * wf     # on the 1 s grid D counts on
    t0 = a_frame * mcr.DT
    n_show = int(round(gr.SHOW_SEC / mcr.DT))
    shown = [t[(t >= a_frame) & (t < a_frame + n_show)] - a_frame for t in trains]

    def tag(ax, s, x=-0.1, y=1.02):
        ax.text(x, y, s, transform=ax.transAxes, fontsize=13, fontweight="bold",
                ha="left", va="bottom")

    def tidy(ax):
        ax.spines[["top", "right"]].set_visible(False)

    def lane_above(lane, times, lo, hi, ms):
        lane.set(ylim=(-1, 1), yticks=[])
        lane.tick_params(labelbottom=False, bottom=False)
        lane.spines[["top", "right", "left", "bottom"]].set_visible(False)
        if times is not None:
            t = times[(times >= lo) & (times <= hi)] - lo
            lane.plot(t, np.zeros_like(t), "v", color="k", ms=ms, ls="")
            lane.set_ylabel("planted", rotation=0, ha="right", va="center")

    # ---- A: the whole recording
    whole = GridSpecFromSubplotSpec(2, 1, gs[0], height_ratios=[0.1, 1], hspace=0.05)
    lane = fig.add_subplot(whole[0])
    raster = fig.add_subplot(whole[1], sharex=lane)
    for i, v in enumerate(trains):
        raster.vlines(v * mcr.DT, i + 0.6, i + 1.4, color="k", lw=0.5)
    raster.set(xlim=(0, T_SEC), ylim=(0.2, N_ROI + 0.8), yticks=[1, N_ROI])
    raster.set_xticks(np.arange(0, T_SEC + 1, 300), ["0m", "5m", "10m", "15m", "20m"])
    raster.set_ylabel(f"ROI ({N_ROI})")
    raster.set_xlabel("time")
    raster.axvspan(t0, t0 + gr.SHOW_SEC, ymin=-0.06, ymax=-0.02, color="#888",
                   clip_on=False)                 # under the axis: the minute B shows
    tidy(raster)
    lane_above(lane, a["gt"].times, 0, T_SEC, 4)
    tag(lane, "A", x=-0.08, y=0.2)

    # ---- B, C: one minute and its shuffled copy, each with its population count under it
    top = GridSpecFromSubplotSpec(3, 2, gs[1], height_ratios=[0.1, 1, 0.42], hspace=0.08,
                                  wspace=0.18)
    sh = [s[(s >= a_frame) & (s < a_frame + n_show)] - a_frame for s in a["shuffles"][0]]
    for col, (tr, label) in enumerate(((shown, "recording"), (sh, "shifted copy"))):
        lane = fig.add_subplot(top[0, col])
        raster = fig.add_subplot(top[1, col], sharex=lane)
        for i, v in enumerate(tr):
            raster.vlines(v * mcr.DT, i + 0.6, i + 1.4, color="k", lw=0.9)
        raster.set(xlim=(0, gr.SHOW_SEC), ylim=(0.2, N_ROI + 0.8), yticks=[1, N_ROI])
        raster.set_ylabel(f"ROI ({N_ROI}), {label}")
        raster.tick_params(labelbottom=False)
        tidy(raster)
        lane_above(lane, a["gt"].times if col == 0 else None, t0, t0 + gr.SHOW_SEC, 6)
        tag(lane, "BC"[col], x=-0.2, y=0.2)
        cnt = fig.add_subplot(top[2, col], sharex=lane)
        c = np.bincount(np.concatenate(tr) // wf, minlength=n_show // wf)[:n_show // wf]
        edges = np.arange(c.size + 1) * pg.WINDOW_SEC
        cnt.stairs(c, edges, fill=True, color="k")
        cnt.set_ylim(0, 30)
        cnt.set_ylabel("events in\nall ROIs per 1 s")
        cnt.set_xticks([0, 15, 30, 45, 60], ["0s", "15s", "30s", "45s", "1m"])
        cnt.set_xlabel("time")
        tidy(cnt)

    # ---- D, E: how often each count occurs; excess pairs and triples
    mid = GridSpecFromSubplotSpec(1, 4, gs[2], width_ratios=[1.3, 1.2, 0.8, 0.8], wspace=0.6)
    ax = fig.add_subplot(mid[0])
    real_c = counts(trains, L, wf)
    top_c = int(real_c.max())
    hr = np.bincount(real_c, minlength=top_c + 1)
    hs = np.mean([np.bincount(np.minimum(counts(s, L, wf), top_c), minlength=top_c + 1)
                  for s in a["shuffles"]], axis=0)
    x = np.arange(top_c + 1)
    ax.bar(x, hr, width=0.8, color="k")
    ax.stairs(hs, np.arange(top_c + 2) - 0.5, color="#888", lw=1.4, ls="--", baseline=None)
    ax.set_yscale("log")
    ax.set_ylim(0.5, 2000)
    ax.set_yticks([1, 10, 100, 1000], ["1", "10", "100", "1000"])
    ax.set_yticks([], minor=True)
    ax.annotate("shifted", xy=(4.5, hs[4]), xytext=(7, hs[4] * 6), fontsize=8.5,
                color="#555", ha="left", va="center",    # Tony, 2026-12-04: name the dashed line
                arrowprops=dict(arrowstyle="->", color="#555", lw=0.9, shrinkA=2, shrinkB=1))
    ax.set_xlabel("events in all ROIs in a 1 s bin")
    ax.set_ylabel(f"number of 1 s bins\n(of {real_c.size}, log scale)")
    tidy(ax)
    tag(ax, "D", x=-0.14)

    # E: D's bins turned into pairs. A bin of n events holds n(n-1)/2 pairs; adding bins up from
    # the quietest, the line climbs to the mean pairs per bin. The gap at the right is the excess.
    ax = fig.add_subplot(mid[1])
    per = x * (x - 1) / 2
    cr, cs = np.cumsum(hr * per) / real_c.size, np.cumsum(hs * per) / real_c.size
    edges = np.arange(top_c + 2) - 0.5
    ax.stairs(cr, edges, color="k", lw=1.6, baseline=None)
    ax.stairs(cs, edges, color="#888", lw=1.4, ls="--", baseline=None)
    ax.annotate("", xy=(top_c + 1.2, cs[-1]), xytext=(top_c + 1.2, cr[-1]),
                arrowprops=dict(arrowstyle="<->", color="k", lw=1.0, shrinkA=0, shrinkB=0))
    ax.annotate("shifted", xy=(14, cs[-1]), xytext=(14, cr[-1] * 0.45), fontsize=8.5,
                color="#555", ha="center", va="center",
                arrowprops=dict(arrowstyle="->", color="#555", lw=0.9, shrinkA=2, shrinkB=1))
    ax.set(xlim=(-1, top_c + 2), ylim=(0, cr[-1] * 1.12))
    ax.set_xlabel("events in all ROIs in a 1 s bin")
    ax.set_ylabel("pairs of events per 1 s bin,\nfrom bins holding up to this many")
    tidy(ax)
    tag(ax, "E", x=-0.22)

    for j, (lab, idx) in enumerate((("excess pairs of events\nsharing a 1 s bin", 0),
                                    ("excess triples of events\nsharing a 1 s bin", 1))):
        ax = fig.add_subplot(mid[2 + j])
        rs = np.random.RandomState(1)
        s = a["surr_pt"][:, idx]
        ax.plot(1 + rs.uniform(-0.15, 0.15, s.size), s, "o", color="#888", ms=4, ls="")
        ax.plot([0], [a["real_pt"][idx]], "o", color="k", ms=7)
        ax.hlines(s.mean(), 0.75, 1.25, color="#888", lw=1.5)
        ax.annotate("", xy=(0, s.mean()), xytext=(0, a["real_pt"][idx]),
                    arrowprops=dict(arrowstyle="<->", color="k", lw=1.0,
                                    shrinkA=4, shrinkB=0))
        ax.hlines(s.mean(), -0.1, 0.1, color="k", lw=0.8, ls=":")
        ax.set_xlim(-0.6, 1.6)
        ax.set_xticks([0, 1], ["recording", "shifted\ncopies (20)"])
        ax.set_ylim(min(0, s.min() * 1.2), a["real_pt"][idx] * 1.15)
        ax.set_ylabel(lab + "\nper bin")
        tidy(ax)
        if j == 0:
            tag(ax, "F", x=-0.5)

    # ---- 5, 6, 7: k from the ratio; background; the correlogram
    low = GridSpecFromSubplotSpec(1, 3, gs[3], width_ratios=[1.1, 0.6, 1.4], wspace=0.95)
    ax = fig.add_subplot(low[0])
    xr = 3 * a["T"] / a["P"]
    xs = np.linspace(0, N_ROI - 2, 50)
    ax.plot(xs, xs + 2, color="#888", lw=1.2)
    ax.plot([xr], [a["k"]], "o", color="k", ms=7, zorder=5)
    ax.plot([xr, xr], [0, a["k"]], ":", color="k", lw=0.9)
    ax.plot([0, xr], [a["k"], a["k"]], ":", color="k", lw=0.9)
    ax.set(xlim=(0, N_ROI - 2), ylim=(0, N_ROI))
    ax.set_xlabel("3 × excess triples ÷ excess pairs")
    ax.set_ylabel(f"ROIs joining each coordinated\nevent (k, of {N_ROI})")
    right = ax.secondary_yaxis("right", functions=(lambda k: k / N_ROI, lambda p: p * N_ROI))
    right.set_ylabel("share of ROIs joining\neach coordinated event")
    ax.spines["top"].set_visible(False)
    tag(ax, "G", x=-0.3)

    ax = fig.add_subplot(low[1])
    coord = a["measured"]["e"] * a["measured"]["q"]
    ax.bar([0], [a["measured"]["bg"]], width=0.6, color="k")
    ax.bar([0], [coord], bottom=[a["measured"]["bg"]], width=0.6, color="#bbb")
    ax.set_xlim(-0.8, 0.8)
    ax.set_xticks([0], ["mean ROI"])
    ax.set_ylabel("events per min per ROI:\nbackground (black),\ncoordinated (grey)")
    tidy(ax)
    tag(ax, "H", x=-1.0)

    ax = fig.add_subplot(low[2])
    k = pg.LAG_SHOWN
    obs, exp = (np.asarray(v, float)[:k + 1] for v in mjc.pairs(trains, L, k))
    obs[0] *= 2
    exp[0] *= 2
    o2, e2 = (np.concatenate([v[k:0:-1], v]) for v in (obs, exp))
    edges = (np.arange(2 * k + 2) - k - 0.5) * mjc.DT
    ax.stairs(o2, edges, baseline=0, fill=True, color="k")
    ax.stairs(e2, edges, baseline=None, color="#999", lw=1.0, ls="--", zorder=3)
    w = a["measured"]["w"]
    half = exp[0] + (obs[0] - exp[0]) / 2
    ax.annotate("", xy=(-w, half), xytext=(w, half),
                arrowprops=dict(arrowstyle="<->", color="#d33", lw=1.4, shrinkA=0, shrinkB=0))
    ax.set(xlim=(edges[0], edges[-1]), ylim=(0, o2.max() * 1.1))
    ax.set_xticks([-3, -2, -1, 0, 1, 2, 3], ["−3", "−2", "−1", "0", "1", "2", "3"])
    ax.set_ylabel("event pairs per 0.1 s bin")
    ax.set_xlabel("interval between events in two ROIs (s)")
    tidy(ax)
    tag(ax, "I", x=-0.18)

    # ---- 8: planted against measured
    bot = GridSpecFromSubplotSpec(1, 4, gs[4], wspace=0.6)
    for j, (key, lab, lim) in enumerate((
            ("q", "share of ROIs joining\neach coordinated event", 1.0),
            ("e", "coordinated\nevents per min", None),
            ("bg", "background: events\nper min per ROI", None),
            ("w", "correlogram\nhalf-width (s)", None))):
        ax = fig.add_subplot(bot[j])
        p, m = a["planted"][key], a["measured"][key]
        ax.plot([0], [p], "v", mfc="white", mec="k", mew=1.3, ms=10)
        ax.plot([1], [m], "o", color="k", ms=8)
        ax.set_xlim(-0.7, 1.7)
        ax.set_ylim(0, lim if lim else max(p, m) * 1.4)
        ax.set_xticks([0, 1], ["planted", "measured"])
        ax.set_ylabel(lab)
        tidy(ax)
        if j == 0:
            tag(ax, "J", x=-0.75)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


# The slides for review take Figure 0 a row at a time (Tony, 2026-12-08).
PAGE_SLIDES = ("A", "BC", "DEF", "GHI", "J")


def page_figure(a=None):
    """Figure 0 at the journal page's width (``page_style``): 10 pt Arial and up, short axis
    labels, the explanation moved to the legend. Returns the figure; the caller saves it."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    import page_style as ps

    a = a or analyse()
    ps.setup()
    trains, L, wf = a["trains"], a["L"], a["wf"]
    fig = plt.figure(figsize=(ps.PAGE_W, 9.3), layout="constrained")
    fig.get_layout_engine().set(h_pad=0.04, w_pad=0.02, hspace=0.06, wspace=0.04)
    rows = fig.subfigures(5, 1, height_ratios=[1.15, 1.9, 1.55, 1.55, 1.25])

    def lane(ax, times, lo, hi, ms, label=True):
        ax.set(ylim=(-1, 1), yticks=[], xlim=(0, hi - lo))
        ax.tick_params(labelbottom=False, bottom=False)
        ax.spines[["left", "bottom"]].set_visible(False)
        t = times[(times >= lo) & (times <= hi)] - lo
        ax.plot(t, np.zeros_like(t), "v", color="k", ms=ms, ls="")
        if label:
            ax.set_ylabel("planted", rotation=0, ha="right", va="center")

    # A: the whole recording
    la, ra = rows[0].subplots(2, 1, sharex=True, height_ratios=[0.16, 1],
                              gridspec_kw=dict(hspace=0.02))
    raster = ra
    for i, v in enumerate(trains):
        raster.vlines(v * mcr.DT, i + 0.6, i + 1.4, color="k", lw=0.35)
    raster.set(xlim=(0, T_SEC), ylim=(0.2, N_ROI + 0.8), yticks=[1, N_ROI])
    raster.set_xticks(np.arange(0, T_SEC + 1, 300), ["0m", "5m", "10m", "15m", "20m"])
    raster.set_ylabel("ROI")
    raster.set_xlabel("time")
    lane(la, a["gt"].times, 0, T_SEC, 4)
    _, t0 = gr.excerpt(trains, L)
    a_frame = int(round(t0 / mcr.DT)) // wf * wf
    t0 = a_frame * mcr.DT
    raster.axvspan(t0, t0 + gr.SHOW_SEC, ymin=-0.16, ymax=-0.1, color="#888", clip_on=False)
    ps.letter(la, "A", x=-0.07, y=2.4)
    ps.tag("A", la, ra)

    # B, C: one minute, the recording and a shuffled copy, each with its count
    n_show = int(round(gr.SHOW_SEC / mcr.DT))
    sub = rows[1].subfigures(1, 2, wspace=0.02)
    copies = (trains, a["shuffles"][0])
    # lab revision 2026-12-11: "shifted", not "shuffled": each ROI's train moves whole
    for col, (tr, who) in enumerate(zip(copies, ("original", "shifted"))):
        tr = [t[(t >= a_frame) & (t < a_frame + n_show)] - a_frame for t in tr]
        lz, rz, cz = sub[col].subplots(3, 1, sharex=True, height_ratios=[0.13, 1, 0.5],
                                       gridspec_kw=dict(hspace=0.04))
        raster = rz
        for i, v in enumerate(tr):
            raster.vlines(v * mcr.DT, i + 0.6, i + 1.4, color="k", lw=0.7)
        raster.set(xlim=(0, gr.SHOW_SEC), ylim=(0.2, N_ROI + 0.8), yticks=[1, N_ROI])
        raster.set_ylabel(f"ROI, {who}")
        if col == 0:
            lane(lz, a["gt"].times, t0, t0 + gr.SHOW_SEC, 6, label=True)
        else:
            lz.set_axis_off()
        c = np.bincount(np.concatenate(tr) // wf, minlength=n_show // wf)[:n_show // wf]
        cz.stairs(c, np.arange(c.size + 1) * pg.WINDOW_SEC, fill=True, color="k")
        cz.set(ylim=(0, 25), yticks=[0, 20])
        cz.set_ylabel("events\nper 1 s")
        cz.set_xticks([0, 15, 30, 45, 60], ["0s", "15s", "30s", "45s", "1m"])
        cz.set_xlabel("time")
        ps.letter(lz, "BC"[col], x=-0.16, y=2.4)
        ps.tag("BC"[col], lz, rz, cz)

    # D, E, F
    d, e, f1, f2 = rows[2].subplots(1, 4, width_ratios=[1.25, 1.25, 0.62, 0.62])
    real_c = counts(trains, L, wf)
    top_c = int(real_c.max())
    hr = np.bincount(real_c, minlength=top_c + 1)
    hs = np.mean([np.bincount(np.minimum(counts(s, L, wf), top_c), minlength=top_c + 1)
                  for s in a["shuffles"]], axis=0)
    x = np.arange(top_c + 1)
    d.bar(x, hr, width=0.8, color="k")
    d.stairs(hs, np.arange(top_c + 2) - 0.5, color="#888", lw=1.2, ls="--", baseline=None)
    d.set_yscale("log")
    d.set(ylim=(0.3, 2000), xlim=(-1.2, top_c + 1), xticks=[0, 10, 20])
    d.set_yticks([1, 10, 100, 1000], ["1", "10", "100", "1000"])
    d.set_yticks([], minor=True)
    d.set_xlabel("events per 1 s bin")
    d.set_ylabel("bins")
    ps.letter(d, "D", x=-0.3)
    ps.tag("D", d)
    per = x * (x - 1) / 2
    cr, cs = np.cumsum(hr * per) / real_c.size, np.cumsum(hs * per) / real_c.size
    edges = np.arange(top_c + 2) - 0.5
    e.stairs(cr, edges, color="k", lw=1.4, baseline=None)
    e.stairs(cs, edges, color="#888", lw=1.2, ls="--", baseline=None)
    e.annotate("", xy=(top_c + 1.3, cs[-1]), xytext=(top_c + 1.3, cr[-1]),
               arrowprops=dict(arrowstyle="<->", color="k", lw=0.9, shrinkA=0, shrinkB=0))
    e.set(xlim=(-1, top_c + 2.2), ylim=(0, cr[-1] * 1.12))
    e.set_xlabel("events per 1 s bin")
    e.set_ylabel("pairs per bin,\nadded up")
    ps.letter(e, "E", x=-0.3)
    ps.tag("E", e)
    # lab revision 2026-12-11: each point is pairs (triples) beyond random scatter; the excess
    # is the original less the copies' mean, so the axis does not call the points "excess"
    for ax, idx, lab in ((f1, 0, "pairs per bin,\nbeyond random"),
                         (f2, 1, "triples per bin,\nbeyond random")):
        s = a["surr_pt"][:, idx]
        rs = np.random.RandomState(1)
        ax.plot(1 + rs.uniform(-0.15, 0.15, s.size), s, "o", color="#888", ms=3.5, ls="",
                clip_on=False)            # points at 0 sit on the axis whole (round 4, role 10)
        ax.plot([0], [a["real_pt"][idx]], "o", color="k", ms=6)
        ax.hlines(s.mean(), 0.75, 1.25, color="#888", lw=1.3)
        ax.set_xlim(-0.6, 1.6)
        # murderboard 2026-12-09: the two marks are told apart by axis labels, as in J
        ax.set_xticks([0, 1], ["original", "shifted"], rotation=90)
        ax.tick_params(axis="x", length=0)
        ax.set_ylim(min(0, s.min() * 1.2), a["real_pt"][idx] * 1.15)
        ax.set_ylabel(lab)
    ps.letter(f1, "F", x=-0.6)
    ps.tag("F", f1, f2)

    # G, H, I
    g, h, i_ = rows[3].subplots(1, 3, width_ratios=[1.05, 0.95, 1.2])
    xr = 3 * a["T"] / a["P"]
    xs = np.linspace(0, N_ROI - 2, 50)
    g.plot(xs, xs + 2, color="#888", lw=1.1)
    g.plot([xr], [a["k"]], "o", color="k", ms=6, zorder=5)
    g.plot([xr, xr], [0, a["k"]], ":", color="k", lw=0.8)
    g.plot([0, xr], [a["k"], a["k"]], ":", color="k", lw=0.8)
    g.set(xlim=(0, N_ROI - 2), ylim=(0, N_ROI), yticks=[0, 20, 40], xticks=[0, 15, 30])
    # lab revision 2026-12-11: the label is the quantity on the axis; the line gives k from it
    g.set_xlabel("3 × excess triples ÷ excess pairs")
    g.set_ylabel("ROIs per event, k")
    right = g.secondary_yaxis("right", functions=(lambda k: k / N_ROI, lambda p: p * N_ROI))
    right.set_ticks([0, 0.5, 1])
    right.set_ylabel("share")
    g.spines["right"].set_visible(True)
    ps.letter(g, "G", x=-0.42)
    ps.tag("G", g)
    # Redesign, 2026-12-09: the split says what its parts are in its own tick labels (no text on
    # a figure but axis labels): all events, then background and coordinated, which sum to it.
    coord = a["measured"]["e"] * a["measured"]["q"]
    bgv = a["measured"]["bg"]
    h.barh([2], [bgv], height=0.6, color="k")
    h.barh([2], [coord], left=[bgv], height=0.6, color="#bbb")
    h.barh([1], [bgv], height=0.6, color="k")
    h.barh([0], [coord], height=0.6, color="#bbb")
    h.set_ylim(-0.6, 2.6)
    h.set_yticks([0, 1, 2], ["coordinated", "background", "all"])
    h.tick_params(axis="y", length=0)
    h.spines["left"].set_visible(False)
    h.set_xlabel("events per min\nper ROI")
    ps.letter(h, "H", x=-0.75)
    ps.tag("H", h)
    k = pg.LAG_SHOWN
    obs, exp = (np.asarray(v, float)[:k + 1] for v in mjc.pairs(trains, L, k))
    obs[0] *= 2
    exp[0] *= 2
    o2, e2 = (np.concatenate([v[k:0:-1], v]) for v in (obs, exp))
    edges = (np.arange(2 * k + 2) - k - 0.5) * mjc.DT
    i_.stairs(o2, edges, baseline=0, fill=True, color="k")
    i_.stairs(e2, edges, baseline=None, color="#999", lw=1.0, ls="--", zorder=3)
    w = a["measured"]["w"]
    half = exp[0] + (obs[0] - exp[0]) / 2
    # murderboard 2026-12-09: at ±3 s the 0.41 s arrow drew as a red x; show ±1 s so the full
    # width at half height (twice the half-width) reads as a span
    i_.annotate("", xy=(-w, half), xytext=(w, half),
                arrowprops=dict(arrowstyle="<->", color="#d33", lw=1.6, shrinkA=0, shrinkB=0,
                                mutation_scale=9))
    i_.set(xlim=(-1.0, 1.0), ylim=(0, o2.max() * 1.1))
    i_.set_xticks([-1, 0, 1], ["−1", "0", "1"])
    i_.set_xlabel("lag between ROIs (s)")
    i_.set_ylabel("event pairs\nper 0.1 s")
    ps.letter(i_, "I", x=-0.36)
    ps.tag("I", i_)

    # J: planted against measured
    js = rows[4].subplots(1, 4)
    # murderboard 2026-12-09: the order of the parameter table (background first), and the
    # planted value as a + as in Figures 3 and 4 (a down triangle belongs to a lane over a raster)
    for j, (ax, key, lab, lim) in enumerate(zip(js, ("bg", "q", "e", "w"), (
            "background, events\nper min per ROI", "share of ROIs",
            "coordinated\nevents per min", "half-width at\nhalf height (s)"),
            (None, 1.0, None, None))):
        p, m = a["planted"][key], a["measured"][key]
        ax.plot([0], [p], "+", color="k", mew=1.6, ms=11)
        ax.plot([1], [m], "o", color="k", ms=6)
        ax.set_xlim(-0.7, 1.7)
        ax.set_ylim(0, lim if lim else max(p, m) * 1.4)
        ax.set_xticks([0, 1], ["planted", "measured"], rotation=90)
        ax.tick_params(axis="x", length=0)
        ax.set_ylabel(lab)
    ps.letter(js[0], "J", x=-0.55)
    ps.tag("J", *js)
    return fig


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="directory (default: the darkroom folder)")
    ap.add_argument("--also", type=Path, help="a second directory for a copy (the repo's)")
    args = ap.parse_args(argv)
    from naming import artifact_name

    a = analyse()
    for key in ("q", "e", "bg", "w"):
        print(f"{key:3s} planted {a['planted'][key]:.3f}  measured {a['measured'][key]:.3f}")
    print(f"excess pairs {a['P']:.3f}, triples {a['T']:.3f} per bin; k {a['k']:.1f} of {N_ROI}")
    if args.out is None:
        from bugarach import paths
        args.out = paths.darkroom() / "2026-12-01-lag-explainer"
    path = args.out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="png",
                                          topic="how-the-measures-are-made", date="20261204")
    draw(path, a)
    print("wrote", path)
    if args.also:
        args.also.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, args.also / path.name)
        print("copied to", args.also / path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Real recordings beside simulated twins that measure the same: how ground truth is simulated.

    BUGARACH_ACK_CONTAMINATION='<why>' python tools/make_ground_truth_twins.py [--out DIR]
        [--examples C H]

The participation grid (``make_participation_grid_real.py``) measures four properties of a real
raster: background (events per min per ROI), participation (share of ROIs joining each
coordinated event), coordinated events per minute, and the width of the correlogram's peak (its
half-width at half height, ``measure_jitter_correlogram.hwhm``). Each is a setting of the repo's
generator, ``bugarach.simulate.simulate_coordination``: background rate, participation, number
of planted events, and jitter. Its ROIs differ in rate as the real ones do (a Gamma shape fitted
to the real per-ROI counts by moments).

**The twin is fitted, not copied.** The estimator reads participation about 16% low and the
correlogram width is not the jitter, so planting the measured values would give a twin that
measures differently from its original. Instead the settings start at the measured values and
are corrected ``ITERATIONS`` times, each by the ratio of the real measurement to the twin's
(one seed throughout), so the twin is judged by the same measurements as the real recording.

Each row: the real raster and its correlogram, then the twin's. Above the twin's raster is its
**ground truth**: a lane of down-pointing triangles, one per planted event, the thing a
simulation guarantees and a recording cannot. Nothing is drawn on either raster. Both rasters
show the minute centred on their busiest 1 s bin. The bottom panels put real (letter) and twin
(letter′) on the participation and events-per-minute axes.

Embargoed data (Tony, 2026-12-04): the darkroom only, redrawn after the re-export. Nothing here
compares groups.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

import make_participation_grid as pg
import make_participation_grid_real as gr
import measure_coordination_rates as mcr
import measure_jitter_correlogram as mjc

ITERATIONS = 4
SEED = 20261204
MIN_SEP_SEC = 2.0     # the event definition's 2 s: planted events no closer than that


def measure(trains, L, T=None, tested=False):
    """The four measures. ``T``: the imaged seconds, when ``L`` holds pads (a spliced recording);
    the rate is per imaged second, as production's (``measure_coordination_rates.measure``).
    ``tested``: the half-width is ``mjc.hwhm_tested`` (NaN unless the 0-lag peak beats 99 of 100
    shifted copies, 2026-12-17) instead of ``mjc.hwhm``, whose ``p[0] > 0`` passes on noise."""
    q, e, found = pg.participation(trains, L)
    N = len(trains)
    rate = sum(map(len, trains)) / N / ((T if T else L * mcr.DT) / 60)
    if tested:
        w = mjc.hwhm_tested(trains, L)[0]
    else:
        w = mjc.hwhm(*mjc.pairs(trains, L))
    return dict(q=q, e=e, found=found, bg=max(rate - e * q, 1e-3), w=w)


def rate_shape(trains, m=None, T=None):
    """Gamma shape of the per-ROI background rate, by moments; None if not over-dispersed.

    The twin applies the shape to its background only, so it is fitted to the background
    (murderboard 2026-12-09, role 6). A ROI's count n is its background B (Poisson, at a
    Gamma-distributed rate) plus its share of coordinated events C (binomial: each of n_ev events
    joins a share q of the ROIs). Then var(n) − mean(n) = var(rate × T) − n_ev q², so the
    background's spread is var(n) − mean(n) + n_ev q² around a mean of bg × T. Fitted to all
    events instead, as before, the shape came out several times too large wherever coordinated
    events are a large part of the count. ``m``: the recording's measures (bg, q, e, per min);
    ``T``: its duration in s. Without them, the old fit to all events."""
    n = np.array([len(t) for t in trains], float)
    extra = n.var() - n.mean()
    mean = n.mean()
    if m is not None and T is not None:
        n_ev = m["e"] * T / 60
        extra += n_ev * m["q"] ** 2
        mean = m["bg"] * T / 60
    return float(mean ** 2 / extra) if extra > 0 and mean > 0 else None


def simulate(p, N, T, shape, seed=SEED):
    from bugarach.simulate import simulate_coordination

    n_ev = max(int(round(p["e"] * T / 60)), 1)
    sl, gt = simulate_coordination(
        duration_sec=T, n_roi=N, bg_rate_hz=p["bg"] / 60, bg_rate_shape=shape,
        participation=(float(np.clip(p["q"], 1.5 / N, 1.0)),), n_per_level=(n_ev,),
        jitter_sec=p["sigma"], min_sep_sec=MIN_SEP_SEC, seed=seed)
    st = sl.streams["events"]
    L = int(round(T / mcr.DT))
    return [mcr._frames(v, 0.0, T) for v in (st.t50rise or st.locs)], L, gt


def fit(real, seed=SEED, tested=False):
    """Settings whose twin measures like ``real``; the twin, its ground truth, and the history.
    ``seed``: the one simulation seed every iteration uses (ADR 2026-12-04-fe4f, open point 1).
    ``tested``: ``measure``'s, for the recording and every twin alike (one instrument, fe4f)."""
    N, T, L = real["N"], real["T"], real["L"]
    want = measure(real["trains"], L, T, tested=tested)
    shape = rate_shape(real["trains"], want, T)
    # HWHM of the pair-lag peak is about 1.665 sigma for Gaussian jitter; a start, then corrected
    p = dict(bg=want["bg"], q=want["q"], e=want["e"],
             sigma=want["w"] / 1.665 if np.isfinite(want["w"]) else 0.2)
    hist = []
    for it in range(ITERATIONS + 1):
        tr, Ls, gt = simulate(p, N, T, shape, seed=seed)
        got = measure(tr, Ls, tested=tested)
        hist.append((dict(p), got))
        if it == ITERATIONS:
            break
        for key, m in (("bg", "bg"), ("q", "q"), ("e", "e"), ("sigma", "w")):
            if got[m] and np.isfinite(got[m]) and np.isfinite(want[m]) and got[m] > 0:
                p[key] *= float(np.clip(want[m] / got[m], 0.5, 2.0))
    return want, tr, Ls, gt, hist, shape


def draw(path, rows):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.transforms as mtransforms
    from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec

    plt.rcParams["font.size"] = 8.5
    n = len(rows)
    fig = plt.figure(figsize=(14, 4.2 * n + 3.6))
    gs = GridSpec(n + 1, 4, figure=fig, height_ratios=[1] * n + [0.85],
                  width_ratios=[1.35, 1, 1.35, 1], hspace=0.45, wspace=0.35)

    def correlogram(ax, tr, L):
        k = pg.LAG_SHOWN
        obs, exp = (np.asarray(v, float)[:k + 1] for v in mjc.pairs(tr, L, k))
        obs[0] *= 2
        exp[0] *= 2
        o2, e2 = (np.concatenate([v[k:0:-1], v]) for v in (obs, exp))
        edges = (np.arange(2 * k + 2) - k - 0.5) * mjc.DT
        ax.stairs(o2, edges, baseline=0, fill=True, color="k")
        ax.stairs(e2, edges, baseline=None, color="#999", lw=1.0, ls="--", zorder=3)
        ax.set(xlim=(edges[0], edges[-1]), ylim=(0, max(o2.max(), e2.max(), 1) * 1.1))
        ax.set_xticks([-3, 0, 3], ["−3", "0", "3"])
        ax.set_ylabel("event pairs\nper 0.1 s bin")
        ax.set_xlabel("interval between events in two ROIs (s)")

    def raster(ax, tr, L, N):
        shown, t0 = gr.excerpt(tr, L)
        for i, v in enumerate(shown):
            ax.vlines(v * mjc.DT, i + 0.6, i + 1.4, color="k", lw=0.9)
        ax.set(xlim=(0, gr.SHOW_SEC), ylim=(0.2, N + 0.8), yticks=[1, N])
        ax.set_xticks([0, 30, 60], ["0s", "30s", "1m"])
        ax.set_ylabel(f"ROI ({N})")
        ax.set_xlabel("time")
        return t0

    pts = []
    for i, (letter, real, want, tr, Ls, gt) in enumerate(rows):
        ax_r = fig.add_subplot(gs[i, 0])
        raster(ax_r, real["trains"], real["L"], real["N"])
        ax_r.text(-0.16, 1.04, letter, transform=ax_r.transAxes, fontsize=14,
                  fontweight="bold", ha="left", va="bottom")
        correlogram(fig.add_subplot(gs[i, 1]), real["trains"], real["L"])
        sub = GridSpecFromSubplotSpec(2, 1, gs[i, 2], height_ratios=[0.12, 1], hspace=0.04)
        lane = fig.add_subplot(sub[0])
        ax_t = fig.add_subplot(sub[1], sharex=lane)
        t0 = raster(ax_t, tr, Ls, real["N"])
        planted = gt.times - t0
        planted = planted[(planted >= 0) & (planted <= gr.SHOW_SEC)]
        lane.plot(planted, np.zeros_like(planted), "v", color="k", ms=6, ls="")
        lane.set(ylim=(-1, 1), yticks=[])
        lane.set_ylabel("planted", rotation=0, ha="right", va="center")
        lane.tick_params(labelbottom=False, bottom=False)
        lane.spines[["top", "right", "left", "bottom"]].set_visible(False)
        lane.text(-0.16, 1.2, letter + "′", transform=lane.transAxes, fontsize=14,
                  fontweight="bold", ha="left", va="bottom")
        correlogram(fig.add_subplot(gs[i, 3]), tr, Ls)
        for ax in fig.axes[-4:]:
            if ax is not lane:
                ax.spines[["top", "right"]].set_visible(False)
        got = measure(tr, Ls)
        pts += [(letter, want), (letter + "′", got)]

    bottom = GridSpecFromSubplotSpec(1, 2, gs[n, :], wspace=0.3)
    for j, (key, label, lim) in enumerate((("q", "share of ROIs joining\neach coordinated event",
                                            (0, 1.05)),
                                           ("e", "coordinated\nevents per min", None))):
        ax = fig.add_subplot(bottom[j])
        ax.set_xscale("log")
        ax.set_xlim(0.1, 10)
        ax.set_ylim(*(lim if lim else (0, max(m["e"] for _, m in pts) * 1.2)))
        marks = [(letter, m["bg"], m[key]) for letter, m in pts]
        for (letter, x, y), (dx, dy) in zip(marks, gr.nudges(ax, marks, 2, 16)):
            at = mtransforms.offset_copy(ax.transData, fig=fig, x=dx, y=dy, units="points")
            twin = letter.endswith("′")
            ax.plot(x, y, "o", mfc="#ddd" if twin else "white", mec="k", mew=1.2,
                    ms=16, clip_on=False, zorder=5, transform=at)
            ax.text(x, y, letter, ha="center", va="center", fontsize=8.5,
                    fontweight="bold", zorder=6, clip_on=False, transform=at)
        ax.set_xticks([0.1, 0.2, 0.5, 1, 2, 5, 10], ["0.1", "0.2", "0.5", "1", "2", "5", "10"])
        ax.set_xticks([], minor=True)
        ax.set_ylabel(label)
        ax.set_xlabel("background: events per min per ROI (log scale)")
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


PAGE_EXAMPLES = ("C", "F")   # places in the real grid's page version (A to I, centre E)
PAGE_SLIDES = (("A", "A′"), ("B", "B′"), ("C",))


def page_figure():
    """Two real recordings and their twins at the journal page's width (``page_style``). The
    real recordings are the real grid's places ``PAGE_EXAMPLES``, lettered A and B here; their
    twins A′ and B′; C puts all four on the share and events-per-minute axes. Embargoed: the
    numbers print to the terminal only."""
    import sys

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.transforms as mtransforms

    import page_style as ps

    recs = gr.survey()
    picks = {pg.LETTERS[3 * r + c]: rec for (r, c), rec in gr.choose(recs).items()}
    ps.setup()
    # Redesign, 2026-12-09: taller, so C is not squeezed and the page is not two-thirds empty;
    # each correlogram carries the other's as a line, on one y scale, so the match at the peak
    # and the mismatch in the shoulders show at once.
    fig = plt.figure(figsize=(ps.PAGE_W, 7.8), layout="constrained")
    # rect stops short of the right edge: the last column's "lag between ROIs" is wider than
    # its axes and constrained layout alone let it run 6 px off the page
    fig.get_layout_engine().set(h_pad=0.05, w_pad=0.03, hspace=0.08, wspace=0.05,
                                rect=(0, 0, 0.985, 1))
    gs = fig.add_gridspec(3, 4, height_ratios=[1, 1, 1.25], width_ratios=[1.15, 1, 2.0, 1])
    pts = []

    def raster(ax, tr, L, N):
        shown, t0 = gr.excerpt(tr, L)
        for i, v in enumerate(shown):
            ax.vlines(v * mjc.DT, i + 0.6, i + 1.4, color="k", lw=0.6)
        ax.set(xlim=(0, gr.SHOW_SEC), ylim=(0.2, N + 0.8), yticks=[1, N])
        ax.set_xticks([0, 30, 60], ["0s", "30s", "1m"])
        ax.set_ylabel("ROI")
        ax.set_xlabel("time")
        return t0

    for i, (name, place) in enumerate(zip("AB", PAGE_EXAMPLES)):
        real = picks[place]
        want, tr, Ls, gt, hist, shape = fit(real)
        got = measure(tr, Ls)
        print(f"{name} (real grid {place}): {real['slice']} {real['stream']}, {real['N']} ROIs; "
              f"real bg {want['bg']:.2f} share {want['q']:.2f} ev/min {want['e']:.2f} hwhm "
              f"{want['w']:.3f} s; twin bg {got['bg']:.2f} share {got['q']:.2f} ev/min "
              f"{got['e']:.2f} hwhm {got['w']:.3f} s", file=sys.stderr)
        ax_r = fig.add_subplot(gs[i, 0])
        raster(ax_r, real["trains"], real["L"], real["N"])
        cr = fig.add_subplot(gs[i, 1])
        o_real = pg.correlogram_counts(real["trains"], real["L"])
        o_twin = pg.correlogram_counts(tr, Ls)
        ymax = max(o_real[0].max(), o_twin[0].max(), 1) * 1.1
        pg.correlogram(cr, real["trains"], real["L"], ymax=ymax, overlay=o_twin[0])
        cr.set_xlabel("lag between ROIs")
        lane, ax_t = gs[i, 2].subgridspec(2, 1, height_ratios=[0.14, 1], hspace=0.02).subplots(
            sharex=True)
        t0 = raster(ax_t, tr, Ls, real["N"])
        planted = gt.times - t0
        planted = planted[(planted >= 0) & (planted <= gr.SHOW_SEC)]
        lane.plot(planted, np.zeros_like(planted), "v", color="k", ms=5, ls="")
        lane.set(ylim=(-1, 1), yticks=[])
        lane.set_ylabel("planted", rotation=0, ha="right", va="center")
        lane.tick_params(labelbottom=False, bottom=False)
        lane.spines[["left", "bottom"]].set_visible(False)
        ct = fig.add_subplot(gs[i, 3])
        pg.correlogram(ct, tr, Ls, ymax=ymax)
        ct.set_xlabel("lag between ROIs")
        ps.letter(ax_r, name, x=-0.2, y=1.04)
        ps.letter(lane, name + "′", x=-0.2, y=1.0)
        ps.tag(name, ax_r, cr)
        ps.tag(name + "′", lane, ax_t, ct)
        pts += [(name, want), (name + "′", got)]

    bottom = gs[2, :].subgridspec(1, 2, wspace=0.15).subplots()
    for j, (ax, key, label, lim) in enumerate(zip(bottom, ("q", "e"), (
            "share of ROIs", "coordinated events per min"), ((0, 1.05), None))):
        ax.set_xscale("log")
        ax.set_xlim(0.1, 10)
        ax.set_ylim(*(lim if lim else (0, max(m["e"] for _, m in pts) * 1.25)))
        marks = [(letter, m["bg"], m[key]) for letter, m in pts if not letter.endswith("′")]
        twins = [(m["bg"], m[key]) for letter, m in pts if letter.endswith("′")]
        # a circle pushed aside takes its twin's dot with it, so the dot's place in the circle
        # is still the twin's difference from its recording
        for (letter, x, y), (tx, ty), (dx, dy) in zip(marks, twins,
                                                       gr.nudges(ax, marks, 2, 17)):
            at = mtransforms.offset_copy(ax.transData, fig=fig, x=dx, y=dy, units="points")
            ax.plot(x, y, "o", mfc="white", mec="k", mew=1.0, ms=17,
                    clip_on=False, zorder=5, transform=at)
            ax.text(x, y, letter, ha="center", va="center", fontweight="bold", zorder=6,
                    clip_on=False, transform=at)
            ax.plot(tx, ty, "o", mfc="none", mec=pg.OVERLAY, mew=1.8, ms=21, clip_on=False,
                    zorder=5.5, transform=at)   # a halo round the circle, under the letter
        ax.set_xticks([0.1, 1, 10], ["0.1", "1", "10"])
        ax.set_xticks([], minor=True)
        ax.set_ylabel(label)
        ax.set_xlabel("background (events per min per ROI)")
    ps.letter(bottom[0], "C", x=-0.12, y=1.02)
    ps.tag("C", *bottom)
    return fig


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="directory (default: the darkroom folder)")
    ap.add_argument("--examples", nargs="+", default=["C", "E"],
                    help="letters of the real participation grid to twin")
    a = ap.parse_args(argv)
    from naming import artifact_name

    recs = gr.survey()
    picks = {chr(64 + k): r for k, (_, r) in enumerate(sorted(gr.choose(recs).items()), 1)}
    rows = []
    for letter in a.examples:
        real = picks[letter]
        want, tr, Ls, gt, hist, shape = fit(real)
        print(f"{letter}: {real['slice']} {real['stream']}, {real['N']} ROIs; rate shape "
              f"{shape if shape is None else round(shape, 2)}")
        print(f"   real:  bg {want['bg']:.2f}  share {want['q']:.2f}  ev/min {want['e']:.2f}  "
              f"hwhm {want['w']:.3f} s")
        for p, got in hist:
            print(f"   set bg {p['bg']:.2f} q {p['q']:.2f} ev/min {p['e']:.2f} sigma "
                  f"{p['sigma']:.3f}  ->  bg {got['bg']:.2f}  share {got['q']:.2f}  "
                  f"ev/min {got['e']:.2f}  hwhm {got['w']:.3f}")
        rows.append((letter, real, want, tr, Ls, gt))
    if a.out is None:
        from bugarach import paths
        a.out = paths.darkroom() / "2026-12-01-lag-explainer"
    path = a.out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="png",
                                       topic="ground-truth-twins", date="20261204")
    draw(path, rows)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

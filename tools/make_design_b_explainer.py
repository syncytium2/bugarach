#!/usr/bin/env python3
"""One figure: how design B sets its own threshold, and why it looks twice.

    python tools/make_design_b_explainer.py [--out DIR]

Design B of ADR 2026-12-18-56bd is ``count_sliding_detect`` with the local-rate threshold: the
event floor is computed inside the detector, moment by moment, from each ROI's own rate within
±20 s. The figure runs that detector, not a drawing of it, on **simulated** onsets: 40 ROIs for
4 minutes, background rate doubling halfway, with coordinated events planted. No recording is read.

Every curve comes from the detector's own functions (``bugarach.detectors.sliding`` and
``count.called_onsets_removed``), evaluated on a regular grid so the threshold can be drawn where
the count is under 3 as well. ``main`` checks the drawn thresholds reproduce the detector's calls.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bugarach.detectors import sliding as sl  # noqa: E402
from bugarach.detectors.count import called_onsets_removed, count_sliding_detect  # noqa: E402

N_ROI, T_SEC = 40, 240.0
WIN, MERGE, W, PCT, K_MIN = 1.0, 1.0, 20.0, 99.99, 3
RATE_LO, RATE_HI, STEP_AT = 2.0, 4.0, 120.0      # onsets per minute per ROI; s
JITTER = 0.15
# (time in s, ROIs taking part). The third is small and sits among three large ones.
PLANTED = ((35.0, 16), (66.0, 26), (72.0, 26), (78.0, 10), (84.0, 26), (165.0, 18), (205.0, 22))
WEAK = 78.0
INK, PASS1, PASS2, GOOD, GREY = "#111111", "#8A8A8A", "#C75B00", "#1A7F37", "#D9D9D9"


def simulate(seed):
    rng = np.random.default_rng(seed)
    trains = []
    for _ in range(N_ROI):
        a = rng.uniform(0, STEP_AT, rng.poisson(RATE_LO * STEP_AT / 60))
        b = rng.uniform(STEP_AT, T_SEC, rng.poisson(RATE_HI * (T_SEC - STEP_AT) / 60))
        trains.append(list(a) + list(b))
    for t, n in PLANTED:
        for r in rng.choice(N_ROI, n, replace=False):
            trains[r].append(t + rng.normal(0, JITTER))
    return [np.unique(np.round(x, 1)) for x in trains]


def chance_at(index, c):
    """Each ROI's chance of an onset in a random 1 s window near ``c``, and the chance count."""
    p = index.catch_probabilities(max(0.0, c - W), min(T_SEC, c + W), WIN)
    return p, (sl.poisson_binomial(p) if p.size else np.ones(1))


def threshold_of(pmf):
    return max(K_MIN, int(np.searchsorted(np.cumsum(pmf), PCT / 100 - 1e-12, side="left")) + 1)


def curve(ev, at):
    index = sl.EventIndex(ev)
    return np.array([threshold_of(chance_at(index, s - WIN / 2)[1]) for s in at], float)


def work(seed):
    """Everything the figure draws, for one seed."""
    ev = simulate(seed)
    starts, ends, S = sl.pieces(ev, WIN, 0.0, T_SEC)
    k1 = curve(ev, starts)
    rest = called_onsets_removed(ev, starts, ends, S, k1, WIN)
    k2 = curve(rest, starts)
    kw = dict(win_sec=WIN, merge_gap_sec=MERGE, local_rate_sec=W, local_pctile=PCT)
    d1 = count_sliding_detect(ev, (0.0, T_SEC), **kw)
    d2 = count_sliding_detect(ev, (0.0, T_SEC), local_two_pass=True, **kw)
    for k, d in ((k1, d1), (k2, d2)):
        sig = np.flatnonzero(S >= k)
        runs = sl.merge_runs(starts[sig], ends[sig], MERGE)
        assert len(runs) == d.n_events, "the drawn threshold is not the detector's"
    return dict(ev=ev, rest=rest, starts=starts, ends=ends, S=S, k1=k1, k2=k2, d1=d1, d2=d2)


def near(d, t, tol=1.0):
    return any(abs(a - t) <= tol or a <= t <= a + b for a, b in zip(d.onset_sec, d.width_sec))


def shows_it(r):
    """The case the figure explains: pass 1 finds all but the weak event, pass 2 finds all, and
    neither calls anything that was not planted."""
    others = [t for t, _ in PLANTED if t != WEAK]
    return (not near(r["d1"], WEAK) and near(r["d2"], WEAK)
            and all(near(r["d1"], t) and near(r["d2"], t) for t in others)
            and r["d1"].n_events == len(others) and r["d2"].n_events == len(PLANTED))


def raster(ax, ev, lo, hi, lw=0.9):
    ax.eventplot([t[(t >= lo) & (t < hi)] for t in ev], colors=INK, linewidths=lw,
                 linelengths=0.9)
    ax.set(xlim=(lo, hi), ylim=(-1, N_ROI))


def minutes(ax, step):
    t = np.arange(0, T_SEC + 1, step)
    ax.set_xticks(t)
    ax.set_xticklabels([f"{int(x // 60)}m" if x % 60 == 0 else f"{int(x // 60)}m{int(x % 60)}s"
                        if x >= 60 else f"{int(x)}s" for x in t])


def draw(r):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 10.5,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "svg.fonttype": "none", "pdf.fonttype": 42})
    ev, S, starts = r["ev"], r["S"], r["starts"]
    fig = plt.figure(figsize=(11, 13.4))
    L, R = 0.085, 0.975

    def head(y, n, text, color=INK):
        x = L
        if n:
            fig.text(x, y, n, fontsize=14, fontweight="bold", color=color, va="baseline")
            x += 0.02
        fig.text(x, y, text, fontsize=11.5, va="baseline", color=INK)

    def box(x0, y0, x1, y1, **kw):
        return fig.add_axes([x0, y0, x1 - x0, y1 - y0], **kw)

    fig.text(L, 0.972, "Figure 1. Design B sets its own floor at every moment, from the event "
             "rates around that moment", fontsize=13, fontweight="bold", va="baseline")

    # --- lane, raster, count: one x axis
    lane = box(L, 0.905, R, 0.958)
    for d, y, c in ((r["d1"], 1, PASS1), (r["d2"], 0, PASS2)):
        lane.plot(d.onset_sec + d.width_sec / 2, np.full(d.n_events, y), "v", ms=8, color=c,
                  clip_on=False)
    lane.set(ylim=(-0.6, 2.7), yticks=[1, 0], yticklabels=["first look", "final calls"],
             xlim=(0, T_SEC))
    lane.tick_params(left=False, bottom=False, labelbottom=False)
    lane.spines[:].set_visible(False)

    ra = box(L, 0.735, R, 0.9, sharex=lane)
    raster(ra, ev, 0, T_SEC)
    ra.set_ylabel(f"{N_ROI} regions of interest\n(ROIs), simulated")
    ra.set_yticks([])
    ra.tick_params(labelbottom=False)

    head(0.704, "1", "Count the ROIs with an event onset in the last 1 s. Where the count "
         "reaches the threshold, call a coordinated event.")
    co = box(L, 0.505, R, 0.672, sharex=lane)
    co.fill_between(starts, S, step="post", color=GREY, lw=0, label="co-active ROIs (count)")
    co.step(starts, r["k1"], where="post", color=PASS1, lw=1.6, ls=(0, (4, 2)),
            label="threshold, first look")
    co.step(starts, r["k2"], where="post", color=PASS2, lw=2.2, label="threshold, second look")
    co.set_ylabel("co-active ROIs")
    co.set_ylim(0, 29)
    minutes(co, 30)
    co.legend(frameon=False, loc="lower right", ncol=3, fontsize=10, bbox_to_anchor=(1.0, 0.95),
              borderaxespad=0)
    co.annotate("low-ROI event", (WEAK + 0.7, 10.2), xytext=(94, 18), fontsize=10,
                color=GOOD, arrowprops=dict(arrowstyle="-", color=GOOD, lw=0.9), va="center")
    co.annotate("event rate doubles:\nthe threshold follows", (STEP_AT, 8.2), xytext=(137, 18),
                fontsize=10, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.9))

    # --- the weak event up close, under each look
    lo, hi = WEAK - W, WEAK + W
    near_weak = np.abs(starts - WEAK) < 1.5
    peak = int(S[near_weak].max())
    c = float(starts[np.argmax(np.where(near_weak, S, 0))]) - WIN / 2
    # where rows 2 and 3 come from: a bracket in the lane, above the raster, never on it
    yb = 2.05
    lane.plot([lo, lo, hi, hi], [yb - 0.35, yb, yb, yb - 0.35], color=GOOD, lw=1.3,
              clip_on=False)
    lane.text(hi + 2, yb, "rows 2 and 3: ±20 s around the low-ROI event", color=GOOD,
              fontsize=10, va="center", ha="left")
    rows = (
        (ev, PASS1, 0.285, "2", "First look. Each ROI's onsets within ±20 s give its chance of "
         "being active in any 1 s. Together those give the count that",
         "independent ROIs would reach in at most 0.01% of 1 s windows. That count is the "
         "threshold, and it is never below 3 ROIs."),
        (r["rest"], PASS2, 0.045, "3", "Second look (the two-pass guard). Leave out the onsets "
         "inside first-look calls, then set the threshold again. Large events",
         "no longer raise the threshold for their neighbours, so the low-ROI event is called."))
    ks = []
    # Each ROI's own chance, ROI by ROI, so a ROI keeps its place across the two looks (the
    # detector's call returns only ROIs with onsets in the context, which loses who is who).
    clo, chi = max(0.0, c - W), min(T_SEC, c + W)

    def per_roi(trains):
        out = np.zeros(N_ROI)
        for i, t in enumerate(trains):
            v = sl.EventIndex([t]).catch_probabilities(clo, chi, WIN) if t.size else np.empty(0)
            out[i] = v[0] if v.size else 0.0
        return 100 * out

    first = per_roi(ev)
    order = np.argsort(-first, kind="stable")
    rank = np.arange(N_ROI)
    for trains, col, y0, n, t1, t2 in rows:
        head(y0 + 0.175, n, t1, col)
        fig.text(L + 0.02, y0 + 0.159, t2, fontsize=11.5, va="baseline", color=INK)
        y1 = y0 + 0.136
        a = box(L, y0, 0.40, y1)
        raster(a, trains, lo, hi, lw=1.0)
        a.set_yticks([])
        a.set_ylabel("ROIs")
        a.set_xticks([lo, WEAK, hi])
        a.set_xticklabels(["−20 s", "0 s", "+20 s"])
        tri = a.get_xaxis_transform()
        a.plot([WEAK], [-0.22], "^", color=GOOD, ms=8, transform=tri, clip_on=False)
        a.text(WEAK + 1.2, -0.22, "low-ROI event", color=GOOD, fontsize=10, transform=tri,
               va="center", ha="left")
        p, pmf = chance_at(sl.EventIndex(trains), c)
        k = threshold_of(pmf)
        ks.append(k)
        mine = per_roi(trains)
        assert np.allclose(np.sort(mine[mine > 0]), np.sort(100 * p)), "per-ROI chance differs"
        b = box(0.475, y0, 0.655, y1)
        if trains is not ev:
            b.plot(rank, first[order], "o", ms=5, mfc="none", mec=PASS1, mew=0.9,
                   label="first look")
        b.plot(rank, mine[order], "o", ms=5, color=col, mec="none",
               label="second look" if trains is not ev else None)
        if trains is not ev:
            b.legend(frameon=False, fontsize=9.5, loc="upper right", handletextpad=0.2,
                     borderaxespad=0)
        b.set(xlim=(-1.5, N_ROI + 0.5), ylim=(-0.6, 17), xlabel=f"{N_ROI} ROIs, one dot each",
              ylabel="chance of an onset\nin any 1 s (%)")
        b.set_xticks([])
        q = box(0.745, y0, R, y1)
        tail = 100 * np.cumsum(pmf[::-1])[::-1]
        x = np.arange(pmf.size)
        q.bar(x, tail, width=0.85, color=[GREY if i < k else col for i in x])
        q.set_yscale("log")
        q.set(xlim=(0.4, 20), ylim=(1e-5, 4000), xticks=[3, 6, 9, 12, 15, 18],
              yticks=[1e-4, 1e-2, 1, 100], xlabel="co-active ROIs",
              ylabel="chance of that many\nor more (%)")
        q.set_yticklabels(["0.0001", "0.01", "1", "100"])
        q.minorticks_off()
        q.axhline(100 - PCT, color=INK, lw=0.9, ls=":")
        q.text(k, 900, f"threshold: {k} ROIs", color=col, fontweight="bold",
               fontsize=10, ha="center", va="bottom")
        for ax_, letter in zip((a, b, q), "abc"):
            ax_.text(0, 1.06, letter, transform=ax_.transAxes, fontsize=13, fontweight="bold",
                     ha="left", va="bottom", color=col)
        ok = peak >= k
        top = max(tail[peak], q.get_ylim()[0])
        q.plot([peak], [top * 6], "v", color=GOOD, ms=8, clip_on=False)
        q.text(peak + 0.8, top * 6, f"low-ROI event:\n{peak} ROIs, " + ("called" if ok else "missed"),
               color=GOOD, fontsize=10, va="center", ha="left")
    return fig, dict(small_event_peak=peak, thresholds=ks)


def filename(ext):
    exe = REPO / "tools" / "naming" / "artifact_name.py"
    return subprocess.run([sys.executable, str(exe), "build", "--type", "explainer", "--topic",
                           "design-b", "--date", date.today().strftime("%Y%m%d"), "--ext", ext],
                          capture_output=True, text=True, check=True).stdout.strip()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=None, help="default: the darkroom")
    ap.add_argument("--seed", type=int, default=None, help="default: the first that shows the case")
    a = ap.parse_args(argv)
    if a.out is None:
        from bugarach import paths

        a.out = paths.darkroom(create=True) / "2026-12-20-design-b-final"
    seeds = [a.seed] if a.seed is not None else range(1, 2000)
    for tried, seed in enumerate(seeds, 1):
        r = work(seed)
        if a.seed is not None or shows_it(r):
            break
    else:
        raise SystemExit("no seed shows the case")
    print(f"seed {seed} ({tried} tried); first look {r['d1'].n_events} calls, "
          f"second look {r['d2'].n_events} calls, {len(PLANTED)} planted")
    a.out.mkdir(parents=True, exist_ok=True)
    fig, info = draw(r)
    print(info)
    for ext in ("png", "pdf"):
        f = a.out / filename(ext)
        fig.savefig(f, dpi=170)
        print(f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

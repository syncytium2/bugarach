#!/usr/bin/env python3
"""One figure: how design A decides a call, on the same simulated onsets as design B's explainer.

    python tools/make_design_a_explainer.py [--out DIR] [--stream combined]

Design A of ADR 2026-12-18-56bd is CoactDetect (sliding, 1 s count window, 1 s merge gap) at a
stream's tuned context, α and guard, with ``min_rois`` set to **one floor for the whole window**:
the smallest count of co-active ROIs that independent ±20 s shifts of every ROI's train reach at
most the calibrated number of times per hour. It is ``detect_floor_designs.a_floor`` and
``detect_floor_designs.detect_a``, imported here and run, not drawn.

The onsets are ``make_design_b_explainer.simulate(1)``: 40 ROIs for 4 minutes, the background
event rate doubling halfway, coordinated events planted. No recording is read. The settings are
read from the design A calibration made on the senktide/TTX FINAL twins.

``main`` checks that what the figure draws reproduces the detector: the floor curve gives
``a_floor``'s floor, the local requirement curve reproduces CoactDetect's z at every candidate and
its calls, and the one shifted copy drawn is draw 0 of the floor's null.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from math import erfc, sqrt
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import detect_floor_designs as dfd  # noqa: E402
import detect_with_floors as dwf  # noqa: E402
import make_design_b_explainer as bx  # noqa: E402
from bugarach import event_floor as ef  # noqa: E402
from bugarach import surrogate_stats as ss  # noqa: E402
from bugarach.detectors import sliding as sl  # noqa: E402

SEED, DT = 1, 0.1          # B's figure uses seed 1; the simulation rounds onsets to 0.1 s
N_ROI, T_SEC, WEAK, PLANTED = bx.N_ROI, bx.T_SEC, bx.WEAK, bx.PLANTED
INK, GREY, GOOD = bx.INK, bx.GREY, bx.GOOD
TEAL, FLOORC = "#00897B", "#8A8A8A"
CAL = ("2026-12-19-design-a-vs-b-final/af/senk-ttx_final_20261215/"
       "calibration_fast+slow+combined.json")
KEY = ("design-a-explainer", SEED)


def settings(stream):
    from bugarach import paths

    cal = json.loads((paths.darkroom() / CAL).read_text(encoding="utf-8"))
    return cal["coact"][stream], float(cal["chosen"][stream][dfd.A_CONFIG]), cal["dataset"]["name"]


def floor_parts(ev, per_hour):
    """The floor's null, step by step, with the floor ``a_floor`` returns."""
    kind, j = ef.NULLS["rigid20"]
    n_frames = int(round(T_SEC / DT))
    frames = dwf.frames_in(ev, 0.0, DT)
    runs, _, hours, _, L, wf = ef.null_curve(frames, n_frames, DT, key=KEY, draws=dfd.DRAWS,
                                             window_sec=dfd.WIN_SEC, j_sec=j, kind=kind)
    per = runs.sum(axis=0) / (dfd.DRAWS * hours)
    floor = max(ef.MINIMUM_ROIS, ef.floor_of(per, per_hour))
    assert floor == dfd.a_floor(ev, 0.0, T_SEC, DT, KEY, per_hour), "floor differs from a_floor"
    # draw 0, exactly as null_curve makes it
    trim = int(np.ceil(j / DT))
    rng = ss.rng_of((*KEY, "rigid", 0))
    sh = ef.rigid_frames([np.asarray(f, np.int64) for f in frames], n_frames, j / DT, rng)
    sh = [t[(t >= trim) & (t < n_frames - trim)] - trim for t in sh]
    counts = ef.coactive_counts(sh, L, wf)
    r0, _ = ef.exceedances(counts, len(frames))
    one, _, _, _, _, _ = ef.null_curve(frames, n_frames, DT, key=KEY, draws=1,
                                       window_sec=dfd.WIN_SEC, j_sec=j, kind=kind)
    assert np.allclose(one.sum(axis=0), r0), "the drawn shifted copy is not draw 0"
    shifted_sec = [(t + trim) * DT for t in sh]        # back on the window's clock
    return dict(per=per, floor=floor, hours=hours, shifted=shifted_sec, counts=counts,
                count_t=(np.arange(counts.size) + trim) * DT, trim_sec=trim * DT)


def null_at(ev, c, prm):
    """Per-ROI catch probability (0 for an ROI with no onset left) under CoactDetect's guarded,
    compacted context centred on ``c``: ``_coact_sliding``'s arithmetic, ROI by ROI."""
    w, C, g = dfd.WIN_SEC, float(prm["context_win_sec"]), float(prm.get("guard_sec", 0.0))
    c_lo, c_hi = max(0.0, c - C / 2), min(T_SEC, c + C / 2)
    if g > 0:
        left = max(c_lo, min(c - g / 2, c_hi))
        right = min(c_hi, max(c + g / 2, c_lo))
        L = (left - c_lo) + (c_hi - right)
        shift = (left - c_lo) - right
        parts = [np.concatenate((v[(v >= c_lo) & (v < left)] - c_lo,
                                 v[(v > right) & (v <= c_hi)] + shift)) for v in ev]
    else:
        L = c_hi - c_lo
        parts = [v[(v >= c_lo) & (v <= c_hi)] - c_lo for v in ev]
    out = np.zeros(len(ev))
    for i, x in enumerate(parts):
        v = sl.catch_from_positions([x], L, w)
        out[i] = v[0] if v.size else 0.0
    return out


def z_alpha(alpha):
    lo, hi = 0.0, 40.0
    for _ in range(200):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if 0.5 * erfc(m / sqrt(2)) > alpha else (lo, m)
    return hi


def work(stream):
    prm, per_hour, cal_name = settings(stream)
    ev = bx.simulate(SEED)
    fl = floor_parts(ev, per_hour)
    det = dfd.detect_a(ev, 0.0, T_SEC, fl["floor"], prm)
    starts, ends, S = det.ctr, None, det.obs
    _, ends, _ = sl.pieces(ev, dfd.WIN_SEC, 0.0, T_SEC)
    za, alpha = z_alpha(float(prm["alpha"])), float(prm["alpha"])
    mu, sd = np.zeros(starts.size), np.zeros(starts.size)
    for i, s0 in enumerate(starts):
        mu[i], sd[i] = sl.moments(null_at(ev, s0 - dfd.WIN_SEC / 2, prm))
    with np.errstate(invalid="ignore", divide="ignore"):
        z = (S - mu) / sd
    cand = np.flatnonzero(S >= fl["floor"])
    ok = np.isfinite(det.z_prof[cand])
    assert np.allclose(z[cand][ok], det.z_prof[cand][ok]), "local z differs from CoactDetect"
    local = np.ceil(mu + za * sd - 1e-9)        # the smallest count with p <= alpha
    p = np.array([0.5 * erfc(x / sqrt(2)) for x in z])
    sig = np.flatnonzero((S >= fl["floor"]) & (p <= alpha))
    assert len(sl.merge_runs(starts[sig], ends[sig], dfd.MERGE_SEC)) == det.n_events
    assert np.array_equal(sig, np.flatnonzero(S >= np.maximum(fl["floor"], local))), \
        "the drawn requirement does not reproduce CoactDetect's test"
    return dict(ev=ev, fl=fl, det=det, starts=starts, S=S, mu=mu, sd=sd, local=local, za=za,
                prm=prm, per_hour=per_hour, cal_name=cal_name, stream=stream)


def called(det, t, tol=1.0):
    return any(abs(a - t) <= tol or a <= t <= a + b for a, b in zip(det.onset_sec, det.width_sec))


def draw(r):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 10.5,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "svg.fonttype": "none", "pdf.fonttype": 42})
    ev, S, starts, fl, det, prm = r["ev"], r["S"], r["starts"], r["fl"], r["det"], r["prm"]
    floor, alpha, C = fl["floor"], float(prm["alpha"]), float(prm["context_win_sec"])
    g = float(prm.get("guard_sec", 0.0))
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

    def letter(ax, s, col):
        ax.text(0, 1.06, s, transform=ax.transAxes, fontsize=13, fontweight="bold",
                ha="left", va="bottom", color=col)

    fig.text(L, 0.972, "Figure 5. Design A: one floor for the whole window, then CoactDetect's "
             "local test", fontsize=13, fontweight="bold", va="baseline")

    # --- lane, raster, count
    near_weak = np.abs(starts - WEAK) < 1.5
    i_w = int(np.argmax(np.where(near_weak, S, 0)))
    peak, c = int(S[i_w]), float(starts[i_w]) - dfd.WIN_SEC / 2
    weak_called = called(det, WEAK)
    lane = box(L, 0.905, R, 0.958)
    lane.plot(det.onset_sec + det.width_sec / 2, np.zeros(det.n_events), "v", ms=8, color=TEAL,
              clip_on=False)
    lane.set(ylim=(-0.6, 2.7), yticks=[0], yticklabels=["calls"], xlim=(0, T_SEC))
    lane.tick_params(left=False, bottom=False, labelbottom=False)
    lane.spines[:].set_visible(False)
    clo, chi = max(0.0, c - C / 2), min(T_SEC, c + C / 2)
    trim = fl["trim_sec"]
    for (a_, b_), y, txt, mid in (
            ((trim, T_SEC - trim), 2.15, "row 2: the floor is measured here, the window less "
             "20 s at each end", True),
            ((clo, chi), 1.05, f"row 3: the ±{C / 2:.0f} s context around the low-ROI event",
             False)):
        lane.plot([a_, a_, b_, b_], [y - 0.35, y, y, y - 0.35], color=GOOD, lw=1.3,
                  clip_on=False)
        if mid:
            lane.text((a_ + b_) / 2, y, txt, color=GOOD, fontsize=10, va="center", ha="center",
                      bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
        else:
            lane.text(b_ + 2, y, txt, color=GOOD, fontsize=10, va="center", ha="left")

    ra = box(L, 0.735, R, 0.9, sharex=lane)
    bx.raster(ra, ev, 0, T_SEC)
    ra.set_ylabel(f"{N_ROI} regions of interest\n(ROIs), simulated")
    ra.set_yticks([])
    ra.tick_params(labelbottom=False)

    head(0.704, "1", "Count the ROIs with an event onset in the last 1 s. A call needs the count "
         "to reach the floor and to pass the local test.")
    co = box(L, 0.505, R, 0.672, sharex=lane)
    co.fill_between(starts, S, step="post", color=GREY, lw=0, label="co-active ROIs (count)")
    co.step(starts, np.full(starts.size, floor), where="post", color=FLOORC, lw=1.6,
            ls=(0, (4, 2)), label=f"floor, whole window ({floor} ROIs)")
    co.step(starts, r["local"], where="post", color=TEAL, lw=2.0,
            label="count the local test needs")
    co.set_ylabel("co-active ROIs")
    co.set_ylim(0, 29)
    bx.minutes(co, 30)
    co.legend(frameon=False, loc="lower right", ncol=3, fontsize=10, bbox_to_anchor=(1.0, 0.95),
              borderaxespad=0)
    co.annotate("low-ROI event", (WEAK + 0.7, peak + 0.2), xytext=(94, 22), fontsize=10,
                color=GOOD, arrowprops=dict(arrowstyle="-", color=GOOD, lw=0.9), va="center")
    co.annotate("event rate doubles:\nthe floor stays put", (STEP_AT := bx.STEP_AT, floor + 0.2),
                xytext=(STEP_AT + 17, 22), fontsize=10, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.9))

    # --- row 2: the floor
    y0 = 0.285
    head(y0 + 0.175, "2", "The floor, once per window. Shift every ROI's train by its own "
         "random offset within ±20 s, 1,000 times, and count calls of chance",
         FLOORC)
    fig.text(L + 0.02, y0 + 0.159, f"at each count. The floor is the smallest count chance "
             f"reaches at most {r['per_hour']:g} times per hour, never below 3 ROIs.",
             fontsize=11.5, va="baseline", color=INK)
    y1 = y0 + 0.136
    end_lbl = f"{int((T_SEC - trim) // 60)}m{int((T_SEC - trim) % 60)}s"
    a = box(L, y0, 0.40, y1)
    bx.raster(a, fl["shifted"], trim, T_SEC - trim, lw=0.6)
    a.set_yticks([])
    a.set_ylabel("ROIs, one\nshifted copy")
    a.set_xticks([trim, T_SEC / 2, T_SEC - trim])
    a.set_xticklabels([f"{trim:.0f} s", "2m", end_lbl])
    b = box(0.475, y0, 0.655, y1)
    b.fill_between(fl["count_t"], fl["counts"], step="post", color=GREY, lw=0)
    b.set(xlim=(trim, T_SEC - trim), ylim=(0, 29), ylabel="co-active ROIs\n(shifted copy)")
    b.set_xticks([trim, T_SEC - trim])
    b.set_xticklabels([f"{trim:.0f} s", end_lbl])
    b.text(0.98, 0.95, f"highest: {int(fl['counts'].max())} ROIs", transform=b.transAxes,
           ha="right", va="top", fontsize=10)
    q = box(0.745, y0, R, y1)
    per = fl["per"]
    x = np.arange(1, per.size)
    vals = per[1:]
    shown = vals > 0
    q.bar(x[shown], vals[shown], width=0.85,
          color=[GREY if k < floor else FLOORC for k in x[shown]])
    q.set_yscale("log")
    lo_y = 0.3 * vals[shown].min()
    q.set(xlim=(0.4, 20), ylim=(lo_y, vals[shown].max() * 40), xticks=[3, 6, 9, 12, 15, 18],
          xlabel="co-active ROIs", ylabel="chance calls\nper hour")
    q.minorticks_off()
    q.axhline(r["per_hour"], color=INK, lw=0.9, ls=":")
    q.text(19.8, r["per_hour"] / 1.4, f"{r['per_hour']:g} per hour", fontsize=9.5, ha="right",
           va="top")
    q.text(floor, vals[shown].max() * 40, f"floor: {floor} ROIs", color=FLOORC,
           fontweight="bold", fontsize=10, ha="center", va="bottom")
    top = per[peak] if peak < per.size and per[peak] > 0 else lo_y
    q.plot([peak], [top * 3], "v", color=GOOD, ms=8, clip_on=False)
    q.text(peak + 0.8, top * 3, f"low-ROI event:\n{peak} ROIs, "
           + ("called" if peak >= floor else "missed"),
           color=GOOD, fontsize=10, va="center", ha="left")
    for ax_, s in zip((a, b, q), "abc"):
        letter(ax_, s, FLOORC)

    # --- row 3: the local test at the low-ROI event
    y0 = 0.045
    p_roi = 100 * null_at(ev, c, prm)
    mu, sd = sl.moments(p_roi / 100)
    need = int(np.ceil(mu + r["za"] * sd - 1e-9))
    z = (peak - mu) / sd
    pv = 0.5 * erfc(z / sqrt(2))
    verdict = ("so the low-ROI event is called" if weak_called else
               "so the low-ROI event is missed")
    head(y0 + 0.175, "3", f"The local test, at every moment over the floor. Each ROI's onsets "
         f"within ±{C / 2:.0f} s, leaving out the {g:.0f} s around the moment,", TEAL)
    fig.text(L + 0.02, y0 + 0.159, f"give its chance of an onset in any 1 s; their sum is the count chance "
             f"predicts. The count passes where a normal tail gives p ≤ {alpha:.5f}.",
             fontsize=11.5, va="baseline", color=INK)
    y1 = y0 + 0.136
    a = box(L, y0, 0.40, y1)
    bx.raster(a, ev, clo, chi, lw=0.8)
    a.set_yticks([])
    a.set_ylabel("ROIs")
    a.set_xticks([clo, WEAK, chi])
    a.set_xticklabels([f"−{WEAK - clo:.0f} s", "0 s", f"+{chi - WEAK:.0f} s"])
    tri = a.get_xaxis_transform()
    a.plot([WEAK], [-0.22], "^", color=GOOD, ms=8, transform=tri, clip_on=False)
    a.text(WEAK + 2.5, -0.22, "low-ROI event", color=GOOD, fontsize=10, transform=tri,
           va="center", ha="left")
    if g > 0:
        gl = a.inset_axes([0, 1.0, 1, 0.12], sharex=a)
        gl.plot([c - g / 2, c + g / 2], [0, 0], color=TEAL, lw=3, solid_capstyle="butt")
        gl.text(c + g / 2 + 2, 0, f"{g:.0f} s left out", color=TEAL, fontsize=9.5,
                va="center", ha="left")
        gl.set(ylim=(-1, 1))
        gl.axis("off")
    b = box(0.475, y0, 0.655, y1)
    order = np.argsort(-p_roi, kind="stable")
    b.plot(np.arange(N_ROI), p_roi[order], "o", ms=5, color=TEAL, mec="none")
    b.set(xlim=(-1.5, N_ROI + 0.5), ylim=(-0.6, max(17, p_roi.max() + 1)),
          xlabel=f"{N_ROI} ROIs, one dot each", ylabel="chance of an onset\nin any 1 s (%)")
    b.set_xticks([])
    b.text(0.98, 0.95, f"sum: {mu:.1f} ROIs expected", transform=b.transAxes, ha="right",
           va="top", fontsize=10)
    q = box(0.745, y0, R, y1)
    ks = np.arange(1, 21)
    tail = 100 * np.array([0.5 * erfc((k - mu) / sd / sqrt(2)) for k in ks])
    thr = max(floor, need)
    q.bar(ks, tail, width=0.85, color=[GREY if k < need else TEAL for k in ks])
    q.set_yscale("log")
    q.set(xlim=(0.4, 20.6), ylim=(1e-7, 4000), xticks=[3, 6, 9, 12, 15, 18],
          yticks=[1e-4, 1e-2, 1, 100], xlabel="co-active ROIs",
          ylabel="chance of that many\nor more (%)")
    q.set_yticklabels(["0.0001", "0.01", "1", "100"])
    q.minorticks_off()
    q.axhline(100 * alpha, color=INK, lw=0.9, ls=":")
    q.text(need, 900, f"local test: {need} ROIs", color=TEAL, fontweight="bold", fontsize=10,
           ha="center", va="bottom")
    top = max(tail[peak - 1], 1e-7) if 1 <= peak <= 20 else 1e-7
    q.plot([peak], [top * 6], "v", color=GOOD, ms=8, clip_on=False)
    q.text(peak + 0.8, top * 6, f"low-ROI event:\n{peak} ROIs, passes;\nfloor {floor} ROIs: "
           + ("called" if weak_called else "missed"), color=GOOD,
           fontsize=10, va="center", ha="left")
    for ax_, s in zip((a, b, q), "abc"):
        letter(ax_, s, TEAL)
    info = dict(stream=r["stream"], floor=floor, per_hour=r["per_hour"], alpha=alpha,
                context_sec=C, guard_sec=g, low_roi_count=peak, local_need=need,
                local_z=round(z, 2), local_p=pv, required=thr, low_roi_called=weak_called,
                calls=int(det.n_events), planted=len(PLANTED),
                calls_at=[round(float(a_ + b_ / 2), 1) for a_, b_ in
                          zip(det.onset_sec, det.width_sec)],
                calibration=r["cal_name"])
    return fig, info


def filename(ext):
    exe = REPO / "tools" / "naming" / "artifact_name.py"
    return subprocess.run([sys.executable, str(exe), "build", "--type", "explainer", "--topic",
                           "design-a", "--date", date.today().strftime("%Y%m%d"), "--ext", ext],
                          capture_output=True, text=True, check=True).stdout.strip()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=None, help="default: the darkroom")
    ap.add_argument("--stream", default="combined", choices=("fast", "slow", "combined"))
    a = ap.parse_args(argv)
    if a.out is None:
        from bugarach import paths

        a.out = paths.darkroom(create=True) / "2026-12-20-design-b-final"
    r = work(a.stream)
    fig, info = draw(r)
    print(info)
    a.out.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        f = a.out / filename(ext)
        fig.savefig(f, dpi=170)
        print(f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""count — the simple rule: a bin and a count.

Split time into fixed bins of ``bin_sec``. In each bin, count the distinct ROIs with an
onset (each ROI capped at one, so a lone bursty ROI cannot drive it). Call a bin when that
count is at least ``min_rois + k_offset``. Join called bins whose gap is at most
``merge_gap_sec``. There is no null, no z-score and no percentile.

**Why it exists** (Tony, 2026-09-26: *"Have we tried to optimize the simple rule: a bin and a
count?"*). Every coded detector here puts a statistic between the count and the call —
CoactDetect a rate-local surrogate null, LoCo and binned SCE a percentile, SPIKE-synch a
synchrony profile. Since ADR-0008 each recording's own chance floor already sets the
participation minimum, so the question is whether anything past the floor earns its cost.
This detector is the answer's baseline: the count against the floor and nothing else.

**The count is CoactDetect's binned statistic** (``coact.py``, the ``obs`` array), counted
the same way here rather than by calling it, for two reasons. CoactDetect draws surrogates
for every candidate bin, which this rule does not need and should not pay for; and a rule
run as "coact at alpha = 1" would put its result under another detector's name.

**The floor is the detector's own minimum**, as for CoactDetect (ADR-0008): the bench sets
``min_rois`` to the recording's floor (``bench.FLOORED_SETTING``) and a search tunes only
``k_offset``, the number of cells above the floor a bin must reach. ``k_offset`` cannot go
below zero, because below the floor is chance by ADR-0008's definition.

Calls are episode spans, like CoactDetect's binned threshold mode: onset at the first called
bin's left edge, width to the last called bin's right edge.

**Two forms, two detector keys**: ``count`` (v1, :func:`count_detect`, fixed bins) and
``count_sliding`` (v2, :func:`count_sliding_detect`, a window that slides). Neither is a flag
on the other, so no result can be read as one when it was the other.

``stack`` was written here on 2026-10-07 and moved the same day to its own self-contained
module, :mod:`bugarach.detectors.stack`, with a local context-window null.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from bugarach.detectors._shared import clip_sorted
from bugarach.detectors.rate import DetectorSignal


@dataclass
class CountDetection:
    """Called episodes plus the per-bin count. Event fields are parallel arrays of length
    ``n_events``; ``width_kind`` is always ``"episode_span"``."""

    onset_sec: np.ndarray
    width_sec: np.ndarray
    strength: np.ndarray            # = nrois: the rule has no statistic past the count
    nrois: np.ndarray               # the episode's largest distinct-ROI count
    width_kind: str
    ctr: np.ndarray                 # bin centres (s)
    obs: np.ndarray                 # distinct ROIs with an onset, per bin
    threshold: int                  # min_rois + k_offset, the count a bin must reach
    signal: DetectorSignal
    ext: tuple[float, float] = (0.0, 0.0)
    opts: dict = field(default_factory=dict)

    @property
    def n_events(self) -> int:
        return self.onset_sec.size


def count_detect(
    trains: list[np.ndarray],
    t_range: tuple[float, float],
    *,
    bin_sec: float = 2.0,
    min_rois: int = 3,
    k_offset: int = 0,
    merge_gap_sec: float = 3.0,
) -> CountDetection:
    """Bins of ``bin_sec`` whose distinct-ROI count reaches ``min_rois + k_offset``, joined
    across gaps of at most ``merge_gap_sec``.

    ``trains`` are per-ROI onset times, clipped to ``t_range`` here. A merge gap of 0 still
    joins called bins that touch; it joins nothing across a bin that was not called.
    """
    if bin_sec <= 0:
        raise ValueError("bin_sec must be positive")
    if k_offset < 0:
        raise ValueError("k_offset must be >= 0: below the floor is chance (ADR-0008)")
    if merge_gap_sec < 0:
        raise ValueError("merge_gap_sec must be >= 0")
    t0, t1 = t_range
    bw = float(bin_sec)
    K = max(1, int(min_rois) + int(k_offset))

    ev = clip_sorted(trains, t0, t1)
    nb = max(1, int(np.ceil((t1 - t0) / bw)))
    edges = t0 + np.arange(nb + 1) * bw
    ctr = t0 + (np.arange(1, nb + 1) - 0.5) * bw

    obs = np.zeros(nb)
    for e in ev:
        if e.size == 0:
            continue
        bi = np.clip(np.floor((e - t0) / bw).astype(int), 0, nb - 1)
        obs[np.unique(bi)] += 1     # distinct-ROI: 1 per ROI per bin

    called = np.flatnonzero(obs >= K)
    starts_b, ends_b = [], []
    if called.size:
        s_cur = prev = called[0]
        for b in called[1:]:
            if edges[b] - edges[prev + 1] <= merge_gap_sec:
                prev = b
            else:
                starts_b.append(s_cur)
                ends_b.append(prev)
                s_cur = prev = b
        starts_b.append(s_cur)
        ends_b.append(prev)

    onset = np.array([edges[s] for s in starts_b], dtype=float)
    width = np.array([edges[e + 1] - edges[s] for s, e in zip(starts_b, ends_b)], dtype=float)
    nrois = np.array([obs[s:e + 1].max() for s, e in zip(starts_b, ends_b)], dtype=float)
    opts = dict(bin_sec=bin_sec, min_rois=min_rois, k_offset=k_offset,
                merge_gap_sec=merge_gap_sec)
    return CountDetection(
        onset_sec=onset, width_sec=width, strength=nrois.copy(), nrois=nrois,
        width_kind="episode_span", ctr=ctr, obs=obs, threshold=K,
        signal=DetectorSignal(t=ctr, y=obs, ref=np.full(nb, float(K)), threshold=None,
                              hilite=np.empty((0, 2)), name="count / floor + k",
                              kind="count"),
        ext=t_range, opts=opts,
    )


def _split_at_dips(S: np.ndarray, idx: np.ndarray, K: int, ratio: float) -> list[np.ndarray]:
    """One merged run (``idx``: its pieces at or above ``K``) cut at every deep valley.

    Walks every piece from the run's first to its last, those under ``K`` included, keeping
    the current peak and the lowest point since it. When the count climbs back to at least
    ``K`` and the valley behind it is below ``ratio`` times the smaller of the two peaks, the
    run is cut at the valley. A higher peak with no deep valley before it simply becomes the
    current peak, so a count that wobbles near its top never splits.
    """
    lo, hi = int(idx[0]), int(idx[-1])
    cuts = []
    peak, valley, v_at = S[lo], np.inf, None
    for i in range(lo + 1, hi + 1):
        s = S[i]
        if v_at is not None and s >= K and valley < ratio * min(peak, s):
            cuts.append(v_at)
            peak, valley, v_at = s, np.inf, None
        elif s > peak:
            peak, valley, v_at = s, np.inf, None
        elif s < valley:
            valley, v_at = s, i
    if not cuts:
        return [idx]
    out, prev = [], lo
    for c in cuts + [hi + 1]:
        part = idx[(idx >= prev) & (idx < c)]
        if part.size:
            out.append(part)
        prev = c
    return out


LOCAL_MINIMUM = 3
"""The local-rate threshold's minimum: a pair never counts as a coordinated event (ADR-0008,
decision 1, kept for the local-rate variant)."""


def local_thresholds(ev, starts, S, w: float, t_range, context_sec: float, pctiles,
                     minimum: int = LOCAL_MINIMUM, guard_sec: float = 0.0,
                     rate_events=None) -> dict:
    """``{pctile: K}``, one threshold per sliding piece, from each ROI's own local event rate.

    For each piece whose count reaches ``minimum`` (the others cannot be called at any level, so
    their K is left at infinity), the window's centre ``c = start - w / 2`` gets a context
    ``[c - context_sec, c + context_sec]`` clipped to the range, each ROI's probability of an onset
    in a random width-``w`` window of it (:meth:`bugarach.detectors.sliding.EventIndex.
    catch_probabilities`, CoactDetect's sliding null), and the Poisson-binomial of the count.
    ``K = max(minimum, q + 1)``, ``q`` the ``pctile`` quantile: the smallest count whose chance
    probability of being reached is at most ``1 - pctile / 100``. Several levels in one pass, for
    calibration.

    ``guard_sec`` > 0 leaves ``[c - guard_sec, c + guard_sec]`` out of the context, so the moment
    under test does not raise its own reference (CFAR's guard cells; Finn & Johnson 1968, Rohling
    1983). ``rate_events`` (default ``ev``) are the onsets the rates are estimated from; the
    two-pass rule passes the onsets with the first pass's called moments removed. A context
    covering the whole range (``context_sec`` = inf) gives every moment the same threshold.
    """
    from bugarach.detectors import sliding as sl

    t0, t1 = t_range
    idx = sl.EventIndex(ev if rate_events is None else rate_events)
    out = {p: np.full(S.size, np.inf) for p in pctiles}
    todo = np.flatnonzero(S >= minimum)
    if todo.size == 0:
        return out

    def levels(p):
        cdf = np.cumsum(sl.poisson_binomial(p)) if p.size else np.ones(1)
        return {pc: max(minimum, float(np.searchsorted(cdf, pc / 100.0 - 1e-12, side="left")) + 1)
                for pc in pctiles}

    if context_sec >= (t1 - t0) and guard_sec <= 0:
        k = levels(idx.catch_probabilities(t0, t1, w))
        for pc in pctiles:
            out[pc][todo] = k[pc]
        return out
    for i in todo:
        c = starts[i] - w / 2
        g = (c - guard_sec, c + guard_sec) if guard_sec > 0 else None
        k = levels(idx.catch_probabilities(max(t0, c - context_sec), min(t1, c + context_sec), w,
                                           guard=g))
        for pc in pctiles:
            out[pc][i] = k[pc]
    return out


def called_onsets_removed(ev, starts, ends, S, K, w: float):
    """``ev`` with every onset that falls in a called moment's window removed: the first pass of
    the two-pass rule, so the rate a threshold is set from is the rate outside the calls."""
    sig = np.flatnonzero(S >= K)
    if sig.size == 0:
        return ev
    lo = starts[sig] - w
    hi = ends[sig]
    order = np.argsort(lo)
    lo, hi = lo[order], hi[order]
    out = []
    for t in ev:
        t = np.asarray(t, float)
        if t.size == 0:
            out.append(t)
            continue
        j = np.searchsorted(lo, t, side="right") - 1
        # any covering interval: the latest-starting interval may not cover t while an earlier,
        # longer one does, so compare against the running maximum of the ends
        hmax = np.maximum.accumulate(hi)
        inside = (j >= 0) & (t <= hmax[np.clip(j, 0, None)])
        out.append(t[~inside])
    return out


def _merge(sl, ev, starts, ends, w, gap, merge_from):
    """``merge_from="window"`` (the default, as shipped) or ``"events"`` (silence between events,
    :func:`~bugarach.detectors.sliding.merge_runs_by_events`)."""
    if merge_from == "window":
        return sl.merge_runs(starts, ends, gap)
    if merge_from == "events":
        return sl.merge_runs_by_events(ev, starts, ends, w, gap)
    raise ValueError('merge_from must be "window" or "events"')


def count_sliding_detect(
    trains: list[np.ndarray],
    t_range: tuple[float, float],
    *,
    win_sec: float = 2.0,
    min_rois: int = 3,
    k_offset: int = 0,
    merge_gap_sec: float = 3.0,
    split_dip: float | None = None,
    local_rate_sec: float | None = None,
    local_pctile: float = 99.99,
    local_keep_floor: bool = False,
    local_guard_sec: float = 0.0,
    local_two_pass: bool = False,
    merge_from: str = "window",
) -> CountDetection:
    """v2, the sliding form (Tony, 2026-09-26: *"Simple rule v2 should be sliding"*).

    **``split_dip``** (off by default) splits a call where the count falls between two peaks:
    at a valley below ``split_dip`` times the smaller of the peaks on either side of it,
    both peaks at or above the threshold. It exists because the window keeps the count up
    for ``win_sec`` after each coordinated event, so two events *a* and *b* seconds apart
    leave runs only *b* − *a* − ``win_sec`` apart, and a 3 s merge gap joins any pair
    closer than about 5 s into one call. Tony found two such pairs on the DI combined
    senktide raster page (2026-09-28, 20260130_270 near 2.5 min, 20260130_272 near 4.5
    min): *"we need to fix the merge"*. A split is taken at the valley, so a ragged single
    event whose count wobbles without falling far stays one call.

    **``local_rate_sec``** (off by default, an experiment) replaces the fixed threshold with a
    local-rate one (Tony, 2026-09-28: "go for it"). At each moment the threshold is the count
    that chance, given each ROI's own event rate within ``±local_rate_sec`` of that moment,
    reaches with probability at most ``1 - local_pctile / 100``, never below
    :data:`LOCAL_MINIMUM` (3), plus ``k_offset`` (:func:`local_thresholds`). **In this mode
    ``min_rois`` is not used**: the recording's ADR-0008 floor, which a bench or
    ``detect_with_floors`` passes as ``min_rois``, is replaced rather than combined, and the
    call's record says so. With ``local_keep_floor`` the floor is kept as well: the threshold at
    each moment is the larger of the local one and ``min_rois`` (the window's or the baseline's
    ADR-0008 floor), so a quiet moment asks exactly what the floor asks and a busy one asks more.
    ``local_guard_sec`` leaves the ``±local_guard_sec`` around each moment out of its rate
    estimate (CFAR's guard cells), and ``local_two_pass`` sets the threshold a second time from
    the onsets outside the first pass's calls (:func:`called_onsets_removed`), so a long
    coordinated event does not raise its own reference either. Both are off by default; the
    rate-window sweep (``tools/rate_window_sweep.py``) scores them.
    ``local_pctile`` is calibrated on baseline windows under rigid-shift
    shuffles to about one chance call per hour (``<darkroom>/bugarach/2026-09-28-senktide-rasters/
    local-rate-floor/``). It exists because the senktide surge raises every ROI's rate together
    for minutes, which ADR-0008's rigid shift cannot break, so the per-window floor rises until
    a small recording cannot be called at all (20240814a47).

    At every instant t, the distinct ROIs with an onset in ``(t - win_sec, t]``; a call while
    that count is at least ``min_rois + k_offset``, and called runs joined when their gap is at
    most ``merge_gap_sec``. Computed exactly as a step function between events
    (:func:`bugarach.detectors.sliding.pieces`), so there is no frame step and no grid for an
    edge to fall between four onsets.

    **It is CoactDetect's sliding form with the null taken out**: the same count, the same run
    merge (:func:`~bugarach.detectors.sliding.merge_runs`) and the same call extent, from the
    first participating event to the last (``width_kind="tightness"``). Kept apart from
    :func:`count_detect` under its own detector key (``count_sliding``) so a result always says
    which form it used; ``search_all_settings --sliding`` switches only LoCo and CoactDetect.

    **The viewer's turbo marks** (``docs/site/viewer.template.html``, ``turboMarks``) count the
    same thing and differ in three details: their window is closed at both ends (a tie at
    exactly ``win_sec`` apart counts, here it does not); their merge gap is measured from the
    end of the events a mark covers, which in these terms joins runs up to
    ``merge_gap_sec + win_sec`` apart; and a mark's time is the middle of its events, not the
    first of them. Those marks have never been scored; this is the scored form.
    """
    from bugarach.detectors import sliding as sl

    if win_sec <= 0:
        raise ValueError("win_sec must be positive")
    if k_offset < 0:
        raise ValueError("k_offset must be >= 0: below the floor is chance (ADR-0008)")
    if merge_gap_sec < 0:
        raise ValueError("merge_gap_sec must be >= 0")
    if split_dip is not None and not 0.0 < split_dip < 1.0:
        raise ValueError("split_dip must be None or strictly between 0 and 1")
    if local_rate_sec is not None and not local_rate_sec > 0:
        raise ValueError("local_rate_sec must be None or positive")
    if local_guard_sec < 0:
        raise ValueError("local_guard_sec must be >= 0")
    if not 0.0 < local_pctile < 100.0:
        raise ValueError("local_pctile must be strictly between 0 and 100")
    t0, t1 = t_range
    w = float(win_sec)
    ev = clip_sorted(trains, t0, t1)
    starts, ends, S = sl.pieces(ev, w, t0, t1)
    if local_rate_sec is None:
        K = max(1, int(min_rois) + int(k_offset))
        Kt = np.full(S.size, float(K))
    else:
        Kt = local_thresholds(ev, starts, S, w, t_range, float(local_rate_sec),
                              (local_pctile,), guard_sec=float(local_guard_sec))[local_pctile]
        if local_two_pass:
            rest = called_onsets_removed(ev, starts, ends, S, Kt, w)
            Kt = local_thresholds(ev, starts, S, w, t_range, float(local_rate_sec),
                                  (local_pctile,), guard_sec=float(local_guard_sec),
                                  rate_events=rest)[local_pctile]
        Kt = Kt + int(k_offset)
        K = LOCAL_MINIMUM + int(k_offset)          # the least any moment asks for
        if local_keep_floor:
            Kt = np.maximum(Kt, float(int(min_rois) + int(k_offset)))
            K = max(K, int(min_rois) + int(k_offset))
    sig = np.flatnonzero(S >= Kt)
    runs = _merge(sl, ev, starts[sig], ends[sig], w, merge_gap_sec, merge_from)
    calls = []                          # arrays of piece indices at or above K, one per call
    for a, b in runs:
        idx = sig[a:b + 1]
        if split_dip is None:
            calls.append(idx)
        else:
            calls.extend(_split_at_dips(S, idx, K, split_dip))
    n = len(calls)
    onset, width, nrois = np.zeros(n), np.zeros(n), np.zeros(n)
    for j, idx in enumerate(calls):
        tfirst, tlast, _ = sl.span_of(ev, starts[idx[0]] - w, ends[idx[-1]])
        onset[j], width[j] = tfirst, tlast - tfirst
        nrois[j] = S[idx].max()
    opts = dict(win_sec=win_sec, min_rois=min_rois, k_offset=k_offset,
                merge_gap_sec=merge_gap_sec, merge_from=merge_from, split_dip=split_dip,
                window_mode="sliding",
                local_rate_sec=local_rate_sec,
                local_pctile=local_pctile if local_rate_sec is not None else None,
                local_keep_floor=bool(local_keep_floor) if local_rate_sec is not None else None,
                local_guard_sec=float(local_guard_sec) if local_rate_sec is not None else None,
                local_two_pass=bool(local_two_pass) if local_rate_sec is not None else None,
                threshold_rule=("min_rois + k_offset" if local_rate_sec is None else
                                "local rate: max(3, chance quantile + 1, min_rois) + k_offset"
                                if local_keep_floor else
                                "local rate: max(3, chance quantile + 1) + k_offset; min_rois "
                                "(the floor) not used"))
    return CountDetection(
        onset_sec=onset, width_sec=width, strength=nrois.copy(), nrois=nrois,
        width_kind="tightness", ctr=starts, obs=S, threshold=K,
        signal=DetectorSignal(t=starts, y=S, ref=Kt.astype(float), threshold=None,
                              hilite=np.empty((0, 2)), name="count (sliding) / floor + k",
                              kind="count"),
        ext=t_range, opts=opts,
    )

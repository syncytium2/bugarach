"""count (sliding)'s local-rate threshold (opt-in, 2026-09-28): off by default, K(t) from each
ROI's own rate around t, never below 3, and a rate rise alone is not a call."""
from __future__ import annotations

import numpy as np
import pytest

from bugarach.detectors import count_sliding_detect
from bugarach.detectors import sliding as sl
from bugarach.detectors.count import LOCAL_MINIMUM, local_thresholds


def quiet_with_one_event(seed=1, n=20, dur=600.0):
    """Sparse background (one onset per ROI per ~60 s) and one 8-ROI coincidence at 300 s."""
    rs = np.random.default_rng(seed)
    tr = [np.sort(rs.uniform(0, dur, rs.poisson(dur / 60))) for _ in range(n)]
    for r in range(8):
        tr[r] = np.sort(np.append(tr[r], 300.0 + 0.1 * r))
    return tr, (0.0, dur)


def busy_stretch(seed=2, n=20, dur=600.0):
    """Every ROI's rate jumps tenfold, independently, for 120 s: co-activity from rate alone."""
    rs = np.random.default_rng(seed)
    tr = []
    for _ in range(n):
        base = rs.uniform(0, dur, rs.poisson(dur / 60))
        burst = rs.uniform(240, 360, rs.poisson(120 / 6))
        tr.append(np.sort(np.concatenate([base, burst])))
    return tr, (0.0, dur)


def test_off_by_default_the_threshold_is_the_floor():
    tr, rng = quiet_with_one_event()
    d = count_sliding_detect(tr, rng, min_rois=5)
    assert d.threshold == 5 and d.opts["local_rate_sec"] is None
    assert np.all(d.signal.ref == 5)


def test_the_local_threshold_is_never_below_three_and_infinite_where_nothing_reaches_it():
    tr, (a, b) = quiet_with_one_event()
    ev = [np.asarray(t, float) for t in tr]
    starts, ends, S = sl.pieces(ev, 2.0, a, b)
    K = local_thresholds(ev, starts, S, 2.0, (a, b), 30.0, (99.99,))[99.99]
    assert np.all(K[S >= LOCAL_MINIMUM] >= LOCAL_MINIMUM)
    assert np.all(np.isinf(K[S < LOCAL_MINIMUM]))


def test_a_real_coincidence_in_a_quiet_stretch_is_called():
    tr, rng = quiet_with_one_event()
    d = count_sliding_detect(tr, rng, local_rate_sec=30.0, local_pctile=99.99)
    assert any(abs(o - 300.0) < 2.0 for o in d.onset_sec)


def test_a_rate_rise_alone_is_not_a_call():
    """Ten times the rate in every ROI at once, independently: a fixed threshold of 3 turns the
    whole stretch into one long call; the local-rate threshold rises with the rate and calls none
    of it."""
    tr, rng = busy_stretch()
    fixed = count_sliding_detect(tr, rng, min_rois=3)
    local = count_sliding_detect(tr, rng, local_rate_sec=30.0, local_pctile=99.99)
    in_burst = lambda d: [(o, w) for o, w in zip(d.onset_sec, d.width_sec)  # noqa: E731
                          if 230 <= o <= 360]
    assert any(w > 100 for _, w in in_burst(fixed)), "the fixed threshold spans the rate rise"
    assert in_burst(local) == []
    assert local.opts["threshold_rule"].startswith("local rate")


def test_the_floor_is_not_used_in_local_mode():
    tr, rng = quiet_with_one_event()
    a = count_sliding_detect(tr, rng, local_rate_sec=30.0, min_rois=3)
    b = count_sliding_detect(tr, rng, local_rate_sec=30.0, min_rois=15)
    assert a.onset_sec.tolist() == b.onset_sec.tolist()


def test_bad_settings_are_refused():
    tr, rng = quiet_with_one_event()
    with pytest.raises(ValueError):
        count_sliding_detect(tr, rng, local_rate_sec=0.0)
    with pytest.raises(ValueError):
        count_sliding_detect(tr, rng, local_rate_sec=30.0, local_pctile=100.0)


def test_keep_floor_takes_the_larger_of_the_floor_and_the_local_threshold():
    tr, rng = quiet_with_one_event()
    local = count_sliding_detect(tr, rng, local_rate_sec=30.0)
    kept = count_sliding_detect(tr, rng, local_rate_sec=30.0, min_rois=6, local_keep_floor=True)
    assert np.all(kept.signal.ref[np.isfinite(kept.signal.ref)] >= 6)
    assert np.all(kept.signal.ref >= local.signal.ref)
    assert kept.opts["threshold_rule"].startswith("local rate: max(3, chance quantile + 1, min_rois)")
    high = count_sliding_detect(tr, rng, local_rate_sec=30.0, min_rois=15, local_keep_floor=True)
    assert not any(abs(o - 300.0) < 2.0 for o in high.onset_sec), "8 planted ROIs cannot reach a floor of 15"


# --- the guard, the two-pass rule and the whole-range context (rate-window sweep, 2026-12-14) ---

def _brute_catch(ev, lo, hi, w, guard):
    """Reference: each ROI's events outside the guard, the two sides joined into one circle."""
    glo, ghi = guard
    gap = ghi - glo
    L = (hi - lo) - gap
    out = []
    for t in ev:
        t = np.asarray(t, float)
        x = np.concatenate([t[(t >= lo) & (t < glo)] - lo, t[(t >= ghi) & (t < hi)] - lo - gap])
        if x.size == 0:
            continue
        x = np.sort(x)
        nxt = np.append(x[1:], x[0] + L)
        out.append(np.minimum(nxt - x, w).sum() / L)
    return np.asarray(out)


def test_guarded_catch_probabilities_match_a_direct_count():
    from bugarach.detectors import sliding as sl
    rng = np.random.default_rng(7)
    ev = [np.sort(rng.uniform(0, 100, rng.integers(0, 12))) for _ in range(9)]
    idx = sl.EventIndex(ev)
    for lo, hi, g in ((10.0, 70.0, (38.0, 42.0)), (0.0, 100.0, (0.0, 3.0)), (5.0, 50.0, (20.0, 20.5))):
        got = idx.catch_probabilities(lo, hi, 1.0, guard=g)
        np.testing.assert_allclose(got, _brute_catch(ev, lo, hi, 1.0, g))


def test_an_empty_guard_changes_nothing():
    from bugarach.detectors import sliding as sl
    rng = np.random.default_rng(3)
    ev = [np.sort(rng.uniform(0, 60, 8)) for _ in range(5)]
    idx = sl.EventIndex(ev)
    np.testing.assert_allclose(idx.catch_probabilities(0, 60, 1.0, guard=(30.0, 30.0)),
                               idx.catch_probabilities(0, 60, 1.0))


def test_the_guard_keeps_a_burst_from_raising_its_own_threshold():
    from bugarach.detectors import sliding as sl
    from bugarach.detectors.count import local_thresholds
    rng = np.random.default_rng(11)
    ev = [np.sort(np.append(rng.uniform(0, 120, 3), 60.0 + 0.01 * i)) for i in range(20)]
    ev = [np.unique(t) for t in ev]
    starts, ends, S = sl.pieces(ev, 1.0, 0.0, 120.0)
    i = int(np.argmax(S))
    k0 = local_thresholds(ev, starts, S, 1.0, (0.0, 120.0), 10.0, (99.99,))[99.99][i]
    kg = local_thresholds(ev, starts, S, 1.0, (0.0, 120.0), 10.0, (99.99,), guard_sec=2.0)[99.99][i]
    assert kg < k0


def test_a_whole_range_context_gives_one_threshold():
    from bugarach.detectors import sliding as sl
    from bugarach.detectors.count import local_thresholds
    rng = np.random.default_rng(5)
    ev = [np.sort(rng.uniform(0, 300, 30)) for _ in range(12)]
    starts, ends, S = sl.pieces(ev, 1.0, 0.0, 300.0)
    K = local_thresholds(ev, starts, S, 1.0, (0.0, 300.0), np.inf, (99.99,))[99.99]
    fin = K[np.isfinite(K)]
    assert fin.size and np.unique(fin).size == 1


def test_two_pass_removes_the_called_onsets_from_the_rate():
    from bugarach.detectors import sliding as sl
    from bugarach.detectors.count import called_onsets_removed
    ev = [np.array([5.0, 50.2, 90.0]), np.array([50.4]), np.array([50.6, 70.0])]
    starts, ends, S = sl.pieces(ev, 1.0, 0.0, 100.0)
    rest = called_onsets_removed(ev, starts, ends, S, np.full(S.size, 3.0), 1.0)
    assert [t.tolist() for t in rest] == [[5.0, 90.0], [], [70.0]]


def test_the_detector_records_the_guard_and_two_pass():
    from bugarach.detectors.count import count_sliding_detect
    rng = np.random.default_rng(2)
    tr = [np.sort(rng.uniform(0, 200, 15)) for _ in range(10)]
    d = count_sliding_detect(tr, (0.0, 200.0), win_sec=1.0, merge_gap_sec=1.0, local_rate_sec=20.0,
                             local_pctile=99.99, local_guard_sec=2.0, local_two_pass=True)
    assert d.opts["local_guard_sec"] == 2.0 and d.opts["local_two_pass"] is True

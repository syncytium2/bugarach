"""Design A in the rate-window sweep is CoactDetect with the floor as ``min_rois``, call for call.

The sweep evaluates design A as a threshold per piece (the floor where CoactDetect's local test
passes at α, else infinity) so it can share B's call and scoring path. This pins that the shortcut
makes exactly the calls ``coact_detect(window_mode="sliding", min_rois=floor, alpha=α)`` makes,
with and without a guard.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import rate_window_sweep as rws  # noqa: E402
from bugarach.detectors import sliding as sl  # noqa: E402
from bugarach.detectors.coact import coact_detect  # noqa: E402
from bugarach.detectors.count import clip_sorted  # noqa: E402


def trains_with_events(seed, n=25, dur=600.0, rate=0.05, events=20, k=6):
    rng = np.random.default_rng(seed)
    out = [list(rng.uniform(0, dur, rng.poisson(rate * dur))) for _ in range(n)]
    for t in rng.uniform(5, dur - 5, events):
        for r in rng.choice(n, k, replace=False):
            out[r].append(t + rng.normal(0, 0.2))
    return [np.unique(np.round(np.clip(x, 0, dur - 0.1), 1)) for x in out]


@pytest.mark.parametrize("guard", [0.0, 8.0])
@pytest.mark.parametrize("floor,alpha", [(3, 1.0), (4, 1e-4), (6, 1e-6), (5, 1e-9)])
def test_design_a_matches_coact_detect(monkeypatch, guard, floor, alpha):
    prm = {"int_win_sec": 1.0, "context_win_sec": 60.0, "alpha": 1e-6, "guard_sec": guard,
           "guard_norm": "compact"}
    monkeypatch.setenv("RWS_COACT", json.dumps({"fast": prm}))
    lo, hi = 0.0, 600.0
    for seed in range(3):
        ev = clip_sorted(trains_with_events(seed), lo, hi)
        starts, ends, S = sl.pieces(ev, 1.0, lo, hi)
        pv = rws.coact_pvals(ev, lo, hi, "fast")
        on, wd = rws.calls_from(starts, ends, S, rws.a_threshold(pv, floor, alpha), ev)
        d = coact_detect(ev, (lo, hi), int_win_sec=1.0, context_win_sec=60.0, min_rois=floor,
                         alpha=alpha, merge_gap_sec=1.0, guard_sec=guard, window_mode="sliding")
        assert on.size == d.n_events
        np.testing.assert_allclose(on, d.onset_sec)
        np.testing.assert_allclose(wd, d.width_sec)
        # The merge the rerun uses (ADR 2026-12-22-7242): the sweep and the detector agree too.
        on, wd = rws.calls_from(starts, ends, S, rws.a_threshold(pv, floor, alpha), ev, "fast")
        d = coact_detect(ev, (lo, hi), int_win_sec=1.0, context_win_sec=60.0, min_rois=floor,
                         alpha=alpha, merge_gap_sec=0.7, guard_sec=guard, window_mode="sliding",
                         merge_from="events")
        assert on.size == d.n_events
        np.testing.assert_allclose(on, d.onset_sec)
        np.testing.assert_allclose(wd, d.width_sec)


def test_no_floor_means_no_calls(monkeypatch):
    pv = np.array([1e-12, 0.5, np.nan])
    assert np.all(np.isinf(rws.a_threshold(pv, None, 1.0)))
    assert list(rws.a_threshold(pv, 4, 1e-3)[:2]) == [4.0, np.inf]


@pytest.mark.parametrize("null", ["rigid20", "rigid5", "jitter5"])
@pytest.mark.parametrize("fa", [1.0, 5.0, 50.0])
def test_calibrated_floor_is_adr_0008s_floor_at_the_detectors_window(monkeypatch, null, fa):
    """Design A's calibrated floor is ``event_floor.window_floor`` at the detector's 1 s count
    window and the chosen chance rate, nothing else."""
    import treatment_bench as tb
    from bugarach import event_floor as ef

    monkeypatch.setenv("RWS_FLOOR_DRAWS", "40")
    lo, hi = 0.0, 600.0
    ev = clip_sorted(trains_with_events(7), lo, hi)
    key = ("t",)
    ph = rws.window_null_rates(ev, lo, hi, key)
    want = ef.window_floor(tb.frames(tb.in_range(ev, lo, hi), lo), int(round((hi - lo) / tb.DT)),
                           tb.DT, key=key + (null, "af"), draws=40, window_sec=tb.WIN_SEC,
                           fa_per_hour=fa, null=null).floor
    assert rws.af_floor(ph[null], fa) == want

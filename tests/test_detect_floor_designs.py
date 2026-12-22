"""The real-data runner makes exactly the calls the rate-window sweep scored, for design B.

The sweep picked the settings on twins through its own threshold-per-piece path; the runner calls
the detectors themselves. If the two ever differ, the bench numbers do not describe the real calls.
(Design A's equality is pinned in ``test_rate_window_sweep_design_a.py``.)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tests"))

import detect_floor_designs as dfd  # noqa: E402
import rate_window_sweep as rws  # noqa: E402
from bugarach.detectors import sliding as sl  # noqa: E402
from bugarach.detectors.count import clip_sorted  # noqa: E402
from test_rate_window_sweep_design_a import trains_with_events  # noqa: E402


def test_the_merge_is_the_one_departure_from_the_bench():
    # Tony, 2026-12-22: the window merge joined two events 1.4 s apart; the runner measures the
    # merge gap as silence between events. The bench scored twins with the window merge, so this
    # is a known departure, and the next test pins that nothing else differs.
    assert dfd.MERGE_FROM == "events"


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_design_b_is_the_configuration_the_sweep_scored(seed, monkeypatch):
    monkeypatch.setattr(dfd, "MERGE_FROM", "window")
    lo, hi = 0.0, 600.0
    ev = clip_sorted(trains_with_events(seed), lo, hi)
    starts, ends, S = sl.pieces(ev, dfd.WIN_SEC, lo, hi)
    K, _ = rws.thresholds(ev, starts, ends, S, lo, hi, dfd.LOCAL_SEC, "twopass", (99.99,))
    on, wd = rws.calls_from(starts, ends, S, K[99.99], ev)
    d = dfd.detect_b(ev, lo, hi, 99.99)
    assert on.size == d.n_events > 0
    np.testing.assert_allclose(on, d.onset_sec)
    np.testing.assert_allclose(wd, d.width_sec)
    for a, b, n in zip(d.onset_sec, d.width_sec, d.nrois):
        assert 3 <= dfd.peak_threshold(d, a, b) <= n


def test_a_shifted_copy_keeps_every_rois_event_count_and_stays_in_the_window():
    ev = clip_sorted(trains_with_events(0), 100.0, 500.0)
    sh = dfd.shifted(ev, 100.0, 500.0, np.random.default_rng(1))
    assert [t.size for t in sh] == [t.size for t in ev]
    assert all(((t >= 100.0) & (t < 500.0)).all() for t in sh)


def test_the_count_window_and_merge_gap_are_the_benchs():
    assert dfd.WIN_SEC == rws.tb.WIN_SEC and dfd.MERGE_SEC == rws.tb.MERGE_SEC

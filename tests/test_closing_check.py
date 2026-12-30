"""The closing check measures what a hand count of the same calls gives."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import closing_check as cc  # noqa: E402


def test_from_calls_by_hand():
    # 4 ROIs over one hour. Two calls: at 100 s (ROIs 0-2 at 100.0, 100.2, 100.4) and at
    # 400 s (all four at 400.0). Background: ROI 3 at 2000 s and 3000 s.
    trains = [[100.0, 400.0], [100.2, 400.0], [100.4, 400.0], [400.0, 2000.0, 3000.0]]
    calls = [(100.0, 0.4), (400.0, 0.0)]
    got = cc.from_calls([(trains, 0.0, 3600.0, calls)])
    assert got["events_per_hour"] == pytest.approx(2.0)
    assert got["participation_peaks"] == pytest.approx(np.median([3 / 4, 4 / 4]))
    assert got["median_gap_sec"] == pytest.approx(300.0)
    assert got["background_per_min"] == pytest.approx(2 / (4 * 60.0))
    # Only the first call has spread: 1.4826 × MAD of (100.0, 100.2, 100.4) = 1.4826 × 0.2;
    # the second's is 0.
    assert got["jitter_sec"] == pytest.approx(np.median([1.4826 * 0.2, 0.0]))


def test_a_stray_onset_does_not_set_the_jitter():
    # Five members within 0.1 s and one stray at the far edge of the span.
    trains = [[50.0], [50.05], [50.1], [49.95], [50.0], [50.5]]
    got = cc.from_calls([(trains, 0.0, 3600.0, [(50.0, 0.5)])])
    assert got["jitter_sec"] < 0.1


def test_gaps_do_not_cross_windows_and_hours_add():
    w1 = ([[10.0], [10.0], [10.0]], 0.0, 1800.0, [(10.0, 0.0)])
    w2 = ([[1900.0], [1900.0], [1900.0]], 1800.0, 3600.0, [(1900.0, 0.0)])
    got = cc.from_calls([w1, w2])
    assert got["events_per_hour"] == pytest.approx(2.0)
    assert np.isnan(got["median_gap_sec"])        # one call per window: no gap
    assert got["background_per_min"] == 0.0


def test_gate():
    assert cc.gate([0.95, 1.0, 1.08])["verdict"] == "pass"
    assert cc.gate([0.5, 0.6, 2.0])["verdict"] == "fail"
    assert cc.gate([float("nan")])["verdict"] == "no finite pair"

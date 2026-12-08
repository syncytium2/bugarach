"""The sweep levels of ADR 2026-11-24-1063 decision 2, as Tony ruled them on 2026-12-08:
5 levels from the minimum to the maximum over the recordings, plus one beyond each end."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import measure_coverage as mc  # noqa: E402


def test_seven_levels_linear():
    sp = mc.levels([0.2, 0.3, 0.6], "share")
    assert sp["spacing"] == "linear"
    assert sp["levels"] == pytest.approx([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
    assert sp["dropped"] == []


def test_log_spaced_past_tenfold():
    sp = mc.levels([0.1, 1.0, 10.0], "positive")
    assert sp["spacing"] == "log"
    assert len(sp["levels"]) == 7
    assert sp["levels"][1] == pytest.approx(0.1) and sp["levels"][5] == pytest.approx(10.0)
    assert sp["levels"][0] == pytest.approx(0.1 / 10 ** 0.5)


def test_a_level_outside_the_domain_is_dropped_and_said():
    sp = mc.levels([0.0, 40.0, 100.0], "positive")      # a recording with no events
    assert sp["levels"][0] == 0.0 and len(sp["levels"]) == 6
    assert any("not above 0" in d for d in sp["dropped"])
    sp = mc.levels([0.5, 0.95], "share")
    assert max(sp["levels"]) <= 1.0
    assert any("share over 1" in d for d in sp["dropped"])


def test_counts_are_whole_and_nan_is_ignored():
    sp = mc.levels([18, float("nan"), 77], "count")
    assert all(isinstance(x, int) for x in sp["levels"])
    assert sp["min"] == 18 and sp["max"] == 77


def test_no_span_from_one_value():
    assert mc.levels([3.0], "positive") is None
    assert mc.levels([2.0, 2.0], "positive") is None

"""The twin specification keeps its recording's total rate, names its fallbacks and knows no group."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import simulate_twins as tw  # noqa: E402

V = {k: {"measured": x} for k, x in (("participation", 0.2), ("jitter_sec", 0.1),
                                     ("rate_shape", 0.8), ("burst_shape_300s", 1.5),
                                     ("burst_shape_60s", 1.4))}
JIT = {"hwhm": {"calibration_sec": {"0.05": 0.1, "0.1": 0.2, "0.2": 0.4}, "jitter_sec": 0.12}}


def rec(**kw):
    return dict(dict(n_roi=30, L=12000, rate_hz=0.02, half_width=0.2, expected_pairs=50.0,
                     f2=1.0, f3=6.0, rate_shape=0.7), **kw)


@pytest.mark.parametrize("kind", tw.KINDS)
def test_total_rate_is_preserved_and_no_group_enters(kind):
    sp = tw.spec(rec(), kind, [12, 14, 16, 10], [100.0] * 12, [50.0], JIT, {"values": V})
    planted = sum(p * n for p, n in zip(sp["participation"], sp["n_per_level"]))
    assert sp["bg_rate_hz"] + planted / sp["duration_sec"] == pytest.approx(0.02)
    assert sp["jitter_sec"] == pytest.approx(0.1)
    assert not any("group" in k for k in sp)


def test_fallbacks_are_named():
    sp = tw.spec(rec(expected_pairs=1.0, rate_shape=None), "peak", [12, 14], [100.0], [50.0], JIT,
                 {"values": V})
    assert sp["jitter_sec"] == 0.12 and sp["gaps"] == [50.0]
    assert sp["notes"] == ["jitter: pooled", "gaps: pooled", "rate shape: pooled"]


def test_a_planted_rate_above_the_total_is_said_not_hidden():
    sp = tw.spec(rec(rate_hz=0.0001), "peak", [30] * 20, [10.0] * 12, [50.0], JIT, {"values": V})
    assert sp["bg_rate_hz"] == 0 and any("exceeds" in n for n in sp["notes"])

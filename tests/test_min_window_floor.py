"""The detector-free tools skip a window imaged for less than ``--min-minutes``.

Tony, 2026-12-26: the coordinated-events review takes windows of 13 minutes or more, where the
tools had skipped anything under 15. The edge counts: a window of exactly 780 s (20241211_127's TTX
period) is 13 minutes and is measured. Unset, both tools keep their old 15-minute floor.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import measure_coordination_rates as mcr  # noqa: E402
import measure_jitter_correlogram as mjc  # noqa: E402


class Measured(Exception):
    """Raised where the tool starts measuring: the window got past the floor."""


def fake_recording(monkeypatch, imaged_sec):
    s = SimpleNamespace(slice_id="x", streams={"fast": None}, regions=[],
                        require_dt=lambda: (_ for _ in ()).throw(Measured()))
    import bugarach.assess_folder as af
    import bugarach.imaging as im
    import bugarach.io as io
    monkeypatch.setattr(io, "load_folder", lambda folder: [s])
    monkeypatch.setattr(im, "for_measurement", lambda s, pad_sec: (s, "spliced"))
    monkeypatch.setattr(im, "imaged_seconds", lambda sp, lo, hi: imaged_sec)
    monkeypatch.setattr(af, "measurement_window", lambda s, which, label=None: ((0.0, 1.0), ""))


def jitter(min_sec):
    return mjc._real(("f", 0, "fast", "treat1", None) + (() if min_sec is None else (min_sec,)))


def rates(min_sec):
    return mcr._real(("f", 0, 1, "treat1", None) + (() if min_sec is None else (min_sec,)))


@pytest.mark.parametrize("tool", [jitter, rates])
@pytest.mark.parametrize("imaged, floor, measured", [
    (780.0, 780.0, True),       # exactly 13 minutes is in
    (779.9, 780.0, False),
    (896.3, 780.0, True),       # 20250912_227's senktide period, out at 15 and in at 13
    (896.3, None, False),       # unset: the old 15-minute floor
    (900.0, None, True),
])
def test_the_floor_is_the_one_asked_for(monkeypatch, tool, imaged, floor, measured):
    fake_recording(monkeypatch, imaged)
    if measured:
        with pytest.raises(Measured):
            tool(floor)
    else:
        assert tool(floor) is None

"""Twins (ADR 2026-11-24-1063, decision 2): the rules that are built in rather than reviewed.

Each test is one of the checks the history review of 2026-12-08 asked to be in the builder from
the start (``docs/process_checks.md``): one export per twin set, no group anywhere, combined
blind to the stream an onset came from, a named participation instrument, and a twin that makes
what its entry asks for.
"""
from __future__ import annotations

import inspect

import pytest

from bugarach import twins

from bugarach.simulate import MEASURED_WIDTH_QUANTILE_LEVELS as LEVELS  # noqa: E402
POOLED = {"bg_rate_shape": 1.5, "bg_burst_shape_300s": 2.0, "bg_burst_shape_60s": 1.4,
          "jitter_sec": 0.12, "participation": 0.25, "gaps_sec": [30.0, 60.0, 90.0, 200.0],
          "width_quantiles": [0.5] * len(LEVELS)}


def row(**over):
    r = {"slice_id": "20260101_1", "group": "DI", "stream": "fast", "rois": "30",
         "background_per_min": "0.6", "bg_rate_shape": "2.0", "bg_burst_shape_300s": "3.0",
         "bg_burst_shape_60s": "1.2", "events_per_hour": "20", "median_gap_sec": "60",
         "participation_clustering": "0.2", "participation_peaks": "0.3", "jitter_sec": "0.1",
         "width_median_sec": "0.6"}
    r.update(over)
    return r


def entry(r=None, **kw):
    args = dict(stream="fast", instrument="peaks", dur_sec=1200.0, widths=[0.5, 0.6, 0.7] * 50,
                gaps=[40.0, 80.0, 120.0], pooled=POOLED, bench_participation=(0.30, 0.20, 0.10),
                burst_bins=(300.0, 60.0), width_levels=LEVELS)
    args.update(kw)
    return twins.twin_entry(r or row(), **args)


def test_a_twin_takes_its_own_recordings_values():
    e = entry()
    p = e["params"]
    assert p["n_roi"] == 30
    assert p["bg_rate_hz"] == pytest.approx(0.01)
    assert p["bg_rate_shape"] == 2.0 and p["bg_burst_shape"] == (3.0, 1.2)
    assert p["participation"][1] == pytest.approx(0.3)          # peaks, the instrument named
    assert p["participation"] == pytest.approx((0.45, 0.3, 0.15))
    assert p["jitter_sec"] == 0.1
    assert sum(p["n_per_level"]) == round(20 * 1200 / 3600)
    assert e["gap_pool"] == "own" and e["pooled"] == {}


def test_nothing_in_a_twin_names_a_group():
    e = entry()
    assert twins.no_group_anywhere(e) == []
    assert twins.no_group_anywhere({"a": [{"group_id": 1}]}) == ["/a[0]/group_id"]


def test_the_generator_and_maker_read_no_group_and_no_source_stream():
    src = inspect.getsource(twins.twin_entry) + inspect.getsource(twins.make_twin)
    code = "\n".join(line for line in src.splitlines()
                     if not line.strip().startswith(("#", '"', "'")))
    assert "source_stream" not in code
    assert '["group' not in code and "'group" not in code and '"group"' not in code


def test_a_combined_twin_is_built_from_combined_rows_only():
    with pytest.raises(ValueError, match="combined twin is built from combined rows only"):
        entry(row(stream="fast"), stream="combined")


def test_the_participation_instrument_must_be_named():
    with pytest.raises(ValueError, match="instrument"):
        entry(instrument="median")


def test_inputs_from_two_exports_are_refused():
    assert twins.check_same_dataset(a="x", b={"dataset": {"name": "x"}}) == "x"
    with pytest.raises(ValueError, match="different exports"):
        twins.check_same_dataset(a="x_thr4x", b={"dataset": {"name": "x_thr3x"}})
    with pytest.raises(ValueError, match="different exports"):
        twins.check_same_dataset(a="x", b={})


def test_what_cannot_be_measured_takes_the_pooled_value_and_says_so():
    e = entry(row(bg_rate_shape="", jitter_sec="nan", participation_peaks=""), gaps=[50.0],
              widths=[0.5])
    p = e["params"]
    assert p["bg_rate_shape"] == 1.5 and p["jitter_sec"] == 0.12
    assert p["participation"][1] == pytest.approx(0.25)
    assert set(e["pooled"]) == {"bg_rate_shape", "jitter_sec", "participation_peaks",
                                "gaps_sec", "width_quantiles"}
    assert e["gap_pool"] == "pooled"


def test_a_recording_with_no_coordinated_event_gets_a_silent_twin():
    e = entry(row(events_per_hour="0"), gaps=[])
    assert sum(e["params"]["n_per_level"]) == 0
    assert "gaps_sec" not in e["pooled"]                        # no event, so no gap is drawn
    s, gt = twins.make_twin(e, seed=3)
    assert len(gt.events) == 0
    assert len(s.streams[next(iter(s.streams))].locs) == 30


def test_a_twin_makes_what_its_entry_asks_for_and_repeats_by_seed():
    e = entry()
    s1, g1 = twins.make_twin(e, seed=7)
    s2, g2 = twins.make_twin(e, seed=7)
    s3, _ = twins.make_twin(e, seed=8)
    trains = lambda s: [list(t) for t in s.streams[next(iter(s.streams))].locs]  # noqa: E731
    assert len(g1.events) == sum(e["params"]["n_per_level"])
    assert len(trains(s1)) == 30
    assert trains(s1) == trains(s2)
    assert trains(s1) != trains(s3)


def test_a_single_bin_stream_keeps_one_burst_shape():
    e = entry(row(stream="slow"), stream="slow", burst_bins=(300.0,),
              bench_participation=(0.63, 0.375, 0.21))
    assert e["params"]["bg_burst_shape"] == 3.0 and e["params"]["bg_burst_bin_sec"] == 300.0
    twins.make_twin(e, seed=1)


# ---------------------------------------------------------------- the round trip (decision 3)

def _round_trip():
    import importlib.util
    from pathlib import Path

    p = Path(__file__).resolve().parents[1] / "tools" / "round_trip_twins.py"
    spec = importlib.util.spec_from_file_location("round_trip_twins", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_planted_width_is_the_tables_median_not_its_first_entry():
    rt = _round_trip()
    e = entry()
    q = list(e["params"]["width_quantiles"])
    q[list(LEVELS).index(50.0)] = 0.9            # levels are percent: the median is at 50
    e["params"]["width_quantiles"] = q
    s, gt = twins.make_twin(e, seed=1)
    assert rt.planted(e, gt, 1200.0)["width_median_sec"] == pytest.approx(0.9)


def test_the_gate_passes_within_ten_percent_at_the_median_and_says_when_it_cannot_judge():
    rt = _round_trip()
    rows = [dict(feature="jitter_sec", ratio=r) for r in (0.5, 0.95, 1.05, 1.08, 3.0)]
    rows += [dict(feature="events_per_hour", ratio=r) for r in (0.6, 0.7, 0.8)]
    rows += [dict(feature="median_gap_sec", ratio=float("nan"))]
    g = rt.gate(rows)
    assert g["jitter_sec"]["pass"] is True and g["jitter_sec"]["median_ratio"] == 1.05
    assert g["events_per_hour"]["pass"] is False
    assert g["median_gap_sec"]["pass"] is None and g["median_gap_sec"]["n"] == 0

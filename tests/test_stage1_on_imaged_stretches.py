"""Stage-1 measuring tools on a recording imaged in stretches (blanked windows are gaps).

Each tool splices the recording through ``bugarach.imaging.for_measurement``, divides by imaged
time, and never counts an interval across a gap (ADR 2026-12-06-da74). Synthetic folders only.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import pytest

from bugarach import imaging

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

SID = "rec"
BASELINE = (0.0, 1300.0)
#: one blanked window, 600-630 s, inside the baseline: 1,270 s imaged
STRETCHES = [(0.0, 600.0), (630.0, 1300.0)]
IMAGED = 1270.0


def _folder(tmp_path, gapped=True, n_roi=20, seed=3):
    rng = np.random.default_rng(seed)
    rows = []
    for r in range(n_roi):
        for a, b in STRETCHES:
            for t in np.sort(rng.uniform(a, b - 1.0, rng.poisson(0.02 * (b - a)))):
                rows.append([r, "fast", f"{t:.1f}"])
    # shared moments either side of the blanked window: 1 s before it and 1 s after it
    for r in range(10):
        rows += [[r, "fast", "598.5"], [r, "fast", "630.5"]]
    with (tmp_path / f"{SID}.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["roi", "stream", "time_sec"])
        w.writerows(rows)
    with (tmp_path / "slices.csv").open("w", newline="") as fh:
        csv.writer(fh).writerows([["slice_id", "frame_interval_sec"], [SID, "0.1"]])
    with (tmp_path / "regions.csv").open("w", newline="") as fh:
        csv.writer(fh).writerows([["slice_id", "region_idx", "label", "start_sec", "end_sec"],
                                  [SID, 1, "baseline", *BASELINE]])
    if gapped:
        with (tmp_path / "imaging.csv").open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["slice_id", "stretch_idx", "start_sec", "end_sec"])
            for k, (a, b) in enumerate(STRETCHES, start=1):
                w.writerow([SID, k, a, b])
    return tmp_path


def test_imaged_seconds_leaves_out_the_pads():
    sp = imaging.splice(_spliced_slice(), pad_sec=4.0)
    assert imaging.imaged_seconds(sp, 0.0, 1304.0) == pytest.approx(IMAGED)
    assert imaging.imaged_seconds(None, 0.0, 100.0) == 100.0


def _spliced_slice():
    from bugarach.io import slice_from_events

    s = slice_from_events([np.array([1.0, 700.0])], dt=0.1)
    s.imaging = STRETCHES
    return s


def test_an_interval_across_a_seam_is_flagged():
    sp = imaging.splice(_spliced_slice(), pad_sec=4.0)
    seam = float(sp.seams[0])                     # 604 s on the spliced clock
    assert imaging.crosses_seam(sp, seam - 2.0, seam + 1.0)
    assert not imaging.crosses_seam(sp, 10.0, 20.0)
    assert not imaging.crosses_seam(None, 10.0, 900.0)


def test_coordination_rates_divide_by_imaged_time(tmp_path):
    import measure_coordination_rates as m

    rec = m._real((str(_folder(tmp_path)), 0, 1))
    assert rec["fast"]["T"] == pytest.approx(IMAGED)


def test_coordination_rates_unchanged_on_a_continuous_recording(tmp_path):
    import measure_coordination_rates as m

    rec = m._real((str(_folder(tmp_path, gapped=False)), 0, 1))
    assert rec["fast"]["T"] == pytest.approx(BASELINE[1] - BASELINE[0])


def test_correlogram_reports_imaged_seconds(tmp_path):
    import measure_jitter_correlogram as mjc

    info, _, _ = mjc._real((str(_folder(tmp_path)), 0, "fast"))
    assert info["window_sec"] == pytest.approx(IMAGED)


def test_intervals_never_span_the_gap_and_report_real_times(tmp_path):
    import measure_real_intervals as mri

    out = mri.task((0, str(_folder(tmp_path)), 50, 2.0))
    (row,) = [r for r in out["rows"] if r["stream"] == "fast"]
    assert row["hours"] * 3600 == pytest.approx(IMAGED)
    times = np.array([e["time_sec"] for e in out["events"]])
    assert not ((times > 600.0) & (times < 630.0)).any()       # nothing placed in the gap
    assert ((times > 597) & (times < 601)).any() and ((times > 629) & (times < 633)).any()
    # the two moments are 32 s apart in fact and about 5 s apart spliced; that interval is
    # not one anybody observed, so it is not a gap row
    assert not any(4.0 < g["gap_sec"] < 7.0 for g in out["gaps"])


def test_bench_measure_reports_imaged_duration_and_the_real_window(tmp_path):
    import remeasure_bench as rb

    rec = rb._measure_recording((str(_folder(tmp_path)), 0, "fast", 5))
    assert rec["skipped"] is None
    assert rec["dur"] == pytest.approx(IMAGED)
    assert rec["window_real"] == pytest.approx(list(BASELINE))

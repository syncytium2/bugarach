"""The folder-to-calls route on a recording imaged in stretches.

Detection runs on the spliced clock with a pad per detector, and every call is reported
on the real clock, cut at the gaps (ADR 2026-11-14-7a3a, ADR 2026-12-06-da74: blanked time
is a gap). Synthetic recordings only.
"""

from __future__ import annotations

import numpy as np
import pytest

from bugarach import detect_folder as df
from bugarach.detectors.count import count_sliding_detect
from bugarach.emit import DetectedEvent
from bugarach.io import slice_from_events

# three stretches of 10 s, 17.5 s apart
STRETCHES = [(0.0, 10.0), (27.5, 37.5), (55.0, 65.0)]
SLIDING = {"win_sec": 2.0, "min_rois": 3, "merge_gap_sec": 3.0}


def _slice(times, imaging=STRETCHES):
    # one declared period over the whole recording, so the scored window is not the span
    # of the events themselves
    s = slice_from_events([np.asarray(t, float) for t in times], dt=0.1,
                          regions=[("baseline", 0.0, 65.0)])
    s.imaging = imaging
    return s


def _sliding(ss, ww):
    """The sliding count over the whole spliced recording, as rows. It has no null, so a
    call says exactly what the windows saw; emit has no entry for it, so rows are built here."""
    trains = [np.asarray(t, float) for t in ss.streams["events"].locs]
    lo = min(w.win_start for w in ww)
    hi = max(w.win_end for w in ww)
    det = count_sliding_detect(trains, (lo, hi), **SLIDING)
    return [DetectedEvent(slice_id=ss.slice_id, stream="events", detector="count_sliding",
                          mode="sliding", onset_sec=float(o), width_sec=float(w),
                          strength=float(n), strength_unit="ROIs")
            for o, w, n in zip(det.onset_sec, det.width_sec, det.strength)]


def _calls(s):
    pad = df.seam_pad_sec("count_sliding", SLIDING)
    events = df.on_imaged_stretches(s, pad, _sliding)
    return sorted((round(e.onset_sec, 3), round(e.width_sec, 3)) for e in events)


def test_three_rois_either_side_of_a_seam_are_not_one_event():
    # 9.5 and 9.9 end stretch 1, 27.6 starts stretch 2: 0.2 s apart once spliced with no pad,
    # 18.1 s apart in fact. A 2 s window must not count them together.
    assert _calls(_slice([[9.5], [9.9], [27.6]])) == []


def test_a_call_inside_a_later_stretch_is_reported_on_the_real_clock():
    assert _calls(_slice([[30.0], [30.3], [30.6]])) == [(30.0, 0.6)]


def test_a_call_a_run_merge_carries_across_a_seam_is_cut_at_the_gap():
    # Two bursts, one ending stretch 1 and one starting stretch 2. Spliced at the 2 s pad
    # they are 2.4 s apart, inside the 3 s merge gap, so the detector joins them. Reported,
    # the call is cut where nothing was imaged.
    calls = _calls(_slice([[9.3, 27.6], [9.5, 27.8], [9.7, 28.0]]))
    assert calls == [(9.3, 0.7), (27.5, 0.5)]


def test_the_same_recording_without_imaging_csv_runs_as_it_always_did():
    s = _slice([[30.0], [30.3], [30.6]], imaging=None)
    assert _calls(s) == [(30.0, 0.6)]


def test_the_detector_sees_only_imaged_time():
    seen = {}

    def run(ss, ww):
        seen["imaging"] = ss.imaging
        seen["last"] = max(float(np.max(t)) for t in ss.streams["events"].locs)
        return []

    df.on_imaged_stretches(_slice([[1.0], [64.0]]), 2.0, run)
    assert seen["imaging"] is None
    # 64.0 is 9 s into stretch 3: spliced, 10 + 2 + 10 + 2 + 9 = 33
    assert seen["last"] == pytest.approx(33.0)


@pytest.mark.parametrize("name", ["rate", "coact", "sync", "loco", "sce"])
def test_through_the_route_every_call_lies_in_imaged_time(name):
    # 12 ROIs of background in each stretch, with a 10-ROI burst in each stretch and one
    # at the very end of stretch 1, against the seam.
    rng = np.random.default_rng(7)
    trains = []
    for i in range(12):
        t = np.concatenate([rng.uniform(a, b - 0.5, 4) for a, b in STRETCHES])
        burst = [5.0, 9.6, 31.0, 60.0] if i < 10 else []
        trains.append(np.sort(np.concatenate([t, np.asarray(burst) + 0.03 * i])))
    s = _slice(trains)
    events, windows = df.detect_slice(s, detectors=(name,))
    if name in ("rate", "sync", "loco"):      # the three that call on this small recording
        assert events
    for e in events:
        end = e.onset_sec + (e.width_sec or 0.0)
        assert any(a - 1e-6 <= e.onset_sec and end <= b + 1e-6 for a, b in STRETCHES), \
            (name, e.onset_sec, e.width_sec)
    # the scored windows are reported on the real clock
    assert [(w.win_start, w.win_end) for w in windows] == [(0.0, 65.0)]


def test_each_detector_has_a_stated_pad_and_an_unknown_one_is_refused():
    assert df.seam_pad_sec("coact", {"int_win_sec": 2.0, "context_win_sec": 60.0}) == 2.0
    assert df.seam_pad_sec("sync", {"tau_max": 0.25, "max_gap": 0.5}) == 0.5
    assert df.seam_pad_sec("sce", {"bin_width_sec": 10.0}) == 10.0
    assert df.seam_pad_sec("cicada", {"n_surrogates": 100}) == 0.0
    assert set(df.AVAILABLE) <= set(df.SEAM_WINDOW_KEYS)
    with pytest.raises(ValueError, match="no stated coincidence window"):
        df.seam_pad_sec("brand_new", {})

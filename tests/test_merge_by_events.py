"""The event-based merge: two events with more than ``merge_gap_sec`` of silence between them
are two calls (Tony, 2026-12-22, first row of the TTX DI fast page: two columns 1.4 s apart
drawn as one call). The onsets are that call's, ROI numbers kept."""
import numpy as np
import pytest

from bugarach.detectors.coact import coact_detect
from bugarach.detectors.count import count_sliding_detect

# 20240930_65 fast, 1502.8 s: five ROIs, 1.4 s of silence, six ROIs (four of them again).
COLUMN_1 = {3: 1502.8, 5: 1502.8, 7: 1502.8, 10: 1502.8, 56: 1502.8}
COLUMN_2 = {3: 1504.2, 5: 1504.4, 30: 1504.4, 56: 1504.4, 10: 1504.5, 17: 1504.6}


def _trains(*columns, n=61):
    out = [[] for _ in range(n)]
    for col in columns:
        for roi, t in col.items():
            out[roi].append(t)
    return [np.array(sorted(v), float) for v in out]


def _count(trains, merge_from):
    return count_sliding_detect(trains, (1490.0, 1520.0), win_sec=1.0, min_rois=4,
                                merge_gap_sec=1.0, merge_from=merge_from)


def test_window_merge_joins_the_two_columns_which_is_the_defect():
    d = _count(_trains(COLUMN_1, COLUMN_2), "window")
    assert d.onset_sec.size == 1


def test_event_merge_splits_them_at_the_silence():
    d = _count(_trains(COLUMN_1, COLUMN_2), "events")
    assert d.onset_sec.size == 2
    assert d.onset_sec[0] == pytest.approx(1502.8)
    assert d.width_sec[0] == pytest.approx(0.0)
    assert d.onset_sec[1] == pytest.approx(1504.2)
    assert d.width_sec[1] == pytest.approx(0.4)


def test_event_merge_still_joins_a_ragged_event_whose_gaps_are_short():
    # 0.6 s of silence inside one event (as at 2139.6 s on the same row): one call.
    a = {1: 1500.0, 2: 1500.1, 3: 1500.2, 4: 1500.3}
    b = {5: 1500.9, 6: 1501.0, 7: 1501.0, 8: 1501.1}
    d = _count(_trains(a, b), "events")
    assert d.onset_sec.size == 1


def test_coact_takes_the_same_merge():
    tr = _trains(COLUMN_1, COLUMN_2)
    kw = dict(int_win_sec=1.0, context_win_sec=60.0, min_rois=4, alpha=1.0,
              merge_gap_sec=1.0, window_mode="sliding")
    assert coact_detect(tr, (1490.0, 1520.0), merge_from="window", **kw).onset_sec.size == 1
    assert coact_detect(tr, (1490.0, 1520.0), merge_from="events", **kw).onset_sec.size == 2


def test_unknown_merge_is_refused():
    with pytest.raises(ValueError):
        _count(_trains(COLUMN_1), "edges")

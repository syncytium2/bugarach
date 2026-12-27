"""The window a characterization tool measures: baseline, or the first or second treatment.

``assess_folder.measurement_window`` lets the baseline tools (background, shoulder, jitter) run on
treat1 / treat2 (Tony, 2026-12-22). Baseline must stay exactly ``generation_window``; treatments
are the non-baseline regions in the order they start, with the producer's analysis window winning.
"""
from types import SimpleNamespace

import pytest

from bugarach.assess_folder import generation_window, measurement_window


def region(name, start, end, analysis=None):
    return SimpleNamespace(name=name, start_sec=start, end_sec=end,
                           has_analysis_window=analysis is not None,
                           analysis_start_sec=analysis[0] if analysis else None,
                           analysis_end_sec=analysis[1] if analysis else None)


def recording(*regions):
    return SimpleNamespace(regions=list(regions))


# Listed out of order on purpose: treatments are ordered by start, not by listing.
S = recording(region("GZ", 2700, 3900, (2760, 3900)), region("baseline", 0, 1200),
              region("APV+CNQX", 1200, 2700, (1500, 2700)))


def test_baseline_is_exactly_the_generation_window():
    assert measurement_window(S, "baseline") == generation_window(S)
    assert measurement_window(S) == generation_window(S)


def test_treatments_are_ordered_by_start_and_take_the_analysis_window():
    w1, why1 = measurement_window(S, "treat1")
    w2, why2 = measurement_window(S, "treat2")
    assert w1 == (1500.0, 2700.0) and "APV+CNQX" in why1
    assert w2 == (2760.0, 3900.0) and "GZ" in why2


def test_a_treatment_without_an_analysis_window_is_its_whole_period():
    w, why = measurement_window(recording(region("baseline", 0, 1200), region("TTX", 1200, 2400)),
                                "treat1")
    assert w == (1200, 2400) and "whole period" in why


def test_a_missing_treatment_is_none_not_another_window():
    w, why = measurement_window(recording(region("baseline", 0, 1200), region("TTX", 1200, 2400)),
                                "treat2")
    assert w is None and "no treat2" in why


def test_a_label_keeps_only_the_recordings_whose_treatment_is_that_drug():
    # senk/TTX: treat1 is senktide in some recordings and TTX in the rest (2026-12-23)
    ttx = recording(region("baseline", 0, 1200), region("TTX", 1200, 2400))
    senk = recording(region("baseline", 0, 1200), region("senktide", 1200, 2400))
    assert measurement_window(ttx, "treat1", "ttx")[0] == (1200, 2400)    # case ignored
    w, why = measurement_window(senk, "treat1", "TTX")
    assert w is None and "senktide" in why and "TTX" in why
    assert measurement_window(ttx, "baseline", "TTX") == generation_window(ttx)
    w, why = measurement_window(senk, "baseline", "TTX")
    assert w is None and "senktide" in why


def test_excess_of_an_empty_pool_is_nan_not_a_crash():
    from measure_jitter_correlogram import excess
    import numpy as np
    assert np.isnan(excess(0.0, 0.0))


@pytest.mark.parametrize("bad",["treat0", "treatment", "treat", "after"])
def test_an_unknown_window_is_refused(bad):
    with pytest.raises(ValueError):
        measurement_window(S, bad)

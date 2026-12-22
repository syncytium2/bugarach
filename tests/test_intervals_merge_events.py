"""Stage 1's events, merged across silence (ADR 2026-12-22-7242): the two events Tony found on
the first TTX DI fast row (1.4 s of silence) are two events at a 1 s window and 0.7 s gap, and one
under the 2 s peak-to-peak rule that ran before."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import measure_real_intervals as mri  # noqa: E402
from bugarach import event_floor as ef  # noqa: E402

DT = 0.1
# frames relative to 1500 s: column 1 at 1502.8 s, column 2 at 1504.2-1504.6 s
COL1 = {3: 28, 5: 28, 7: 28, 10: 28, 56: 28}
COL2 = {3: 42, 5: 44, 30: 44, 56: 44, 10: 45, 17: 46}


def frames():
    out = [[] for _ in range(61)]
    for col in (COL1, COL2):
        for r, f in col.items():
            out[r].append(f)
    return [np.unique(np.asarray(v, np.int64)) for v in out]


def test_the_old_rule_makes_them_one_event():
    fr = frames()
    wf = 20
    e = mri.events_of(ef.coactive_counts(fr, 300, wf), 4, DT, wf, 1500.0)
    assert len(e) == 1


def test_silence_merge_at_one_second_makes_them_two():
    fr = frames()
    wf = 10
    e = mri.events_of(ef.coactive_counts(fr, 300, wf), 4, DT, wf, 1500.0, merge_sec=0.7,
                      frames=fr)
    assert len(e) == 2


def test_a_short_silence_still_merges():
    fr = frames()
    wf = 10
    e = mri.events_of(ef.coactive_counts(fr, 300, wf), 4, DT, wf, 1500.0, merge_sec=1.5,
                      frames=fr)
    assert len(e) == 1

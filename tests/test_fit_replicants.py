"""tools/fit_replicants.py: a fit on a simulated recording, its replicant files, and fe4f's
failure reasons."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import fit_replicants as fr  # noqa: E402
import make_ground_truth_twins as gt  # noqa: E402
import make_participation_grid as pg  # noqa: E402


def _rec(trains, L, T, N):
    q, e, found = pg.participation(trains, L)
    return dict(slice="sim", stream="fast", N=N, T=T, L=L, trains=trains, q=q, e=e,
                found=found)


def _drift(rec):
    n = rec["L"]
    flat = np.ones(n)
    return dict(T_img=rec["T"], L=rec["L"], gaps=[], prof=flat, prof_test=flat)


def _run(rec, out, monkeypatch, tested=False):
    # a flat 5 min profile: the test is about the files, not the profile
    monkeypatch.setattr(fr.art, "profiles",
                        lambda d: (d["L"], dict(flat=np.ones(d["L"]), p5=np.ones(d["L"]))))
    return fr.task(("sim-role", rec, _drift(rec), 2, str(out), "sim-role", "test", tested))


def test_a_simulated_recording_fits_and_writes_three_constructions(tmp_path, monkeypatch):
    tr, L, _ = gt.simulate(dict(bg=0.5, q=0.5, e=1.0, sigma=0.1), 30, 600.0, None, seed=7)
    row, hist, names = _run(_rec(tr, L, 600.0, 30), tmp_path, monkeypatch)
    assert row["failure"] == ""
    assert len(hist) == gt.ITERATIONS + 1
    assert row["converged"] == all(abs(row[f"ratio_{m}"] - 1) <= fr.TOLERANCE
                                   for m, _ in fr.MEASURES)
    assert names == [fr.FLAT, fr.NULL, fr.NULL_RATE]
    flat = json.loads((tmp_path / "sim_fast_fitted-flat_seed02.json").read_text())
    assert flat["n_rois"] == 30 and flat["seed"] == 2 and flat["planted"]
    assert all(len(e["rois"]) == len(e["onsets_s"]) for e in flat["planted"])
    null = json.loads((tmp_path / "sim_fast_fitted-null_seed02.json").read_text())
    assert null["planted"] == [] and null["n_rois"] == 30


def test_an_unreadable_recording_is_not_fitted_but_gets_its_nulls(tmp_path, monkeypatch):
    rng = np.random.RandomState(3)
    L = 6000
    tr = [np.unique(rng.randint(0, L, 40)) for _ in range(20)]
    row, hist, names = _run(_rec(tr, L, L * 0.1, 20), tmp_path, monkeypatch)
    assert row["failure"].startswith("real: ")
    assert row["off"] == "not fitted" and hist == [] and "would_plant_e" in row
    assert names == [fr.NULL, fr.NULL_RATE]


def test_under_three_rois_is_named():
    assert fr.real_failure(dict(N=2, found=False, q=0)) == "real: under 3 ROIs"


def test_a_replicant_that_loses_its_peak_is_named_and_not_converged(tmp_path, monkeypatch):
    real_measure = gt.measure
    calls = []

    def measure(trains, L, T=None, tested=False):
        m = real_measure(trains, L, T, tested=tested)
        calls.append(T)
        if T is None:              # the replicant's measures; the recording's carry T
            m["w"] = float("nan")
        return m

    monkeypatch.setattr(gt, "measure", measure)
    tr, L, _ = gt.simulate(dict(bg=0.5, q=0.5, e=1.0, sigma=0.1), 30, 600.0, None, seed=7)
    row, hist, _ = _run(_rec(tr, L, 600.0, 30), tmp_path, monkeypatch)
    assert any(t is None for t in calls)
    assert "replicant: no half-width" in row["failure"]
    assert row["converged"] is False
    flat = json.loads((tmp_path / "sim_fast_fitted-flat_seed02.json").read_text())
    assert flat["settings"]["failure"] == row["failure"]


def test_the_tested_fit_measures_recording_and_every_replicant_with_the_peak_test(
        tmp_path, monkeypatch):
    import measure_jitter_correlogram as mjc
    calls = []
    real_tested = mjc.hwhm_tested

    def tested(trains, L, **kw):
        calls.append(L)
        return real_tested(trains, L, **kw)

    monkeypatch.setattr(mjc, "hwhm_tested", tested)
    tr, L, _ = gt.simulate(dict(bg=0.5, q=0.5, e=1.0, sigma=0.1), 30, 600.0, None, seed=7)
    row, hist, _ = _run(_rec(tr, L, 600.0, 30), tmp_path, monkeypatch, tested=True)
    # the recording in task, again in fit, then the twin once per iteration and once at the end
    assert len(calls) == 2 + gt.ITERATIONS + 1
    flat = json.loads((tmp_path / "sim_fast_fitted-flat_seed02.json").read_text())
    assert flat["settings"]["half_width"] == "measure_jitter_correlogram.hwhm_tested"


def test_replicant_failure_joins_every_reason():
    assert fr.replicant_failure(dict(found=True, w=0.2)) == ""
    assert fr.replicant_failure(dict(found=False, w=float("nan"))) == (
        "replicant: no fixed-k solution; replicant: no half-width")

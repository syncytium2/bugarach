"""Detection at shipped settings is refused (ADR 2026-12-01-c7e4)."""
from pathlib import Path

import pytest

from bugarach.detect_folder import STALE_ENV, STALE_SETTINGS, StaleSettings, detect_folder


def _folder(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    (d / "slices.csv").write_text("slice_id,frame_interval_sec\ns1,0.1\n")
    (d / "s1.csv").write_text("roi,time_sec\n1,1.0\n2,1.1\n3,1.0\n")
    return d


@pytest.mark.parametrize("value", [None, "", "  "])
def test_shipped_settings_are_refused_and_nothing_is_written(tmp_path, monkeypatch, value):
    monkeypatch.delenv(STALE_ENV, raising=False)
    if value is not None:
        monkeypatch.setenv(STALE_ENV, value)
    with pytest.raises(StaleSettings):
        detect_folder(_folder(tmp_path), out_dir=tmp_path / "out", detectors=("rate",))
    assert not (tmp_path / "out").exists()


def test_a_reason_allows_it_and_is_echoed(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv(STALE_ENV, "reproducing the old table")
    detect_folder(_folder(tmp_path), out_dir=tmp_path / "out", detectors=("rate",))
    err = capsys.readouterr().err
    assert STALE_SETTINGS in err and "reproducing the old table" in err


def test_a_settings_file_needs_no_reason(tmp_path, monkeypatch):
    d = _folder(tmp_path)
    detect_folder(d, out_dir=tmp_path / "out", detectors=("rate",))
    monkeypatch.delenv(STALE_ENV, raising=False)
    detect_folder(d, out_dir=tmp_path / "out2", detectors=("rate",),
                  settings=tmp_path / "out" / "detector_settings.csv")


def test_the_notice_names_a_record_that_exists():
    name = STALE_SETTINGS.split("(")[1].rstrip(")")
    assert (Path(__file__).resolve().parents[1] / name).is_file()

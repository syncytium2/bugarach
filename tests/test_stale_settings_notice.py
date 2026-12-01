"""A run at shipped settings says they are stale (Tony, 2026-12-01)."""
from bugarach.detect_folder import STALE_SETTINGS, detect_folder


def _folder(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    (d / "slices.csv").write_text("slice_id,frame_interval_sec\ns1,0.1\n")
    (d / "s1.csv").write_text("roi,time_sec\n1,1.0\n2,1.1\n3,1.0\n")
    return d


def test_shipped_settings_are_called_stale(tmp_path, capsys):
    detect_folder(_folder(tmp_path), out_dir=tmp_path / "out", detectors=("rate",))
    assert STALE_SETTINGS in capsys.readouterr().err


def test_the_notice_names_a_record_that_exists():
    from pathlib import Path
    name = STALE_SETTINGS.split("(")[1].rstrip(")")
    assert (Path(__file__).resolve().parents[1] / name).is_file()


def test_a_settings_file_silences_it(tmp_path, capsys):
    d = _folder(tmp_path)
    detect_folder(d, out_dir=tmp_path / "out", detectors=("rate",))
    capsys.readouterr()
    detect_folder(d, out_dir=tmp_path / "out2", detectors=("rate",),
                  settings=tmp_path / "out" / "detector_settings.csv")
    assert STALE_SETTINGS not in capsys.readouterr().err

#!/usr/bin/env python3
"""ADR 2026-12-18-56bd's two floor designs on every analysis window of a real export folder.

    python tools/detect_floor_designs.py --role senk-ttx_final_20261215 --calibration <json> \
        --af-calibration <json> --out <run>

``--role`` is a table of ``current_export.toml``; without it, the default dataset is read.

Each window is cut out first and analysed alone (``detect_folder.folder_analysis_windows``, the
windows every other detection tool uses), so no onset outside it can change a threshold.

* **B** (``count_local · design B``): ``count_sliding_detect`` with the local-rate threshold: 1 s count window,
  the stream's merge gap measured as silence between events (``merge_gap``, ADR 2026-12-22-7242), rates from ±20 s, the two-pass guard, at the percentile ``--calibration`` chose.
* **A** (``coact · design A``): CoactDetect's count and local test at the stream's tuned α, with the window's
  own floor inside it, measured at the same 1 s count window under the rigid ±20 s null, at the
  chance rate ``--af-calibration`` chose (the sweep's ``Af_own_rigid20_tuned``).

Both calibrations were made on twins of one cohort; the tool refuses a calibration whose dataset
stamp is another folder's.

**Chance, measured on the window itself.** ``--shuffles`` copies of each window have every ROI's
train shifted by its own offset, uniform in ±20 s and wrapped at the window's ends. That breaks
the timing between ROIs and keeps each ROI's count and its rate over longer times, so calls on the
copies are calls chance makes there. Coordination slower than about 20 s survives the shift.

Writes ``calls.csv`` and ``windows.csv`` in ``detect_with_floors``' columns, so
``make_group_raster_summary.py --calls`` draws them, and ``results.json``. In ``calls.csv``,
``own_floor`` is the threshold the call had to reach: for A the window's floor, for B the local
threshold at the call's largest count. ``baseline_floor`` is empty: neither design uses it.
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import subprocess
import sys
import time
import zlib
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import detect_with_floors as dwf  # noqa: E402

WIN_SEC, LOCAL_SEC, SHIFT_SEC = 1.0, 20.0, 20.0
# Both designs join two runs only across at most the stream's gap of silence between events
# (ADR 2026-12-22-7242: fast 0.7 s, slow 1.2 s, combined 1.5 s), not 1 s after the count window
# closes, which let two events 1.4 s apart become one call (Tony, 2026-12-22, first row of the
# TTX DI fast page; sliding.merge_runs_by_events).
MERGE_FROM = "events"


def merge_gap(stream: str) -> float:
    from bugarach.detectors.sliding import MERGE_GAP_SEC

    return MERGE_GAP_SEC[stream]
B_CONFIG, A_CONFIG = "w20_twopass", "Af_own_rigid20_tuned"
A_KEY, B_KEY = "coact · design A", "count_local · design B"   # lane names on a raster page
DRAWS = 1000


def detect_b(ev, lo, hi, pctile, gap):
    """Design B on one window: the detector itself, as ``bugarach`` ships it."""
    from bugarach.detectors.count import count_sliding_detect

    return count_sliding_detect(ev, (lo, hi), win_sec=WIN_SEC, merge_gap_sec=gap,
                                local_rate_sec=LOCAL_SEC, local_pctile=pctile,
                                local_two_pass=True, merge_from=MERGE_FROM)


def a_floor(ev, lo, hi, dt, key, per_hour):
    """Design A's floor for one window, or None where the window is too short for the null."""
    from bugarach import event_floor as ef

    kind, sec = ef.NULLS["rigid20"]
    n_frames = int(round((hi - lo) / dt))
    try:
        runs, _, hours, _, _, _ = ef.null_curve(dwf.frames_in(ev, lo, dt), n_frames, dt, key=key,
                                                draws=DRAWS, window_sec=WIN_SEC, j_sec=sec,
                                                kind=kind)
    except ValueError:
        return None
    return max(ef.MINIMUM_ROIS, ef.floor_of(runs.sum(axis=0) / (DRAWS * hours), per_hour))


def detect_a(ev, lo, hi, floor, prm, gap):
    """Design A on one window: CoactDetect, sliding, with the floor as its ``min_rois``."""
    from bugarach.detectors.coact import coact_detect

    return coact_detect(ev, (lo, hi), int_win_sec=WIN_SEC,
                        context_win_sec=float(prm["context_win_sec"]), min_rois=int(floor),
                        alpha=float(prm["alpha"]), merge_gap_sec=gap,
                        guard_sec=float(prm.get("guard_sec", 0.0)),
                        guard_norm=prm.get("guard_norm", "compact"), window_mode="sliding",
                        merge_from=MERGE_FROM)


def shifted(ev, lo, hi, rng, shift=SHIFT_SEC):
    """Every ROI's train moved by its own offset in ±``shift`` s, wrapped in the window."""
    return [np.sort(lo + np.mod(t - lo + rng.uniform(-shift, shift), hi - lo))
            for t in ev]


def peak_threshold(det, onset, width):
    """B's threshold at the largest count inside a call."""
    t, S, K = det.ctr, det.obs, det.signal.ref
    inside = np.flatnonzero((t >= onset) & (t <= onset + width + WIN_SEC) & (S >= K))
    return int(K[inside[np.argmax(S[inside])]]) if inside.size else None


_SLICES: dict = {}


def task(args):
    folder, i, sname, pct, per_hour, prm, shuffles, shift = args
    from bugarach.detect_folder import _region_index, folder_analysis_windows
    from bugarach.detectors._shared import clip_sorted
    from bugarach.detectors.rate import stream_trains
    from bugarach.io import load_folder

    if folder not in _SLICES:
        _SLICES[folder] = load_folder(Path(folder))
    s0 = _SLICES[folder][i]
    meta = getattr(s0, "meta", {}) or {}
    head = dict(slice_id=s0.slice_id, group=str(meta.get("group_id") or "").strip() or None,
                mouse=str(meta.get("subject_id") or s0.slice_id), stream=sname)
    try:
        s, windows = folder_analysis_windows(s0)
        dt = s.require_dt()
        gap = merge_gap(sname)
        calls, rows = [], []
        for w in windows:
            lo, hi = float(w.win_start), float(w.win_end)
            if hi <= lo or sname not in s.streams:
                continue
            idx, label = _region_index(w), (w.label or "").strip() or None
            hours = (hi - lo) / 3600.0
            ev = clip_sorted(stream_trains(s.streams[sname], (lo, hi)), lo, hi)
            key = ("detect-floor-designs", s.slice_id, sname, idx)
            floor = a_floor(ev, lo, hi, dt, key, per_hour)
            rng = np.random.default_rng(zlib.crc32("|".join(map(str, key)).encode()))
            null = {A_KEY: [], B_KEY: []}
            for _ in range(shuffles):
                sh = shifted(ev, lo, hi, rng, shift)
                null[B_KEY].append(detect_b(sh, lo, hi, pct, gap).n_events)
                if floor is not None:
                    null[A_KEY].append(detect_a(sh, lo, hi, floor, prm, gap).n_events)
            common = dict(head, region_idx=idx, label=label,
                          window_kind="baseline" if dwf.is_baseline(label) else "treatment",
                          win_start=lo, win_end=hi, hours=hours, n_roi=len(ev),
                          variant="own_floor", **dwf.denominators(s, ev, lo, hi))
            for det_name in (A_KEY, B_KEY):
                if det_name == A_KEY and floor is None:
                    rows.append(dict(common, detector=det_name))
                    continue
                det = detect_a(ev, lo, hi, floor, prm, gap) if det_name == A_KEY else \
                    detect_b(ev, lo, hi, pct, gap)
                ks = []
                for a_, b_ in zip(det.onset_sec, det.width_sec):
                    k = floor if det_name == A_KEY else peak_threshold(det, a_, b_)
                    ks.append(k)
                    calls.append(dict(common, detector=det_name, onset_sec=float(a_),
                                      width_sec=float(b_), own_floor=k,
                                      participants=dwf.participants(ev, a_, b_)))
                sh = null[det_name]
                kk = [k for k in ks if k is not None]
                rows.append(dict(common, detector=det_name, n_calls=len(ks),
                                 calls_per_hour=len(ks) / hours,
                                 shuffled_calls_per_hour=float(np.mean(sh)) / hours if sh else None,
                                 own_floor=floor if det_name == A_KEY else
                                 (float(np.median(kk)) if kk else None),
                                 threshold_min=min(kk) if kk else None,
                                 threshold_max=max(kk) if kk else None))
        return dict(ok=True, calls=calls, rows=rows)
    except Exception as ex:  # noqa: BLE001 - recorded in results.json, not hidden
        return dict(ok=False, slice_id=s0.slice_id, stream=sname, error=repr(ex))


CALL_FIELDS = ["slice_id", "group", "mouse", "region_idx", "label", "window_kind", "stream",
               "detector", "variant", "onset_sec", "width_sec", "participants", "own_floor",
               "baseline_floor"]
WINDOW_FIELDS = ["slice_id", "group", "mouse", "region_idx", "label", "window_kind", "stream",
                 "detector", "variant", "n_calls", "calls_per_hour", "shuffled_calls_per_hour",
                 "own_floor", "threshold_min", "threshold_max", "hours", "n_roi", "n_active_roi",
                 "n_events", "minutes_imaged", "win_start", "win_end"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--role", default="default")
    ap.add_argument("--calibration", type=Path, required=True, help="design B's calibration")
    ap.add_argument("--af-calibration", type=Path, required=True, help="design A's calibration")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--streams", nargs="+", default=list(dwf.STREAMS))
    ap.add_argument("--shuffles", type=int, default=20)
    ap.add_argument("--shift-sec", type=float, default=SHIFT_SEC,
                    help="how far each ROI is shifted in the copies. Calls that a 2 s shift "
                         "removes came from timing tighter than that")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--limit", type=int, default=None, help="only the first N recordings")
    a = ap.parse_args(argv)

    from bugarach import dataset
    from bugarach.io import load_folder

    folder, stamp = dataset.current(a.role), dataset.stamp(a.role)
    cal, af = (json.loads(p.read_text(encoding="utf-8"))
               for p in (a.calibration, a.af_calibration))
    for name, c in (("--calibration", cal), ("--af-calibration", af)):
        if c["dataset"]["name"] != stamp["name"]:
            ap.error(f"{name} was made on twins of {c['dataset']['name']}, not {stamp['name']}")
    settings = {st: dict(pctile=cal["chosen"][st][B_CONFIG],
                         floor_chance_per_hour=af["chosen"][st][A_CONFIG],
                         coact=af["coact"][st]) for st in a.streams}
    n = len(load_folder(folder))
    n = min(n, a.limit) if a.limit else n
    tasks = [(str(folder), i, st, settings[st]["pctile"], settings[st]["floor_chance_per_hour"],
              settings[st]["coact"], a.shuffles, a.shift_sec) for i in range(n) for st in a.streams]
    t0 = time.time()
    with mp.Pool(a.workers) as pool:
        recs = list(pool.imap(task, tasks, chunksize=1))
    failed = [r for r in recs if not r["ok"]]
    calls = [c for r in recs if r["ok"] for c in r["calls"]]
    rows = [w for r in recs if r["ok"] for w in r["rows"]]
    a.out.mkdir(parents=True, exist_ok=True)
    for name, fields, data in (("calls.csv", CALL_FIELDS, calls),
                               ("windows.csv", WINDOW_FIELDS, rows)):
        with (a.out / name).open("w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            wr.writeheader()
            wr.writerows(data)

    def git(*args):
        return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True,
                              text=True).stdout.strip()

    res = dict(tool="tools/detect_floor_designs.py", dataset=stamp, recordings=n,
               commit=git("rev-parse", "HEAD"),
               uncommitted_files=len(git("status", "--porcelain").splitlines()),
               win_sec=WIN_SEC, merge_gap_sec={s: merge_gap(s) for s in a.streams},
               merge_from=MERGE_FROM,
               local_rate_sec=LOCAL_SEC, two_pass=True,
               shift_sec=a.shift_sec, shuffles=a.shuffles, draws=DRAWS, settings=settings,
               calibration=str(a.calibration), af_calibration=str(a.af_calibration),
               calls=len(calls), failed=failed, elapsed_sec=time.time() - t0)
    (a.out / "results.json").write_text(json.dumps(res, indent=1, default=float) + "\n",
                                        encoding="utf-8")
    print(f"{n} recordings, {len(failed)} failed, {len(calls)} calls, {time.time() - t0:.0f} s; "
          f"wrote {a.out}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

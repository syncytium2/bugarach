#!/usr/bin/env python3
"""The closing check: stage 1's quantities measured again from the calls on real baseline.

    python tools/closing_check.py --role senk-ttx_final_20261215 --calls <detect run> \\
        --coverage <stage 1 coverage folder> [--out <folder>] [--figure 1]

**Why this exists.** The route ([ADR b16b](../docs/adr/2026-11-17-b16b-the-route-to-calls-has-three-human-reviews-and-a-treatment-l.md),
``docs/pipelines/stream-readiness.md``, *Owed* item 8) ends where it began. Stage 1 measured the
real baseline with its own instrument, the twins planted those values, and the detector was tuned
on the twins. If the detector's calls on the same real baseline do not give back the same values,
the loop has not closed, whatever the reviews said.

**What is measured, per recording, stream and detector,** on the baseline analysis window(s) the
detection run used, from its ``calls.csv`` and the onsets of the export folder:

* ``events_per_hour``: calls per hour of baseline;
* ``participation_peaks``: the median call's participants over the window's ROIs. A call's
  participants are the ROIs with an onset within 1 s of its span, the detection run's own rule
  (``detect_with_floors.participants``); stage 1 counted each event's peak 2 s co-activity;
* ``median_gap_sec``: the median gap between successive call onsets, within a window;
* ``background_per_min``: onsets per ROI per minute that fall in no call's span (±1 s). Stage 1
  took the mean onset rate minus the coordinated share its rate model estimated;
* ``jitter_sec``: per call, the spread of each member's first onset in
  [onset − 1 s, onset + width] (the 1 s count window trails the onset), as 1.4826 × the median
  absolute deviation, so a stray background onset does not set it; median over calls with at
  least 3 members. Stage 1 read the cross-ROI correlogram's half-width through its calibration
  curve, so this is the same quantity by another instrument: the twins plant it as the SD of
  members' onsets (``bugarach.simulate``, ``jitter_sec``). **Checked on twins** before use
  (2026-12-21, design B's calls on 15 fast, 13 slow and 16 combined senktide/TTX twins at
  seed 1): recovered ÷ planted 1.0, 1.0 and 1.1 at the median. The plain SD over the padded
  span read 1.5, 1.1 and 1.7, which is why it is not used.

The background shapes and the event widths are not coordination quantities and are not here.

**The gate**, as the twins' round trip: per stream, detector and quantity, the ratio
from-calls ÷ stage 1 for every recording where both are finite, the median of those, and ``pass``
when it lies within 10 % of 1. Beside it, the middle half of the ratios, so a pass made of
recordings far off in both directions is visible.

**Groups appear only as a column.** Nothing here compares them (ADR-0017).

Writes ``closing_check.csv`` (one row per recording, stream, detector and quantity),
``closing_check.json`` (the gate) and one figure, stage 1 against from-calls, named under the
estate scheme. Refuses a detection run or coverage record made on another folder.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

TOLERANCE = 0.10
PAD_SEC = 1.0          # detect_with_floors.PARTICIPANT_PAD_SEC, the detection run's own rule
WIN_SEC = 1.0          # both designs' count window, which trails the call's onset
MAD_TO_SD = 1.4826     # the median absolute deviation of a normal, scaled to its SD
MIN_JITTER_ROIS = 3
QUANTITIES = (("events_per_hour", "per hour"),
              ("participation_peaks", "share of ROIs"),
              ("median_gap_sec", "s"),
              ("background_per_min", "onsets per minute per ROI"),
              ("jitter_sec", "s"))
LABELS = {"events_per_hour": "coordinated events", "participation_peaks": "participation",
          "median_gap_sec": "median gap between events", "background_per_min": "background",
          "jitter_sec": "jitter"}


def in_calls(t: np.ndarray, spans) -> np.ndarray:
    """Which onsets fall inside any ``(lo, hi)`` span."""
    hit = np.zeros(t.shape, bool)
    for lo, hi in spans:
        hit |= (t >= lo) & (t <= hi)
    return hit


def from_calls(windows) -> dict:
    """The five quantities from one recording's calls in one stream.

    ``windows``: one ``(trains, lo, hi, calls)`` per baseline window, ``trains`` the ROI onset
    trains clipped to ``[lo, hi)`` and ``calls`` the ``(onset_sec, width_sec)`` pairs in it.
    """
    hours = n_calls = 0.0
    n_roi = 0
    parts, gaps, sds = [], [], []
    bg_onsets = roi_minutes = 0.0
    for trains, lo, hi, calls in windows:
        trains = [np.asarray(t, float) for t in trains]
        hours += (hi - lo) / 3600.0
        n_roi = max(n_roi, len(trains))
        calls = sorted((float(a), float(w) if np.isfinite(w) and w > 0 else 0.0)
                       for a, w in calls)
        n_calls += len(calls)
        spans = [(a - PAD_SEC, a + w + PAD_SEC) for a, w in calls]
        gaps.extend(np.diff([a for a, _ in calls]).tolist())
        for (a, w), (lo_s, hi_s) in zip(calls, spans):
            hit = [np.any((t >= lo_s) & (t <= hi_s)) for t in trains]
            parts.append(sum(hit) / len(trains) if trains else np.nan)
            # Jitter: the count window trails by WIN_SEC, so a call's members lie in
            # [onset − WIN_SEC, onset + width]. The padded span lets stray background in, and
            # the SD it gives read 1.1 to 1.7 times the planted jitter on twins.
            first = np.array([t[(t >= a - WIN_SEC) & (t <= a + w)][0] for t in trains
                              if np.any((t >= a - WIN_SEC) & (t <= a + w))])
            if first.size >= MIN_JITTER_ROIS:
                sds.append(float(MAD_TO_SD * np.median(np.abs(first - np.median(first)))))
        bg_onsets += sum(int(np.sum(~in_calls(t, spans))) for t in trains)
        roi_minutes += len(trains) * (hi - lo) / 60.0
    nan = float("nan")
    return dict(events_per_hour=n_calls / hours if hours else nan,
                participation_peaks=float(np.median(parts)) if parts else nan,
                median_gap_sec=float(np.median(gaps)) if gaps else nan,
                background_per_min=bg_onsets / roi_minutes if roi_minutes else nan,
                jitter_sec=float(np.median(sds)) if sds else nan,
                n_calls=int(n_calls), n_roi=n_roi, hours=hours)


def gate(ratios) -> dict:
    r = np.asarray([x for x in ratios if np.isfinite(x)], float)
    if not r.size:
        return dict(n=0, median=None, q25=None, q75=None, verdict="no finite pair")
    med = float(np.median(r))
    return dict(n=int(r.size), median=med, q25=float(np.percentile(r, 25)),
                q75=float(np.percentile(r, 75)),
                verdict="pass" if abs(med - 1.0) <= TOLERANCE else "fail")


def _onsets(args):
    """One recording: its baseline windows' onset trains per stream. Top level for Windows."""
    folder, i, streams = args
    import detect_with_floors as dwf
    from bugarach.detect_folder import _region_index, folder_analysis_windows
    from bugarach.detectors._shared import clip_sorted
    from bugarach.detectors.rate import stream_trains
    from bugarach.io import load_folder

    s0 = load_folder(Path(folder))[i]
    s, windows = folder_analysis_windows(s0)
    out = {}
    for w in windows:
        label = (w.label or "").strip() or None
        if not dwf.is_baseline(label):
            continue
        lo, hi = float(w.win_start), float(w.win_end)
        for st in streams:
            if hi > lo and st in s.streams:
                ev = clip_sorted(stream_trains(s.streams[st], (lo, hi)), lo, hi)
                out.setdefault(st, []).append(
                    (_region_index(w), [np.asarray(t, float).tolist() for t in ev], lo, hi))
    return s0.slice_id, out


def _stamp_name(path: Path) -> str | None:
    return (json.loads(path.read_text(encoding="utf-8")).get("dataset") or {}).get("name")


def figure_name(date: str, groups) -> str:
    from naming import artifact_name

    return artifact_name.build(
        artifact_name.load_codes(), type="recovery", ext="png", date=date, signal="roi",
        stream="fast-slow-combined", treatment="baseline",
        groups="-".join(g.lower() for g in groups), win="win20min", thr="thr4x")


def figure(rows, verdicts, detectors, streams, path: Path, number: int, dataset: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Not blue against pink: those are the groups' colours (males, females) on every figure.
    colours = ["#222222", "#e07b00", "#2e7d32", "#6a1b9a"]
    fig, axes = plt.subplots(len(streams), len(QUANTITIES),
                             figsize=(3.3 * len(QUANTITIES), 3.0 * len(streams) + 0.9),
                             squeeze=False)
    for i, st in enumerate(streams):
        for j, (q, unit) in enumerate(QUANTITIES):
            ax = axes[i][j]
            lo, hi = np.inf, -np.inf
            notes = []
            for k, det in enumerate(detectors):
                pts = [(r["stage1"], r["from_calls"]) for r in rows
                       if r["stream"] == st and r["detector"] == det and r["quantity"] == q
                       and np.isfinite(r["stage1"]) and np.isfinite(r["from_calls"])]
                if pts:
                    x, y = np.array(pts).T
                    ax.scatter(x, y, s=14, alpha=0.75, color=colours[k % 4], lw=0,
                               label=det if i == 0 and j == 0 else None)
                    lo, hi = min(lo, x.min(), y.min()), max(hi, x.max(), y.max())
                g = verdicts[st][det][q]
                notes.append(f"{det.split(' · ')[-1]}: ×{g['median']:.2f} {g['verdict']}"
                             if g["median"] is not None else f"{det.split(' · ')[-1]}: —")
            if np.isfinite(lo):
                pad = 0.05 * (hi - lo or 1.0)
                ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], color="0.6", lw=0.8)
                ax.set_xlim(lo - pad, hi + pad)
                ax.set_ylim(lo - pad, hi + pad)
            ax.text(0.03, 0.97, "\n".join(notes), transform=ax.transAxes, va="top",
                    fontsize=7.5, color="0.2")
            if i == len(streams) - 1:
                ax.set_xlabel(f"stage 1 ({unit})", fontsize=8)
            ax.set_ylabel(f"{st} · from calls" if j == 0 else "", fontsize=8)
            if i == 0:
                ax.set_title(LABELS[q], fontsize=9)
            ax.tick_params(labelsize=7)
    n_rec = len({r["slice_id"] for r in rows})
    fig.legend(loc="upper center", bbox_to_anchor=(0.5, 1 - 0.55 / fig.get_figheight()),
               ncol=len(detectors), fontsize=8.5, frameon=False, markerscale=1.6)
    fig.text(0.01, 0.995,
             f"Figure {number}. The closing check: stage 1 against the same quantity from each "
             f"design's calls, real baseline, {n_rec} recordings · {dataset}. One dot per "
             "recording; grey line: equal. In each panel, the median ratio from-calls ÷ stage 1 "
             f"and whether it is within {TOLERANCE:.0%} of 1.",
             va="top", fontsize=8.5, wrap=True)
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.95 / fig.get_figheight()))
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--role", default="default")
    ap.add_argument("--calls", type=Path, required=True,
                    help="a detection run folder: calls.csv and results.json")
    ap.add_argument("--coverage", type=Path, required=True,
                    help="stage 1's coverage folder for the same table: coverage.csv/json")
    ap.add_argument("--out", type=Path, default=None, help="default: <darkroom>/closing_check")
    ap.add_argument("--figure", type=int, default=1, help="the figure's number")
    ap.add_argument("--jobs", type=int, default=12)
    a = ap.parse_args(argv)

    from bugarach import dataset
    from bugarach.io import load_folder
    from bugarach.paths import darkroom

    dataset.refuse_if_contaminated(a.role)
    folder, stamp = dataset.current(a.role), dataset.stamp(a.role)
    print(f"dataset: {stamp['name']} ({folder})", file=sys.stderr)
    for p in (a.calls / "results.json", a.coverage / "coverage.json"):
        if _stamp_name(p) != stamp["name"]:
            ap.error(f"{p} was made on {_stamp_name(p)!r}, not {stamp['name']!r}")
    out = a.out or darkroom() / "closing_check"
    out.mkdir(parents=True, exist_ok=True)

    calls = defaultdict(list)          # (slice, stream, detector, region_idx) -> [(on, w)]
    detectors, streams = [], []
    with (a.calls / "calls.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["window_kind"] != "baseline":
                continue
            calls[(r["slice_id"], r["stream"], r["detector"], int(r["region_idx"]))].append(
                (float(r["onset_sec"]), float(r["width_sec"] or "nan")))
    with (a.calls / "windows.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["detector"] not in detectors:
                detectors.append(r["detector"])
            if r["stream"] not in streams:
                streams.append(r["stream"])
    stage1 = {}
    with (a.coverage / "coverage.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            stage1[(r["slice_id"], r["stream"])] = r

    n = len(load_folder(folder))
    with ProcessPoolExecutor(a.jobs) as ex:
        onsets = dict(ex.map(_onsets, [(str(folder), i, tuple(streams)) for i in range(n)]))

    rows = []
    for sid, per_stream in onsets.items():
        for st, wins in per_stream.items():
            ref = stage1.get((sid, st))
            for det in detectors:
                got = from_calls([(tr, lo, hi, calls.get((sid, st, det, idx), []))
                                  for idx, tr, lo, hi in wins])
                for q, _ in QUANTITIES:
                    s1 = float(ref[q]) if ref and ref.get(q) not in (None, "") else float("nan")
                    fc = got[q]
                    rows.append(dict(slice_id=sid, group=(ref or {}).get("group"), stream=st,
                                     detector=det, quantity=q, stage1=s1, from_calls=fc,
                                     ratio=fc / s1 if np.isfinite(fc) and np.isfinite(s1)
                                     and s1 > 0 else float("nan"),
                                     n_calls=got["n_calls"], n_roi=got["n_roi"],
                                     hours=got["hours"]))

    verdicts = {st: {det: {q: gate([r["ratio"] for r in rows if r["stream"] == st
                                    and r["detector"] == det and r["quantity"] == q])
                           for q, _ in QUANTITIES} for det in detectors} for st in streams}
    fields = ["slice_id", "group", "stream", "detector", "quantity", "stage1", "from_calls",
              "ratio", "n_calls", "n_roi", "hours"]
    with (out / "closing_check.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        wr.writeheader()
        wr.writerows(rows)
    calls_res = json.loads((a.calls / "results.json").read_text(encoding="utf-8"))
    (out / "closing_check.json").write_text(json.dumps(dict(
        tool="tools/closing_check.py", dataset=stamp, calls=str(a.calls),
        calls_commit=calls_res.get("commit"), coverage=str(a.coverage), tolerance=TOLERANCE,
        pad_sec=PAD_SEC, units=dict(QUANTITIES), recordings=len(onsets), gate=verdicts),
        indent=1, default=float) + "\n", encoding="utf-8")

    from bugarach.groups import in_group_order
    groups = in_group_order({r["group"] for r in rows if r["group"]})
    date = calls_res.get("date") or __import__("datetime").date.today().strftime("%Y%m%d")
    png = out / figure_name(date, groups)
    figure(rows, verdicts, detectors, streams, png, a.figure, stamp["name"])
    for st in streams:
        for det in detectors:
            line = ", ".join(f"{q} ×{g['median']:.2f} {g['verdict']}" if g["median"] is not None
                             else f"{q} —" for q, g in verdicts[st][det].items())
            print(f"{st:9s} {det:24s} {line}")
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

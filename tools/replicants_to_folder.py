#!/usr/bin/env python3
"""Replicants as an export folder, so the repo's own raster tools can show them beside the real data.

    python tools/replicants_to_folder.py --replicants <folder of replicant JSONs> \
        [--constructions peaks-flat peaks-null-rate] [--seeds 1 2 3] [--recordings ID ...] [--out <folder>]

**Why.** Tony, 2026-12-15, on a Review A page drawn by a page builder of its own: *"this looks like
it was built from scratch with no reference … this doesn't even declare the data stream"*. The repo
already has two raster surfaces built under its conventions (one ink, nothing on the raster, lanes
above it pointing down, the stream named on every panel, Igor-style zoom): the browser viewer
(``bugarach view`` / ``docs/site/raster_viewer.html``) and the group raster pages
(``tools/make_group_raster_summary.py``). Both read an export folder and nothing else. So this tool
writes no figure. It writes the folder, and those two draw it.

**What the folder holds.**

* ``<slice_id>.csv``: the real recording's **baseline period only** (all three streams, every
  column as the producer sent it), read from the export the replicants were measured on (each
  replicant file names it). Nothing is re-timed.
* ``<slice_id>_<construction>_s<seed>.csv``: one replicant, all three streams, on **the real
  recording's clock**: its onsets are shifted by the baseline analysis window's start, so the
  replicant and its recording share one x-axis. ``width_sec`` is the replicant's own, under
  ``width_def`` ``twin:width_quantiles``. A ROI with no event in a stream is written as a
  ``time_sec = NA`` row, so the population is the recording's.
* ``slices.csv``: the producer's identity columns for each real recording, carried to its
  replicants, plus ``kind`` (real / replicant), ``replicant_of``, ``construction`` and ``seed``.
* ``regions.csv``: each recording's baseline row, unchanged; a replicant carries its recording's.
* ``detections.csv``: every **planted** event as a call of detector ``planted``, so the viewer draws
  what was planted as a lane above the raster (▼), never on it. ``onset_sec`` is the first
  participant's onset, ``width_sec`` the spread to the last, ``n_roi`` and ``strength`` the
  participant count. A construction that plants nothing has no rows.

Display and review only: nothing here is a measurement, and the folder is not an analysis input.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

STREAMS = ("fast", "slow", "combined")
WIDTH_DEF = "twin:width_quantiles"
NA = "NA"


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def baseline_row(regions: list[dict], slice_id: str) -> dict:
    rows = [r for r in regions if r["slice_id"] == slice_id]
    base = [r for r in rows if r["label"].strip().lower() == "baseline"]
    if len(base) != 1:
        sys.exit(f"{slice_id}: expected one baseline row in regions.csv, found {len(base)}")
    return base[0]


def fnum(x) -> str:
    return f"{float(x):.6f}"


def write_rows(path: Path, header: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(rows)


def real_recording(src: Path, slice_id: str, base: dict) -> tuple[list[str], list[dict], int]:
    """The baseline period of one real recording, every column kept, plus NA rows so a ROI quiet
    in a stream over the period stays in the population."""
    rows = read_csv(src / f"{slice_id}.csv")
    header = list(rows[0].keys())
    lo, hi = float(base["start_sec"]), float(base["end_sec"])
    rois = sorted({int(r["roi"]) for r in rows})
    keep, seen = [], set()
    for r in rows:
        t = r["time_sec"].strip()
        if t.lower() in ("", "na", "nan"):
            continue
        if lo <= float(t) <= hi:
            keep.append(r)
            seen.add((int(r["roi"]), r["stream"]))
    for st in STREAMS:
        for roi in rois:
            if (roi, st) not in seen:
                keep.append({"roi": str(roi), "time_sec": NA, "stream": st})
    return header, keep, len(rois)


def replicant_rows(files: dict[str, dict], offset: float) -> list[dict]:
    out = []
    for st in STREAMS:
        d = files[st]
        for i, (ons, wid) in enumerate(zip(d["onsets_s"], d["widths_s"])):
            if not ons:
                out.append({"roi": str(i + 1), "time_sec": NA, "stream": st})
            for t, w in zip(ons, wid):
                out.append({"roi": str(i + 1), "time_sec": fnum(t + offset), "stream": st,
                            "width_sec": fnum(w), "width_def": WIDTH_DEF})
    return out


def planted_rows(files: dict[str, dict], slice_id: str, offset: float, base: dict,
                 construction: str) -> list[dict]:
    out = []
    for st in STREAMS:
        for p in files[st].get("planted") or []:
            ons = [t for t in p["onsets_s"] if t is not None]
            if not ons:
                continue
            n = len(p["rois"])
            out.append({"slice_id": slice_id, "stream": st, "detector": "planted", "mode": NA,
                        "region_idx": base["region_idx"], "region_label": base["label"],
                        "onset_sec": fnum(min(ons) + offset),
                        "width_sec": fnum(max(ons) - min(ons)), "width_def": "participant_onset_span",
                        "n_roi": str(n), "strength": f"{float(n):.1f}",
                        "strength_unit": "planted_participant_count", "variant": construction})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--replicants", type=Path, required=True,
                    help="folder of replicant JSONs (<slice>_<stream>_<construction>_seedNN.json)")
    ap.add_argument("--constructions", nargs="+", default=["peaks-flat"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[1])
    ap.add_argument("--recordings", nargs="+", default=None, help="slice ids; default every one")
    ap.add_argument("--out", type=Path, default=None,
                    help="default: <darkroom>/bugarach/2026-12-15-replicant-review/<constructions>")
    a = ap.parse_args(argv)

    files: dict[tuple, dict] = {}
    for p in sorted(a.replicants.glob("*_seed*.json")):
        d = json.loads(p.read_text())
        if d["construction"] in a.constructions and d["seed"] in a.seeds:
            files[(d["slice"], d["construction"], d["seed"], d["stream"])] = d
    if not files:
        sys.exit("no replicant files match")
    src = {Path(d["dataset"]["name"]) for d in files.values()}
    if len(src) != 1:
        sys.exit(f"replicants come from more than one export: {sorted(map(str, src))}")
    src = src.pop()
    slices = sorted({k[0] for k in files})
    if a.recordings:
        slices = [s for s in slices if s in set(a.recordings)]

    if a.out is None:
        from bugarach.paths import darkroom
        a.out = darkroom() / "2026-12-15-replicant-review" / "+".join(a.constructions)
    a.out.mkdir(parents=True, exist_ok=True)

    regions = read_csv(src / "regions.csv")
    ident = {r["slice_id"]: r for r in read_csv(src / "slices.csv")}
    s_rows, r_rows, det = [], [], []
    for sid in slices:
        base = baseline_row(regions, sid)
        header, rows, n_roi = real_recording(src, sid, base)
        write_rows(a.out / f"{sid}.csv", header, rows)
        s_rows.append({**ident[sid], "kind": "real", "replicant_of": sid, "construction": NA,
                       "seed": NA})
        r_rows.append(base)
        offset = float(base["analysis_start_sec"])
        for c in a.constructions:
            for seed in a.seeds:
                per = {st: files.get((sid, c, seed, st)) for st in STREAMS}
                if any(v is None for v in per.values()):
                    print(f"skip {sid} {c} seed {seed}: missing "
                          f"{[s for s, v in per.items() if v is None]}", file=sys.stderr)
                    continue
                if any(v["n_rois"] != n_roi for v in per.values()):
                    sys.exit(f"{sid}: replicant ROI count differs from the recording's {n_roi}")
                rid = f"{sid}_{c}_s{seed}"
                write_rows(a.out / f"{rid}.csv",
                           ["roi", "time_sec", "stream", "width_sec", "width_def"],
                           replicant_rows(per, offset))
                s_rows.append({**ident[sid], "slice_id": rid, "kind": "replicant",
                               "replicant_of": sid, "construction": c, "seed": str(seed)})
                r_rows.append({**base, "slice_id": rid})
                det.extend(planted_rows(per, rid, offset, base, c))

    write_rows(a.out / "slices.csv",
               list(next(iter(ident.values())).keys()) + ["kind", "replicant_of", "construction",
                                                          "seed"], s_rows)
    write_rows(a.out / "regions.csv", list(regions[0].keys()), r_rows)
    if det:
        write_rows(a.out / "detections.csv",
                   ["slice_id", "stream", "detector", "mode", "region_idx", "region_label",
                    "onset_sec", "width_sec", "width_def", "n_roi", "strength", "strength_unit",
                    "variant"], det)
    (a.out / "README.md").write_text(
        "# Replicants beside their real baselines, as an export folder\n\n"
        f"Written by `tools/replicants_to_folder.py` from `{a.replicants.name}` "
        f"(constructions {', '.join(a.constructions)}; seeds {', '.join(map(str, a.seeds))}).\n"
        f"Real recordings: the baseline period of `{src.name}`, unchanged.\n"
        "Replicants: shifted onto their recording's clock by the baseline analysis start.\n"
        "Planted events: `detections.csv`, detector `planted`, drawn as a lane above the raster.\n\n"
        "Review only. Not an analysis input; no number here is a measurement.\n", encoding="utf-8")
    print(f"{len(slices)} recordings, {len(s_rows) - len(slices)} replicants, "
          f"{len(det)} planted events -> {a.out}")


if __name__ == "__main__":
    main()

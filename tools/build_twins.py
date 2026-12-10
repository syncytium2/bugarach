#!/usr/bin/env python3
"""Build the twin specifications of one export: one twin per baseline recording and stream.

    python tools/build_twins.py --role apv-cnqx-then-gz_4x_20261209_v2 \\
        --stage1 docs/learned/runs/2026-12-07-stage1-r5 \\
        --coverage docs/learned/runs/2026-12-08-coverage-r5/4x --participation peaks

**Why.** [ADR 2026-11-24-1063](../docs/adr/2026-11-24-1063-the-benches-cover-the-range-the-recordings-show-a-twin-for-e.md),
decision 2 (accepted 2026-12-08): a twin for every real baseline recording, built from that
recording's own measured value of every feature, the folder's pooled value where one cannot be
measured, and the record saying which. :mod:`bugarach.twins` holds the rules; this tool measures
and writes. Nothing here searches, scores or tunes.

**The coverage gate runs first** (decision 5). This tool reads the coverage record of the same
export and refuses one measured on another; it re-measures every recording itself (the
duration and the event widths, which the coverage record does not keep) and refuses to go on if
the ROI count it gets differs from the coverage record's. Stage 1's intervals give each
recording's gaps; its jitter record gives the pooled jitter.

**The participation instrument is named, never defaulted** (decision 3). Two instruments
disagree by up to twofold; stage 3 decides between them. ``--participation`` is required, and
the record says the participation is chosen, not measured.

**Writes** ``<out>/<stream>_<instrument>.json`` per stream: the export's stamp, the sources, the
inherited and open choices, the pooled values, and one entry per twin. Each twin is made once
(seed 1) before it is written: the record keeps the seconds it took and checks the planted ROI
and event counts against the entry. Baseline analysis windows only (FOUNDATIONS §9).
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import importlib
import json
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

STREAMS = ("fast", "slow", "combined")
SURROGATES = 200                       # as measure_coverage: only ROI count and participants read
SHAPE_BOUND = 0.99e4


def _inputs(args):
    """One recording and stream: imaged duration, ROI count, onset trains and widths. Top level,
    so Windows can spawn it."""
    folder, index, stream = args
    import measure_coverage as mc
    import remeasure_bench as rb

    rec = rb._measure_recording((folder, index, stream, SURROGATES))
    out = {"slice_id": rec["slice_id"], "skipped": rec["skipped"]}
    if rec["skipped"]:
        return out
    s, _ = rb.load_measured(folder, index, stream)
    out.update(dur=float(rec["dur"]), n_roi=int(rec["n_roi"]), trains=rec["trains"],
               shape_usable=bool(rec["shape_usable"]),
               widths=mc.window_widths(s.streams[stream], *rec["window"]))
    return out


def _coverage_rows(path: Path) -> dict:
    rows = defaultdict(dict)
    with path.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            rows[r["stream"]][r["slice_id"]] = r
    return rows


def _gaps(path: Path) -> dict:
    out = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            out[(r["stream"], r["slice_id"])].append(float(r["gap_sec"]))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--role", default="default",
                    help="the export, as a table of current_export.toml (default: the default)")
    ap.add_argument("--stage1", type=Path, required=True,
                    help="the stage 1 run folder on this export (intervals/, jitter/)")
    ap.add_argument("--coverage", type=Path, required=True,
                    help="the coverage folder on this export (coverage.csv, coverage.json)")
    ap.add_argument("--participation", choices=("clustering", "peaks"), required=True,
                    help="the participation instrument (chosen until stage 3 decides)")
    ap.add_argument("--out", type=Path, default=None,
                    help="default: docs/learned/twins/<role>/")
    ap.add_argument("--streams", nargs="+", default=list(STREAMS), choices=STREAMS)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args(argv)

    import fit_background_shape as fb
    import remeasure_bench as rb

    from bugarach import dataset, twins
    from bugarach.io import load_folder
    from bugarach.simulate import MEASURED_WIDTH_QUANTILE_LEVELS

    folder = dataset.current(a.role)
    stamp = dataset.stamp(a.role)
    cov_json = json.loads((a.coverage / "coverage.json").read_text(encoding="utf-8"))
    jitter_rec = json.loads((a.stage1 / "jitter" / "jitter_correlogram.json")
                            .read_text(encoding="utf-8"))
    intervals = json.loads((a.stage1 / "intervals" / "summary.json").read_text(encoding="utf-8"))
    try:
        twins.check_same_dataset(export=stamp["name"], coverage=cov_json, jitter=jitter_rec,
                                 intervals=intervals)
    except ValueError as e:
        raise SystemExit(str(e)) from None
    rows = _coverage_rows(a.coverage / "coverage.csv")
    gaps = _gaps(a.stage1 / "intervals" / "gaps.csv")
    n = len(load_folder(folder))
    out_dir = a.out or REPO / "docs" / "learned" / "twins" / stamp.get("role", a.role)
    out_dir.mkdir(parents=True, exist_ok=True)

    with ProcessPoolExecutor(a.jobs) as ex:
        for stream in a.streams:
            bench = importlib.import_module(twins.STREAM_BENCHES[stream])
            br = bench.BENCH_RECORDING
            bins = br["bg_burst_bin_sec"]
            bins = tuple(bins) if isinstance(bins, tuple) else (float(bins),)
            recs = list(ex.map(_inputs, [(str(folder), i, stream) for i in range(n)]))
            skipped = {r["slice_id"]: r["skipped"] for r in recs if r["skipped"]}
            recs = [r for r in recs if not r["skipped"]]
            mine = rows[stream]
            for r in recs:
                row = mine.get(r["slice_id"])
                if row is None:
                    raise SystemExit(f"{r['slice_id']} has no {stream} row in the coverage "
                                     "record; run coverage on this export again")
                if int(row["rois"]) != r["n_roi"]:
                    raise SystemExit(f"{r['slice_id']} {stream}: {r['n_roi']} ROIs measured now, "
                                     f"{row['rois']} in the coverage record. The two disagree, "
                                     "so one of them read a different folder.")

            usable = [r for r in recs if r["shape_usable"]]
            counts = [np.array([len(t) for t in r["trains"]], float) for r in usable]
            windows_t = [([np.asarray(t, float) for t in r["trains"]], r["dur"]) for r in usable]
            pooled = {"bg_rate_shape": float(fb.fit(counts))}
            for b in (300.0, 60.0):
                pooled[f"bg_burst_shape_{b:.0f}s"] = float(fb.fit_burst(windows_t, b))
            for b in bins:
                k = f"bg_burst_shape_{b:.0f}s"
                if pooled[k] >= SHAPE_BOUND:
                    raise SystemExit(f"{stream}: the pooled {k} is at the fit's bound, so no "
                                     "pooled value exists for a flat recording to take")
            s = jitter_rec["streams"][stream]
            pooled["jitter_sec"] = float(s[s.get("primary", "hwhm")]["jitter_sec"])
            part = [float(r[f"participation_{a.participation}"]) for r in mine.values()
                    if r[f"participation_{a.participation}"] not in ("", "nan")]
            pooled["participation"] = float(np.median(part))
            pooled["gaps_sec"] = [g for (st, _), gs in gaps.items() if st == stream for g in gs]
            all_w = np.concatenate([np.asarray(r["widths"], float) for r in recs])
            pooled["width_quantiles"] = twins.width_table(all_w, MEASURED_WIDTH_QUANTILE_LEVELS)

            entries = []
            for r in recs:
                e = twins.twin_entry(
                    mine[r["slice_id"]], stream=stream, instrument=a.participation,
                    dur_sec=r["dur"], widths=r["widths"],
                    gaps=gaps.get((stream, r["slice_id"]), []), pooled=pooled,
                    bench_participation=tuple(br["participation"]), burst_bins=bins,
                    width_levels=MEASURED_WIDTH_QUANTILE_LEVELS)
                t0 = time.perf_counter()
                sl, gt = twins.make_twin(e, seed=1)
                secs = time.perf_counter() - t0
                planted = sum(e["params"]["n_per_level"])
                got_roi = len(sl.streams[next(iter(sl.streams))].locs)
                got_ev = len(gt.events)
                if got_roi != e["params"]["n_roi"] or got_ev != planted:
                    raise SystemExit(f"twin {r['slice_id']} {stream}: made {got_roi} ROIs and "
                                     f"{got_ev} events from an entry asking {e['params']['n_roi']}"
                                     f" and {planted}")
                e["made_once"] = {"seed": 1, "seconds": round(secs, 3), "rois": got_roi,
                                  "events": got_ev}
                entries.append(e)

            record = {
                "dataset": stamp, "stream": stream, "participation_instrument": a.participation,
                "adr": "2026-11-24-1063, decisions 2, 3, 4 and 9",
                "window": rb.WINDOW_RULE,
                "sources": {"coverage": rb._repo_relative(a.coverage),
                            "stage1": rb._repo_relative(a.stage1)},
                "inherited": {
                    "participation_levels": f"three, at {stream} bench's ratios "
                                            f"{list(br['participation'])} around each twin's own",
                    "burst_bins_sec": list(bins),
                    "decoys": "none (ADR-0019)",
                    "elevated_rate_stretch": "none (ADR-0009: its own recording)"},
                "open_choices": [
                    f"participation instrument: {a.participation}, chosen until stage 3 decides "
                    "(ADR 1063 decision 3)",
                    "per-group or whole-range setting for the calls a comparison is built on "
                    "(ADR 1063 decision 4): Tony's",
                    "the 0.10 F1 adoption margin is provisional (ADR 1063 decision 7)"],
                "pooled_values": pooled | {"gaps_sec": f"{len(pooled['gaps_sec'])} gaps"},
                "skipped": skipped,
                "twins": entries,
                "built_on": _dt.date.today().isoformat(), "commit": rb._commit(),
                "tool": "tools/build_twins.py",
            }
            leaks = twins.no_group_anywhere(record)
            if leaks:
                raise SystemExit(f"a twin record may not name a group (ADR 1063 decision 4): "
                                 f"{leaks}")
            path = out_dir / f"{stream}_{a.participation}.json"
            path.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
            secs = [e["made_once"]["seconds"] for e in entries]
            took = sum(1 for e in entries if e["pooled"])
            print(f"{stream:8s} {len(entries)} twins ({len(skipped)} skipped), {took} take a "
                  f"pooled value; one twin made in {np.median(secs):.2f} s (median, "
                  f"max {max(secs):.2f} s) -> {rb._repo_relative(path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

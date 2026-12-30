"""Twins: one simulated recording per real baseline recording (ADR 2026-11-24-1063, decision 2).

A **twin** is built from its own recording's measured value of every feature the generator
plants: ROI count, background rate, the background's spread across ROIs and over time,
coordinated events per hour and the gaps between them, participation, jitter and event widths.
Where a feature cannot be measured on that one recording, the twin takes the folder's pooled
value and its entry says so (decision 2). ``tools/build_twins.py`` measures the recordings and
writes the entries; this module holds the pure parts, so they can be tested without data:

* :func:`twin_entry` turns one recording's measured row into a twin entry;
* :func:`make_twin` makes a recording from an entry and a seed;
* :func:`check_same_dataset` refuses inputs measured on different exports.

**Three rules are built in, not left to review** (``docs/process_checks.md``, checks 1, 5 and 6;
ADR 1063 decisions 4 and 9):

1. **No group.** An entry carries its recording's identifier, for tracing, and its values. It
   never carries a group, and nothing here reads one: :func:`twin_entry` drops every key it does
   not use, ``group`` included. A per-group search is handed its list of recording identifiers by
   the coverage report; the generator never learns which group a twin came from.
2. **Combined is blind.** A combined twin is measured from the exported combined stream and
   simulated as one stream. Nothing here reads which stream an onset came from, and
   :func:`twin_entry` refuses a row of another stream than the one asked for.
3. **One export.** Every input names the export it was measured on, and
   :func:`check_same_dataset` refuses a mixture. A twin set records the export it was built from,
   so a re-export makes it visibly stale rather than silently wrong.

**What a twin inherits rather than measures**, each named in the entry's ``inherited``:

* the participation **levels**: three, at the stream bench's ratios around the recording's own
  measured participation (the bench's convention, so recall can resolve a participant floor;
  ``bugarach.bench_sets`` does the same);
* the burst-shape **bins**: the stream bench's (300 s and 60 s on fast, 300 s on slow and
  combined);
* no decoys (ADR-0019), no elevated-rate stretch (ADR-0009: that is its own recording).

**What stays open, and is recorded as chosen, not measured** (ADR 1063 decision 3 and its
Consequences): the participation instrument. Two instruments disagree by up to twofold on the
same recording; stage 3 decides between them. Until it does, a twin set is built for one named
instrument, and its record says the participation is chosen.
"""
from __future__ import annotations

import math

import numpy as np

SHAPES = ("bg_rate_shape", "bg_burst_shape_300s", "bg_burst_shape_60s")
INSTRUMENTS = ("clustering", "peaks")
MIN_OWN_GAPS = 3
"""Fewer measured gaps than this and a twin draws its gaps from the folder's pooled gaps: a
bootstrap from one or two values would plant the same spacing every time."""
MAX_PARTICIPATION = 0.95
STREAM_BENCHES = {"fast": "bugarach.bench", "slow": "bugarach.bench_slow",
                  "combined": "bugarach.bench_combined"}


def _finite(x) -> bool:
    try:
        return x is not None and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def check_same_dataset(**records) -> str:
    """The one export name every record was measured on, or ``ValueError`` naming the mixture.

    Each value is a record with a ``dataset`` stamp (``{"name": ...}``) or the name itself."""
    names = {}
    for what, rec in records.items():
        name = rec if isinstance(rec, str) else (rec.get("dataset") or {}).get("name")
        names[what] = name
    distinct = {n for n in names.values()}
    if len(distinct) != 1 or None in distinct:
        listing = "; ".join(f"{k}: {v!r}" for k, v in names.items())
        raise ValueError(f"the inputs were measured on different exports ({listing}). A twin "
                         "set is built from one export; run stage 1 and coverage on it first.")
    return distinct.pop()


def counts_per_level(total: int, n_levels: int) -> tuple[int, ...]:
    """``total`` events over the levels as the bench splits them: evenly, the middle level first,
    then the highest (``bench.realistic_counts``)."""
    base, rem = divmod(int(total), n_levels)
    counts = [base] * n_levels
    order = (n_levels // 2, 0, n_levels - 1) if n_levels >= 3 else tuple(range(n_levels))
    for i in order[:rem]:
        counts[i] += 1
    return tuple(counts)


def twin_entry(row: dict, *, stream: str, instrument: str, dur_sec: float, widths: list[float],
               gaps: list[float], pooled: dict, bench_participation: tuple[float, ...],
               burst_bins: tuple[float, ...], width_levels) -> dict:
    """One twin's entry from its recording's measured row (a ``coverage.csv`` row).

    ``pooled`` holds the folder's pooled value of every feature a recording may lack: the three
    shapes, ``jitter_sec``, ``participation`` (for ``instrument``), ``gaps_sec`` and
    ``width_quantiles``. Every pooled value an entry takes is listed in its ``pooled`` map with
    the reason. Keys of ``row`` that are not features (``group`` among them) are dropped."""
    if row.get("stream") != stream:
        raise ValueError(f"a {stream} twin is built from {stream} rows only; got a "
                         f"{row.get('stream')!r} row for {row.get('slice_id')!r} (decision 9: "
                         "the streams are measured and simulated separately)")
    if instrument not in INSTRUMENTS:
        raise ValueError(f"participation instrument {instrument!r} is not one of {INSTRUMENTS}")
    took = {}

    def own_or_pooled(key, pooled_key=None, why="not measurable on this recording"):
        v = row.get(key)
        if _finite(v) and float(v) > 0:
            return float(v)
        took[key] = why
        return float(pooled[pooled_key or key])

    n_roi = int(round(float(row["rois"])))
    bg_hz = max(float(row["background_per_min"]), 0.0) / 60.0
    rate_shape = own_or_pooled("bg_rate_shape", why="no spread measurable across ROIs (flat, or "
                               "the recording is under the fit's floors); the pooled shape, "
                               "scaled to this recording's own mean (ADR 1063, Consequences)")
    burst = []
    for b in burst_bins:
        key = f"bg_burst_shape_{b:.0f}s"
        burst.append(own_or_pooled(key, why="no spread measurable over time at this bin (flat, "
                                   "or under the fit's floors); the pooled shape"))
    part_key = f"participation_{instrument}"
    mid = own_or_pooled(part_key, "participation", why="no coordinated event to measure it on")
    ratio = mid / float(bench_participation[len(bench_participation) // 2])
    participation = tuple(min(MAX_PARTICIPATION, float(p) * ratio) for p in bench_participation)
    jitter = own_or_pooled("jitter_sec", why="no measurable correlogram peak, or the calibration "
                           "curve is not monotone there")

    per_hour = float(row["events_per_hour"]) if _finite(row.get("events_per_hour")) else 0.0
    total = int(round(per_hour * dur_sec / 3600.0))
    if len(gaps) >= MIN_OWN_GAPS:
        gap_list, gap_pool = [float(g) for g in gaps], "own"
    else:
        gap_list, gap_pool = [float(g) for g in pooled["gaps_sec"]], "pooled"
        if total > 0:
            took["gaps_sec"] = (f"{len(gaps)} gaps measured, under {MIN_OWN_GAPS}; the folder's "
                                "pooled gaps")
    if len(widths) >= len(width_levels):
        wq = width_table(widths, width_levels)
    else:
        wq = [float(q) for q in pooled["width_quantiles"]]
        took["width_quantiles"] = f"{len(widths)} widths in the window; the pooled widths"

    params = dict(
        duration_sec=float(dur_sec), n_roi=n_roi, bg_rate_hz=bg_hz, bg_rate_shape=rate_shape,
        bg_burst_shape=tuple(burst) if len(burst) > 1 else burst[0],
        bg_burst_bin_sec=tuple(burst_bins) if len(burst_bins) > 1 else burst_bins[0],
        participation=participation, n_per_level=counts_per_level(total, len(participation)),
        jitter_sec=jitter, width_quantiles=wq, n_distractors=0, hot_window=None,
        hot_rate_hz=0.0, ramp_sec=0.0)
    return {"recording": str(row["slice_id"]), "stream": stream, "params": params,
            "gaps_sec": gap_list, "gap_pool": gap_pool, "pooled": took,
            "participation_instrument": instrument}


def width_table(widths, levels) -> list[float]:
    """Width quantiles at ``levels`` (percent), rounded as the bench's tables are, by the
    project's one percentile rule (``detectors._shared.matlab_prctile``), so a twin's own table
    and the pooled one are computed alike."""
    from bugarach.detectors._shared import matlab_prctile

    w = np.asarray(widths, float)
    return [round(float(matlab_prctile(w, float(q))), 2) for q in levels]


def make_twin(entry: dict, seed: int):
    """``(Slice, GroundTruth)`` for one twin and seed, with its ADR-0008 floor, as every bench
    recording carries. The planted stream is the generator's single stream; nothing names which
    exported stream it imitates beyond the entry it was made from."""
    from bugarach.bench import STREAM, with_floor
    from bugarach.real_intervals import GapDistribution
    from bugarach.simulate import simulate_coordination

    p = dict(entry["params"])
    for k in ("participation", "n_per_level", "width_quantiles"):
        p[k] = tuple(p[k])
    for k in ("bg_burst_shape", "bg_burst_bin_sec"):
        if isinstance(p[k], list):
            p[k] = tuple(p[k])
    if sum(p["n_per_level"]) > 0:
        p["gap_source"] = GapDistribution(entry["stream"], f"twin {entry['recording']}",
                                          tuple(entry["gaps_sec"]), "twin entry")
        p["gap_mix"] = 0.0
    pair = simulate_coordination(seed=seed, slice_id=f"twin_{entry['recording']}", **p)
    # (064, 2026-12-14; todo 2026-12-14-a-near-silent-twin-has-no-extent): a near-silent recording can give a
    # twin with fewer than two onsets, from which no extent can be derived and the floor fails.
    # Only then is the twin rebuilt with one region over its duration; every other twin is
    # built exactly as before.
    # 2026-12-15, final export: an extent can also exist but be too short for the floor's null
    # (a slow twin spanning 38.2 s against J = 20 s); the same fallback covers that case.
    from bugarach.detectors.rate import recording_extent
    import sys
    from bugarach.store import Region

    def fallback(why):
        print(f"FALLBACK region over duration: twin {entry['recording']} {entry['stream']} "
              f"seed {seed} ({why})", file=sys.stderr)
        p["regions"] = [Region(name="baseline", slot=None, start_sec=0.0,
                               end_sec=float(p["duration_sec"]))]
        return simulate_coordination(seed=seed, slice_id=f"twin_{entry['recording']}", **p)

    try:
        recording_extent(pair[0])
    except ValueError:
        pair = fallback("no extent")
    try:
        return with_floor(pair, STREAM)
    except ValueError as e:
        if "too short" not in str(e):
            raise
        return with_floor(fallback("extent too short for the floor"), STREAM)


def no_group_anywhere(obj, path="") -> list[str]:
    """Every key path in ``obj`` named like a group (``group``, ``group_id``, ``groups``). A twin
    record must return an empty list."""
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            here = f"{path}/{k}"
            if "group" in str(k).lower():
                hits.append(here)
            hits.extend(no_group_anywhere(v, here))
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            hits.extend(no_group_anywhere(v, f"{path}[{i}]"))
    return hits

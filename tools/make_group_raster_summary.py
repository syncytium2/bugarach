#!/usr/bin/env python3
"""Per group and per treatment: every recording a row, aligned at baseline end.

    python tools/make_group_raster_summary.py
    python tools/make_group_raster_summary.py --treatments TTX senktide high\\ K+
    python tools/make_group_raster_summary.py --folder <a flagged review copy>

One page per (group, treatment, stream), named under the estate filename scheme
(`tools/naming/`) — `raster_roi_fast_ttx_male_win20min_20261007.html` and so on. Each
page carries the recordings in that group whose FIRST treatment, the period right
after baseline, was that treatment — a later period never adds a recording — one
above the next, **all re-zeroed at the end of their own baseline** so the moment
the drug arrives is the same vertical line on every row and the rows can be read
against each other. Time runs negative through baseline and positive through
treatment.

**Display only. No detector is constructed and none is run.**

DRAWN THROUGH `ui.diagnostic`, WHICH IS THE POINT. A first version of this tool
drew its own raster in matplotlib, and it was unreadable — but the deeper problem
was that it was a SECOND DRAWING PATH. `make_real_detection_figure.py` says it in
terms: it has no plotting code of its own because *"every convention it must obey
is enforced where the panels are built, and a second drawing path is how those
conventions come apart."* Mine came apart exactly there: no lane for the
treatment cue, no shared time axis, a legend invented locally. So the two things
this figure needed that the module did not have were added TO the module —
`raster_panel(marked=...)` for the producer's second ink, and
`region_lane_panel` for the treatment strip — and this file builds panels and
saves them the way every other `make_*_figure.py` does.

WHY THE ALIGNMENT CHANGES WHAT YOU CAN SEE. Unaligned, the recordings start
together and drift apart: baseline runs 17 to 31 minutes depending on the day, so
the drug arrives at a different x on every row and a column of rows shares no
moment. Anchored at baseline end, every row's treatment starts at 0 — for TTX,
exactly 0 on all 38 recordings — and a change at the transition is a change you
can see down the page rather than one you have to take on trust.

THE FOLDER THIS READS IS NOT THE ANALYSIS FOLDER, AND IT MUST NOT BE. The
producer ships the field-step artifacts *removed*; `..._STEPS_EXCLUDED` is the
dataset. The flagged twin exists as a named exception for one purpose, their
words: *"seeing how the artifacts change the impression the data gives."* This
tool is that review, so it reads the flagged copy and refuses anything else — a
folder with no `field_steps_flagged.tsv` has no red to draw, and a page with no
red in it looks exactly like a corpus that never had an artifact.

THE FLAGS DO NOT COME THROUGH THE LOADER, DELIBERATELY. `io.py` recognises
`width_sec`, `width_def`, `peak_sec` and `amp` and nothing else, so
`on_field_step` and `field_step_id` are read and dropped; `store.Stream` has no
per-event flag field. Widening a structure every detector depends on is the wrong
move for a display tool, so this joins the producer's sidecar TSV on
`(slice_id, stream, roi, time_sec)` — four fields the loader already keeps.

Destination is the darkroom, resolved by `bugarach.paths`; `--also` writes a
second copy into the repo. The path is never hardcoded: it carries a person's
name and this repo is public.
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import os
import sys
import tempfile
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from bugarach import paths  # noqa: E402
from bugarach.groups import group_key, in_group_order  # noqa: E402
from bugarach.io import load_folder  # noqa: E402

MANIFEST = "field_steps_flagged.tsv"

#: The analysis folder's record of what was taken OUT: one row per event removed
#: for sitting within ±2 s of a confirmed field step. Its presence, with no
#: `MANIFEST` beside it, is what identifies the steps-excluded export.
EXCLUDED_MANIFEST = "field_steps_excluded.tsv"

#: The analysis dataset: the declared default in `current_export.toml`, never a
#: folder name or a role of our own (Tony, 2026-09-21 — one default dataset). It
#: carries `field_steps_excluded.tsv`, which `resolve_folder` requires.
EXCLUDED_ROLE = "default"

#: Names the flagged review copy has shipped under. The producer's README calls
#: it `..._STEPS_FLAGGED_FOR_REVIEW`; it arrived on this machine as
#: `_superseded_flagrun2`. Neither is a path — `dataset` resolves a NAME against
#: the data root on whatever machine this is (SAP004).
FLAGGED_NAMES = (
    "2026-09-03_revised_2v_long_STEPS_FLAGGED_FOR_REVIEW",
    "_superseded_flagrun2",
)

#: What gets its own page. Tony, 2026-09-04. `high K+` is deliberately NOT here:
#: it is a terminal viability challenge given to 60 of the 84 recordings, so a
#: page of it would be most of the corpus sorted by nothing.
DEFAULT_TREATMENTS = ("TTX", "senktide")

#: The anchor. Every recording in this export has exactly one `baseline`, and it
#: is always first, so its end is a real shared moment rather than a convention.
ANCHOR = "baseline"

#: Proportional to ROI count: every ROI gets the same pitch on every recording,
#: so a 10-ROI recording is a sixth the height of a 61-ROI one and the ink
#: density reads the same down the page (Tony, 2026-09-15: *"the height of the row
#: should be proportional to the number of ROIs"*). It replaced the constant 116 px
#: row he asked for on 2026-09-04, which drew a small recording's ROIs far apart
#: and a large one's packed together.
RASTER_PX_PER_ROI = 3

#: The slice id, rotated, in a column left of its block (Tony, 2026-09-15). A
#: 10-ROI block is shorter than its own id, so the block gets whitespace BELOW the
#: raster rather than a taller raster: the ink stays proportional and only the
#: gap grows.
LABEL_COL_PX = 18
SCROLL_GUTTER_PX = 60  # empty page margin on the left: somewhere to scroll from
LABEL_PX_PER_CHAR = 6.2
BLOCK_GAP_PX = 6

#: Halved, and for the same reason the raster is dense: a detector row carries at
#: most one mark per call, so the height it needs is the height of a mark, not the
#: height of its label (Tony, 2026-09-08 — *"vertically shrink the detector row.
#: rasters can be halved for detector (similar to data rasters)"*). At 13 px a
#: ten-detector block is about the height of the raster it sits on rather than
#: twice it, and the page holds six recordings instead of three.
LANE_PX = 13
LANE_PAD_PX = 6  # above and below a lane block's rows; lane_panel's own floor is set aside
REGION_PX = 14   # two strips in one lane: the period, and the window scored
REGION_PAIRS_PX = 22  # three strips, with --pairs5: the period, the window scored, PAIRS5
AXIS_PX = 30     # what the bottom raster adds for the page's one x-axis

#: No padding above or below a panel. Bokeh's default border is the white band
#: between the period lane and its raster, and on a page of eleven blocks it was
#: most of the vertical space that was not data.
TIGHT = {"plot.min_border_top": 0, "plot.min_border_bottom": 0}
PAGE_PX = 1500


def read_manifest(folder: Path) -> dict[tuple[str, str, str], list[float]]:
    """The producer's flagged events, keyed the way a Slice is keyed.

    `roi` in the manifest is the SOURCE-STORE ROI index and `Slice.roi_ids`
    carries the same strings, so the join needs no renumbering.
    """
    out: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    with (folder / MANIFEST).open(newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            out[(row["slice_id"], row["stream"], str(row["roi"]).strip())].append(
                float(row["time_sec"]))
    return out


def read_removed(folder: Path) -> dict[tuple[str, str], int]:
    """Events the producer removed, counted per (slice_id, stream)."""
    out: dict[tuple[str, str], int] = defaultdict(int)
    with (folder / EXCLUDED_MANIFEST).open(newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            out[(row["slice_id"], str(row["stream"]).strip().lower())] += 1
    return out



def resolve_folder(explicit: str | None, *, unscanned: bool = False,
                   steps_excluded: bool = False) -> Path:
    """Find the flagged review copy, and refuse anything that is not one.

    ``unscanned`` is one exception, and it has to be asked for by name: a
    folder the producer has NEVER scanned for field steps (their export report
    says ``step-artifacts: UNCHECKED``) has no manifest because nothing was
    looked for, not because the artifacts were removed. That folder may be
    drawn — with no red, and with the page saying in its header that no scan
    was run, so the absence of red cannot be read as a clean corpus.

    ``steps_excluded`` is the other, also by name: the analysis dataset itself,
    artifacts already removed (Tony, 2026-09-15 — the pages people read the data
    from, rather than the review of what the artifacts did). It has no red to
    draw, so the header says the steps were REMOVED and how many events that
    took from the page's recordings, read from the producer's own
    ``field_steps_excluded.tsv``. A folder without that file is refused: absent
    red on a page claiming exclusion has to be backed by the exclusion record.
    """
    from bugarach import dataset

    if unscanned and steps_excluded:
        raise SystemExit("--unscanned and --steps-excluded contradict each other: "
                         "one says no scan was run, the other that its results were applied")
    if steps_excluded:
        folder = (Path(dataset.require(explicit, want="export_folder", flag="--folder"))
                  if explicit else Path(dataset.current(EXCLUDED_ROLE)))
        if not (folder / EXCLUDED_MANIFEST).is_file():
            raise SystemExit(
                f"{folder.name} has no {EXCLUDED_MANIFEST}, so nothing records that "
                "field steps were removed from it — refusing to label it steps-excluded.")
        if (folder / MANIFEST).is_file():
            raise SystemExit(
                f"{folder.name} has a {MANIFEST}: it is the flagged review copy, with the "
                "artifacts still in it. Drop --steps-excluded and let the marks be drawn.")
        return folder
    if unscanned:
        if not explicit:
            raise SystemExit("--unscanned needs --folder: there is no name to resolve "
                             "for a folder that was never scanned")
        folder = Path(dataset.require(explicit, want="export_folder", flag="--folder"))
        if (folder / MANIFEST).is_file():
            raise SystemExit(
                f"{folder.name} HAS a {MANIFEST}, so it was scanned — drop --unscanned "
                "and let the marks be drawn.")
        return folder
    if explicit:
        folder = Path(explicit).expanduser()
    else:
        folder = None
        for name in FLAGGED_NAMES:
            try:
                cand = Path(dataset.resolve(name))
            except Exception:
                continue
            if cand.is_dir():
                folder = cand
                break
        if folder is None:
            raise SystemExit(
                "could not find the flagged review copy under the data root.\n"
                f"tried: {', '.join(FLAGGED_NAMES)}\n"
                "pass --folder <path> if the producer shipped it under another name.")
    if not folder.is_dir():
        raise SystemExit(f"not a folder: {folder}")
    if not (folder / MANIFEST).is_file():
        raise SystemExit(
            f"{folder.name} has no {MANIFEST}, so it is not the flagged review copy.\n"
            "This tool draws the field-step artifacts, which means it needs the folder\n"
            "where they are STILL PRESENT and marked. The analysis folder\n"
            "(..._STEPS_EXCLUDED) has had them removed — pointing this at it would\n"
            "render pages with no red at all, which is indistinguishable from a corpus\n"
            "that never had an artifact. Refusing rather than drawing that.")
    return folder


def _anchor_of(sl) -> float | None:
    """End of this recording's baseline, or None if it has no baseline to use."""
    for r in sl.regions or []:
        if (r.name or "").strip().lower() == ANCHOR:
            return float(r.end_sec)
    return None


def treatment_one(sl) -> str | None:
    """The first period after baseline, in time order, or None if there is none."""
    for r in sorted(sl.regions or [], key=lambda r: float(r.start_sec)):
        lab = (r.name or "").strip()
        if lab and lab.lower() != ANCHOR:
            return lab
    return None


def _shift_stream(stream, shift: float):
    """The same stream, re-zeroed. Times move; nothing else does.

    **`width` is deliberately untouched, and that is the whole of this
    function's opinion about duration.** A width is an interval, so a change of
    origin cannot alter it; shifting it would be deriving a new one, which is
    the producer's call and not this repo's (FOUNDATIONS §7). The three fields
    below are absolute times and are the only things a re-zeroing may move.

    Each is assigned on its own line ON PURPOSE. Written as one `replace(...)`
    call the three names share a line, and SAP012 blocks that — correctly, by
    its own design: it matches the comma form precisely because the defect it
    was written for hid a subtraction across two of these fields. A per-line
    matcher cannot tell "subtract one of these from another" from "apply the
    same offset to each", and it should not try. See
    `docs/sapper_feedback/2026-09-04-sap012-cannot-see-a-shift.md`.
    """
    def mv(rows):
        if rows is None:
            return None
        return [np.asarray(v, dtype=float) - shift for v in rows]

    moved = {}
    moved["locs"] = mv(stream.locs)
    moved["t50rise"] = mv(stream.t50rise)
    moved["peak"] = mv(stream.peak)
    return dataclasses.replace(stream, **moved)


#: The slow ink on the combined page. Vermillion, not the field-step red, and the reason is
#: measured rather than taste (from the stashed prototype on `wip/combined-stream-raster`,
#: 2026-09-22): against RASTER_INK at 2 px, OKLab ΔE ×100 under the worse of protan/deutan
#: is 28.1 for #d55e00 against 15.0 for MARKED_INK's #c1272d, because red against near-black
#: is exactly the pair a protan reader loses. It also keeps the second ink meaning one thing
#: per page: red is a field step, vermillion is a slow onset.
SLOW_INK = "#d55e00"


#: The page key's group when ``all_groups`` puts every group on one page.
ALL_GROUPS = "ALL"


def group_of(sl) -> str:
    return sl.meta.get("group_id") or "UNGROUPED"


#: The facts a page's filename states that the recordings cannot: which signal the export
#: carries, which analysis window it was cut with, and whether it is a pilot. They belong to
#: the EXPORT, so they are declared once beside its name in ``current_export.toml`` (keys
#: ``signal``, ``win`` and, for a pilot, ``source``) and a flag only overrides that.
NAME_FACTS = ("signal", "win", "source")


def naming_facts(folder: Path, given: dict) -> dict:
    """``signal``, ``win`` and ``source`` for this folder's page names, or refuse.

    A folder declared in ``current_export.toml`` answers from its table, where a table with
    no ``source`` is the main imaging series. A folder that is not declared (a pilot passed
    with ``--folder``) has nothing to answer from, so all three must be given, ``--source
    none`` included: a name that silently claimed the main series for a pilot is exactly the
    kind of name this scheme exists to stop (``ALL_APV+CNQX+GZ_combined.html``, 2026-10-06).
    """
    from bugarach import dataset

    table = next((t for t in dataset.declared_exports().values()
                  if t.get("name") == folder.name), None)
    facts = {}
    for key in NAME_FACTS:
        val = given.get(key)
        if val is None and table is not None:
            val = table.get(key, "none" if key == "source" else None)
        if val is None:
            where = (f"its table in current_export.toml has no `{key}`" if table is not None
                     else "it is not declared in current_export.toml")
            raise SystemExit(
                f"cannot name the pages: {folder.name} does not say its {key}, and {where}.\n"
                f"Pass --{key} (see --help), or declare `{key}` in the folder's table.")
        facts[key] = None if val == "none" else val
    facts["thr"] = given.get("thr") or thr_of(folder.name)
    return facts


def thr_of(folder_name: str) -> str | None:
    """The detection threshold an export's own name states (``..._thr4x_...``), or None.

    An export name has always carried its threshold, and from 2026-12-01 a page name must too
    (armory ``codes.json`` ``thr_rule``): a missing threshold is refused rather than read as
    4x. So the page takes it from the folder, the same way it takes nothing else on trust.
    With no ``thr`` in the folder's name and no ``--thr``, the builder refuses the page name.
    """
    import re

    m = re.search(r"(?:^|_)(thr\d+x)(?:_|$)", folder_name)
    return m.group(1) if m else None


def page_filename(facts: dict, group: str, treatment: str, stream: str, members,
                  *, ext: str = "html", date: str | None = None,
                  name_treatment: str | None = None) -> str:
    """The page's name under the estate filename scheme (vendored ``tools/naming``).

    An all-groups page names the groups actually on it, in display order and side by side
    (``di-ovx-male-orx``), never ``ALL``: the rows are separate recordings, not pooled.
    Raises ``naming.artifact_name.NameError_`` when a value has no registered code.

    ``name_treatment`` replaces the treatment in the NAME only. A page is keyed by treatment 1
    and draws every period after it, so where a whole cohort was given a sequence (the
    September 2026 pilot: APV+CNQX, then gabazine added) the name can say the sequence,
    ``apv+cnqx-then-gz``, where treatment 1 alone would name a page that also shows gabazine.
    Which recordings go on the page does not change.
    """
    treatment = name_treatment or treatment
    from naming import artifact_name

    groups = (in_group_order(group_of(sl) for sl, _ in members)
              if group == ALL_GROUPS else [group])
    return artifact_name.build(
        artifact_name.load_codes(), type="raster", ext=ext, date=date,
        source=facts["source"], signal=facts["signal"], stream=stream,
        treatment=treatment, groups="-".join(groups), win=facts["win"], thr=facts.get("thr"))


def measure(folder: Path, treatments: tuple[str, ...], *, unscanned: bool = False,
            steps_excluded: bool = False, groups: tuple[str, ...] | None = None,
            combined: bool = False, all_groups: bool = False):
    """Which recordings go on which page, and what each page's extent must be.

    ``combined`` asks for pages of the combined stream. The export ships that stream
    (ADR-0023); a folder without it gets no combined page, and nothing is built here.

    ``all_groups`` puts every group on one page per treatment and stream, rows ordered DI,
    OVX, MALE, ORX (``bugarach.groups``) and by slice id within a group. It is for a small
    cohort read as one set (Tony, 2026-10-05: the six September APV+CNQX+GZ recordings, one
    page per stream with all six). The page key's group is :data:`ALL_GROUPS`."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        slices = load_folder(folder)
    manifest = {} if (unscanned or steps_excluded) else read_manifest(folder)
    if groups:
        slices = [sl for sl in slices if group_of(sl) in groups]

    pages: dict[tuple[str, str], list] = defaultdict(list)
    skipped: list[str] = []
    for sl in slices:
        anchor = _anchor_of(sl)
        if anchor is None:
            skipped.append(f"{sl.slice_id} (no {ANCHOR} region to align on)")
            continue
        # TREATMENT 1 DECIDES THE PAGE, AND NOTHING AFTER IT (Tony, 2026-09-15:
        # "treatment 1 is the only one that matters for inclusion on a page").
        # Matching any period put a recording given TTX and then senktide on the
        # senktide page too, where its senktide arrives on a slice already
        # treated — 35 recordings on the senktide pages against the producer's
        # 29 in its senktide-first folder.
        first = treatment_one(sl)
        hit = [t for t in treatments if t == first]
        if not hit:
            skipped.append(f"{sl.slice_id} (treatment 1: {first or 'none'})")
        for t in hit:
            # ONE PAGE PER STREAM, not one page carrying both (Tony, 2026-09-08).
            # fast and slow are different measurements, and stacking them per
            # recording doubled every page while inviting exactly the comparison
            # down the page that "never pooled" exists to prevent. Split, each
            # page is one measurement of six recordings and half the height.
            for sname in sorted(sl.streams):
                if sname == "combined" and not combined:
                    continue
                pages[(ALL_GROUPS if all_groups else group_of(sl), t, sname)].append(
                    (sl, anchor))

    built = {}
    for key, members in pages.items():
        members.sort(key=lambda p: (group_key(group_of(p[0])), p[0].slice_id))
        lo = min(-a for _, a in members)
        # THE FULL RECORDING, not the last event in it. Taking the extent from
        # the last onset ends the page wherever the quietest tail happened to
        # stop firing, so a recording whose high-K+ period runs on in silence is
        # drawn as if the acquisition ended early, and its period bar is cut off
        # mid-bar with nothing to say it was cut. The period bounds are what the
        # producer recorded, so they set the extent and the events sit inside it
        # (Tony, 2026-09-08: "show the full calcium trace length and all
        # treatments").
        hi = max(max([float(np.nanmax(v)) for st in sl.streams.values()
                      for v in st.t50rise if len(v) and np.isfinite(v).any()]
                     + [float(r.end_sec) for r in sl.regions or []]
                     or [a]) - a
                 for sl, a in members)
        # out to a whole minute, so the tick ladder lands on labelled values
        built[key] = dict(members=members,
                          ext=(float(np.floor(lo / 60.0) * 60.0),
                               float(np.ceil(hi / 60.0) * 60.0)))
    return built, manifest, skipped


#: Fills for period labels the shared palette does not know. `REGION_FILL` names
#: this lab's own treatments; a stranger's folder arrives with labels it has never
#: seen, and two unknown labels falling back to the same grey is a lane where the
#: two periods a reader must tell apart cannot be told apart (murderboard
#: 2026-09-07, role 10, on the pilot cohort's APV+CNQX+GZ against high K+).
UNKNOWN_LABEL_FILLS = ("#d08a3a", "#5a9a6a", "#9a5aa0", "#c9a227", "#4a90a4")


def _name_unknown_labels(members):
    """Give each period label the palette does not know a distinct colour, once."""
    from bugarach.ui import diagnostic

    unknown = []
    for sl, _ in members:
        for r in sl.regions or []:
            lab = (r.name or "").strip()
            if lab and lab not in diagnostic.REGION_FILL and lab not in unknown:
                unknown.append(lab)
    for i, lab in enumerate(unknown):
        diagnostic.REGION_FILL[lab] = UNKNOWN_LABEL_FILLS[i % len(UNKNOWN_LABEL_FILLS)]
    return unknown


#: Display names for the lane rows, overriding the viewer's map. `cicada` is the
#: output contract and `locust` is the detector; the viewer still says "sixth",
#: which is a stale label with an open item against it and must not reach a
#: reader outside this project.
LANE_NAMES = {"cicada": "locust"}

#: A PAGE PALETTE, not the viewer's. Tony, 2026-09-08: *"more striking, contrasty
#: colors."* The viewer's inks are a muted qualitative set chosen to sit under a
#: user's attention for an hour; ten of them stacked at a few pixels a row on a
#: printed page is a different problem, and the marks a reader must tell apart
#: are one or two pixels wide. So: full-saturation hues for the six, well spread
#: around the wheel, and the learned family in a gold-to-brown ramp that reads as
#: one kind at a glance while still separating its four members.
LANE_COLORS = {
    "rate": "#0B5FFF", "coact": "#00B3A4", "loco": "#7A00E6",
    # The local-rate threshold (PR #856): amber, the floor-kept form darker.
    "count_local": "#E08E0B", "count_local_floor": "#8A4B08",
    "sce": "#00A100", "cicada": "#FF00A8", "sync": "#FF3B00",
    # A warm ramp, dark to light, well separated at the ends AND in the middle.
    # A first attempt ran four browns from #4A2E00 to #D4A017 and the top two were
    # one colour at a 13 px row height.
    "tube": "#7F0000", "tube_guard": "#D62828",
    "tube_ratio": "#F77F00", "tube_ratio_guard": "#FCBF49",
    "trace": "#5C5C5C", "tiny": "#8C8C8C",
    # The chorus models (the learned family's current names), in the same warm ramp.
    "chorus_norm": "#7F0000", "chorus_gain_norm": "#F77F00",
}

#: A lane key may name a variant of a detector, "<detector> · <variant>" (for example
#: "coact · floor+1"). It takes its detector's colour; a "+N" variant takes it lighter, so the
#: two lanes of one detector read as one family. A lane's label is its key.
LANE_VARIANT_SEP = " · "


def _lighter(hex_color: str, amount: float = 0.45) -> str:
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(c + (255 - c) * amount):02X}" for c in rgb)


def lane_color(lane: str, fallback: str = "#555555") -> str:
    """The colour for one lane key: its detector's, lightened for a "+N" variant."""
    from bugarach.ui.app import COLORS

    if lane in LANE_COLORS:
        return LANE_COLORS[lane]
    base, *parts = lane.split(LANE_VARIANT_SEP)
    c = LANE_COLORS.get(base) or COLORS.get(base, fallback)
    light = any("+" in v or v in LIGHTER_VARIANTS for v in parts)
    return _lighter(c) if light else c


#: Variants drawn lighter than their detector's own-floor lane: the treatment window's calls at
#: the baseline floor (ADR-0008 decision 4), beside the same detector at the window's own floor.
LIGHTER_VARIANTS = ("baseline_floor",)


def lane_key(detector: str, variant, null=None) -> str:
    """The lane a call is drawn in. A detector run at more than one floor
    (``tools/detect_with_floors.py``: ``own_floor`` and ``baseline_floor``) gets one lane per floor,
    so the two runs are never drawn as one. Until 2026-12-13 they were: the pipeline dry run's
    review page put a treatment window's own-floor and baseline-floor calls in one lane, and the two
    could not be told apart. A call with no variant, or one that ran once (``unfloored``), keeps the
    detector's own lane.

    ``null`` names the null the floor was computed under (``floor_null``), given only when the
    detections hold more than one (ADR 2026-12-13-c4e1: rigid20, rigid5 and jitter5 shown side by
    side), so each floor under each null gets its own lane: ``count_sliding · own_floor · jitter5``.
    An unfloored call is the same under every null and keeps one lane."""
    v = (variant or "").strip()
    if v in ("", "unfloored", "NA"):
        return detector
    n = (null or "").strip()
    return f"{detector}{LANE_VARIANT_SEP}{v}" + (f"{LANE_VARIANT_SEP}{n}" if n and n != "NA" else "")


def read_floors(results: Path) -> dict:
    """``(slice_id, region_idx, stream) -> own floor`` from ``tools/detect_with_floors.py``'s
    ``results.json``, for the page header. ``None`` where a window had no floor."""
    rec = json.loads(Path(results).read_text(encoding="utf-8"))
    floors = rec.get("floors") or {}
    nulls = rec.get("nulls") or []
    if len(nulls) > 1:
        # One floor per null, written "rigid20 6 / rigid5 7 / jitter5 8" (ADR 2026-12-13-c4e1).
        acc: dict = defaultdict(list)
        for nl in nulls:
            for sid, per in (floors.get(nl) or {}).items():
                for key, f in per.items():
                    idx, _, stream = key.partition("|")
                    v = (f or {}).get("floor")
                    acc[(sid, idx, stream)].append(f"{nl} {'—' if v is None else v}")
        return {k: " / ".join(v) for k, v in acc.items()}
    out = {}
    for sid, per in floors.items():
        for key, f in per.items():
            idx, _, stream = key.partition("|")
            out[(sid, idx, stream)] = (f or {}).get("floor")
    return out


def detector_lanes(*detections: Path):
    """(slice_id, stream) -> {detector: (onsets, widths)}, in the glossary's order.

    Read straight from the detect step's own output, so the marks on the page
    are the calls in the table and not a second opinion about them.
    """
    from bugarach.detect_folder import DETECTORS
    from bugarach.emit import read_detections

    # ORDER IS THE GLOSSARY'S, THEN ARRIVAL. The six ports have a canonical order
    # and keep it; anything else — a learned model, a detector from outside this
    # project — lands after them in the order its file was given, so the page
    # never reorders itself because a run produced a different set.
    acc: dict = defaultdict(lambda: defaultdict(lambda: ([], [])))
    seen_order: list[str] = []
    rows = [r for path in detections for r in read_detections(path)]
    # The null joins the lane's name only when the calls were floored under more than one.
    many_nulls = len({(r.get("floor_null") or "").strip() for r in rows} - {"", "NA"}) > 1
    seen_unfloored: set = set()
    for r in rows:
        key = (r["slice_id"], str(r["stream"]).strip().lower())
        lane = lane_key(r["detector"], r.get("variant"),
                        r.get("floor_null") if many_nulls else None)
        if many_nulls and lane == r["detector"]:
            # An unfloored call is written once per null; draw it once.
            ident = (key, lane, r["onset_sec"], r.get("width_sec"))
            if ident in seen_unfloored:
                continue
            seen_unfloored.add(ident)
        if lane not in seen_order:
            seen_order.append(lane)
        on, wd = acc[key][lane]
        on.append(float(r["onset_sec"]))
        wd.append(float(r.get("width_sec") or 0.0))
    DETECTORS = list(DETECTORS) + [d for d in seen_order if d not in DETECTORS]
    # EVERY DETECTOR GETS A ROW ON EVERY RECORDING, including the ones that
    # called nothing there. Dropping a silent detector's row silently changes
    # which rows a reader is looking at from one recording to the next, so the
    # eye compares LoCo against SPIKE-synch without noticing, and a detector
    # that found nothing — which is a result — looks like a detector that was
    # never asked. An empty row here means exactly what it should: it ran.
    ran = [d for d in DETECTORS if any(d in per for per in acc.values())]
    out = {}
    for key, per_det in acc.items():
        out[key] = {d: (np.asarray(per_det[d][0] if d in per_det else [], float),
                        np.asarray(per_det[d][1] if d in per_det else [], float))
                    for d in ran}
    return out


#: --lanes-all-streams: a lane's ink is its stream's, matching the two-ink combined raster.
STREAM_LANE_INK = {"fast": "#000000", "slow": "#d55e00", "combined": "#8C8C8C"}


def all_stream_lanes(lanes: dict) -> dict:
    """Every (slice, stream) key gets the slice's lanes from all three streams.

    Lane keys become ``"<detector> · <stream>"``, ordered detector by detector and, within one,
    fast, slow, combined, so each detector's three lanes sit together. The colours are registered
    in :data:`LANE_COLORS` under those keys."""
    streams = ("fast", "slow", "combined")
    by_slice: dict = defaultdict(dict)
    for (sid, st), per in lanes.items():
        by_slice[sid][st] = per
    out = {}
    for sid, per_stream in by_slice.items():
        dets = list(dict.fromkeys(d for st in streams for d in per_stream.get(st, {})))
        merged = {}
        for d in dets:
            for st in streams:
                if d in per_stream.get(st, {}):
                    key = f"{d}{LANE_VARIANT_SEP}{st}"
                    merged[key] = per_stream[st][d]
                    LANE_COLORS[key] = STREAM_LANE_INK[st]
        for st in streams:
            out[(sid, st)] = merged
    return out


def call_line(row: dict) -> str:
    """One call's hover line: its participants and its window's two floors, in co-active ROIs."""
    def n(v):
        return "—" if v in (None, "") else f"{int(float(v))}"
    return (f"{n(row.get('participants'))} participants · own floor {n(row.get('own_floor'))} · "
            f"baseline floor {n(row.get('baseline_floor'))} (co-active ROIs)")


def call_lanes(calls_csv: Path, variant: str = "own_floor"):
    """(slice_id, stream) -> {detector: (onsets, widths, hover lines)}, from
    ``tools/detect_with_floors.py``'s ``calls.csv``.

    Every call a detector made is drawn (ADR-0010 part 6). A detector that takes the floor as its
    own participation minimum ran once per floor, so its lane shows the run at ``variant``; one
    without (rate+context, locust, chorus) ran once, under ``unfloored``, and every call is
    shown. Each call's participants and its window's floors go in the hover, never on the raster.
    """
    import csv

    from bugarach.detect_folder import DETECTORS

    acc: dict = defaultdict(lambda: defaultdict(lambda: ([], [], [])))
    seen_order: list[str] = []
    with Path(calls_csv).open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r.get("variant") not in (variant, "unfloored"):
                continue
            key = (r["slice_id"], str(r["stream"]).strip().lower())
            det = r["detector"]
            if det not in seen_order:
                seen_order.append(det)
            on, wd, info = acc[key][det]
            on.append(float(r["onset_sec"]))
            wd.append(float(r.get("width_sec") or 0.0))
            info.append(call_line(r))
    order = list(DETECTORS) + [d for d in seen_order if d not in DETECTORS]
    ran = [d for d in order if any(d in per for per in acc.values())]
    return {key: {d: (np.asarray(per[d][0] if d in per else [], float),
                      np.asarray(per[d][1] if d in per else [], float),
                      list(per[d][2]) if d in per else [])
                  for d in ran}
            for key, per in acc.items()}


#: PAIRS5 geometry (Tony, 2026-11-04; interface2 `if2_pair_windows`): 5-minute windows and a
#: 2-minute solution delay after a treatment's onset.
PAIRS5_WIN_S = 300.0
PAIRS5_DELAY_S = 120.0


def pairs5_windows(sl) -> list[tuple[float, float, str, int]]:
    """The fireflies before/after windows of one recording, from its own period table.

    ``(start, end, window_id, pair_id)``: ``base_last5`` and ``t1_first5`` (pair 1),
    ``t1_last5`` and ``t2_first5`` (pair 2). Baseline's last 5 min run back from its end;
    a treatment's first 5 min start 2 min after its onset; treatment 1's last 5 min run
    back from its end and never start before its delayed onset. Each window is clipped to
    its period. A recording missing any of the four (one that stops before treatment 2)
    gets none, as fireflies' export leaves it out. The raw period bounds are used,
    not the scored window: that is the regime's definition (Tony, 2026-12-01).
    """
    regs = sorted(sl.regions or [], key=lambda r: float(r.start_sec))
    base = next((i for i, r in enumerate(regs) if (r.name or "").strip() == "baseline"), None)
    if base is None:
        return []
    t1 = regs[base + 1] if base + 1 < len(regs) else None
    t2 = regs[base + 2] if base + 2 < len(regs) else None
    b = regs[base]
    out = []
    b0, b1 = float(b.start_sec), float(b.end_sec)
    out.append((max(b0, b1 - PAIRS5_WIN_S), b1, "base_last5", 1))
    if t1 is not None:
        s, e = float(t1.start_sec), float(t1.end_sec)
        a = s + PAIRS5_DELAY_S
        if a < e:
            out.append((a, min(e, a + PAIRS5_WIN_S), "t1_first5", 1))
            out.append((max(a, e - PAIRS5_WIN_S), e, "t1_last5", 2))
    if t2 is not None:
        s, e = float(t2.start_sec), float(t2.end_sec)
        a = s + PAIRS5_DELAY_S
        if a < e:
            out.append((a, min(e, a + PAIRS5_WIN_S), "t2_first5", 2))
    # ALL FOUR OR NONE. fireflies' export gate leaves out a recording without both pairs
    # (20261020_439 stops at the end of treatment 1); drawing its first pair would say it was
    # compared when it was not.
    return out if len(out) == 4 else []


def build_page(members, *, ext, manifest, width: int, stream: str,
               lanes=None, not_run=(), lane_px: int = None, roi_px: int = None,
               pairs5: bool = False, svg: bool = False):
    """Regions over detector lanes over raster, for ONE stream, per recording."""
    from bugarach import imaging
    from bugarach.detect_folder import folder_analysis_windows
    from bugarach.ui.app import _time_axis_hook
    from bugarach.ui.diagnostic import lane_panel, raster_panel, region_lane_panel
    from bugarach.ui.navigate import navigation_hook

    _name_unknown_labels(members)
    lanes = lanes or {}
    blocks, red_drawn = [], 0
    for sl, anchor in members:
        # A UNIQUE y-DIMENSION PER PANEL. The name is what links y-ranges across
        # panels, so leaving the defaults draws every recording against the ROI
        # count of the largest one on the page — a 19-ROI raster fills the bottom
        # 40% of its band and reads as sparse rather than small, which is the one
        # comparison a constant row height exists to make honest.
        _, wins = folder_analysis_windows(sl)
        panels = [region_lane_panel(sl.regions, ext=ext, width=width,
                                    height=REGION_PAIRS_PX if pairs5 else REGION_PX,
                                    shift=anchor,
                                    ydim=f"region_{sl.slice_id}",
                                    analysis=[(w.win_start, w.win_end) for w in wins],
                                    pairs=pairs5_windows(sl) if pairs5 else None,
                                    gaps=imaging.gaps(sl))]
        for sname in (stream,):
            st = sl.streams.get(sname)
            if st is None:
                continue
            # The detector's calls sit between the periods and the raster they
            # were made on: below the window that says what was going on, above
            # the marks they are a claim about.
            per_det = lanes.get((sl.slice_id, sname), {})
            if per_det or not_run:
                shifted = {d: (v[0] - anchor, *v[1:]) for d, v in per_det.items()}
                row = lane_px or LANE_PX
                n_rows = len(set(per_det) | set(not_run))
                # SIZED TO ITS ROWS, NOT TO lane_panel's FLOOR. The shared panel is
                # max(90, rows x row_px + 46) tall: room for an axis and borders a
                # standalone figure needs and this page strips. With two detectors
                # that floor made the lanes as tall as a 30-cell raster (Tony,
                # 2026-09-21: "the rasters themselves should dominate. the detection
                # has too much white space"). The rows keep their size; the padding goes.
                panels.append(lane_panel(shifted, ext=ext, width=width,
                                         row_px=row, not_run=not_run,
                                         names=LANE_NAMES,
                                         colors={d: lane_color(d)
                                                 for d in set(per_det) | set(not_run)})
                              .opts(height=row * n_rows + LANE_PAD_PX,
                                    backend_opts=TIGHT))
            marked, n_red = [], 0
            if st.label is not None:
                # THE COMBINED STREAM'S TWO INKS: fast in the raster's own ink, slow in
                # the second. `label` is the producer's partition — which stream the
                # export put each onset in — which is what the second ink is reserved for
                # (Tony, 2026-09-22: "rasters with detection (two color)"). A combined
                # page has no field-step manifest entries to compete with it.
                marked = [np.asarray(t, float)[np.asarray(lab) == "slow"] - anchor
                          for t, lab in zip(st.t50rise, st.label)]
            for i in range(st.n_rois if st.label is None else 0):
                rid = (str(sl.roi_ids[i]) if sl.roi_ids is not None
                       and i < len(sl.roi_ids) else str(i + 1))
                hits = manifest.get((sl.slice_id, sname, rid), ())
                marked.append(np.asarray(hits, dtype=float) - anchor)
                n_red += len(hits)
            red_drawn += n_red
            # No y-label: the slice id sits rotated to the left of the block, the
            # stream is in the page title, and the top tick already says the ROI
            # count. A rotated label inside a 30 px raster is clipped anyway.
            panels.append(raster_panel(
                _shift_stream(st, anchor), ext=ext, width=width,
                height=raster_px(st.n_rois, roi_px), name=sname, marked=marked,
                marked_px=(2.0 if st.label is not None else None),
                marked_ink=(SLOW_INK if st.label is not None else None),
                ydim=f"roi_{sl.slice_id}_{sname}", ticks="minimal"
            ).opts(ylabel="", backend_opts=TIGHT))
        blocks.append((sl, panels))

    # ONE X-AXIS PER LINKED GROUP, on the bottom row only (CLAUDE.md). Every
    # panel carrying its own drew the tick ladder and the `t` label eighteen
    # times down a page whose rows share one axis by construction, which is both
    # noise and a lie about how many axes there are. The last raster keeps its
    # own and gets the height back that the others give up.
    flat = [p for _, ps in blocks for p in ps]
    for p in flat[:-1]:
        p.opts(xaxis=None, toolbar=None, backend_opts=TIGHT)
    if flat:
        last_h = flat[-1].opts.get("plot").kwargs.get("height") or 0
        flat[-1].opts(height=last_h + AXIS_PX, toolbar=None)
    # NAVIGATION IS GESTURES ON THE PLOT, SO NO TOOLBAR COMES BACK. Every panel gets the
    # box zoom and the Ctrl+wheel zoom (`ui.navigate`), in time only (ADR-0016).
    for p in flat:
        p.opts(hooks=[_time_axis_hook, navigation_hook])
        if svg:
            # VECTOR, for the printed copy only. Each mark becomes an SVG element, which
            # prints as vector but makes the interactive page slow to zoom and pan.
            # MERGED WITH TIGHT, not in place of it: backend_opts replaces as a whole, and
            # without the zero borders a 22 px period lane is all border and draws nothing.
            p.opts(backend_opts={**TIGHT, "plot.output_backend": "svg"})
    return blocks, red_drawn


def raster_px(n_rois: int, roi_px: int | None = None) -> int:
    return (roi_px or RASTER_PX_PER_ROI) * max(int(n_rois), 1)


#: Page order within a treatment, and so figure order: the two measurements, then the page
#: drawing both. Any other stream name follows, alphabetically.
STREAM_ORDER = ("fast", "slow", "combined")


def stream_key(stream: str) -> tuple[int, str]:
    return ((STREAM_ORDER.index(stream), "") if stream in STREAM_ORDER
            else (len(STREAM_ORDER), stream))


def row_label(sl, *, all_groups: bool = False) -> str:
    """The id at the left of a recording's block, with its group on a page of every group."""
    return f"{group_of(sl)} · {sl.slice_id}" if all_groups else sl.slice_id


def page_title(group: str, members) -> str:
    """The page's group as a reader sees it: on an all-groups page, which groups and how many."""
    if group != ALL_GROUPS:
        return group
    from bugarach.groups import in_group_order

    present = [group_of(sl) for sl, _ in members]
    return "all groups — " + ", ".join(
        f"{present.count(g)} {g}" for g in in_group_order(present)) + " recordings"


def block_heights(slice_id: str, n_rois: int,
                  region_px: int = REGION_PX) -> tuple[int, int]:
    """(data height, label height) for one block, in px.

    The label height is the larger of the two: an id longer than its block gets
    the room it needs as whitespace below the raster, never as a taller raster.
    """
    data = region_px + raster_px(n_rois)
    return data, max(data, int(len(slice_id) * LABEL_PX_PER_CHAR) + 6)


def header_html(group: str, treatment: str, members, ext, folder: Path,
                *, stream: str = "", unscanned: bool = False, ran=(), not_run=(),
                excluded=(), note=None, removed: dict | None = None,
                detections: Path | None = None, roi_px: int | None = None,
                floors: dict | None = None, figure: int | None = None,
                hand_reviewed: bool = False, pairs5: bool = False) -> str:
    """The key, and the provenance. Outside every plot, per the conventions.

    ``hand_reviewed`` is a finished page of a reviewed folder: its key names only what is
    drawn, so no chip for a red mark that cannot occur and no note about detectors not run.

    ``floors`` (from :func:`read_floors`) adds each recording's own floor per window, in
    co-active ROIs, as a header line: a floor is a number about the window, and nothing is drawn
    on the raster."""
    from bugarach.ui.diagnostic import MARKED_INK, PAIR_INK, RASTER_INK, REGION_FILL

    def chip(colour, label, style="border:0.5px solid #fff"):
        return (f"<span style='display:inline-block;width:11px;height:11px;"
                f"background:{colour};vertical-align:-1px;margin-right:5px;"
                f"{style}'></span>{label}")

    seen = []
    for sl, _ in members:
        for r in sl.regions or []:
            lab = (r.name or "").strip()
            if lab and lab not in seen:
                seen.append(lab)
    regions = " &nbsp; ".join(chip(REGION_FILL.get(l, "#9e9e9e"), l) for l in seen)
    from bugarach import imaging
    from bugarach.ui.diagnostic import GAP_INK

    n_gaps = sum(len(imaging.gaps(sl)) for sl, _ in members)
    if n_gaps:
        # Said in the key because a hatched bar is otherwise unexplained, with the count so a
        # reader knows how many to look for at page width. The chip is hatched and dashed like
        # the bar (diagnostic.GAP_INK's note).
        noun = "gap" if n_gaps == 1 else "gaps"
        hatch = f"repeating-linear-gradient(135deg,{GAP_INK} 0 1px,#fff 1px 4px)"
        regions += (" &nbsp; " + chip(hatch, f"artifact blanked ({n_gaps} {noun} on "
                                             "this page; no event can fall in one)",
                                      style=f"border:1px dashed {GAP_INK};"
                                            "box-sizing:border-box"))
    # Built here rather than inline in the f-string below. A newline INSIDE an
    # f-string expression is PEP 701, which is 3.12+; on 3.11 the same source is
    # `SyntaxError: unterminated string literal` at import, so the whole module
    # fails to load and every test in the file errors at collection. Local 3.14
    # accepted it and CI's 3.11 leg did not — this project supports >=3.11.
    red_key = chip(MARKED_INK, "event on a confirmed whole-field brightness step "
                               "(field-step artifact)")
    event_key = chip(RASTER_INK, "event")
    # WHAT WAS DONE ABOUT FIELD STEPS, said on every page including the combined one. The
    # combined page's second ink is the slow label, and until 2026-10-05 that took the slot this
    # line lived in, so an unscanned folder's combined page dropped the warning while its fast
    # and slow pages carried it.
    scan_key = ""
    if unscanned:
        # No red on this page, and the reader has to be told WHY there is none:
        # nobody looked, which is not the same as nothing being there.
        scan_key = ("<b style='color:#b00'>⚠ no field-step scan has been run on this "
                    "folder</b> (the producer's export report says UNCHECKED) — nothing "
                    "is marked, and the absence of red is not evidence of a clean cohort")
    # A FOLDER WHOSE ARTIFACTS WERE ALREADY TAKEN OUT GETS NO LINE ABOUT IT. Until 2026-12-01
    # the header counted "field-step artifacts removed by the producer" and, briefly, events
    # "removed by human review". Tony, on the revised-study pages: "that line will get me
    # hanged. Very poorly worded and sounds like I just deleted events" — a count of
    # removals with no account of why reads as data thrown away. What was excluded and why is
    # the producer's README and manifest, which travel with the folder; the page draws events.
    if stream == "combined":
        # The second ink means the slow label here, and nothing else on this page.
        event_key = chip(RASTER_INK, "fast onset")
        red_key = chip(SLOW_INK, "slow onset — every onset of both streams, one stream, "
                                   "nothing merged away")
        if scan_key:
            red_key += f"<div style='margin:3px 0 0'>{scan_key}</div>"
    elif scan_key:
        red_key = scan_key
    elif hand_reviewed or removed is not None:
        red_key = ""  # no red can be drawn, so no red in the key
    from bugarach.ui.app import COLORS, TITLES

    if ran:
        det_key = (
            "<div style='margin:4px 0 0;color:#444'>detector lanes, one block per "
            "stream, between the periods and the raster they were called on: &nbsp; "
            + " &nbsp; ".join(
                chip(lane_color(d),
                     LANE_NAMES.get(d, TITLES.get(d, d)))
                for d in ran))
        if excluded:
            det_key += (
                " &nbsp;&nbsp; <span style='color:#777'>left off this page to save "
                "space: <b>" + ", ".join(
                    LANE_NAMES.get(d, TITLES.get(d, d)) for d in excluded)
                + "</b> — their calls are still in the files above</span>")
        if not_run:
            det_key += (
                " &nbsp;&nbsp; " + chip("#d8d8d8", "")
                + "<b>" + ", ".join(LANE_NAMES.get(d, TITLES.get(d, d)) for d in not_run) + "</b> — "
                "trained in the bake-off and <b>not runnable on real data</b>: nothing "
                "persists a trained model, so these rows are grey rather than empty, "
                "because an empty lane would say the detector ran and found nothing")
        det_key += "</div>"
    elif hand_reviewed:
        det_key = ""
    else:
        det_key = ("<div style='margin:4px 0 0;color:#444'>no detector was run — "
                   "pass <code>--detections</code> to draw the calls</div>")
    src = "".join(f" &nbsp;·&nbsp; {d.parent.name}/{d.name}" for d in (detections or []))
    note_html = (f"<div style='margin:4px 0 0;color:#b00'>⚠ {note}</div>") if note else ""
    if floors:
        per = []
        for sl, _ in members:
            ws = [f"{r.name or r.slot} {floors[(sl.slice_id, str(r.slot), stream)]}"
                  for r in sl.regions
                  if floors.get((sl.slice_id, str(r.slot), stream)) is not None]
            per.append(f"<b>{sl.slice_id}</b>: {', '.join(ws) if ws else 'no floor'}")
        note_html += ("<div style='margin:4px 0 0;color:#444'>own floor per window "
                      "(co-active ROIs; floor + 1 is one more): " + " &nbsp;·&nbsp; ".join(per)
                      + "</div>")
    fig = f"Figure {figure}. " if figure else ""
    if pairs5:
        scored_key = chip("#222222", "the window bugarach scores (coordination: 2-min solution "
                                     "delay, 15–20 min), under its period bar")
        pairs_key = (
            "<div style='margin:4px 0 0;color:#444'>bottom strip, fireflies before/after "
            "windows (PAIRS5, 5 min, 2-min solution delay; hover for the name): &nbsp; "
            + chip(PAIR_INK[1], "pair 1: base_last5 → t1_first5") + " &nbsp; "
            + chip(PAIR_INK[2], "pair 2: t1_last5 → t2_first5")
            + " &nbsp; <span style='color:#777'>t1_last5 runs back from the end of the whole "
              "treatment-1 period, not from the end of the scored window; a recording without "
              "all four windows has none, as fireflies leaves it out</span></div>")
    else:
        scored_key = chip("#222222", "the window actually scored, along the bottom of its "
                                     "period bar")
        pairs_key = ""
    return (
        f"<div style='font:13px system-ui,sans-serif;color:#111;margin:0 0 6px'>"
        f"<b style='font-size:16px'>{fig}{page_title(group, members)} · {treatment} · "
        f"{stream}</b> &nbsp;—&nbsp; "
        f"{len(members)} recording{'' if len(members) == 1 else 's'}, each row one recording, "
        f"<b>t = 0 is the end of that recording's baseline</b>"
        f"<div style='margin:5px 0 0;color:#444'>"
        f"{event_key} &nbsp; "
        f"{red_key}"
        f"</div>"
        f"{note_html}"
        f"<div style='margin:4px 0 0;color:#444'>regions: {regions} &nbsp;&nbsp; "
        f"{scored_key}"
        f"</div>"
        f"{pairs_key}"
        f"{det_key}"
        f"<div style='margin:5px 0 0;color:#777;font-size:11px'>"
        f"{folder.name}{src} &nbsp;·&nbsp; extent {ext[0] / 60:.0f}m to +{ext[1] / 60:.0f}m, "
        f"the full recorded length of the longest recording &nbsp;·&nbsp; "
        f"raster height is proportional to ROI count ({roi_px or RASTER_PX_PER_ROI} px per ROI); "
        f"slice id at the left of each recording</div></div>")


#: The PDF's plots are bitmaps (bokeh draws on a canvas), embedded at this device pixel
#: ratio. At 1 a raster row is 3 image pixels and a phone zoom shows blocks (Tony,
#: 2026-12-01, reviewing the first revised-study PDFs on his phone); at 4 it is 12.
PDF_SCALE = 4


def render_pdf(html_path: Path, out: Path, *, scale: int = PDF_SCALE,
               width: int = PAGE_PX) -> bool:
    """One tall PDF page of the whole figure. False when no browser is available."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": width + 300, "height": 1200},
                                    device_scale_factor=scale)
            page.goto(html_path.resolve().as_uri())
            page.wait_for_timeout(2500)  # bokeh draws after load
            height = page.evaluate("document.documentElement.scrollHeight")
            tmp = out.with_name(out.name + ".part")
            page.pdf(path=str(tmp), width=f"{width + 300}px", height=f"{height + 40}px",
                     print_background=True)
            browser.close()
        os.replace(tmp, out)  # write-then-replace, as for the page: out is in Dropbox
        return True
    except Exception as exc:  # a missing PDF must not cost the page
        print(f"(no PDF: {exc})", file=sys.stderr)
        return False


def _assemble(a, group, treatment, stream, spec, *, manifest, lanes, not_run, ran, removed,
              floors, figure, folder, svg: bool = False):
    """Header and one block per recording, as Panel items; and the red marks drawn."""
    import panel as pn

    blocks, red = build_page(spec["members"], ext=spec["ext"],
                             manifest=manifest, width=a.width, stream=stream,
                             lanes=lanes, not_run=not_run, lane_px=a.lane_px,
                             roi_px=a.roi_px, pairs5=a.pairs5, svg=svg)
    items = [pn.pane.HTML(header_html(group, treatment, spec["members"],
                                      spec["ext"], folder, stream=stream,
                                      unscanned=a.unscanned, ran=ran,
                                      not_run=not_run, excluded=a.exclude,
                                      detections=a.detections, note=a.note,
                                      removed=removed, roi_px=a.roi_px,
                                      floors=floors, figure=figure,
                                      hand_reviewed=a.hand_reviewed,
                                      pairs5=a.pairs5))]
    for sl, panels in blocks:
        # THE ID, ROTATED, IN ITS OWN COLUMN — an HTML block and not the
        # raster's y-label. As a y-label it is clipped to the plot's height:
        # at 116 px it came out as "0240827a55", and a truncated identifier
        # still looks like an answer. Its own column is as tall as the id
        # needs, and a block shorter than that gets the difference as space.
        st = sl.streams.get(stream)
        # On a page holding every group, each row says which group it is.
        row_id = row_label(sl, all_groups=group == ALL_GROUPS)
        data_h, label_h = block_heights(row_id, st.n_rois if st else 0,
                                        region_px=REGION_PAIRS_PX if a.pairs5 else REGION_PX)
        label = pn.pane.HTML(
            f"<div style='height:{label_h}px;width:{LABEL_COL_PX}px;"
            f"display:flex;align-items:center;justify-content:center'>"
            f"<span style='writing-mode:vertical-rl;transform:rotate(180deg);"
            f"font:600 10px system-ui,sans-serif;color:#111;white-space:nowrap'>"
            f"{row_id}</span></div>",
            width=LABEL_COL_PX, height=label_h, margin=(0, 0, 0, 0))
        col = [pn.pane.HoloViews(p, margin=0, linked_axes=True) for p in panels]
        if label_h > data_h:
            col.append(pn.Spacer(height=label_h - data_h, margin=0))
        items.append(pn.Row(label, pn.Column(*col, margin=0),
                            margin=(0, 0, BLOCK_GAP_PX, 0)))
    return items, red


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--folder", default=None,
                    help="path to the flagged review copy (default: resolve by name)")
    ap.add_argument("--out", default=None,
                    help="destination directory (default: the darkroom)")
    ap.add_argument("--also", default=None, help="write a second copy here")
    ap.add_argument("--pairs5", action="store_true",
                    help="also mark fireflies' 5-min before/after windows (PAIRS5: base_last5, "
                         "t1_first5, t1_last5, t2_first5) in a strip below the scored window, "
                         "computed from the folder's own period table (Tony, 2026-12-01: a review "
                         "raster marks both timing regimes)")
    ap.add_argument("--treatments", nargs="+", default=list(DEFAULT_TREATMENTS),
                    help=f"one page per group per treatment (default: "
                         f"{' '.join(DEFAULT_TREATMENTS)})")
    ap.add_argument("--width", type=int, default=PAGE_PX)
    ap.add_argument("--png", action="store_true",
                    help="also write a flat .png beside each page (needs playwright chromium). "
                         "Off by default: the page is the .html (Tony, 2026-10-12)")
    ap.add_argument("--no-png", action="store_true",
                    help="accepted and ignored: HTML only is the default now, and commands "
                         "written before 2026-10-12 still pass it")
    ap.add_argument("--unscanned", action="store_true",
                    help="the folder was NEVER scanned for field steps (producer: "
                         "UNCHECKED), so it has no manifest. Draw it with no red and "
                         "say so in the header. Needs --folder.")
    ap.add_argument("--hand-reviewed", action="store_true",
                    help="the folder has no manifest because a person reviewed every recording "
                         "by hand and the producer removed what they marked (Tony, 2026-10-12, "
                         "on the two 2026 pilots: every minute of every ROI). Drawn as "
                         "--unscanned draws it, with no red, and WITHOUT the no-scan warning, "
                         "which would be false. Needs --folder.")
    ap.add_argument("--steps-excluded", action="store_true",
                    help=f"draw the ANALYSIS dataset, field-step artifacts already "
                         f"removed (default: the '{EXCLUDED_ROLE}' export). No red; the header "
                         f"counts what {EXCLUDED_MANIFEST} says was removed.")
    ap.add_argument("--groups", nargs="+", default=None, metavar="GROUP",
                    help="only these groups (e.g. DI) — for rendering one page to review")
    ap.add_argument("--all-groups", action="store_true",
                    help="one page per treatment and stream with every group on it, rows "
                         "ordered DI, OVX, MALE, ORX and each labelled with its group — for "
                         "a small cohort read as one set (default: one page per group)")
    ap.add_argument("--detections", default=None, nargs="+", type=Path,
                    help="one or more detections.csv — detect's own, and any other "
                         "file in the same contract (a learned run, say). Draws a "
                         "detector lane block between the periods and each raster.")
    ap.add_argument("--exclude", nargs="*", default=(), metavar="DETECTOR",
                    help="detectors to leave off the page. Their calls stay in the "
                         "files this reads — this is page space, not a data decision.")
    ap.add_argument("--lane-px", type=int, default=None,
                    help=f"height of one detector row in px (default {LANE_PX})")
    ap.add_argument("--streams", nargs="+", default=None, metavar="STREAM",
                    help="only these streams' pages (default: every stream). Tony, "
                         "2026-09-21: fast only until the slow bench's run has finished")
    ap.add_argument("--png-scale", type=int, default=3,
                    help="device pixel ratio of the flat PNG (default 3; 6 doubles it — "
                         "Tony, 2026-09-21. A tall page can reach Chromium's ~16k px "
                         "screenshot limit)")
    ap.add_argument("--pdf", action="store_true",
                    help="also write a one-page .pdf beside each page (needs playwright "
                         "chromium)")
    ap.add_argument("--pdf-scale", type=int, default=PDF_SCALE,
                    help=f"device pixel ratio the plots are embedded at in the PDF (default "
                         f"{PDF_SCALE}; at 1 a phone zoom breaks the rows into blocks)")
    ap.add_argument("--roi-px", type=int, default=None,
                    help=f"raster height per ROI in px (default {RASTER_PX_PER_ROI}). "
                         f"Still proportional to the ROI count, so ink density reads the "
                         f"same down the page; a larger value lets the raster dominate a "
                         f"page with few detector lanes")
    ap.add_argument("--note", default=None,
                    help="one extra line for the header — a caveat this page must "
                         "carry that the files it reads cannot tell it")
    ap.add_argument("--not-run", nargs="*", default=None, metavar="DETECTOR",
                    help="detectors to show as rows that never ran (grey, labelled), "
                         "so their absence is visible rather than silent. Defaults to "
                         "the learned models when --detections is given, because "
                         "nothing persists a trained model.")
    ap.add_argument("--floors", type=Path, default=None,
                    help="results.json from tools/detect_with_floors.py: put each recording's "
                         "own floor per window, in co-active ROIs, in the page header")
    ap.add_argument("--calls", type=Path, default=None,
                    help="calls.csv from tools/detect_with_floors.py: draw every call it lists, "
                         "each with its participants and its window's floors in the lane's "
                         "hover (ADR-0010 part 6). Replaces --detections for the detectors it "
                         "contains")
    ap.add_argument("--signal", default=None, choices=("roi", "pensub"),
                    help="the export's signal, for the page names (default: the folder's "
                         "`signal` in current_export.toml)")
    ap.add_argument("--win", default=None,
                    help="the export's analysis window, e.g. win20min or long_window_20 "
                         "(default: the folder's `win` in current_export.toml)")
    ap.add_argument("--source", default=None,
                    help="pilot-YYYYMMDD for a pilot cohort, or none for the main series "
                         "(default: the folder's `source` in current_export.toml)")
    ap.add_argument("--thr", default=None,
                    help="the detection threshold for the page names, e.g. thr4x (default: the "
                         "one the export folder's own name states)")
    ap.add_argument("--name-treatment", default=None, metavar="TREATMENT",
                    help="the treatment as the page NAMES say it, in the filename scheme's own "
                         "terms, e.g. apv+cnqx-then-gz for a cohort given a sequence (default: "
                         "treatment 1). Needs exactly one --treatments value; changes no page's "
                         "contents")
    ap.add_argument("--calls-variant", default="own_floor",
                    help="which run to draw for detectors that take the floor as their own "
                         "minimum (default own_floor); the rest ran once and are all drawn")
    ap.add_argument("--lanes-all-streams", action="store_true",
                    help="every page carries each detector's calls on the fast, slow AND combined "
                         "streams, one lane per detector and stream, grouped by detector (Tony, "
                         "2026-12-23: the two-ink combined raster with both designs' lanes for "
                         "each stream). Lane colour is the stream's: fast in the raster's ink, "
                         "slow in the slow ink, combined grey")
    a = ap.parse_args(argv)
    floors = read_floors(a.floors) if a.floors else None
    if a.calls:
        from detect_with_floors import PARTICIPANTS_RULE

        rule = (f"Hover a call for its participants ({PARTICIPANTS_RULE}) and its window's "
                f"floors. Every call is drawn; no floor removes one.")
        a.note = f"{a.note} {rule}" if a.note else rule

    if a.name_treatment and len(a.treatments) != 1:
        ap.error("--name-treatment names the pages of ONE treatment; pass exactly one "
                 "--treatments value with it")
    if a.hand_reviewed and a.unscanned:
        ap.error("--hand-reviewed and --unscanned contradict each other: one says a person "
                 "looked at everything, the other that nobody looked")
    # No manifest either way, so the folder is found and read the same way; only the header
    # differs, and it takes a.unscanned alone.
    no_manifest = a.unscanned or a.hand_reviewed
    folder = resolve_folder(a.folder, unscanned=no_manifest,
                            steps_excluded=a.steps_excluded)
    removed = read_removed(folder) if a.steps_excluded else None
    facts = naming_facts(folder, {k: getattr(a, k) for k in (*NAME_FACTS, "thr")})
    if a.out:
        dest = Path(a.out).expanduser()
    else:
        root = paths.darkroom(create=True)
        if root is None:
            print(paths.unresolved_message(), file=sys.stderr)
            return 2
        # Named for what is in it, not for the branch that made it.
        # A separate folder for the excluded pages: same filenames, different
        # data, and overwriting the flagged review in place would lose it.
        dest = root / ("rasters_by_group_and_treatment_baseline_aligned"
                       + ("_steps_excluded" if a.steps_excluded else ""))
    dest.mkdir(parents=True, exist_ok=True)

    import panel as pn

    pages, manifest, skipped = measure(folder, tuple(a.treatments),
                                       unscanned=no_manifest,
                                       steps_excluded=a.steps_excluded,
                                       groups=tuple(a.groups) if a.groups else None,
                                       combined=bool(a.streams and "combined" in a.streams),
                                       all_groups=a.all_groups)
    if not pages:
        print("no (group, treatment) page has any recording", file=sys.stderr)
        return 1
    # EVERY NAME BEFORE ANY PAGE. A group or treatment with no registered code would
    # otherwise stop the run halfway, with some pages written and the rest not.
    from naming.artifact_name import NameError_
    names, unnamed = {}, []
    for key, spec in pages.items():
        try:
            names[key] = page_filename(facts, *key, spec["members"],
                                       name_treatment=a.name_treatment)
        except NameError_ as exc:
            unnamed.append(f"  {key[0]} / {key[1]} / {key[2]}: {exc}")
    if unnamed:
        print("cannot name these pages under the filename scheme (tools/naming/), so none "
              "were drawn:\n" + "\n".join(unnamed), file=sys.stderr)
        return 2

    lanes = detector_lanes(*a.detections) if a.detections else {}
    if a.calls:
        for key, per in call_lanes(a.calls, a.calls_variant).items():
            lanes.setdefault(key, {}).update(per)
    if a.exclude:
        drop = set(a.exclude)
        lanes = {k: {d: v for d, v in per.items() if d not in drop}
                 for k, per in lanes.items()}
    if a.lanes_all_streams:
        lanes = all_stream_lanes(lanes)
    ran = list(dict.fromkeys(d for per in lanes.values() for d in per))
    not_run = tuple(a.not_run) if a.not_run is not None else ()

    written, total_red, figure = [], 0, 0
    for (group, treatment, stream), spec in sorted(
            pages.items(), key=lambda kv: (group_key(kv[0][0]), kv[0][1], stream_key(kv[0][2]))):
        if a.streams and stream not in a.streams:
            continue
        # Numbered in the order the run writes them (CLAUDE.md: number every figure).
        figure += 1
        html = dest / names[(group, treatment, stream)]
        items, red = _assemble(a, group, treatment, stream, spec, manifest=manifest,
                               lanes=lanes, not_run=not_run, ran=ran, removed=removed,
                               floors=floors, figure=figure, folder=folder)
        total_red += red

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td) / "p.html"
            # write-then-replace: the darkroom is inside Dropbox, and writing in
            # place is what produced its 188 MB of hash-named orphans.
            # A SCROLL GUTTER. The plots span the page, so there was nowhere to rest the
            # cursor and scroll without landing on a plot (Tony, 2026-09-21: "need a
            # little space on the left so there is a place to put the cursor to scroll").
            pn.Column(*items, margin=(0, 0, 0, SCROLL_GUTTER_PX)).save(str(tmp))
            shot = None
            if a.png:
                # THE PNG IS TAKEN BEFORE THE NAVIGATION GOES IN. The bar that names the
                # gestures sticks to the bottom of the window, and in a screenshot it is
                # a row of buttons nobody can press.
                from make_diagnostic import _render_png
                shot = html.with_suffix(".png")
                if not _render_png(tmp, shot, scale=a.png_scale):
                    shot = None
                    print("(no PNG: pip install playwright && python -m playwright "
                          "install chromium)", file=sys.stderr)
            pdf = None
            if a.pdf:
                # THE PDF IS VECTOR: the same page built again with every plot drawn as SVG
                # (Tony, 2026-12-01, on the first PDFs: "PDF is vector?" — they were canvas
                # bitmaps). The interactive page keeps the canvas, which zooms fast.
                vec, _ = _assemble(a, group, treatment, stream, spec, manifest=manifest,
                                   lanes=lanes, not_run=not_run, ran=ran, removed=removed,
                                   floors=floors, figure=figure, folder=folder, svg=True)
                vtmp = Path(td) / "v.html"
                pn.Column(*vec, margin=(0, 0, 0, SCROLL_GUTTER_PX)).save(str(vtmp))
                pdf = html.with_suffix(".pdf")
                if not render_pdf(vtmp, pdf, scale=a.pdf_scale, width=a.width):
                    pdf = None
                    print("(no PDF: pip install playwright && python -m playwright "
                          "install chromium)", file=sys.stderr)
            from bugarach.ui.navigate import add_navigation
            tmp.write_text(add_navigation(tmp.read_text(encoding="utf-8")),
                           encoding="utf-8")
            os.replace(tmp, html)
        written.append(html)
        if shot is not None:
            written.append(shot)
        if pdf is not None:
            written.append(pdf)
        print(f"  {group:9s} {treatment:9s} {len(spec['members']):2d} recording(s), "
              f"{red:3d} red, extent {spec['ext'][0] / 60:+.0f}m..{spec['ext'][1] / 60:+.0f}m")

    if a.also:
        alt = Path(a.also).expanduser()
        alt.mkdir(parents=True, exist_ok=True)
        for p in written:
            (alt / p.name).write_bytes(p.read_bytes())

    in_manifest = sum(len(v) for v in manifest.values())
    print(f"\nread   {folder}")
    print(f"wrote  {len(written)} file(s) -> {dest}")
    if skipped:
        # Said out loud, every run. A recording that is on no page is invisible,
        # and a reader who does not know that will read these eight pages as the
        # whole corpus.
        print(f"\n{len(skipped)} recording(s) on NO page "
              f"(treatment 1 is not {'/'.join(a.treatments)}):")
        for s in sorted(skipped):
            print(f"  {s}")
    if removed is not None:
        print(f"\nsteps-excluded: no red drawn; {sum(removed.values())} events listed "
              f"as removed in {EXCLUDED_MANIFEST}")
    else:
        print(f"\nred marks {total_red} drawn / {in_manifest} in {MANIFEST} "
              f"(a recording on two pages is drawn on both)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

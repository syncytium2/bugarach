"""Does this folder conform to the import contract? — the producer's own check.

``docs/export_folder_spec.md`` tells a producer what to write. This tells them
whether they wrote it, without needing anyone on this side to look. That is the
whole design goal: a contract nobody can test against is a contract enforced by
correspondence, and the failures it lets through are the quiet ones — a window
that never arrived, a `slice_id` off by a character, an ROI population smaller
than the microscope saw.

It reports rather than judges. Every check names the file and the line, counts
what it found, and separates **can't read this** from **read it, and here is what
you may not have meant** — because most conformance failures parse perfectly.

**Its verdict is binding on the rest of the app.** A folder this says is
conforming is one ``bugarach detect`` will score, and a recording it refuses is
one ``detect`` refuses for the same stated reason — because both ask
:func:`bugarach.detect_folder.folder_analysis_windows`, the one resolver, rather
than each deriving windows from the same rules read twice.
"""

from __future__ import annotations

import csv
import textwrap
import warnings
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from bugarach.detect_folder import folder_analysis_windows
from bugarach.io import NO_EVENT, NOT_RECORDINGS, RESERVED, RESULTS, load_folder
from bugarach.windows import SCAFFOLD_LABEL


#: The notes a recording can carry, as fixed strings.
#:
#: **Fixed because they repeat, and repetition is what made this report
#: unreadable.** On the lab's own 84-recording export, `bugarach check` printed
#: 166 lines of which 76 were byte-identical copies of one 40-word advisory,
#: and the verdict — the answer to the question the command asks — was the last
#: line of the file. A folder that is fine read like a fault log. So a note is
#: now a short invariant sentence, its explanation lives once in
#: ``NOTE_DETAIL``, and ``format_report`` says it once and names how many
#: recordings it covers.
NO_FRAME_INTERVAL = "no frame interval — bugarach will ask for it"
NO_WINDOWS = "no treatment windows — analysed as one whole-recording window"
ANALYSIS_WINDOWS_SUPPLIED = "analysis windows supplied — scored as given"
RAW_BOUNDS_SCORED = "no analysis windows — the raw period bounds are scored as given"
NO_SILENCE_DECLARED = "no ROI declared with no events"
NO_WIDTH = "no per-event width"
PART_WIDTH = "some streams carry no per-event width"

#: The folder-level half of "there are no periods here". Named so
#: :data:`PROMOTED` can suppress it: with the header saying it at length, this
#: printed the same fact a third time.
NO_REGIONS_FILE = ("no regions.csv — allowed; every recording is then analysed "
                   "as one unlabelled window spanning its own extent.")

#: Notes promoted out of the notes block and into the header by
#: :func:`_hard_tell`. They are the two things stage one of the loop asks a user
#: for, and as notes they printed at line 91 of 94 on the lab's own export.
#: Kept in ``RecordingReport.notes`` and ``FolderReport.notes`` so a
#: programmatic caller still sees them — only the rendering moved.
PROMOTED = (NO_WINDOWS, RAW_BOUNDS_SCORED, NO_REGIONS_FILE)

#: The long half of each note, said once per folder rather than once per
#: recording. Keyed by the note itself.
NOTE_DETAIL = {
    NO_SILENCE_DECLARED: (
        f"If every ROI in those recordings fired, this is right. If some were "
        f"quiet they are missing from the population, every per-ROI figure "
        f"computed from it is too high, and nothing downstream can tell — "
        f"write them as time_sec = {NO_EVENT[1].upper()}."),
    ANALYSIS_WINDOWS_SUPPLIED: (
        "This project's wash-in delay and duration caps are not applied to "
        "them; your bounds are used exactly as sent."),
    RAW_BOUNDS_SCORED: (
        "start_sec and end_sec are scored verbatim — no wash-in delay, no "
        "duration cap, no baseline measured backward from its end, and no "
        "exemption for a label containing \"hi\". Those encode this project's "
        "protocol and are not applied to yours. If the part of a period you "
        "want scored is narrower than the period itself, say so in "
        "analysis_start_sec / analysis_end_sec."),
    # Scoped to the reader, and named per ADR-0002. Both producer-facing documents
    # were corrected on 2026-08-28 (export contract revision 8) to say "runs in
    # `bugarach detect`", because the browser viewer's locust declines without a
    # peak — this string was the last copy still claiming it flatly, and it is the
    # one a producer actually reads. "CICADA" here named the upstream tool for a
    # detector ADR-0002 renamed; the identifier `cicada` is untouched.
    NO_WIDTH: (
        "width_sec is asked for and not required, so this folder conforms and "
        "every detector runs in bugarach detect. What it cannot do is score "
        "per-event durations: the coactivity detector's per-event mode has nothing "
        "to read, and no other column implies a width. In the browser viewer, which "
        "runs per-event by default, it also needs a peak. Send width_sec with "
        "the width_def naming the rule that produced it, and send peak_sec if "
        "you have it."),
    PART_WIDTH: (
        "Width is per stream, so a stream without one is simply not available "
        "to per-event duration scoring while the others are."),
    NO_FRAME_INTERVAL: (
        "Three of the six detectors build their analysis grid from it, it is a "
        "property of the microscope, and there is no default — so bugarach "
        "asks rather than guessing. Put it in slices.csv to stop being asked."),
}


@dataclass
class RecordingReport:
    """What one recording file turned out to hold."""

    slice_id: str
    n_rois: int = 0
    n_events: int = 0
    n_silent: int = 0
    streams: list[str] = field(default_factory=list)
    windows: list[str] = field(default_factory=list)
    frame_interval: str | None = None
    #: the producer's own name(s) for the rule behind width_sec, one per stream
    width_defs: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


#: The producer's record that each ROI label is bound to its own events (revision 14).
#: The name is the one registered in armory naming (armory PR #61, 2026-12-10).
IDENTITY_FILE = "roi_identity.tsv"


@dataclass
class Comparison:
    """One recording held against its copy in an earlier export, ROI by ROI.

    An ROI is matched by its events: the same event times in every stream. That is
    the only identity two folders share, and it is exactly what a label bound to the
    wrong cell breaks (20261023_452, 2026-12-09: eight labels shifted one place).
    """

    slice_id: str
    same: int = 0          # same label (after roi_map) and the same events
    renumbered: int = 0    # a roi_map.csv row maps it, and the events agree
    changed: int = 0       # same label, different events: a re-export can do this
    #: with a tolerance: same label, its events matched its own earlier ones better
    #: than any other ROI's (a re-segmentation moves every event a little)
    held: int = 0
    #: with a tolerance: per held label, the share of its events within the tolerance
    #: of its own earlier events
    own_share: list[float] = field(default_factory=list)
    new: list[str] = field(default_factory=list)    # in this folder, not in the earlier one
    gone: list[str] = field(default_factory=list)   # in the earlier one, not in this
    #: changes nothing in either folder explains. Each one fails the comparison.
    unexplained: list[str] = field(default_factory=list)

    @property
    def quiet(self) -> bool:
        return not (self.changed or self.new or self.gone or self.unexplained)


@dataclass
class FolderReport:
    folder: Path
    recordings: list[RecordingReport] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    #: "roi_identity.tsv: 14 of 14 recordings PASS" when the folder carries the record
    identity: str | None = None
    #: the earlier export this folder was compared with (``--against``), if any
    against: Path | None = None
    #: seconds; set when labels were matched by event coincidence rather than exactly
    tolerance: float | None = None
    comparisons: list[Comparison] = field(default_factory=list)
    #: recordings or roi_map rows that exist on one side only, said once per folder
    against_notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors and all(r.ok for r in self.recordings)

    @property
    def unexplained(self) -> int:
        return sum(len(c.unexplained) for c in self.comparisons)

    @property
    def n_ok(self) -> int:
        return sum(1 for r in self.recordings if r.ok)


def _header(path: Path) -> list[str]:
    with path.open(newline="") as f:
        return next(csv.reader(f), [])


#: The dead-ROI rule this project analyses under (Tony, 2026-12-13; ADR 2026-12-13-5d0a): an ROI
#: with no event anywhere in the recording, fast or slow, is dead, and one event anywhere keeps it.
#: The producer calls it the rule's full-trace mode. Its windowed mode also rejects an ROI that is
#: silent in the judged windows but has events elsewhere, which leaves quiet live cells out of the
#: population and every per-ROI rate and floor high: the provisional SENK/TTX folder of 2026-12-13
#: was built that way, and lost up to 64 live ROIs.
#:
#: Only the producer's explicit ``mode`` field counts. Until interface2 PR #69 (2026-12-13) its
#: export wrote "full-trace" into every manifest's rule text whatever actually ran, so the words of
#: ``rule`` cannot tell the two modes apart.
DEAD_ROI_FULL_TRACE = "full_trace"


def dead_roi_rule_error(folder) -> str | None:
    """Why the folder fails the dead-ROI rule check, or ``None`` when it passes.

    Read from the producer's ``manifest.json``: ``screens.dead_roi.mode`` must be ``full_trace``.
    Windowed fails, and so does a manifest with no ``mode``, whatever its ``rule`` text says (see
    :data:`DEAD_ROI_FULL_TRACE`). A folder with no ``manifest.json`` is another producer's and is
    not judged here."""
    import json

    m = Path(folder) / "manifest.json"
    if not m.is_file():
        return None
    try:
        man = json.loads(m.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        return f"manifest.json cannot be read, so the dead-ROI rule cannot be checked: {exc}"
    dr = ((man.get("screens") or {}).get("dead_roi")) if isinstance(man, dict) else None
    if not isinstance(dr, dict):
        return ("manifest.json does not record the dead-ROI step (screens.dead_roi), so the "
                "dead-ROI rule cannot be checked")
    mode = str(dr.get("mode") or "").strip().lower().replace("-", "_").replace(" ", "_")
    if mode == DEAD_ROI_FULL_TRACE:
        return None
    if not mode:
        return ("dead-ROI rule: manifest.json does not record the dead-ROI step's mode "
                "(screens.dead_roi.mode), so whether it was full-trace cannot be checked. Its rule "
                "text is not evidence: exports before interface2 PR #69 wrote 'full-trace' there "
                "whatever ran. Ask the producer for the folder rebuilt with the mode recorded "
                "(ADR 2026-12-13-5d0a)")
    said = f"mode {dr.get('mode')!r}"
    return (f"dead-ROI rule: the folder's dead-ROI step is not full-trace ({said}). This project "
            f"keeps any ROI with one event anywhere in the recording, fast or slow, and rejects "
            f"only an ROI with none (ADR 2026-12-13-5d0a). A windowed verdict drops quiet live "
            f"ROIs, and every per-ROI rate and floor comes out high. Ask the producer for the "
            f"folder rebuilt with the full-trace rule")


def check_folder(folder, against=None, tolerance: float | None = None) -> FolderReport:
    """Read a folder as the contract and report what conformed.

    Errors are things that stop a recording being read at all. Notes are things
    that read fine and are probably not what the producer meant — a population
    with no silent ROIs declared, a table that missed a recording, an interval
    nobody supplied. Notes never fail the check; they are what a human should
    look at before believing the numbers.

    When the folder carries ``roi_identity.tsv`` (revision 14), every recording
    needs a row in it saying PASS, with the ROI count the file actually holds.

    ``against`` names an earlier export of the same recordings. Each recording
    is then held against its copy there ROI by ROI (:func:`compare`), and an ROI
    whose label moved with no ``roi_map.csv`` row saying so is counted in
    ``FolderReport.unexplained``. That is a second verdict beside conformance:
    the folder can conform and still have arrived with its labels on the wrong
    cells.

    ``tolerance`` (seconds) is for an earlier export of the same cells segmented
    differently, where every event moves a little and none matches exactly: each
    label is then matched by event coincidence (:func:`compare_tolerant`).
    """
    folder = Path(folder)
    rep = FolderReport(folder=folder)

    if not folder.is_dir():
        rep.errors.append(f"{folder} is not a folder")
        return rep

    files = sorted(p for p in folder.glob("*.csv") if p.name not in NOT_RECORDINGS)
    if not files:
        rep.errors.append(
            f"no recording files. A folder holds one CSV per recording, named "
            f"by the recording; only {', '.join(RESERVED)} are reserved, and "
            f"result files ({', '.join(RESULTS)}) are skipped. "
            f"Found: {sorted(p.name for p in folder.glob('*.csv')) or 'no CSVs at all'}")
        return rep

    # the reserved tables, checked for shape before anything depends on them
    for name, required in (("regions.csv",
                            ("slice_id", "region_idx", "label",
                             "start_sec", "end_sec")),
                           ("slices.csv", ("slice_id", "frame_interval_sec"))):
        p = folder / name
        if not p.is_file():
            rep.notes.append(
                f"no {name} — allowed. Without regions.csv every recording is "
                f"one unlabelled window; without slices.csv bugarach asks for "
                f"the frame interval at load and will not proceed without it."
                if name == "slices.csv" else NO_REGIONS_FILE)
            continue
        missing = [c for c in required if c not in _header(p)]
        if missing:
            rep.errors.append(f"{name}: missing column(s) {', '.join(missing)}")

    # imaging.csv: only for a recording imaged in stretches (spec revision 11). Absent is
    # the normal case and needs no note; an event outside its stretches fails the load
    # below, which is where the check reports it.
    p = folder / "imaging.csv"
    if p.is_file():
        missing = [c for c in ("slice_id", "stretch_idx", "start_sec", "end_sec")
                   if c not in _header(p)]
        if missing:
            rep.errors.append(f"imaging.csv: missing column(s) {', '.join(missing)}")

    # The dead-ROI rule (ADR 2026-12-13-5d0a): a hard failure, so the final run stops at stage 0.
    dead = dead_roi_rule_error(folder)
    if dead:
        rep.errors.append(dead)

    if rep.errors:
        return rep

    # one load, so the check exercises the same reader the analysis will
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            slices = load_folder(folder)
    except (ValueError, OSError) as exc:
        rep.errors.append(str(exc))
        return rep

    for w in caught:
        rep.notes.append(str(w.message).replace(f"{folder.name}: ", ""))

    for s in slices:
        r = RecordingReport(slice_id=s.slice_id, streams=sorted(s.streams))
        first = s.streams[r.streams[0]]
        r.n_rois = first.n_rois
        r.n_events = sum(st.n_events for st in s.streams.values())
        # an ROI silent in EVERY stream is one the producer declared and nothing
        # else would have shown; per-stream silence is normal and not counted
        r.n_silent = sum(
            1 for i in range(r.n_rois)
            if all(st.locs[i].size == 0 for st in s.streams.values()))
        r.windows = [w.name or "(unnamed)" for w in s.regions]
        r.frame_interval = s.meta.get("frame_interval_sec")

        if r.frame_interval is None:
            r.notes.append(NO_FRAME_INTERVAL)
        else:
            try:
                if float(r.frame_interval) <= 0:
                    r.errors.append(
                        f"frame_interval_sec is {r.frame_interval}, which is not "
                        f"a positive number of seconds")
            except ValueError:
                r.errors.append(
                    f"frame_interval_sec is {r.frame_interval!r}, which is not a "
                    f"number of seconds")
        # A scaffold that shipped. `bugarach windows --create` writes this label
        # because it cannot know the treatment names, and the contract requires
        # `label` to be the period's real one — so a folder still carrying it is
        # not conforming. This is an ERROR rather than a note on purpose: it is
        # the one absence here that a machine can be certain about, because the
        # string exists nowhere except in a file this app wrote and told the user
        # to edit.
        if any(lbl == SCAFFOLD_LABEL for lbl in r.windows):
            n = sum(1 for lbl in r.windows if lbl == SCAFFOLD_LABEL)
            r.errors.append(
                f"regions.csv still carries the scaffold placeholder "
                f"{SCAFFOLD_LABEL!r} on {n} region(s) — replace it with what "
                f"that period actually was. Every figure axis and every results "
                f"row is named by this label")
        if not r.windows:
            r.notes.append(NO_WINDOWS)
        else:
            # Loading a folder is not the same as being able to analyse it, so
            # the check resolves the windows too — through
            # `folder_analysis_windows`, which is the SAME function `bugarach
            # detect` calls and not a second reading of the same rules. The
            # second reading is what went wrong: this call site used to derive
            # its own with `effective_region_windows`, which falls through into
            # `region_windows` and halts on a baseline that does not begin at 0
            # or a gap between periods. Those two guards are aCa5z's protocol,
            # correct for a `.mat` store and wrong as a condition of entry for
            # anybody else (FOUNDATIONS §4) — so a lab that started recording
            # before it started treating was told at the door that its legal
            # folder was malformed, and then watched `detect` score it without
            # complaint. Conforming is conforming, and one resolver is how the
            # two commands stay unable to disagree.
            finite = [rg for rg in s.regions if np.isfinite(rg.start_sec)]
            supplied = bool(finite) and all(
                rg.has_analysis_window for rg in finite)
            try:
                folder_analysis_windows(s)
            except ValueError as exc:
                r.errors.append(
                    f"loads, but no detector can run on it: {exc}")
            else:
                # what will actually be scored, said plainly, because the two
                # answers are different numbers and the file does not show which
                r.notes.append(ANALYSIS_WINDOWS_SUPPLIED if supplied
                               else RAW_BOUNDS_SCORED)
        if r.n_silent == 0:
            r.notes.append(NO_SILENCE_DECLARED)
        # width is asked for and not required, so its absence is a note. What it
        # costs is real and invisible from the file: CICADA's per-event duration
        # mode has nothing to run on, and no other column implies the width.
        bare = [n for n, st in s.streams.items() if not st.has_width]
        if bare and len(bare) == len(s.streams):
            r.notes.append(NO_WIDTH)
        elif bare:
            r.notes.append(f"{PART_WIDTH} ({', '.join(sorted(bare))})")
        r.width_defs = sorted({st.width_def for st in s.streams.values()
                               if st.width_def})
        r.errors.extend(_pooled_stream_errors(s))
        rep.recordings.append(r)

    _check_identity(folder, rep)
    if against is not None:
        _compare_folder(slices, folder, Path(against), rep, tolerance)
    return rep


def _check_identity(folder: Path, rep: FolderReport) -> None:
    """Hold the producer's ``roi_identity.tsv`` to the folder it describes.

    Absent is allowed: the record is the producer's, and a folder without it is
    what every export before 2026-12-10 was. Present, it fails on anything but a
    PASS for every recording, and on an ROI count that is not the file's own,
    because a record that disagrees with the folder it sits in is not evidence
    of anything.
    """
    stray = sorted(p.name for p in folder.glob("roi_identity_*.tsv"))
    if stray:
        rep.notes.append(
            f"{', '.join(stray)}: not read — the registered name is {IDENTITY_FILE}, "
            f"one file per folder")
    p = folder / IDENTITY_FILE
    if not p.is_file():
        return
    header = _tsv_header(p)
    missing = [c for c in ("slice_id", "verdict") if c not in header]
    if missing:
        rep.errors.append(f"{IDENTITY_FILE}: missing column(s) {', '.join(missing)}")
        return
    with p.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    # a record may cover several consumers' folders; only bugarach's rows are this one's
    rows = [row for row in rows
            if (row.get("consumer") or "bugarach").strip() == "bugarach"]
    by_id: dict[str, dict] = {}
    for row in rows:
        sid = (row["slice_id"] or "").strip()
        if sid in by_id:
            rep.errors.append(f"{IDENTITY_FILE}: two rows for {sid}")
        by_id[sid] = row
    here = {r.slice_id for r in rep.recordings}
    for sid in sorted(set(by_id) - here):
        rep.errors.append(f"{IDENTITY_FILE} has a row for {sid}, which is not in this folder")

    n_pass = 0
    for r in rep.recordings:
        row = by_id.get(r.slice_id)
        if row is None:
            r.errors.append(f"{IDENTITY_FILE} has no row for it, so its ROI labels "
                            f"are unchecked")
            continue
        verdict = (row["verdict"] or "").strip()
        if verdict != "PASS":
            said = "; ".join(f"{k} {row[k].strip()}" for k in ("missing", "extra", "unbound")
                             if (row.get(k) or "").strip())
            r.errors.append(f"{IDENTITY_FILE} says {verdict or '(empty)'}"
                            f"{': ' + said if said else ''}")
            continue
        shipped = (row.get("n_shipped") or "").strip()
        if shipped:
            try:
                n = int(shipped)
            except ValueError:
                r.errors.append(f"{IDENTITY_FILE}: n_shipped is {shipped!r}, not a count")
                continue
            if n != r.n_rois:
                r.errors.append(f"{IDENTITY_FILE} says {n} ROIs were shipped and the "
                                f"file holds {r.n_rois}")
                continue
        n_pass += 1
    rep.identity = f"{n_pass} of {len(rep.recordings)} recordings PASS ({IDENTITY_FILE})"


def _tsv_header(p: Path) -> list[str]:
    with p.open(newline="", encoding="utf-8") as f:
        return next(csv.reader(f, delimiter="\t"), [])


def _signature(s, i: int):
    """ROI ``i``'s events, every stream, as something two folders can compare."""
    return tuple((name, tuple(np.round(np.sort(st.locs[i]), 6).tolist()))
                 for name, st in sorted(s.streams.items()))


def _roi_ids(s) -> list[str]:
    n = next(iter(s.streams.values())).n_rois
    return [str(x) for x in s.roi_ids] if s.roi_ids else [str(i + 1) for i in range(n)]


def compare(new, old, renumbered: dict[str, str] | None = None) -> Comparison:
    """Hold one recording against its earlier export, ROI by ROI.

    ``renumbered`` maps this folder's ROI id to the earlier one, from
    ``roi_map.csv``; an ROI it does not name is expected under its own id.

    What fails is a label that moved without a map row: ROI *L* now holds the
    events ROI *X* held, and nothing says *X* became *L*. A map row whose two
    ROIs do not exist fails too. An ROI that is new or gone, or whose events
    changed under the same label, is reported and does not fail: a re-export
    with new blanking changes events, and a revised cell set adds and drops
    cells. Those are for a person to read; the moved label is the one a machine
    can be sure of.
    """
    renumbered = renumbered or {}
    c = Comparison(slice_id=new.slice_id)
    new_ids, old_ids = _roi_ids(new), _roi_ids(old)
    old_sig = {rid: _signature(old, i) for i, rid in enumerate(old_ids)}
    holders: dict[tuple, list[str]] = {}
    for rid, sig in old_sig.items():
        if any(times for _, times in sig):       # an ROI with no events matches nothing
            holders.setdefault(sig, []).append(rid)

    for roi, prev in sorted(renumbered.items()):
        if roi not in new_ids:
            c.unexplained.append(f"roi_map.csv maps {prev} to {roi}, and this folder "
                                 f"has no ROI {roi}")
        if prev not in old_sig:
            c.unexplained.append(f"roi_map.csv maps {prev} to {roi}, and the earlier "
                                 f"export has no ROI {prev}")

    # an earlier id the map moved to another ROI is that ROI's; an unmapped ROI here
    # that reuses it is a different cell, and is new
    moved_away = set(renumbered.values())
    accounted = set()
    for i, rid in enumerate(new_ids):
        expected = renumbered.get(rid, None if rid in moved_away else rid)
        sig = _signature(new, i)
        if expected in old_sig and old_sig[expected] == sig:
            accounted.add(expected)
            if rid in renumbered:
                c.renumbered += 1
            else:
                c.same += 1
            continue
        moved = [x for x in holders.get(sig, []) if x != expected]
        if moved:
            accounted.update(moved)
            c.unexplained.append(
                f"ROI {rid} holds the events ROI {moved[0]} held, and no roi_map.csv "
                f"row maps {moved[0]} to {rid}")
        elif expected in old_sig:
            accounted.add(expected)
            c.changed += 1
        else:
            c.new.append(rid)
    c.gone = [rid for rid in old_ids if rid not in accounted]
    return c


#: A label moved, under a tolerance, when another earlier ROI holds at least this
#: many of its events, at least this share of them, and this many times as many as
#: its own earlier ROI does. Chosen on the first re-segmentation (L0.5 to L0.7,
#: 2026-12-10): in a synchronous field another cell often shares an event or two
#: with a label, and on those folders the closest any label came was a cell with
#: 14 events beating its own by one. Every one of the three rules alone would have
#: let such coincidences fail the check.
MOVED_MIN_EVENTS = 5
MOVED_MIN_SHARE = 0.5
MOVED_OVER_OWN = 2.0


def _hits(a: np.ndarray, b: np.ndarray, tol: float) -> int:
    """How many times in ``a`` lie within ``tol`` of some time in ``b``."""
    if len(a) == 0 or len(b) == 0:
        return 0
    j = np.searchsorted(b, a)
    lo = b[np.clip(j - 1, 0, len(b) - 1)]
    hi = b[np.clip(j, 0, len(b) - 1)]
    return int(np.sum(np.minimum(np.abs(a - lo), np.abs(a - hi)) <= tol))


def _times(s, i: int) -> dict[str, np.ndarray]:
    return {name: np.sort(np.asarray(st.locs[i], float)) for name, st in s.streams.items()}


def compare_tolerant(new, old, tolerance: float,
                     renumbered: dict[str, str] | None = None) -> Comparison:
    """Hold one recording against an earlier export of the same cells segmented
    differently: the same labels, every event a little moved.

    An event matches when it lies within ``tolerance`` seconds of an earlier event
    of the same stream. A label is held when its events match its own earlier ROI
    (the label ``roi_map.csv`` gives it, else its own); it moved when another
    earlier ROI holds clearly more of them (:data:`MOVED_MIN_EVENTS`,
    :data:`MOVED_MIN_SHARE`, :data:`MOVED_OVER_OWN`), and a moved label fails as it
    does under :func:`compare`. How much of each held label matched is kept in
    ``own_share`` for a person to read; a low share does not fail, because a
    re-segmentation can split or merge events as well as move them.
    """
    renumbered = renumbered or {}
    c = Comparison(slice_id=new.slice_id)
    new_ids, old_ids = _roi_ids(new), _roi_ids(old)
    old_times = {rid: _times(old, i) for i, rid in enumerate(old_ids)}
    for roi, prev in sorted(renumbered.items()):
        if roi not in new_ids:
            c.unexplained.append(f"roi_map.csv maps {prev} to {roi}, and this folder "
                                 f"has no ROI {roi}")
        if prev not in old_times:
            c.unexplained.append(f"roi_map.csv maps {prev} to {roi}, and the earlier "
                                 f"export has no ROI {prev}")
    moved_away = set(renumbered.values())
    accounted = set()
    for i, rid in enumerate(new_ids):
        expected = renumbered.get(rid, None if rid in moved_away else rid)
        mine = _times(new, i)
        n = sum(len(v) for v in mine.values())

        def held_by(prev):
            return sum(_hits(v, old_times[prev].get(name, np.empty(0)), tolerance)
                       for name, v in mine.items())

        hits = {prev: held_by(prev) for prev in old_times}
        own = hits.get(expected, 0)
        rival = max((p for p in hits if p != expected), key=hits.get, default=None)
        if (rival is not None and hits[rival] >= MOVED_MIN_EVENTS
                and hits[rival] >= MOVED_MIN_SHARE * n
                and hits[rival] >= MOVED_OVER_OWN * own):
            accounted.add(rival)
            c.unexplained.append(
                f"ROI {rid}: {hits[rival]} of its {n} events are within {tolerance:g} s "
                f"of ROI {rival}'s earlier events and {own} of "
                + (f"ROI {expected}'s" if expected in old_times else "any of its own")
                + f", and no roi_map.csv row maps {rival} to {rid}")
        elif expected in old_times:
            accounted.add(expected)
            c.held += 1
            if rid in renumbered:
                c.renumbered += 1
            if n:
                c.own_share.append(own / n)
        else:
            c.new.append(rid)
    c.gone = [rid for rid in old_ids if rid not in accounted]
    return c


def _read_roi_map(folder: Path, against: Path, rep: FolderReport) -> dict[str, dict[str, str]]:
    """``roi_map.csv`` rows naming ``against`` as the earlier export, by recording."""
    p = folder / "roi_map.csv"
    out: dict[str, dict[str, str]] = {}
    if not p.is_file():
        return out
    other = set()
    with p.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            prev_export = (row.get("previous_export") or "").strip()
            if prev_export and prev_export != against.name:
                other.add(prev_export)
                continue
            out.setdefault(row["slice_id"].strip(), {})[row["roi"].strip()] = \
                row["roi_previous"].strip()
    for name in sorted(other):
        rep.against_notes.append(f"roi_map.csv rows naming {name} are not about "
                                 f"{against.name} and were not applied")
    return out


def _compare_folder(slices, folder: Path, against: Path, rep: FolderReport,
                    tolerance: float | None = None) -> None:
    rep.against = against
    rep.tolerance = tolerance
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            earlier = {s.slice_id: s for s in load_folder(against)}
    except (ValueError, OSError) as exc:
        rep.errors.append(f"cannot read the earlier export {against}: {exc}")
        return
    maps = _read_roi_map(folder, against, rep)
    here = {s.slice_id for s in slices}
    for s in slices:
        if s.slice_id not in earlier:
            rep.against_notes.append(f"{s.slice_id} is new: {against.name} does not have it")
            continue
        rep.comparisons.append(
            compare(s, earlier[s.slice_id], maps.get(s.slice_id)) if tolerance is None
            else compare_tolerant(s, earlier[s.slice_id], tolerance, maps.get(s.slice_id)))
    for sid in sorted(set(earlier) - here):
        rep.against_notes.append(f"{sid} is gone: {against.name} has it and this folder "
                                 f"does not")
    for sid in sorted(set(maps) - here):
        rep.against_notes.append(f"roi_map.csv has rows for {sid}, which is not in this folder")


def _pooled_stream_errors(s) -> list[str]:
    """A stream pooled from others holds exactly their events (contract revision 10).

    The producer states which events a pooled stream holds; this only checks the
    file against that statement, per ROI and per source stream, on event times.
    """
    out = []
    for name, st in s.streams.items():
        if st.label is None:
            continue
        for src in sorted({str(v) for lab in st.label for v in lab}):
            if src == name:
                out.append(f"the '{name}' stream names itself as a source_stream on some "
                           f"rows and other streams on others")
                continue
            if src not in s.streams:
                out.append(f"the '{name}' stream names source_stream '{src}', and this "
                           f"recording has no '{src}' stream")
                continue
            other = s.streams[src]
            off = sum(
                1 for i in range(st.n_rois)
                if not np.array_equal(np.sort(st.locs[i][st.label[i] == src]),
                                      np.sort(other.locs[i])))
            if off:
                out.append(f"the '{name}' stream's events from '{src}' are not the "
                           f"'{src}' stream's events in {off} of {st.n_rois} ROI(s). A "
                           f"pooled stream holds every event of each stream it names, "
                           f"and no other")
    return out


NOT_CONFORMING = (
    "NOT CONFORMING — see the export contract: docs/export_folder_spec.md in "
    "the bugarach repo, or export_folder_spec.html beside the one-page "
    "producer guide wherever that was sent to you")


def _wrap(text: str, width: int = 76, indent: str = " " * 9) -> list[str]:
    """Fold one explanation to terminal width. Only used for the folder notes,
    which are said once and can therefore afford to be a sentence."""
    return [indent + line for line in textwrap.wrap(text, width) or [""]]


def _shared_notes(rep: FolderReport) -> tuple[list[tuple[str, list[str]]], set[str]]:
    """Notes that more than one recording carries, and the set of them.

    A note repeated 76 times is not 76 findings; it is one finding about 76
    recordings, and printing it per recording buries the ones that are not.
    """
    order: list[str] = []
    who: dict[str, list[str]] = {}
    for r in rep.recordings:
        for n in r.notes:
            if n not in who:
                order.append(n)
                who[n] = []
            who[n].append(r.slice_id)
    shared = [(n, who[n]) for n in order if len(who[n]) > 1]
    return shared, {n for n, _ in shared}


def _hard_tell(rep: FolderReport) -> list[str]:
    """The two absences stage one of the loop cannot proceed without, said where
    they cannot be missed.

    **Both of these used to be notes**, which meant they printed after every
    per-recording line and never failed anything. On the lab's own export that is
    line 91 of 94. A user could take such a folder through `check`, `assess` and
    `detect`, open the table, and never learn that every number in it came from
    one unlabelled window — the absence is invisible in the output as well as in
    the input.

    They are still not errors. A folder holding only recording files conforms
    (contract rule 2), and export contract revision 7 records what happened the
    last time this side made its own protocol a condition of entry: 83 of 85
    recordings refused at the door and then scored happily by the next command.
    So this is volume, not a gate.
    """
    total = len(rep.recordings)
    if not total:
        return []
    no_timing = [r.slice_id for r in rep.recordings if NO_WINDOWS in r.notes]
    no_analysis = [r.slice_id for r in rep.recordings
                   if RAW_BOUNDS_SCORED in r.notes]
    out: list[str] = []

    def scope(ids):
        return ("every recording" if len(ids) == total
                else f"{len(ids)} of {total} recording(s)")

    if no_timing:
        out += ["",
                f"⚠  TREATMENT TIMING IS MISSING — {scope(no_timing)}"]
        out += _wrap(
            "Each of those is analysed as ONE unlabelled window, so there is no "
            "before-and-after in it: nothing downstream can put two periods "
            "side by side, and a result computed from it cannot answer whether "
            "coordination changed with a treatment. The folder conforms — this "
            "is not a fault in it — but the question most people bring here is "
            "not available until the periods arrive.",
            indent=" " * 4)
        out += ["    Send them in regions.csv (one row per period: slice_id, "
                "region_idx, label,",
                "    start_sec, end_sec), or start one from the recordings:",
                f"        bugarach windows {rep.folder} --create"]
    if no_analysis:
        out += ["",
                f"⚠  NO ANALYSIS WINDOWS — {scope(no_analysis)}"]
        out += _wrap(
            "Those periods are scored WHOLE, start_sec to end_sec verbatim — no "
            "wash-in delay, no duration cap, no baseline measured backward from "
            "its end. That is correct if the whole period is what you want "
            "scored. If it is not — a drug that takes two minutes to reach the "
            "tissue, a long application you do not want outweighing a short one "
            "— say so in analysis_start_sec / analysis_end_sec and they are used "
            "exactly as sent. Both bounds or neither, and all periods of a "
            "recording or none.",
            indent=" " * 4)
        out += ["    To start from the raw bounds and narrow them by hand:",
                f"        bugarach windows {rep.folder} --create --with-analysis"]
    return out


def format_report(rep: FolderReport) -> str:
    """The report a producer reads in a terminal.

    **The verdict is the second line, not the last.** This is the first command
    a lab runs against its own folder, so what it prints is the app's first
    impression — and the answer to "does my folder conform" should not be at
    the bottom of ninety lines of detail that only matter if it does not.
    """
    if rep.errors:
        out = [f"export folder: {rep.folder}", "", NOT_CONFORMING, ""]
        for e in rep.errors:
            out.append(f"  FAIL  {e}")
        return "\n".join(out)

    verdict = "CONFORMING" if rep.ok else NOT_CONFORMING
    out = [f"export folder: {rep.folder}",
           f"{verdict} — {len(rep.recordings)} recording(s), "
           f"{rep.n_ok} conforming"]

    # Which width rules arrived, named rather than counted: width is defined by
    # the producer and the definition is the only thing that says what the
    # number means. Two rules across two streams is the expected shape, not a
    # warning — a fast transient and a slow one are not measured the same way.
    widths = sorted({d for r in rep.recordings for d in r.width_defs})
    if widths:
        n_with = sum(1 for r in rep.recordings if r.width_defs)
        out.append(f"per-event width: {', '.join(widths)} "
                   f"({n_with} of {len(rep.recordings)} recordings)")
    if rep.identity:
        out.append(f"ROI identity: {rep.identity}")

    # Directly under the verdict, above the per-recording lines. The whole point
    # is position: as notes these two printed at line 91 of 94.
    out.extend(_hard_tell(rep))
    out.append("")

    shared, collapsed = _shared_notes(rep)
    # Said once, at the top, by `_hard_tell`. Leaving them in the notes block as
    # well would print each twice — and this report's whole editing history is
    # about saying a repeated thing once.
    shared = [(n, ids) for n, ids in shared if n not in PROMOTED]
    w = max((len(r.slice_id) for r in rep.recordings), default=10)
    for r in rep.recordings:
        flag = "ok  " if r.ok else "FAIL"
        out.append(
            f"  {flag} {r.slice_id:<{w}}  {r.n_rois:4d} ROI "
            f"({r.n_silent} with no events)  {r.n_events:6d} events  "
            f"streams {'+'.join(r.streams)}  "
            f"dt {r.frame_interval or '—'}  "
            f"windows {', '.join(r.windows) or '—'}")
        for e in r.errors:
            out.append(f"       ! {e}")
        # a note the whole folder shares is said once, below, with its count —
        # here we keep only what is true of THIS recording and not the others
        for n in r.notes:
            if n in collapsed or n in PROMOTED:
                continue
            out.append(f"       · {n}")
            out.extend(_wrap(NOTE_DETAIL[n]) if n in NOTE_DETAIL else [])

    total = len(rep.recordings)
    folder_notes = [n for n in rep.notes if n not in PROMOTED]
    if shared or folder_notes:
        out.append("")
        out.append("  notes — these read fine and may still not be what you meant:")
    for n, ids in shared:
        scope = ("every recording" if len(ids) == total
                 else f"{len(ids)} of {total} recordings")
        named = "" if len(ids) == total else \
            f" ({', '.join(ids[:4])}{' …' if len(ids) > 4 else ''})"
        out.append(f"       · {n} — {scope}{named}")
        out.extend(_wrap(NOTE_DETAIL[n]) if n in NOTE_DETAIL else [])
    for n in folder_notes:
        out.append(f"       · {n}")
    out.extend(_format_comparison(rep))
    return "\n".join(out)


def _format_tolerant(rep: FolderReport) -> list[str]:
    """The same verdict when every event moved a little: did each label keep its cell?"""
    n_bad = rep.unexplained
    shares = [x for c in rep.comparisons for x in c.own_share]
    held = sum(c.held for c in rep.comparisons)
    out = ["", f"against the earlier export: {rep.against.name}",
           f"labels matched by events within {rep.tolerance:g} s, every stream "
           f"(a re-segmentation: no event is expected to match exactly)",
           (f"LABELS MOVED — {n_bad} change(s) no roi_map.csv row explains"
            if n_bad else "no label moved without a roi_map.csv row")]
    if shares:
        out.append(f"  {held} labels held their cell; a held label's events matched its "
                   f"own earlier ones {100 * float(np.median(shares)):.0f}% of the time "
                   f"(median), and {sum(x < 0.5 for x in shares)} labels matched under half")
    for c in rep.comparisons:
        if not (c.new or c.gone or c.unexplained):
            continue
        parts = [f"{c.held} held"]
        if c.new:
            parts.append(f"new ROI {', '.join(c.new)}")
        if c.gone:
            parts.append(f"gone ROI {', '.join(c.gone)}")
        out.append(f"  {'MOVED' if c.unexplained else 'look '} {c.slice_id}  "
                   + " · ".join(parts))
        for u in c.unexplained:
            out.append(f"       ! {u}")
    for n in rep.against_notes:
        out.append(f"       · {n}")
    return out


def _format_comparison(rep: FolderReport) -> list[str]:
    """The second verdict: did the labels arrive on the cells they were on before?"""
    if rep.against is None:
        return []
    if rep.tolerance is not None:
        return _format_tolerant(rep)
    n_bad = rep.unexplained
    quiet = [c for c in rep.comparisons if c.quiet]
    out = ["", f"against the earlier export: {rep.against.name}",
           (f"LABELS MOVED — {n_bad} change(s) no roi_map.csv row explains"
            if n_bad else "no label moved without a roi_map.csv row"),
           f"  {len(quiet)} of {len(rep.comparisons)} recordings: every ROI has the "
           f"same events under the same label"
           + (" (or the label roi_map.csv gives it)" if any(c.renumbered for c in quiet)
              else "")]
    for c in rep.comparisons:
        if c.quiet:
            continue
        parts = [f"{c.same} same"]
        if c.renumbered:
            parts.append(f"{c.renumbered} renumbered by roi_map.csv")
        if c.changed:
            parts.append(f"{c.changed} with changed events")
        if c.new:
            parts.append(f"new ROI {', '.join(c.new)}")
        if c.gone:
            parts.append(f"gone ROI {', '.join(c.gone)}")
        out.append(f"  {'MOVED' if c.unexplained else 'look '} {c.slice_id}  "
                   + " · ".join(parts))
        for u in c.unexplained:
            out.append(f"       ! {u}")
    for n in rep.against_notes:
        out.append(f"       · {n}")
    return out

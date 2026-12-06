"""Export folder in, ``detections.csv`` out — the headless route.

    bugarach detect my_export/

**One of the six detector keys here is ``cicada``, and it is named locust.** This
module is where the key becomes a column value, so the two have to agree: the
``detector`` column of the file this writes says ``cicada``, which is output
contract, while every screen and figure says *locust*. Same detector;
``bugarach.detectors.cicada`` carries the three-way split between the key, the
name, and CICADA the upstream tool.

``check`` says whether a folder can be read and ``assess`` says how coordinated
it is without a detector. This is the third question and the one the six ports
exist to answer: **run them, and write the events down.**

Until this module there was no way to do that outside a browser. ``emit`` — the
writer for the whole output contract — had no caller anywhere in ``src/`` or
``tools/``, so a lab wanting a detections file had to open the page, click
through it and save by hand. Nothing could be scripted, scheduled, or run over
84 recordings while somebody had lunch.

The windowing default, and why it is not the store's
----------------------------------------------------
A recording that states ``analysis_start_sec`` / ``analysis_end_sec`` is scored
on exactly those bounds. **A recording that states nothing is scored on its raw
period bounds, with no protocol applied at all** — no wash-in delay, no cap, no
backward-measured baseline, no ``"hi"``-substring exemption, and none of the
HALT guards that require a baseline to begin at 0 and the periods to be
contiguous.

That is Tony's decision of 2026-08-18, point 4, recorded in
``docs/todo/2026-08-18-windowing-default-and-the-three-delta-interface.md`` and
never applied to code until now. It is also what FOUNDATIONS §4 has said all
along: store input derives its windows, folder input does not, and *"the two
paths must not be merged"*. What was actually happening is that the folder path
fell **through** into the store path — ``effective_region_windows`` tries the
producer's windows, and where there are none it calls ``region_windows``, which
is a 1e-9 parity port of this lab's own convention and halts on anything else.
A lab that recorded before it started treating, or left the tissue alone between
conditions, is describing its experiment; it was getting a refusal.

**The parity port is untouched**, which is the constraint the decision came
with. ``region_windows`` still encodes aCa5z's convention, still halts on the
data it was written for, and is still what a ``.mat`` store gets. This module
settles the folder's windows **once, before any detector runs**, by writing them
into the region rows as analysis windows. Every detector then reads them through
``supplied_region_windows`` — including ``sce_detect`` and ``cicada_detect``,
which derive their own windows internally and have no argument to divert. One
resolution, one policy, and the producer's bounds are validated by the same door
a producer's own windows go through.

A run that scored nothing is a failed run
------------------------------------------
**Some recordings skipped is a finding; every recording skipped is a broken
run.** That split is the one ``tools/make_diagnostic.py`` was given in PR #255,
and it is deliberately the same split, because somebody who learns the rule from
one tool should not be surprised by the other. One malformed region in a folder
of 85 must not cost the other 84 — that recording is named in the roster, named
again in a block of its own at the foot of the report, and named in
``run.json``. Nothing at all being scored has never once meant 85 independent
findings; it means the folder could not be run, and it is answered with
:class:`NoRecordingDetectedOn`, a non-zero exit, and no ``detections.csv``.

Whether to write the empty file was the real question here. A ``detections.csv``
holding a header and no rows is honest about **nothing found** — a quiet slice
is a result, and ``emit.write_detections`` writing that header is how "we looked
and there was nothing" stays different from "we never looked". It is a lie about
**nothing ran**, and on disk the two are the same byte for byte. So the file is
written whenever at least one recording was scored, however few events came out
of it, and is not written when none was: the result file exists only where there
is a result. ``run.json`` is written either way and says which happened in as
many words, with counts beside it — the record of a failed attempt is worth
keeping, and a record is not a result.

Two detector families, and they see different spans
----------------------------------------------------
``loco``, ``sce`` and ``cicada`` take the whole recording and window it
themselves, so they scan the full extent and tag each event with the period it
landed in — including events that landed in none, when ``regions.csv`` stops
before the recording does. ``rate``, ``coact`` and ``sync`` take a stream and a
time range, and are run **once per declared window**: their rolling context then
stays inside one condition instead of straddling a treatment boundary, and every
row they produce carries the producer's own ``region_idx``. The consequence is
worth knowing rather than hiding — only the first three can report a detection
outside every declared period, and the run summary says how many did.
"""

from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from bugarach import provenance
from bugarach.emit import (
    events_from,
    write_detections,
    write_detector_settings,
    write_run,
)
from bugarach import imaging as _imaging
from bugarach.combined import COMBINED, only_combined, without_combined
from bugarach.store import Slice, validated_dt

#: Seed for every detector that draws surrogates, so a run reproduces. Written
#: into ``detector_settings.csv`` beside the parameters rather than left as a
#: default in code — a setting a reader cannot see is a setting they cannot
#: reproduce.
RNG_SEED = 20260706

#: The six, in the order the glossary names them. Three take a stream's trains
#: and a time range; three take the whole slice and window it themselves.
FLAT = ("rate", "coact", "sync", "count", "count_sliding")
NESTED = ("loco", "sce", "cicada")
DETECTORS = ("rate", "coact", "loco", "sce", "cicada", "sync")
#: What may be asked for by name. ``count`` and ``count_sliding`` (the simple rule, binned and
#: sliding, 2026-09-26) run when named and are **not** in the default :data:`DETECTORS`: adding
#: them there would change what every existing folder run writes to ``detections.csv``, and
#: they are on the bench to be measured, not shipped.
AVAILABLE = DETECTORS + ("count", "count_sliding")

#: Which per-event time each detector anchors on. Recorded in
#: ``detector_settings.csv`` rather than left implicit, because **the six do not
#: agree and that is deliberate**: CICADA anchors on the peak (``locs``) and the
#: rest on the half-rise (``t50rise``). ⚠ **On a folder ``locs`` IS the half-rise**
#: (``bugarach.io``), so from this path locust anchors on the half-rise too, which
#: ``export_folder_spec.md`` revision 8 records as deliberate while the browser
#: anchors on ``peak_sec``. The two readers disagree; that is open, not settled
#: here. The gap between the two runs ~0.3 s in a
#: fast stream and ~2 s in a slow one — wider than the tolerance a detection is
#: scored at — so a reader who assumes one convention for all six reads the
#: wrong thing off five columns. :mod:`bugarach.store` has the full note,
#: including why cicada's is not to be "corrected".
ONSET_FIELD = {"rate": "t50rise", "coact": "t50rise", "sync": "t50rise",
               "loco": "t50rise", "sce": "t50rise", "cicada": "locs", "count": "t50rise",
               "count_sliding": "t50rise"}


class NoRecordingDetectedOn(RuntimeError):
    """The whole folder was skipped, so there is no result — only an empty file.

    **The per-recording ``except`` is right and this is not a retreat from it.**
    A recording the detectors cannot run on is a finding: name it, score the
    other 84, and let whoever is troubleshooting see both. That is what a folder
    command is for, and one bad region must not cost a morning's export.

    *Every* recording failing at once is a different animal. It has not once
    meant 85 independent findings; it means one fact the whole folder needed was
    missing — most often the acquisition frame interval, which no recording can
    be measured without and none of them will ever have on its own. The run
    reported success anyway, and handed back a ``detections.csv`` of one line:
    a header, no rows, and a zero exit status that a pipeline reads as done.

    That file is the harm. Header-and-no-rows is the honest shape of **nothing
    found** and is written for it; letting it also stand for **nothing ran**
    makes the one file a lab takes away unable to tell a quiet preparation from
    a broken run. So no ``detections.csv`` is written here at all, ``run.json``
    is, and the refusal reaches the exit code.

    Carries the :class:`DetectionRun` as ``.run`` so the caller can still print
    the per-recording reasons — the refusal says the folder failed, and the
    roster says what each recording raised.
    """

    def __init__(self, message: str, run: "DetectionRun | None" = None) -> None:
        super().__init__(message)
        self.run = run


@dataclass
class RecordingDetections:
    """One recording's events, or the reason there are none."""

    slice_id: str
    n_roi: int = 0
    streams: tuple[str, ...] = ()
    windows: list[dict] = field(default_factory=list)
    n_events: int = 0
    n_outside: int = 0
    """Detections that fell in no declared period. Not an error: the three
    region-aware ports scan the whole recording, so a ``regions.csv`` that
    covers less than the recording produces them, and saying so is how a reader
    finds out the periods stop before the data does."""
    seconds: float = 0.0
    frame_interval_sec: float | None = None
    skipped: str = ""
    """Non-empty means the recording produced nothing, and this says why. An
    empty result and an absent one are different findings."""
    declined: dict[str, str] = field(default_factory=dict)
    """Detectors that did not run on this recording while the others did, each with
    its reason. Today only locust declines — see :func:`locust_declines`."""


@dataclass
class DetectionRun:
    folder: Path
    out_dir: Path
    detectors: tuple[str, ...]
    stream_asked: str | None
    records: list[RecordingDetections] = field(default_factory=list)
    n_events: int = 0
    seconds: float = 0.0
    paths: dict[str, Path] = field(default_factory=dict)

    @property
    def detected(self) -> list[RecordingDetections]:
        return [r for r in self.records if not r.skipped]

    @property
    def skipped(self) -> list[RecordingDetections]:
        return [r for r in self.records if r.skipped]


def with_folder_windows(s: Slice) -> Slice:
    """Settle this recording's analysis windows before any detector sees it.

    Where the producer stated windows, nothing changes — they are already the
    thing every detector reads. Where the producer stated none, the **raw period
    bounds become the analysis window verbatim**, which is how a folder gets
    "no protocol at all" out of machinery whose only other setting is this
    lab's protocol.

    Returns a new :class:`~bugarach.store.Slice`; the caller's is untouched, so
    a slice can still be handed to the store path afterwards.

    Three cases are deliberately left alone. A recording with no regions keeps
    none, and gets the implicit whole-recording window every consumer already
    gives it. A recording where *some* regions carry a window and others do not
    is not repaired — that is two policies inside one number, and
    ``supplied_region_windows`` says so in terms. A region whose start is not a
    finite time is skipped by every window function anyway.
    """
    regs = [r for r in s.regions if np.isfinite(r.start_sec)]
    if not regs or any(r.has_analysis_window for r in regs):
        return s
    return replace(s, regions=[
        replace(r, analysis_start_sec=float(r.start_sec),
                analysis_end_sec=float(r.end_sec))
        if np.isfinite(r.start_sec) else r
        for r in s.regions])


def folder_analysis_windows(s: Slice):
    """A folder recording, settled, and the windows it will be scored on.

    **The one place the folder path answers this question**, and the reason it
    is a function rather than three lines repeated at each call site: ``detect``
    and ``check`` had a copy each, the copies disagreed, and the answer a lab
    got depended on which command they ran. A folder that is legal under the
    contract — a baseline beginning at 500 s, a gap after it — was refused at
    the door by ``check`` and then scored happily by ``detect``, which is worse
    than either behaviour alone because nothing tells the lab which answer is
    true. ``tests/test_check_detect_agree.py`` pins the two together.

    Returns ``(slice, windows)`` and **both halves matter**. ``loco``, ``sce``
    and ``cicada`` take the whole recording and re-derive their own windows from
    its regions, with no argument that could divert them — so a caller that kept
    the unsettled slice would resolve one policy here and hand a different one
    to three of the six detectors. The settled slice is the thing to pass on.

    Idempotent: settling an already-settled recording changes nothing.
    """
    from bugarach.detectors.loco import effective_region_windows
    from bugarach.detectors.rate import recording_extent

    s = with_folder_windows(s)
    return s, effective_region_windows(s, recording_extent(s))


def _region_index(window) -> int | None:
    """The producer's own ``region_idx``, carried through the window.

    ``load_folder`` puts it in ``Region.slot``, so it survives into the
    ``RegionWindow`` a detector reports against. The implicit whole-recording
    window has no slot, and gets no index rather than an invented one.
    """
    try:
        return int(window.slot)
    except (TypeError, ValueError):
        return None


def _by_label(windows) -> dict[str, object]:
    """Label -> window, for the three detectors that report a label per event.

    Only where labels are unique. Two regions with one name cannot be told
    apart from the label alone, and guessing which is which would put the wrong
    index on a row that no reader could check.
    """
    seen: dict[str, object] = {}
    for w in windows:
        if w.label in seen:
            seen[w.label] = None
        else:
            seen[w.label] = w
    return {k: v for k, v in seen.items() if v is not None}


#: Rows in a settings file that say where a value CAME FROM rather than what it
#: is. The browser writes them — ``fitted_on``, ``fitted_knob``, ``fitted_f1``,
#: the grid endpoints. They are provenance, not detector arguments, and handing
#: one to a detector is a ``TypeError``. Carried into ``run.json`` instead, so
#: applying a settings file does not lose the record of what fitted it.
PROVENANCE_PREFIX = "fitted_"

#: Columns a settings file carries that are NOT knobs to apply, and are skipped on
#: the way in. **A file this module wrote has to load back into it**, and the
#: round-trip test caught this the first time it ran: `detect` writes all three.
#:
#: * ``onset_field`` is a fact about the detector, recorded so a reader knows which
#:   per-event time it anchored on. It is not an argument.
#: * ``grid_dt`` and ``imaging_rate_hz`` are the MICROSCOPE, recomputed from the
#:   recording in front of us every time — see :func:`detector_params`. Skipping
#:   them here is the same rule as applying them last: a file fitted on another rig
#:   states that rig's interval, and must not be able to impose it.
NOT_A_PARAMETER = frozenset({"onset_field", "grid_dt", "imaging_rate_hz"})

#: What :func:`detect_folder` writes into a value when one folder's recordings ran
#: at different frame intervals. It is a report, not a setting, and a run cannot be
#: made at it — so reading one back is refused by name rather than coerced to a NaN.
VARIES = "varies by recording"


def _coerce(value, like):
    """A CSV string back to the type the shipped default has.

    The value column holds a threshold, a count, a percentile and a boolean in
    different rows on purpose (`emit.read_detector_settings`'s own note), so the
    type cannot be read off the row. It is read off the parameter the row names,
    which makes the shipped operating point the schema — the one place in the
    tree that already knows what each knob is.
    """
    if value is None:
        return None
    if isinstance(like, bool):
        low = str(value).strip().lower()
        if low in ("true", "1", "yes"):
            return True
        if low in ("false", "0", "no"):
            return False
        raise ValueError(f"{value!r} is not a boolean")
    if isinstance(like, int) and not isinstance(like, bool):
        return int(float(value))
    if isinstance(like, float):
        return float(value)
    return value


def _signature_defaults(name: str) -> dict:
    """Keyword parameters the detector function takes, with their defaults.

    The data arguments (event times, spans, streams) come first and have no default
    in any of the six, so only parameters with a default are settings.
    """
    import inspect

    from bugarach.detectors.cicada import cicada_detect
    from bugarach.detectors.coact import coact_detect
    from bugarach.detectors.count import count_detect, count_sliding_detect
    from bugarach.detectors.loco import loco_detect
    from bugarach.detectors.rate import rate_detect
    from bugarach.detectors.sce import sce_detect
    from bugarach.detectors.sync import sync_detect

    fn = {"rate": rate_detect, "coact": coact_detect, "loco": loco_detect,
          "sce": sce_detect, "cicada": cicada_detect, "sync": sync_detect,
          "count": count_detect, "count_sliding": count_sliding_detect}[name]
    return {p.name: p.default for p in inspect.signature(fn).parameters.values()
            if p.default is not inspect.Parameter.empty}


def _coerce_like(value, like):
    """:func:`_coerce`, and for a default of ``None`` a number if it reads as one."""
    if like is None:
        if value is None:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return value
    return _coerce(value, like)


def load_settings(path):
    """A settings CSV as ``({(detector, stream): {parameter: typed}}, provenance)``.

    **The file the browser saves and the file this module writes are one format**
    — ``detector,stream,parameter,value`` — and :func:`emit.read_detector_settings`
    has parsed both since it was written, precisely so there are not two dialects
    of one table. What was missing was anything calling it on the way *in*: a knob
    calibrated on simulated data could not reach a real folder from the command
    line, so the loop this project exists to run stopped one step short of closing
    and the detectors scored on the bench were not the detectors that ran.

    Refuses rather than half-applies, because a settings file quietly ignored in
    part is worse than one rejected outright:

    * an unknown detector name — a file from a tree with a different detector set;
    * a parameter no such detector takes, which catches a typo and a newer tree's
      knob in the same breath;
    * a value that will not coerce to the shipped default's type.

    ``fitted_*`` rows come back separately: provenance to record, not arguments to
    pass.

    **What counts as a parameter is the detector's own signature**, not the shipped
    operating point. Until 2026-09-21 it was the shipped point, so a setting the bench
    had tuned but not shipped could not reach a real folder: the weekend's every-knob
    search chose CoactDetect's ``merge_gap_sec``, ``guard_sec`` and ``window_mode`` and
    LoCo's ``null_context_mode`` and ``window_mode``, none of which the shipped points
    name, and this function refused every one — the same break in the loop the
    paragraph above describes, one knob further along. A typo is still refused: it is
    in no signature. The type comes from the shipped value where there is one, then
    from the signature's default.
    """
    from bugarach.bench import OPERATING_POINTS
    from bugarach.emit import read_detector_settings

    raw = read_detector_settings(path)
    params: dict[tuple[str, str], dict] = {}
    provenance: dict[str, dict] = {}
    for (name, sname), row in raw.items():
        if name not in OPERATING_POINTS:
            raise ValueError(
                f"{path}: settings for unknown detector {name!r} — this tree has "
                f"{', '.join(DETECTORS)}. A file naming a detector that is not "
                f"here is not applied by halves.")
        shipped = OPERATING_POINTS[name].params
        signature = _signature_defaults(name)
        for key, value in row.items():
            if key.startswith(PROVENANCE_PREFIX):
                provenance.setdefault(f"{name}/{sname}" if sname else name,
                                      {})[key] = value
                continue
            if key in NOT_A_PARAMETER:
                continue
            if value == VARIES:
                raise ValueError(
                    f"{path}: {name}.{key} says {VARIES!r}. That is what a run "
                    f"over a folder of mixed frame intervals reports, not a "
                    f"value anything can be run at. Take the settings from a "
                    f"run over recordings that share an interval, or set this "
                    f"parameter by hand.")
            if key == "rng_seed":
                params.setdefault((name, sname), {})[key] = int(float(value))
                continue
            if key not in shipped and key not in signature:
                raise ValueError(
                    f"{path}: {name!r} has no parameter {key!r}. It takes "
                    f"{', '.join(sorted(set(shipped) | set(signature)))}.")
            like = shipped[key] if key in shipped else signature[key]
            try:
                params.setdefault((name, sname), {})[key] = _coerce_like(value, like)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"{path}: {name}.{key} = {value!r} is not a "
                    f"{type(like).__name__} ({exc})") from None
    return params, provenance


def detector_params(name: str, *, frame_interval_sec: float,
                    overrides: dict | None = None,
                    stream: str | None = None) -> dict:
    """One detector's operating point, plus what the recording decides.

    The settings come from :data:`bugarach.bench.OPERATING_POINTS`, which is the
    one place in the tree that records a calibrated point together with where it
    came from. Two values are taken from the **recording** instead, because they
    are properties of the microscope and not of the calibration:

    * ``rate.grid_dt`` — the bench's 0.1 s is the generator's own grid, and the
      detector's docstring says the value MUST be the acquisition interval.
    * ``cicada.imaging_rate_hz`` — otherwise 10.0 in silence for a rig that is
      not 10 Hz, which is exactly the failure FOUNDATIONS §6 exists to prevent.

    ``overrides`` is :func:`load_settings`' first return value.

    **A file supplies a knob; it does not supply the microscope.** The two
    recording-derived values are applied AFTER the override for that reason, so a
    settings file fitted on another rig cannot smuggle in that rig's frame
    interval. Rows keyed to the empty stream — what the browser writes when no
    stream is chosen — apply to every stream; a row for some other stream is not
    this call's.
    """
    from bugarach.bench import OPERATING_POINTS

    op = OPERATING_POINTS[name]
    params = dict(op.params)
    if op.takes_rng:
        params["rng_seed"] = RNG_SEED
    for key in ("", stream) if stream is not None else ("",):
        params.update((overrides or {}).get((name, key), {}))
    # AFTER the overrides, deliberately — see the docstring.
    return with_microscope(name, params, frame_interval_sec)


def with_microscope(name: str, params: dict, frame_interval_sec: float) -> dict:
    """``params`` with the values that belong to the recording's microscope, not the calibration:
    rate+context's ``grid_dt`` and locust's ``imaging_rate_hz`` (see :func:`detector_params`).

    Applied last, over any setting, by every path that runs a detector on real recordings with
    settings from elsewhere (``detector_params``, ``tools/detect_with_floors.py``), so no bench
    grid or rig rate reaches a real recording. Returns a new dict."""
    params = dict(params)
    if name == "rate":
        params["grid_dt"] = float(frame_interval_sec)
    elif name == "cicada":
        params["imaging_rate_hz"] = 1.0 / float(frame_interval_sec)
    return params


def _run_flat(name, s, windows, want_streams, params_by_stream, identity):
    """The three that take one stream at a time — so they can take one stream's
    settings at a time, which is what the settings file's `stream` column is for."""
    from bugarach.detectors.coact import coact_detect
    from bugarach.detectors.count import count_detect, count_sliding_detect
    from bugarach.detectors.rate import rate_detect, stream_trains
    from bugarach.detectors.sync import sync_detect

    out = []
    for w in windows:
        span = (float(w.win_start), float(w.win_end))
        if span[1] <= span[0]:
            continue
        idx = _region_index(w)
        for sname in want_streams:
            st = s.streams[sname]
            params = params_by_stream[sname]
            if name == "rate":
                res = rate_detect(stream_trains(st, span), span, **params)
            elif name == "coact":
                res = coact_detect(st.t50rise, span, **params)
            elif name == "count":
                res = count_detect(st.t50rise, span, **params)
            elif name == "count_sliding":
                res = count_sliding_detect(st.t50rise, span, **params)
            else:
                res = sync_detect(st.t50rise, span, **params)
            out.extend(events_from(
                res, detector=name, slice_id=s.slice_id, stream=sname,
                region_idx=idx, region_label=w.label or None,
                identity=identity))
    return out


def _run_nested(name, s, windows, want_streams, params, identity):
    from bugarach.detectors.cicada import cicada_detect
    from bugarach.detectors.loco import loco_detect
    from bugarach.detectors.sce import sce_detect

    fn = {"loco": loco_detect, "sce": sce_detect, "cicada": cicada_detect}[name]
    # Every stream runs, even when only one was asked for: the three draw their
    # surrogates from ONE RNG stream in declaration order, so dropping a stream
    # from the call changes the numbers of the ones that remain (FOUNDATIONS
    # §2). The filter belongs on the output, not on the input.
    det = fn(s, **params)
    lookup = _by_label(windows)
    declared = {w.label for w in windows}
    out = []
    for sname in want_streams:
        res = det.streams[sname]
        rows = events_from(res, detector=name, slice_id=s.slice_id,
                           stream=sname, identity=identity)
        for row in rows:
            w = lookup.get(row.region_label)
            if w is None:
                w = next((x for x in windows
                          if x.win_start <= row.onset_sec <= x.win_end), None)
            if w is None and row.region_label not in declared:
                # The three region-aware ports scan the whole recording and tag
                # each event with the period it landed in, writing the literal
                # "none" where it landed in no declared period. That string is
                # bugarach's, and this column is the producer's own name for a
                # period — so it is written as missing rather than as a name
                # nobody sent. Contract rule 7: missing is written as missing.
                # A producer who really named a period "none" keeps it: the test
                # is whether the folder declared the label, not what it spells.
                row.region_label = None
            row.region_idx = None if w is None else _region_index(w)
        out.extend(rows)
    return out


def _run_learned(trained, s, windows, want_streams, identity):
    """One saved model over one recording, in the six ports' output contract.

    **Run inside each analysis window separately**, the way the flat three are, so
    each period is judged against its own background and no model gets context
    across a drug transition that the hand-written detectors were denied. That
    difference would otherwise land in a comparison without appearing in it.

    ``n_roi`` is ``None``, and that is honest rather than lazy: the model emits a
    per-frame score and never says which cells it was answering about. The six
    report a participation count because they compute one.
    """
    from bugarach.emit import DetectedEvent

    out = []
    for w in windows:
        span = (float(w.win_start), float(w.win_end))
        if span[1] <= span[0]:
            continue
        idx = _region_index(w)
        for sname in want_streams:
            res, _enc = trained.predict(s, stream=sname, extent=span)
            for on, wd in zip(res.onset_sec, res.width_sec):
                out.append(DetectedEvent(
                    slice_id=s.slice_id, stream=sname, detector=trained.name,
                    mode="learned", onset_sec=float(on), width_sec=float(wd),
                    strength=float(trained.threshold),
                    strength_unit="score threshold",
                    width_def="above threshold, merged",
                    region_idx=idx,
                    region_label=(w.label or "").strip() or None,
                    n_roi=None, identity=identity))
    return out


def locust_declines(s: Slice) -> str | None:
    """Why locust cannot run on this recording, or ``None`` when it can.

    locust holds each cell active for the event's own **width**, as the folder
    sent it (FOUNDATIONS §7). Running without one paints a duration nobody
    measured — which is what this path did on every recording until 2026-09-16,
    at a fixed second.

    Checked across **every** stream, not only the one asked for: locust draws its
    surrogates across all streams in one RNG sequence, so it runs on all or none.
    """
    missing = []
    for name, st in s.streams.items():
        if not st.has_width:
            missing.append(f"stream {name!r} has no `width_sec` with its `width_def`")
        elif any(np.isnan(np.asarray(w, dtype=float)).any() for w in st.width):
            missing.append(f"stream {name!r} has events without a width")
    if not missing:
        return None
    return ("locust holds each cell active for the event's own width from the "
            "folder, and " + "; ".join(missing) + " (docs/export_folder_spec.md)")


#: The setting(s) that are each detector's coincidence window: how far apart two events can
#: be and still be counted together. A seam is padded with at least that much empty time, so
#: no window, bin or tolerance reaches from one imaged stretch into the next
#: (docs/adr/2026-11-14-7a3a-a-recording-imaged-in-stretches-says-so-in-imaging-csv-detec.md,
#: point 5). locust looks at one frame at a time and takes 0, CICADA's own convention. The
#: rolling contexts (`context_win_sec`, `context_win`) are not here: a background estimate
#: that spans a seam pairs no events. Run merges (`merge_gap_sec`) are not here either; the
#: calls are cut at the gaps instead (`on_imaged_stretches`). A detector missing from this
#: table is refused on a gapped recording rather than run with a guessed pad.
SEAM_WINDOW_KEYS = {
    "rate": ("rate_win",),
    "coact": ("int_win_sec",),
    "sync": ("tau_max", "max_gap"),
    "count": ("bin_sec",),
    "count_sliding": ("win_sec",),
    "loco": ("bin_width_sec",),
    "sce": ("bin_width_sec",),
    "cicada": (),
}


def seam_pad_sec(name: str, params: dict) -> float:
    """The empty time to insert at each seam for detector ``name`` at ``params``."""
    if name not in SEAM_WINDOW_KEYS:
        raise ValueError(
            f"{name!r} has no stated coincidence window, so the pad that keeps it from "
            f"pairing events across a gap in imaging is unknown. Add it to "
            f"SEAM_WINDOW_KEYS before running it on a recording with imaging.csv.")
    return max((float(params[k]) for k in SEAM_WINDOW_KEYS[name]
                if params.get(k) is not None), default=0.0)


def on_imaged_stretches(s: Slice, pad_sec: float, run) -> list:
    """``run(slice, windows)`` on the recording's spliced clock, its calls on the real clock.

    The recording's imaged stretches are put back to back ``pad_sec`` apart
    (:func:`bugarach.imaging.splice`), so every null, shuffle and rolling rate sees only
    imaged time. The analysis windows are settled on that clock, the detector runs, and each
    call is mapped back with ``to_real`` and **cut at the gaps** (:func:`bugarach.imaging.pieces`):
    a call that a run merge carried across a seam becomes one row per imaged piece, each with
    the original call's strength and ROI count, and a call that lies wholly in a pad is
    dropped, because nothing was imaged there. A recording with one stretch is run as it is.
    """
    if _imaging.stretches(s) is None:
        ss, ww = folder_analysis_windows(s)
        return run(ss, ww)
    sp = _imaging.splice(s, pad_sec=pad_sec)
    ss, ww = folder_analysis_windows(sp.slice)
    out = []
    for e in run(ss, ww):
        on = float(e.onset_sec)
        width = float(e.width_sec) if e.width_sec is not None else float("nan")
        if not np.isfinite(width) or width <= 0:
            k = int(np.clip(np.searchsorted(sp.spliced_starts, on, side="right") - 1, 0, None))
            if on - sp.spliced_starts[k] > sp.durations[k] + _imaging.TOL_SEC:
                continue                                   # a point inside a pad
            out.append(replace(e, onset_sec=float(sp.to_real(on))))
            continue
        a, b = float(sp.to_real(on)), float(sp.to_real(on + width))
        for pa, pb in _imaging.pieces(a, b, s.imaging):
            out.append(replace(e, onset_sec=pa, width_sec=pb - pa))
    return out


def detect_slice(s: Slice, *, detectors=DETECTORS, stream: str | None = None,
                 frame_interval_sec: float | None = None,
                 overrides: dict | None = None, models=(),
                 declined: dict | None = None):
    """Run the detectors over one recording. Returns ``(events, windows)``.

    ``declined``, when given, is filled with ``{detector: reason}`` for a detector
    that could not run on this recording while the others did.

    ``models`` are reloaded checkpoints — :class:`~bugarach.learn.train.Trained`
    objects. They emit into the same contract as the six, so every reader of
    ``detections.csv`` takes them without knowing the difference.

    ``s`` is taken as it came out of :func:`bugarach.io.load_folder`; the
    windowing is settled here, so a caller cannot forget to.

    ``frame_interval_sec`` overrides what the folder declared, for a folder that
    legally declared nothing. Omit it and the recording is asked, through
    :meth:`~bugarach.store.Slice.require_dt` — the one accessor in the tree that
    can return an interval, with the refusal already written (FOUNDATIONS §6).
    This used to hand-parse ``meta["frame_interval_sec"]`` and phrase its own
    refusal, which made three sentences in the tree saying the same thing to the
    same producer; the todo behind PR #250 asked for exactly this deletion.

    A recording whose export carries a combined stream beside others is run in
    two parts: the combined stream **alone**
    (:func:`bugarach.combined.only_combined`), and the others without it. The three
    shared-RNG ports draw for every stream they are given, so this keeps a fast or
    slow call the same whether or not the export ships the combined stream.
    """
    if COMBINED in s.streams and len(s.streams) > 1:
        if stream is None:
            kw = dict(detectors=detectors, frame_interval_sec=frame_interval_sec,
                      overrides=overrides, models=models, declined=declined)
            events, windows = detect_slice(without_combined(s), **kw)
            more, _ = detect_slice(only_combined(s), **kw)
            return events + more, windows
        s = only_combined(s) if stream == COMBINED else without_combined(s)
    # A recording imaged in stretches (imaging.csv, blanked windows included) runs on its
    # spliced clock, one splice per detector at that detector's pad, and every call comes
    # back on the real clock (on_imaged_stretches). `windows` stays on the real clock: it is
    # what run.json reports as scored. A continuous recording takes the path it always took.
    real = s
    gapped = _imaging.stretches(s) is not None
    s, windows = folder_analysis_windows(s)

    names = list(s.streams)
    want = [n for n in names if stream is None or n == stream]
    if not want:
        raise ValueError(
            f"{s.slice_id}: no stream named {stream!r} — this recording carries "
            f"{', '.join(names)}. Stream names are the lab's own strings and "
            f"bugarach does not translate them")

    dt = (s.require_dt("detecting")
          if frame_interval_sec is None
          else validated_dt(frame_interval_sec, what=f"slice {s.slice_id!r}"))

    identity = dict(s.meta)
    events = []
    pads = []
    for name in detectors:
        by_stream = {n: detector_params(name, frame_interval_sec=dt,
                                        overrides=overrides, stream=n)
                     for n in want}
        if name in FLAT:
            if not gapped:
                events.extend(_run_flat(name, s, windows, want, by_stream, identity))
                continue
            # One stream at a time, so each stream's settings, and so each stream's pad.
            for n in want:
                pad = seam_pad_sec(name, by_stream[n])
                pads.append(pad)
                events.extend(on_imaged_stretches(
                    real, pad, lambda ss, ww, n=n: _run_flat(
                        name, ss, ww, [n], {n: by_stream[n]}, identity)))
            continue
        if name == "cicada":
            why = locust_declines(s)
            if why is not None:
                if declined is not None:
                    declined[name] = why
                continue
        # THE THREE NESTED PORTS TAKE THE WHOLE RECORDING and window it
        # themselves, drawing surrogates from one RNG stream across every stream
        # in declaration order — so there is no seam at which a per-stream
        # setting could be applied, and pretending otherwise would silently use
        # one stream's value for both. A file that asks for two different values
        # is refused by name rather than resolved by luck.
        distinct = {tuple(sorted(p.items())) for p in by_stream.values()}
        if len(distinct) > 1:
            differing = sorted(
                k for k in set().union(*(p.keys() for p in by_stream.values()))
                if len({p.get(k) for p in by_stream.values()}) > 1)
            raise ValueError(
                f"{s.slice_id}: the settings file gives {name!r} different "
                f"values per stream ({', '.join(differing)}), and {name} cannot "
                f"take them. It reads the whole recording and draws surrogates "
                f"across every stream in one RNG sequence, so one call answers "
                f"for all of them. Give {name} one value, or run one stream at a "
                f"time with --stream.")
        params = next(iter(by_stream.values()))
        if not gapped:
            events.extend(_run_nested(name, s, windows, want, params, identity))
            continue
        pad = seam_pad_sec(name, params)
        pads.append(pad)
        events.extend(on_imaged_stretches(
            real, pad, lambda ss, ww: _run_nested(name, ss, ww, want, params, identity)))
    # A saved model states no coincidence window, so it gets the widest pad any detector in
    # this run needed: never narrower than the windows it is compared against.
    model_pad = max(pads, default=0.0)
    for trained in models:
        if not gapped:
            events.extend(_run_learned(trained, s, windows, want, identity))
            continue
        events.extend(on_imaged_stretches(
            real, model_pad,
            lambda ss, ww, trained=trained: _run_learned(trained, ss, ww, want, identity)))
    return events, windows


#: Set to the reason for running at shipped settings. The value is echoed with the notice.
STALE_ENV = "BUGARACH_STALE_SETTINGS"

#: Why a run at shipped settings is refused, and the notice when the variable allows it. Tony,
#: 2026-12-01: "shipped bench is now stale. it is based on ancient data". He had ruled the
#: same on 2026-11-13 and nothing a run printed said so. Delete it with the stale bench.
STALE_SETTINGS = (
    "STALE SETTINGS: no settings file was given, and the shipped settings were tuned "
    "on a bench measured from a withdrawn dataset. Their calls are not results. "
    "(docs/adr/2026-12-01-c7e4-"
    "the-shipped-bench-and-its-settings-are-stale.md)")


class StaleSettings(ValueError):
    """A run asked for the shipped settings, which rest on the stale bench."""


def detect_folder(folder, *, out_dir, detectors=DETECTORS,
                  stream: str | None = None,
                  frame_interval_sec: float | None = None,
                  limit: int | None = None, progress=None,
                  settings=None, models=()) -> DetectionRun:
    """Detect over a whole export folder and write the output contract.

    ``models`` are paths to saved checkpoints (:mod:`bugarach.learn.checkpoint`).
    **This is how a trained model reaches a user's recordings from the command
    line.** Until a checkpoint existed, a model could not outlive the process that
    fitted it, so a separate program had no way to be handed one and the learned
    branch ended at the bake-off table.

    ``settings`` is a path to a ``detector_settings.csv`` — the file this function
    writes, and the file the browser's *Save these settings* writes, which are one
    format. **This is how a calibration reaches real recordings.** Without it every
    detector runs at its shipped operating point, which is what made a bake-off's
    tuned knobs a record rather than an input, and left the instrument that was
    scored different from the instrument that ran.

    Writes three files into ``out_dir``: ``detections.csv`` (one row per event),
    ``detector_settings.csv`` (every parameter each detector ran with) and
    ``run.json`` (the roster, the frame intervals, the windowing policy and the
    windows actually scored).

    ``progress`` is called as ``progress(done, total, slice_id)`` before each
    recording, so a caller can say what it is doing rather than going quiet for
    two minutes.

    **A recording that fails is recorded, not fatal.** One malformed region in a
    folder of 85 must not cost the other 84; the reason lands in the run's
    roster where a reader can see which recordings produced nothing and why.
    """
    from bugarach.io import load_folder

    folder = Path(folder)
    out_dir = Path(out_dir)
    bad = [d for d in detectors if d not in AVAILABLE]
    if bad:
        raise ValueError(
            f"unknown detector(s) {', '.join(bad)} — have "
            f"{', '.join(AVAILABLE)}")

    # Same rule as the settings file below: a checkpoint that no longer matches
    # its architecture fails on recording 0, not on 84 of 85.
    loaded = []
    if models:
        from bugarach.learn.checkpoint import load as _load_model
        loaded = [m if hasattr(m, "predict") else _load_model(m) for m in models]
        clash = sorted({m.name for m in loaded} & (set(DETECTORS) | set(AVAILABLE)))
        if clash:
            raise ValueError(
                f"model(s) named {', '.join(clash)} collide with a hand-written "
                f"detector of the same name. The `detector` column of "
                f"detections.csv is ONE namespace across both families "
                f"(docs/run_records.md §1), so every reader keyed on it — and "
                f"every run id — would be ambiguous.")

    # Loaded ONCE, before any recording is read, so a malformed settings file
    # fails before the folder is walked rather than on recording 84 of 85.
    overrides, fitted = ({}, {})
    if settings is not None:
        overrides, fitted = load_settings(settings)
    elif detectors:
        why = os.environ.get(STALE_ENV, "").strip()
        if not why:
            raise StaleSettings(
                f"{STALE_SETTINGS}\nPass a settings file tuned on current data, or set "
                f"{STALE_ENV}='<why this run needs the old settings>'.")
        print(f"{STALE_SETTINGS} Allowed by {STALE_ENV}={why}", file=sys.stderr)

    run = DetectionRun(folder=folder, out_dir=out_dir,
                       detectors=tuple(detectors), stream_asked=stream)
    slices = load_folder(folder)
    if limit is not None:
        slices = slices[:limit]

    started = time.monotonic()
    all_events: list = []
    # `used_settings` is what each detector ACTUALLY ran with, written back out;
    # `settings` is the file that may have been read in. Two different things,
    # and the second used to be called the first — a shadowing that worked only
    # because of statement order.
    used_settings: dict[tuple[str, str], dict] = {}
    windows_by_slice: dict[str, list] = {}
    intervals: dict[str, float | None] = {}

    for i, s in enumerate(slices):
        if progress is not None:
            progress(i, len(slices), s.slice_id)
        rec = RecordingDetections(slice_id=s.slice_id, streams=tuple(s.streams))
        run.records.append(rec)
        if s.streams:
            rec.n_roi = s.streams[next(iter(s.streams))].n_rois

        # `Slice.dt` is the producer's column already read, once, by the loader.
        # This used to re-parse `meta["frame_interval_sec"]` itself and swallow a
        # typo into None — the last of the four hand-written parses PR #250's
        # todo listed. A caller's override still wins, for a folder that legally
        # ships no slices.csv.
        dt = (validated_dt(frame_interval_sec, what=f"slice {s.slice_id!r}")
              if frame_interval_sec is not None else s.dt)
        rec.frame_interval_sec = dt
        intervals[s.slice_id] = dt

        t0 = time.monotonic()
        try:
            events, windows = detect_slice(
                s, detectors=detectors, stream=stream, frame_interval_sec=dt,
                overrides=overrides, models=loaded, declined=rec.declined)
        except Exception as exc:                      # noqa: BLE001
            rec.skipped = f"{type(exc).__name__}: {exc}"
            rec.seconds = time.monotonic() - t0
            continue
        rec.seconds = time.monotonic() - t0
        rec.n_events = len(events)
        rec.n_outside = sum(1 for e in events if e.region_idx is None
                            and windows and windows[0].slot)
        rec.windows = [
            dict(region_idx=_region_index(w), label=w.label,
                 raw_start_sec=w.raw_start, raw_end_sec=w.raw_end,
                 scored_start_sec=w.win_start, scored_end_sec=w.win_end)
            for w in windows]
        windows_by_slice[s.slice_id] = rec.windows
        all_events.extend(events)

        ran_on = [n for n in s.streams if stream is None or n == stream]
        for name in detectors:
            for sname in ran_on:
                row = dict(detector_params(name, frame_interval_sec=dt,
                                           overrides=overrides, stream=sname),
                           onset_field=ONSET_FIELD[name])
                # A folder whose recordings carry different frame intervals runs
                # the grid-building detectors at different settings, and one row
                # cannot say two things. Flagged rather than silently overwritten.
                prev = used_settings.get((name, sname))
                if prev is not None and prev != row:
                    row = {k: (v if prev.get(k) == v else VARIES)
                           for k, v in row.items()}
                used_settings[(name, sname)] = row

    if progress is not None:
        progress(len(slices), len(slices), None)

    run.seconds = time.monotonic() - started
    run.n_events = len(all_events)

    out_dir.mkdir(parents=True, exist_ok=True)
    # The result files exist only where there is a result. Scored nothing means
    # no detections.csv and no detector_settings.csv — a header with no rows
    # under it is what "nothing found" looks like, and letting it also be what
    # "nothing ran" looks like is the whole defect.
    scored = bool(run.detected)
    if scored:
        run.paths["detections"] = write_detections(all_events,
                                                   out_dir / "detections.csv")
        run.paths["settings"] = write_detector_settings(
            used_settings, out_dir / "detector_settings.csv")
    run.paths["run"] = write_run(
        out_dir / "run.json",
        slices=[r.slice_id for r in run.records],
        frame_interval_sec=intervals,
        provenance=provenance.stamp(
            produced_by="bugarach detect (headless)",
            detectors=list(detectors),
            rng_seed=RNG_SEED),
        extra={
            "input_folder": str(folder),
            "detectors": list(detectors),
            "stream": stream,
            "rng_seed": RNG_SEED,
            # WHERE THE SETTINGS CAME FROM, and it is the difference between a
            # run at the shipped operating points and a run at a calibration.
            # `null` keeps meaning what it always has: nothing was passed, so
            # every detector ran shipped. `fitted_on` and its siblings are the
            # provenance rows the file carried; they are not detector arguments
            # and would be a TypeError if handed to one, so they are recorded
            # here instead of being dropped at the boundary.
            "settings_file": None if settings is None else str(settings),
            # WHICH MODELS RAN. A learned call in detections.csv is deliberately
            # indistinguishable from a hand-written one — same contract — so the
            # roster has to live here or a reader cannot tell which rows came
            # from weights, nor what those weights were fitted on.
            "models": [
                {"arch": m.name, "threshold": m.threshold, "dt_sec": m.dt,
                 "n_params": m.n_params,
                 "file": None if hasattr(p, "predict") else str(p)}
                for p, m in zip(models, loaded)] or None,
            "settings_fitted_on": fitted or None,
            "window_policy": (
                "the producer's analysis windows where the folder states them, "
                "and otherwise the raw period bounds verbatim — no wash-in "
                "delay, no cap, no baseline privilege, no label special-casing "
                "(Tony 2026-08-18; FOUNDATIONS §4)"),
            "windows": windows_by_slice,
            "not_detected": {r.slice_id: r.skipped for r in run.skipped},
            "declined": {r.slice_id: r.declined for r in run.records
                         if r.declined} or None,
            "elapsed_sec": round(run.seconds, 3),
            # The four numbers that separate an empty result from an absent one,
            # so a reader does not have to infer it from a file's line count.
            "n_recordings": len(run.records),
            "n_detected_on": len(run.detected),
            "n_not_detected": len(run.skipped),
            "n_detections": run.n_events,
            "detections_written": scored,
            "outcome": (
                f"detected on {len(run.detected)} of {len(run.records)} "
                f"recording(s); {run.n_events} detection(s) in detections.csv"
                if scored else
                f"NO recording was detected on — all {len(run.records)} were "
                f"skipped, this run produced no result, and no detections.csv "
                f"was written. See not_detected for what each one raised."),
        })
    if not scored:
        raise NoRecordingDetectedOn(_nothing_detected_message(run), run=run)
    return run


def _nothing_detected_message(run: DetectionRun) -> str:
    """Why the folder failed, and the one thing most likely to fix it.

    Names the column, the file and the flag — the three facts
    :meth:`~bugarach.store.Slice.require_dt` names — rather than inventing a
    third phrasing of them. The per-recording reasons above it are that
    accessor's own words, carried through verbatim.
    """
    lines = [
        f"not one of the {len(run.records)} recording(s) in {run.folder} could "
        f"be detected on, so this run has no result to write. A detections.csv "
        f"with a header and no rows would say \"nothing found\"; what happened "
        f"is \"nothing ran\". None was written; run.json was, and says so."]
    # The first few reasons, not all 85 of them — every one is in the roster and
    # in run.json, and a refusal nobody reads to the end is a refusal that did
    # not land.
    for r in run.skipped[:3]:
        lines.append(f"  {r.slice_id}: {r.skipped}")
    if len(run.skipped) > 3:
        lines.append(f"  … and {len(run.skipped) - 3} more, all named in "
                     f"run.json under not_detected.")
    if run.skipped and all("sampling interval" in r.skipped
                           for r in run.skipped):
        lines.append(
            "Every one of them is missing the acquisition frame interval, which "
            "is one fact about the folder rather than 85 findings about "
            "recordings. Declare frame_interval_sec in the folder's slices.csv, "
            "or pass --frame-interval to supply it for this run.")
    return "\n".join(lines)




def format_run(run: DetectionRun) -> str:
    """What the terminal says when it is over."""
    L = [f"export folder: {run.folder}",
         f"{len(run.records)} recording(s), {len(run.detected)} detected on, "
         f"{len(run.skipped)} not",
         f"detectors: {', '.join(run.detectors)} · stream "
         + (run.stream_asked or "every stream in each recording")
         + f" · seed {RNG_SEED}",
         ""]
    for rec in run.records:
        if rec.skipped:
            L.append(f"  {rec.slice_id}  — nothing detected: {rec.skipped}")
            continue
        outside = f"  ({rec.n_outside} outside every period)" if rec.n_outside else ""
        L.append(f"  {rec.slice_id}  {rec.n_roi} ROI  "
                 f"streams {'+'.join(rec.streams)}  "
                 f"{len(rec.windows)} window(s)  "
                 f"{rec.n_events} detection(s){outside}  {rec.seconds:.1f}s")
    L.append("")
    if run.skipped and run.detected:
        # Loud, and a second time. The roster above already names every skipped
        # recording, and in a folder of 85 those four lines scroll past between
        # eighty that worked — which is how "some of your export is missing from
        # this file" gets read as a successful run. Counts first, because the
        # number is what a reader checks against what they sent.
        L.append(f"  ** {len(run.skipped)} of {len(run.records)} recording(s) "
                 f"produced NOTHING and are absent from detections.csv:")
        for rec in run.skipped:
            L.append(f"     {rec.slice_id}: {rec.skipped}")
        L.append(f"  ** every number below is over the {len(run.detected)} "
                 f"recording(s) that were detected on, not over the folder.")
        L.append("")
    L.append(f"  {run.n_events} detection(s) in {run.seconds:.1f}s")
    n_out = sum(r.n_outside for r in run.records)
    if n_out:
        L.append(f"  {n_out} of them fell in no declared period and carry no "
                 f"region — regions.csv")
        L.append("  stops before the recording does. The three region-aware "
                 "ports scan the whole")
        L.append("  extent and tag; the other three are run per declared "
                 "window and cannot.")
    for key in ("detections", "settings", "run"):
        if key in run.paths:
            L.append(f"  wrote {run.paths[key]}")
    if "detections" not in run.paths:
        L.append("  no detections.csv — nothing was detected on, so there is no "
                 "result to write.")
    L.append("")
    L.append("  Windows: the producer's analysis windows where the folder states")
    L.append("  them, and otherwise the raw period bounds as sent — no wash-in")
    L.append("  delay, no cap, no label special-casing. run.json records the")
    L.append("  exact span scored for every region.")
    return "\n".join(L)

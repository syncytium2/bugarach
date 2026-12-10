"""bugarach command line: launch the viewer, and run a folder through the ports.

Four things a lab does with an export folder, one word each: ``check`` that it
conforms, ``assess`` how coordinated it is with no detector involved, ``detect``
the coordinated events and write them down, ``view`` the recordings in a browser.

``detect`` is the newest and closes a hole. :mod:`bugarach.emit` — the writer for
the whole output contract — had no caller anywhere outside the tests, so the only
route to a ``detections.csv`` ran through a browser page and a person clicking in
it. Nothing could be scripted, scheduled, or run over 84 recordings unattended.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

CONTRACT = ("see the export contract: docs/export_folder_spec.md in the "
            "bugarach repo, or export_folder_spec.html beside the one-page "
            "producer guide wherever that was sent to you")


def _folder_or_exit(path: str) -> Path:
    """A readable export folder, or a message a producer can act on.

    ``bugarach check`` has always reported a bad path cleanly; ``assess`` handed
    the same path back as a ``NotADirectoryError`` traceback out of the loader.
    A stack trace says the tool did not expect this, when what happened is
    entirely expected and has a one-line answer.
    """
    p = Path(path)
    if not p.exists():
        sys.exit(f"bugarach: no such folder: {p}\n  An export folder holds one "
                 f"CSV per recording, plus optionally slices.csv and "
                 f"regions.csv — {CONTRACT}")
    if not p.is_dir():
        sys.exit(f"bugarach: {p} is a file, not a folder. bugarach reads an "
                 f"export folder — one CSV per recording — {CONTRACT}")
    return p


def _load_or_exit(fn, *args, **kw):
    """Run something that reads a folder, reporting a bad folder as a message.

    The loader's own refusals are precise and worth showing — *no recordings in
    here*, *region_idx is not an integer*, *analysis_start_sec without an end*.
    What they should not arrive as is a traceback.
    """
    try:
        return fn(*args, **kw)
    except (OSError, ValueError) as exc:
        sys.exit(f"bugarach: {exc}\n  {CONTRACT}")


def _progress(label: str):
    """A per-recording progress line on stderr, with what is left to go.

    The folder commands went **blind for two minutes**: 117 s over an
    84-recording folder with not one byte printed until the whole report landed
    at the end, so a new user could not tell working from hung. It goes to
    stderr, so redirecting the report to a file still yields a clean report; it
    rewrites one line on a terminal and prints plainly when piped.
    """
    start = time.monotonic()

    def cb(done: int, total: int, slice_id: str | None) -> None:
        el = time.monotonic() - start
        if slice_id is None:
            msg, end = f"{label}: {total}/{total} in {el:.0f}s", "\n"
        else:
            eta = f", ~{(el / done) * (total - done):.0f}s left" if done else ""
            msg, end = f"{label}: {done}/{total} · {slice_id} ({el:.0f}s{eta})", ""
        if sys.stderr.isatty():
            print(f"\r\033[K{msg}", end=end, file=sys.stderr, flush=True)
        else:
            print(msg, file=sys.stderr, flush=True)

    return cb


def _earlier_export(spec: str) -> Path:
    """Where ``check --against`` reads the earlier export from.

    A role is looked up by its folder name and not through ``dataset.current``,
    because the earlier export is usually archived by the time anyone asks, and
    comparing ROI labels with it is reading it by name on purpose: nothing is
    analysed. The comparison reads ROI ids and event times and nothing else.
    """
    from bugarach import dataset

    p = Path(spec).expanduser()
    if p.is_dir():
        return p
    try:
        roles = dataset.declared_exports()
    except dataset.DataError:
        roles = {}
    try:
        if spec == "default" and roles:
            return dataset.resolve(dataset.current_name())
        if spec in roles:
            return dataset.resolve(dataset.current_name(spec))
        return dataset.resolve(spec)
    except dataset.DataError as exc:
        print(f"bugarach check --against: {exc}", file=sys.stderr)
        raise SystemExit(2) from None


def _is_export_folder(p: Path) -> bool:
    """A folder written to ``docs/export_folder_spec.md``, rather than a pile
    of files that happen to be CSVs. Decided by the reserved names, because
    that is exactly what separates the two — without this check `slices.csv`
    and `regions.csv` load as if they were recordings, and a folder of 85
    recordings opens as 87 with two of them nonsense."""
    from bugarach.io import RESERVED

    return p.is_dir() and any((p / n).is_file() for n in RESERVED)


def _collect(paths: list[str]) -> list[Path]:
    files = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files.extend(sorted(p.glob("*.mat")))
            files.extend(sorted(p.glob("*.csv")))
        elif p.exists():
            files.append(p)
        else:
            sys.exit(f"bugarach: no such file or directory: {p}")
    if not files:
        sys.exit("bugarach: no .mat/.csv slices found")
    return files


def _baseline_labels(raw: str | None) -> tuple[str, ...] | None:
    """`--baseline vehicle` or `--baseline vehicle,naive` -> what to match.

    ``None`` means the reader said nothing, which is NOT the same as saying
    nothing matched: the built-in vocabulary is the default only in the first
    case. An all-whitespace value is refused rather than silently treated as
    "no designation", because `--baseline ""` is somebody's shell handing over
    an unset variable and quietly guessing instead is how the wrong window gets
    measured under a flag that says otherwise.
    """
    if raw is None:
        return None
    labels = tuple(s for s in (p.strip() for p in raw.split(",")) if s)
    if not labels:
        sys.exit("bugarach: --baseline was given nothing to match. Pass the "
                 "label your folder uses for the untreated period, e.g. "
                 "--baseline vehicle")
    return labels


def main(argv: list[str] | None = None) -> None:
    # The one bugarach import at parser-build time, and it is here rather than
    # at module top to keep that discipline: `assess_folder` reaches only
    # stdlib and `bugarach.dataset`, so it costs nothing, while `--baseline`'s
    # help has to NAME the built-in vocabulary rather than restate it and drift.
    from bugarach.assess_folder import BASELINE_TOKENS

    ap = argparse.ArgumentParser(
        prog="bugarach",
        description="Browse event slices and tune coordination detectors "
                    "in a browser (no MATLAB required).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    view = sub.add_parser("view", help="launch the viewer")
    view.add_argument("paths", nargs="+",
                      help="store .mat files, event CSVs, or directories")
    view.add_argument("--port", type=int, default=5006)
    view.add_argument("--no-show", action="store_true",
                      help="don't open a browser tab")
    view.add_argument("--raster-only", action="store_true",
                      help="show the recordings and nothing else — no "
                           "detectors, no parameters. The first look at a "
                           "folder somebody just sent you.")
    chk = sub.add_parser(
        "check", help="does an export folder conform to the import contract?")
    chk.add_argument("folder", help="the export folder to check")
    chk.add_argument(
        "--against", default=None, metavar="FOLDER",
        help="an earlier export of the same recordings: a path, a folder name, a role "
             "in current_export.toml, or 'default'. Every ROI is matched to the "
             "earlier one by its events, and a label that moved with no roi_map.csv "
             "row saying so fails the check. Run it on every new folder before it "
             "becomes the default, against the default it replaces")
    chk.add_argument(
        "--tolerance", type=float, default=None, metavar="SECONDS",
        help="with --against, for an earlier export of the same cells segmented "
             "differently (L0.5 against L0.7): match each label by events within "
             "SECONDS of its earlier ones rather than exactly. A label fails only when "
             "another earlier ROI clearly holds its events")

    asr = sub.add_parser(
        "assess", help="how coordinated are these recordings? (no detector)")
    asr.add_argument("folder", help="the export folder to assess")
    asr.add_argument("--baseline", default=None, metavar="LABEL[,LABEL…]",
                     help="what YOUR folder calls its untreated period — "
                          "'--baseline vehicle', or a comma-separated list. "
                          "Matched case-insensitively on the start of the "
                          "label, so 'vehicle' covers 'Vehicle 2'. Without it "
                          "the guess is "
                          + "/".join(BASELINE_TOKENS)
                          + ", and a folder using anything else has its "
                            "recordings skipped rather than measured on a "
                            "treatment. When you pass this it REPLACES that "
                            "list: designating 'vehicle' in a folder that also "
                            "has 'pre-wash' means vehicle")
    asr.add_argument("--stream", default=None,
                     help="which stream; default is the first in each recording")
    asr.add_argument("--surrogates", type=int, default=1000,
                     help="circular-shift surrogates per recording (default 1000, "
                          "the value the reference numbers were produced at)")
    asr.add_argument("--bin-width", type=float, default=None,
                     help="coactivity bin in seconds; default 1.0. It interacts "
                          "with what counts as one event — say which you used")
    asr.add_argument("--limit", type=int, default=None,
                     help="assess only the first N recordings")
    asr.add_argument("--k-percent", default=None,
                     help="scan K as PERCENTAGES of each recording's ROI "
                          "population instead of absolute counts — e.g. "
                          "'5,10,15,20,25', or 'default' for the standard scan. "
                          "This is the space K is set in: three co-active ROIs "
                          "is a third of a 10-ROI field and six percent of a "
                          "51-ROI one, and both are in this corpus. The report "
                          "names the count each percentage came to")
    asr.add_argument("--k-floor", type=int, default=None,
                     help="an absolute floor under --k-percent, applied per "
                          "recording after the percentage meets that recording's "
                          "ROI count. A percentage alone reaches K=1 on a small "
                          "field and one co-active ROI is not coordination. The "
                          "report says where the floor BOUND, because a floor "
                          "that binds on part of the corpus means two K rules "
                          "were running and a number pooled over them came from "
                          "both")
    asr.add_argument("--for-annotation", action="store_true",
                     help="scan down to K=2 instead of stopping at 3. A proposal "
                          "list censored at the floor being estimated makes that "
                          "floor the answer, so use this when the candidates are "
                          "going to a person to judge. The default scan is what "
                          "every published number was produced at — do not mix "
                          "them")

    win = sub.add_parser(
        "windows", help="what this folder says about its treatment periods — "
                        "and start a regions.csv if it says nothing")
    win.add_argument("folder", help="the export folder")
    win.add_argument("--create", action="store_true",
                     help="write a regions.csv for you to edit: one period per "
                          "recording, spanning its own events, with the label "
                          "left as a placeholder that `bugarach check` refuses "
                          "until you replace it")
    win.add_argument("--with-analysis", action="store_true",
                     help="also write analysis_start_sec / analysis_end_sec, "
                          "pre-filled equal to the raw bounds, for you to narrow")
    win.add_argument("--force", action="store_true",
                     help="overwrite an existing regions.csv. It records what a "
                          "person did to the tissue, so this is never the default")

    from bugarach.detect_folder import AVAILABLE, DETECTORS

    det = sub.add_parser(
        "detect", help="run the detectors over a folder and write detections.csv")
    det.add_argument("folder", help="the export folder to detect on")
    # NOT required, and that is a rule rather than a convenience: a tool whose
    # output is meant for a person defaults its destination to the darkroom,
    # because the one deliverable that required --out was the one that never
    # reached anybody (sapper SAP006).
    det.add_argument("--out", default=None, type=Path,
                     help="where the three output files go; defaults to the "
                          "darkroom, under detect/<folder name>")
    det.add_argument("--stream", default=None,
                     help="report only this stream; default is every stream. "
                          "The three region-aware ports still RUN every stream "
                          "either way — they share one RNG stream in "
                          "declaration order, so dropping one would move the "
                          "numbers of the rest")
    det.add_argument("--detectors", default=None,
                     help=f"comma-separated subset of {','.join(AVAILABLE)}; "
                          f"default is the six ({','.join(DETECTORS)})")
    det.add_argument("--frame-interval", type=float, default=None,
                     help="the acquisition interval in seconds, for a folder "
                          "whose slices.csv does not carry it. There is no "
                          "default: a default here is a guess about somebody "
                          "else's microscope (FOUNDATIONS §6)")
    det.add_argument("--limit", type=int, default=None,
                     help="detect on only the first N recordings")
    # THE FLAG THAT CLOSES THE LOOP. Without it every detector runs at its
    # shipped operating point, so a calibration fitted on simulated data derived
    # from these very recordings could not reach them from the command line —
    # the instrument that was scored was not the instrument that ran. The file
    # is `detector_settings.csv`: the one this command writes, and the one the
    # browser's "Save these settings" writes, which are one format.
    det.add_argument("--settings", default=None, type=Path,
                     help="a detector_settings.csv to run at, instead of the "
                          "shipped operating points. Takes the file this "
                          "command writes and the file the browser saves — one "
                          "format, either direction. Provenance rows travel "
                          "into run.json rather than being dropped")
    # THE OTHER HALF OF CLOSING THE LOOP. --settings lets a calibrated knob reach
    # real recordings; this lets a trained model reach them. Until a checkpoint
    # existed a model could not outlive its process, so this command had no way
    # to be handed one and the learned branch stopped at the bake-off table.
    det.add_argument("--model", action="append", default=None, type=Path,
                     metavar="CKPT.json",
                     help="a saved model to run beside the six; repeatable. "
                          "Plain JSON, so it loads in the browser too and opening "
                          "a stranger's model cannot execute their code. Its calls "
                          "land in detections.csv in the same contract as the six, "
                          "and run.json says which models ran")

    # Imported at module scope below rather than lazily: the help text quotes
    # the default port, so a reader of `bugarach lab --help` sees the number
    # this server actually binds instead of one written twice.
    from bugarach import lab as lab_mod

    lab = sub.add_parser(
        "lab", help="serve the viewer locally, with training enabled")
    lab.add_argument("--port", type=int, default=lab_mod.DEFAULT_PORT,
                     help=f"loopback port (default {lab_mod.DEFAULT_PORT}); "
                          f"0 picks a free one")
    lab.add_argument("--no-show", action="store_true",
                     help="don't open a browser tab")
    lab.add_argument("--stub", action="store_true",
                     help="serve the endpoints against a trainer that fits "
                          "nothing and calls an event a minute — for driving "
                          "the page against the seam without paying for a fit")
    args = ap.parse_args(argv)

    if args.cmd == "lab":
        # The published page is untouched by this. The server appends the
        # `window.__lab` shim to the copy it hands out; the copy on disk — the
        # one `build_site.py` publishes — never grows a transport.
        # docs/adr/0001-the-lab-server.md.
        raise SystemExit(lab_mod.serve(
            port=args.port,
            trainer=lab_mod.StubTrainer() if args.stub else None,
            open_browser=not args.no_show))

    if args.cmd == "detect":
        # importable without panel, like `check` and `assess`: a lab running its
        # own folder through the ports should not need the viewer installed
        from bugarach.detect_folder import (
            NoRecordingDetectedOn,
            detect_folder,
            format_run,
        )
        from bugarach.paths import darkroom

        folder = _folder_or_exit(args.folder)
        names = (DETECTORS if args.detectors is None
                 else tuple(x.strip() for x in args.detectors.split(",") if x.strip()))
        bad = [d for d in names if d not in AVAILABLE]
        if bad:
            sys.exit(f"bugarach: unknown detector(s) {', '.join(bad)} — have "
                     f"{', '.join(AVAILABLE)}")

        out = args.out
        if out is None:
            dark = darkroom()
            if dark is None:
                sys.exit(
                    "bugarach: no --out, and the darkroom could not be "
                    "resolved. Set BUGARACH_DARKROOM, or pass --out. "
                    "`python -m bugarach.paths` says what it looked at")
            out = dark / "detect" / folder.name

        try:
            run = _load_or_exit(
                detect_folder, folder, out_dir=out, detectors=names,
                stream=args.stream, frame_interval_sec=args.frame_interval,
                limit=args.limit, settings=args.settings,
                models=tuple(args.model or ()),
                progress=_progress("detecting"))
        except NoRecordingDetectedOn as exc:
            # The refusal has to reach the EXIT CODE, because that is the only
            # thing a pipeline reads from this process — the same reasoning
            # `tools/make_diagnostic.py` was given in PR #255, and the same
            # threshold, so the two tools cannot teach a user opposite rules.
            # The roster still prints: the refusal says the folder failed, and
            # the roster says what each recording raised.
            if exc.run is not None:
                print(format_run(exc.run))
                # stdout is block-buffered when redirected and stderr is not, so
                # without this the refusal lands above the report it explains.
                sys.stdout.flush()
            sys.exit(f"bugarach: {exc}")
        print(format_run(run))
        # Exit 0 once at least one recording was scored, whatever the detectors
        # then found. Zero detections across scored recordings is a finding
        # about the tissue, and a folder where SOME recordings were skipped is a
        # finding about those recordings — both are named in the report and in
        # run.json, and turning either into a failure invites somebody to make
        # it pass. Scoring nothing at all is not a finding: it is this command
        # not having run, and it exits above.
        raise SystemExit(0)

    if args.cmd == "assess":
        # importable without panel, for the same reason `check` is: a lab
        # measuring its own folder should not need the viewer installed
        from bugarach.assess_folder import assess_folder, format_assessment

        from bugarach.assess import DEFAULT_MIN_ROIS_FRAC, PROPOSAL_MIN_ROIS

        fracs = None
        if args.k_percent is not None:
            if args.k_percent.strip().lower() == "default":
                fracs = DEFAULT_MIN_ROIS_FRAC
            else:
                try:
                    fracs = tuple(float(x) / 100.0
                                  for x in args.k_percent.split(",") if x.strip())
                except ValueError:
                    sys.exit(f"bugarach: --k-percent takes percentages, "
                             f"comma-separated — got {args.k_percent!r}. "
                             f"Ten percent is '10', not '0.10'.")
            if not fracs:
                sys.exit("bugarach: --k-percent was empty")
            if any(not (0.0 < f <= 1.0) for f in fracs):
                sys.exit(f"bugarach: --k-percent values must be in (0, 100] — "
                         f"got {args.k_percent!r}")
        if args.k_floor is not None and fracs is None:
            sys.exit("bugarach: --k-floor applies to --k-percent. With an "
                     "absolute K the floor is either already in the number or is "
                     "a second opinion about it; pass one.")
        if args.k_floor is not None and args.k_floor < 1:
            sys.exit(f"bugarach: --k-floor must be at least 1, got "
                     f"{args.k_floor}. A floor below one co-active ROI is not a "
                     f"floor.")
        if fracs is not None and args.for_annotation:
            sys.exit("bugarach: --k-percent and --for-annotation are two ways of "
                     "choosing the scan. Pass a low percentage instead — the "
                     "proposal has to sit below the K being set either way.")

        fa = _load_or_exit(
            assess_folder, _folder_or_exit(args.folder), stream=args.stream,
            n_surrogates=args.surrogates, bin_width_sec=args.bin_width,
            limit=args.limit, progress=_progress("assessing"),
            min_rois=(PROPOSAL_MIN_ROIS if args.for_annotation else None),
            min_rois_frac=fracs, min_rois_floor=args.k_floor,
            baseline_labels=_baseline_labels(args.baseline))
        print(format_assessment(fa))
        # Exit 0 whether or not anything was assessable. This is a MEASUREMENT,
        # not a gate: "no recording carried a baseline region" is an answer about
        # the folder, and turning it into a non-zero exit would put it in a build
        # where somebody would make it pass.
        raise SystemExit(0)

    if args.cmd == "windows":
        # importable without panel, like `check` and `assess`: the command a lab
        # runs when its folder has no periods yet must not need the viewer
        from bugarach.windows import (
            RegionsFileExists, SCAFFOLD_LABEL, describe, format_windows,
            scaffold,
        )

        folder = _folder_or_exit(args.folder)
        if args.with_analysis and not args.create:
            raise SystemExit(
                "bugarach windows: --with-analysis only means something with "
                "--create; on its own there is nothing to write it into.")
        if args.force and not args.create:
            raise SystemExit(
                "bugarach windows: --force only means something with --create.")

        if not args.create:
            print(format_windows(_load_or_exit(describe, folder)))
            raise SystemExit(0)

        try:
            path, rows = scaffold(folder, with_analysis=args.with_analysis,
                                  force=args.force)
        except RegionsFileExists as exc:
            raise SystemExit(f"bugarach windows: {exc}") from None
        except ValueError as exc:
            raise SystemExit(f"bugarach windows: {exc}") from None

        print(f"wrote {path} — {len(rows)} recording(s), one period each")
        print()
        print("THIS IS A DRAFT AND IT IS NOT FINISHED. Two things only you know:")
        print(f"  1. the LABEL. Every row says {SCAFFOLD_LABEL!r}, and "
              f"`bugarach check`")
        print("     refuses the folder until it does not. Use the period's real "
              "name —")
        print("     every figure axis and every results row is named by it.")
        print("  2. the PERIODS. One row per recording is a guess that nothing "
              "was done")
        print("     to it. If you ran a baseline and two drugs, that is three "
              "rows per")
        print("     recording, numbered 1, 2, 3 in time order.")
        print()
        print("The bounds are a starting point, not a reading: they span the "
              "first and last")
        print("event in each recording, which is not the same as when recording "
              "started and")
        print("stopped — nothing in the folder carries that. Correct them.")
        raise SystemExit(0)

    if args.cmd == "check":
        # deliberately importable without panel: a producer checking a folder
        # should not need the viewer's dependencies installed
        from bugarach.conform import check_folder, format_report

        against = None
        if args.tolerance is not None and args.against is None:
            print("bugarach check: --tolerance needs --against", file=sys.stderr)
            raise SystemExit(2)
        if args.against is not None:
            against = _earlier_export(args.against)
        rep = check_folder(args.folder, against=against, tolerance=args.tolerance)
        print(format_report(rep))
        raise SystemExit(0 if rep.ok and not rep.unexplained else 1)

    import panel as pn

    from bugarach.io import load_folder
    from bugarach.ui.app import build_viewer, load_any

    slices = {}

    def add(sid, s):
        name, k = sid, 2
        while name in slices:            # disambiguate duplicate slice ids
            name = f"{sid} ({k})"
            k += 1
        slices[name] = s

    plain = []
    for p in args.paths:
        # an export folder is read as one thing, by the contract's own reader,
        # rather than swept for files — see _is_export_folder
        if _is_export_folder(Path(p)):
            for s in load_folder(p):
                add(s.slice_id, s)
        else:
            plain.append(p)
    for f in _collect(plain) if plain else []:
        add(*load_any(f))

    if not slices:
        sys.exit("bugarach: nothing to view")
    app = build_viewer(slices, raster_only=args.raster_only)
    # Loopback, and both spellings of it.
    #
    # This served on every interface until 2026-08-23 — `pn.serve` with no
    # address binds 0.0.0.0 and ::, so a laptop on a conference network was
    # handing out its real recordings to anyone who knew the port. `bugarach
    # lab` has bound 127.0.0.1 from the start and says why; the asymmetry was
    # exactly the wrong way round, since lab serves simulated data and this
    # serves the recordings.
    #
    # Binding loopback is not enough on its own: Bokeh checks the websocket
    # Origin against the address it was given, so a user who typed the IP got a
    # blank page and the reason only in the server log ("Refusing websocket
    # connection from Origin ... 403 GET /ws"). Both spellings are allowed so
    # neither is a dead end. Port 0 picks a port at runtime and cannot be named
    # in an origin ahead of time, so it keeps Bokeh's own default.
    origins = ([f"localhost:{args.port}", f"127.0.0.1:{args.port}"]
               if args.port else None)
    pn.serve(app, port=args.port, address="127.0.0.1",
             websocket_origin=origins, show=not args.no_show)


if __name__ == "__main__":
    main()

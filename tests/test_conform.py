"""Tests for the conformance check a producer runs on their own export folder.

The point of each test is the *message*: a check that says "not conforming" and
nothing else sends the producer back to the spec to guess, which is the failure
this tool exists to remove.
"""

from __future__ import annotations

from pathlib import Path

from bugarach.conform import (NO_SILENCE_DECLARED, NO_WIDTH,
                              RAW_BOUNDS_SCORED, check_folder, format_report)


def _write(d: Path, **files) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (d / f"{name}.csv").write_text(text)
    return d


GOOD = "roi,time_sec,stream\n1,1.0,fast\n1,2.0,fast\n2,NA,fast\n2,5.0,slow\n"


def test_a_conforming_folder_passes_and_reports_what_it_found(tmp_path: Path):
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec\n"
                       "s1,2,TTX,60,120\ns1,1,baseline,0,60\n",
               slices="slice_id,frame_interval_sec\ns1,0.05\n")
    rep = check_folder(d)
    assert rep.ok and rep.n_ok == 1
    r, = rep.recordings
    assert (r.slice_id, r.n_rois, r.n_events) == ("s1", 2, 3)
    assert r.streams == ["fast", "slow"]
    assert r.windows == ["baseline", "TTX"]        # producer's own order
    assert r.frame_interval == "0.05"
    assert r.n_silent == 0                          # ROI 2 fires in slow
    assert "CONFORMING" in format_report(rep)


def test_silence_is_counted_across_streams_not_within_one(tmp_path: Path):
    """An ROI quiet in FAST but firing in SLOW was not missed by the producer;
    only an ROI quiet everywhere is one they had to declare."""
    d = _write(tmp_path / "e",
               s1="roi,time_sec,stream\n1,1.0,fast\n2,NA,fast\n2,NA,slow\n")
    r, = check_folder(d).recordings
    assert r.n_rois == 2 and r.n_silent == 1


def test_no_declared_silence_is_a_note_not_a_failure(tmp_path: Path):
    d = _write(tmp_path / "e", s1="roi,time_sec\n1,1.0\n2,2.0\n")
    rep = check_folder(d)
    assert rep.ok                                   # conforming: it may be true
    r, = rep.recordings
    assert NO_SILENCE_DECLARED in r.notes
    # the short note carries the finding; the reason is said once in the report
    assert "too high" in format_report(rep)


def test_a_folder_with_no_recordings_says_what_it_found(tmp_path: Path):
    d = _write(tmp_path / "e", slices="slice_id,frame_interval_sec\ns1,0.05\n")
    rep = check_folder(d)
    assert not rep.ok
    msg = format_report(rep)
    assert "no recording files" in msg and "slices.csv" in msg


def test_a_label_in_the_ordering_column_names_the_line_and_the_column(tmp_path):
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec\n"
                       "s1,baseline,baseline,0,60\n")
    rep = check_folder(d)
    assert not rep.ok
    msg = format_report(rep)
    assert "line 2" in msg and "'label'" in msg


def test_an_unreadable_time_names_the_line(tmp_path: Path):
    d = _write(tmp_path / "e", s1="roi,time_sec\n1,1.0\n2,about noon\n")
    rep = check_folder(d)
    assert not rep.ok and "line 3" in format_report(rep)


def test_a_frame_interval_that_is_not_seconds_fails_that_recording(tmp_path):
    """The likeliest interval mistake is shipping a rate instead of a period."""
    d = _write(tmp_path / "e", s1=GOOD,
               slices="slice_id,frame_interval_sec\ns1,30fps\n")
    rep = check_folder(d)
    assert not rep.ok
    r, = rep.recordings
    assert any("not a number of seconds" in e for e in r.errors)


def test_a_nonpositive_frame_interval_fails(tmp_path: Path):
    d = _write(tmp_path / "e", s1=GOOD,
               slices="slice_id,frame_interval_sec\ns1,0\n")
    assert not check_folder(d).ok


def test_a_missing_table_column_is_named(tmp_path: Path):
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec\ns1,1,baseline,0\n")
    rep = check_folder(d)
    assert not rep.ok and "end_sec" in format_report(rep)


def test_a_table_that_misses_a_recording_is_a_folder_note(tmp_path: Path):
    d = _write(tmp_path / "e", s1=GOOD, s2="roi,time_sec\n1,1.0\n",
               slices="slice_id,frame_interval_sec\ns1,0.05\n")
    rep = check_folder(d)
    assert rep.ok                                   # readable, just incomplete
    assert any("no row for" in n for n in rep.notes)


def test_absent_tables_are_allowed_and_explained(tmp_path: Path):
    d = _write(tmp_path / "e", s1=GOOD)
    rep = check_folder(d)
    assert rep.ok
    joined = " ".join(rep.notes)
    assert "no regions.csv" in joined and "no slices.csv" in joined
    assert "asks for" in joined                     # says what happens next


def test_not_a_folder(tmp_path: Path):
    rep = check_folder(tmp_path / "nope")
    assert not rep.ok and "not a folder" in format_report(rep)


def test_bounds_that_are_not_zero_based_or_contiguous_pass(tmp_path: Path):
    """The export this used to cost, and the reason the answer went the other way.

    interface2 read the contract, trimmed their windows into `start_sec`/`end_sec`
    exactly as it then asked, and every detector halted on 83 of 85 recordings:
    `region_windows` requires a baseline beginning at 0 and periods that touch,
    and those are **aCa5z's protocol**, not a property of a well-formed export.
    The check learned to fail such a folder at the door, which stopped the silent
    halt and kept the wrong verdict.

    A folder whose baseline begins at 60 s with a two-minute gap after it is a lab
    that started recording before it started treating and left the tissue alone in
    between. It conforms, `bugarach detect` scores it on those bounds verbatim, and
    so the door has to let it through.
    """
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec\n"
                       "s1,1,baseline,60,1260\n"        # does not start at 0
                       "s1,2,TTX,1380,2580\n")          # 120 s gap after it
    rep = check_folder(d)
    assert rep.ok, [e for r in rep.recordings for e in r.errors] + rep.errors
    r, = rep.recordings
    # and it says what it will score, because "used as given" is a different
    # number from what this project's own convention would have produced
    assert RAW_BOUNDS_SCORED in r.notes
    assert "verbatim" in format_report(rep)


def test_supplied_analysis_windows_are_used_as_given(tmp_path: Path):
    """Raw bounds plus the producer's own windows: their windows get scored, and
    the wash-in delay and cap this project would have applied do not appear."""
    from bugarach.detectors.loco import effective_region_windows
    from bugarach.detectors.rate import recording_extent
    from bugarach.io import load_folder

    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec,"
                       "analysis_start_sec,analysis_end_sec\n"
                       "s1,1,baseline,0,1260,60,1260\n"      # window not at 0
                       "s1,2,TTX,1260,2580,1380,2400\n")     # their delay + cap
    rep = check_folder(d)
    assert rep.ok, [e for r in rep.recordings for e in r.errors] + rep.errors
    r, = rep.recordings
    assert any("scored as given" in n for n in r.notes)

    s, = load_folder(d)
    rw = effective_region_windows(s, recording_extent(s))
    assert [(w.win_start, w.win_end) for w in rw] == [(60.0, 1260.0), (1380.0, 2400.0)]
    # the raw period travels alongside, so how much was trimmed stays visible
    assert [(w.raw_start, w.raw_end) for w in rw] == [(0.0, 1260.0), (1260.0, 2580.0)]


def test_half_a_slice_of_analysis_windows_is_refused(tmp_path: Path):
    """Two policies inside one number is worse than either one alone."""
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec,"
                       "analysis_start_sec,analysis_end_sec\n"
                       "s1,1,baseline,0,1260,60,1260\n"
                       "s1,2,TTX,1260,2580,,\n")
    rep = check_folder(d)
    assert not rep.ok
    assert any("two policies" in e for r in rep.recordings for e in r.errors)


def test_one_bound_of_an_analysis_window_is_refused(tmp_path: Path):
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec,"
                       "analysis_start_sec,analysis_end_sec\n"
                       "s1,1,baseline,0,1260,60,\n")
    rep = check_folder(d)
    assert not rep.ok
    assert any("given together" in e for e in rep.errors)


def test_raw_contiguous_windows_pass(tmp_path: Path):
    """The same two periods, sent raw: region 1 at 0, region 2 where 1 ended."""
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec\n"
                       "s1,1,baseline,0,1260\n"
                       "s1,2,TTX,1260,2580\n")
    rep = check_folder(d)
    assert rep.ok, [e for r in rep.recordings for e in r.errors] + rep.errors


# --- the gates a producer sending analysis windows used to fall straight through
#
# Supplying the columns routes a folder through `supplied_region_windows`, which
# validated nothing at all, so the two pairs of bounds that decide what gets
# scored were checked by neither side. Found by interface2 running our own gates
# against a deliberately broken folder, 2026-08-18.


BAD_WINDOW_FOLDER = ("slice_id,region_idx,label,start_sec,end_sec,"
                     "analysis_start_sec,analysis_end_sec\n"
                     "s1,1,baseline,500,1400,99999,-500\n"
                     "s1,2,TTX,10300,12000,10400,11000\n")


def test_the_folder_that_passed_while_scoring_minus_100499_seconds(tmp_path: Path):
    """interface2's reproduction, verbatim. `bugarach check` printed CONFORMING
    and `effective_region_windows` handed the detectors a window of -100,499 s."""
    d = _write(tmp_path / "e", s1=GOOD, regions=BAD_WINDOW_FOLDER)
    rep = check_folder(d)
    assert not rep.ok
    joined = " ".join(e for r in rep.recordings for e in r.errors)
    assert "-100499" in joined.replace(",", "").replace(".000000", ""), joined
    assert "scores nothing" in joined


def test_an_analysis_window_that_ends_before_it_starts_is_refused(tmp_path: Path):
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec,"
                       "analysis_start_sec,analysis_end_sec\n"
                       "s1,1,baseline,0,1260,900,300\n")
    rep = check_folder(d)
    assert not rep.ok
    assert any("scores nothing" in e for r in rep.recordings for e in r.errors)


def test_an_analysis_window_outside_its_own_period_is_refused(tmp_path: Path):
    """The two pairs contradict each other and the file cannot say which is wrong."""
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec,"
                       "analysis_start_sec,analysis_end_sec\n"
                       "s1,1,baseline,0,1260,60,1260\n"
                       "s1,2,TTX,1260,2580,1380,9999\n")
    rep = check_folder(d)
    assert not rep.ok
    assert any("outside its own period" in e
               for r in rep.recordings for e in r.errors)


def test_a_period_that_ends_before_it_starts_is_refused(tmp_path: Path):
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec,"
                       "analysis_start_sec,analysis_end_sec\n"
                       "s1,1,baseline,1260,60,100,200\n")
    rep = check_folder(d)
    assert not rep.ok
    assert any("cannot end first" in e for r in rep.recordings for e in r.errors)


def test_a_non_finite_analysis_start_is_refused(tmp_path: Path):
    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec,"
                       "analysis_start_sec,analysis_end_sec\n"
                       "s1,1,baseline,0,1260,nan,1260\n")
    rep = check_folder(d)
    assert not rep.ok
    assert any("finite time" in e for r in rep.recordings for e in r.errors)


def test_a_foreign_folder_that_is_neither_contiguous_nor_zero_based_passes(tmp_path):
    """FOUNDATIONS §4, and the reason these guards are the universal subset only.

    interface2 asked for `region_windows`' two HALT guards on this path — baseline
    at 0, regions contiguous. Both encode aCa5z's protocol. This folder violates
    both and is perfectly legal: recording starts 500 s in, and 8,900 s of the
    recording sit between the two periods because nothing was being applied then.
    Its windows are sane, so it must load and score.
    """
    from bugarach.detectors.loco import effective_region_windows
    from bugarach.detectors.rate import recording_extent
    from bugarach.io import load_folder

    d = _write(tmp_path / "e", s1=GOOD,
               regions="slice_id,region_idx,label,start_sec,end_sec,"
                       "analysis_start_sec,analysis_end_sec\n"
                       "s1,1,pre-drug,500,1400,600,1400\n"
                       "s1,2,TTX,10300,12000,10400,11000\n")
    rep = check_folder(d)
    assert rep.ok, [e for r in rep.recordings for e in r.errors] + rep.errors

    s, = load_folder(d)
    rw = effective_region_windows(s, recording_extent(s))
    assert [(w.win_start, w.win_end) for w in rw] == [(600.0, 1400.0),
                                                      (10400.0, 11000.0)]


def test_a_period_running_to_the_end_of_the_recording_still_clamps(tmp_path: Path):
    """A non-finite `end_sec` means "it ran to the end", which is legal and is
    why the clamp exists. The new period guard must not refuse it."""
    from bugarach.detectors.loco import supplied_region_windows
    from bugarach.store import Region, Slice

    s = Slice(slice_id="s1", streams={}, dt=None, roi_ids=None, regions=[
        Region(name="baseline", slot="1", start_sec=0.0, end_sec=600.0,
               analysis_start_sec=0.0, analysis_end_sec=600.0),
        Region(name="TTX", slot="2", start_sec=600.0, end_sec=float("inf"),
               analysis_start_sec=700.0, analysis_end_sec=float("inf")),
    ])
    rw = supplied_region_windows(s, 1800.0)
    assert [(w.win_start, w.win_end) for w in rw] == [(0.0, 600.0), (700.0, 1800.0)]
    assert rw[1].raw_end == 1800.0


# ------------------------------------------------- width, and saying it only once

WIDE = ("roi,time_sec,stream,width_sec,width_def,peak_sec,amp\n"
        "1,1.0,fast,0.6,halfprom_width_findpeaks_w,1.6,0.02\n"
        "2,NA,fast,,halfprom_width_findpeaks_w,,\n"
        "1,2.0,slow,3.0,rise_interval_peak_minus_t50rise,5.0,0.11\n")


def test_the_report_names_the_width_rules_the_folder_carries(tmp_path: Path):
    """Width is defined by the producer, so the definition is the only thing
    that says what the number means. Two rules across two streams is the
    expected shape and is reported as fact, not as a warning."""
    rep = check_folder(_write(tmp_path / "e", s1=WIDE))
    r, = rep.recordings
    assert r.width_defs == ["halfprom_width_findpeaks_w",
                            "rise_interval_peak_minus_t50rise"]
    msg = format_report(rep)
    assert "per-event width: halfprom_width_findpeaks_w" in msg
    assert NO_WIDTH not in msg


def test_a_folder_with_no_width_is_a_note_and_still_conforms(tmp_path: Path):
    """`width_sec` is asked for and not required, so its absence cannot fail a
    folder — but it costs locust's per-event mode, which the file cannot show."""
    rep = check_folder(_write(tmp_path / "e", s1="roi,time_sec\n1,1.0\n2,NA\n"))
    assert rep.ok
    r, = rep.recordings
    assert NO_WIDTH in r.notes
    text = format_report(rep)
    assert "per-event mode" in text
    # SCOPED to a reader, and named per ADR-0002. Both producer-facing documents
    # were corrected on 2026-08-28 (export contract revision 8) to stop claiming
    # flatly that every detector runs — the browser viewer's locust declines
    # without a peak. This string is the copy a producer actually reads at
    # `bugarach check`, and it was the last one still saying it unscoped.
    assert "bugarach detect" in text, "name the reader the claim is true of"
    assert "CICADA" not in text, (
        "ADR-0002 reserves CICADA for the upstream tool; the detector a person "
        "is shown is locust")


def test_one_advisory_about_eighty_recordings_is_printed_once(tmp_path: Path):
    """A note repeated eighty times is not eighty findings; it is one finding
    about eighty recordings. On the lab's own export this printed 76 identical
    copies of a 40-word paragraph and buried the verdict under them."""
    def report(n):
        d = tmp_path / f"e{n}"
        return format_report(check_folder(_write(
            d, **{f"s{i:02d}": "roi,time_sec\n1,1.0\n" for i in range(n)})))

    big = report(20)
    assert big.count(NO_SILENCE_DECLARED) == 1
    assert "20 of 20" in big or "every recording" in big
    # the verdict is where the eye lands, not at the bottom of the detail
    assert big.splitlines()[1].startswith("CONFORMING")
    # the report grows one line per recording; the advice does not grow at all
    assert (len(big.splitlines()) - len(report(5).splitlines())) == 15


def test_a_note_only_one_recording_has_stays_on_that_recording(tmp_path: Path):
    """Collapsing must not hide the recording that differs from the rest."""
    files = {f"s{i:02d}": "roi,time_sec\n1,1.0\n2,NA\n" for i in range(3)}
    files["s99"] = WIDE                      # this one has a width; the others do not
    rep = check_folder(_write(tmp_path / "e", **files))
    msg = format_report(rep)
    assert msg.count(NO_WIDTH) == 1
    assert "3 of 4 recordings" in msg and "s00" in msg


# ---- roi_identity.tsv (revision 14) -------------------------------------------------

IDENT_HEAD = "cohort\tconsumer\tfile\tslice_id\tn_expected\tn_shipped\tmissing\textra\tunbound\tverdict\n"


def _identity(d: Path, *rows: str) -> Path:
    (d / "roi_identity.tsv").write_text(IDENT_HEAD + "".join(r + "\n" for r in rows))
    return d


def _ident_row(sid, n, verdict="PASS", unbound=""):
    return f"c\tbugarach\t{sid}.csv\t{sid}\t{n}\t{n}\t\t\t{unbound}\t{verdict}"


def test_a_folder_without_the_identity_record_is_unchanged(tmp_path: Path):
    rep = check_folder(_write(tmp_path / "e", s1=GOOD))
    assert rep.ok and rep.identity is None
    assert "ROI identity" not in format_report(rep)


def test_an_identity_record_of_passes_is_reported_under_the_verdict(tmp_path: Path):
    d = _identity(_write(tmp_path / "e", s1=GOOD, s2=GOOD),
                  _ident_row("s1", 2), _ident_row("s2", 2))
    rep = check_folder(d)
    assert rep.ok
    assert "ROI identity: 2 of 2 recordings PASS (roi_identity.tsv)" in format_report(rep)


def test_anything_but_a_pass_fails_that_recording_and_says_what_the_record_said(tmp_path):
    d = _identity(_write(tmp_path / "e", s1=GOOD, s2=GOOD),
                  _ident_row("s1", 2), _ident_row("s2", 2, "FAIL", unbound="2"))
    rep = check_folder(d)
    assert not rep.ok
    s1, s2 = rep.recordings
    assert s1.ok
    assert s2.errors == ["roi_identity.tsv says FAIL: unbound 2"]


def test_a_recording_the_record_does_not_name_is_unchecked_and_fails(tmp_path: Path):
    d = _identity(_write(tmp_path / "e", s1=GOOD, s2=GOOD), _ident_row("s1", 2))
    rep = check_folder(d)
    assert not rep.recordings[0].errors
    assert "no row for it" in rep.recordings[1].errors[0]


def test_a_record_that_counts_other_rois_than_the_file_holds_fails(tmp_path: Path):
    d = _identity(_write(tmp_path / "e", s1=GOOD), _ident_row("s1", 3))
    rep = check_folder(d)
    assert rep.recordings[0].errors == [
        "roi_identity.tsv says 3 ROIs were shipped and the file holds 2"]


def test_a_row_for_a_recording_not_in_the_folder_fails_the_folder(tmp_path: Path):
    d = _identity(_write(tmp_path / "e", s1=GOOD), _ident_row("s1", 2), _ident_row("s9", 4))
    rep = check_folder(d)
    assert rep.errors == ["roi_identity.tsv has a row for s9, which is not in this folder"]


def test_rows_for_another_consumer_are_not_this_folders(tmp_path: Path):
    d = _identity(_write(tmp_path / "e", s1=GOOD), _ident_row("s1", 2),
                  "c\tfireflies\tx.csv\ts9\t4\t4\t\t\t\tFAIL")
    assert check_folder(d).ok


def test_the_unregistered_per_cohort_name_is_not_read_and_says_so(tmp_path: Path):
    d = _write(tmp_path / "e", s1=GOOD)
    (d / "roi_identity_di.tsv").write_text(IDENT_HEAD + _ident_row("s1", 2, "FAIL") + "\n")
    rep = check_folder(d)
    assert rep.ok and rep.identity is None
    assert any("roi_identity_di.tsv: not read" in n for n in rep.notes)


# ---- --against: ROI labels held against the earlier export --------------------------

#: Four cells with events of their own; the 2026-12-09 fault shifted labels by one.
EARLIER = "roi,time_sec\n1,1.0\n2,2.0\n3,3.0\n4,4.0\n"
SHIFTED = "roi,time_sec\n1,1.0\n3,2.0\n4,3.0\n5,4.0\n"     # 2..4 moved to 3..5


def _pair(tmp_path: Path, new: str, roi_map: str | None = None):
    old = _write(tmp_path / "old", s1=EARLIER)
    d = _write(tmp_path / "new", s1=new)
    if roi_map is not None:
        (d / "roi_map.csv").write_text("slice_id,roi_previous,roi,previous_export\n" + roi_map)
    return d, old


def test_an_unchanged_folder_compares_quietly(tmp_path: Path):
    d, old = _pair(tmp_path, EARLIER)
    rep = check_folder(d, against=old)
    assert rep.unexplained == 0
    c, = rep.comparisons
    assert c.quiet and c.same == 4
    assert "no label moved without a roi_map.csv row" in format_report(rep)


def test_labels_that_moved_with_no_map_row_are_named_and_counted(tmp_path: Path):
    d, old = _pair(tmp_path, SHIFTED)
    rep = check_folder(d, against=old)
    assert rep.ok                       # it conforms; the labels are the other verdict
    assert rep.unexplained == 3
    c, = rep.comparisons
    assert c.unexplained[0] == ("ROI 3 holds the events ROI 2 held, and no roi_map.csv "
                                "row maps 2 to 3")
    msg = format_report(rep)
    assert "LABELS MOVED — 3 change(s)" in msg and "MOVED s1" in msg


def test_the_same_move_with_its_map_rows_is_explained(tmp_path: Path):
    rows = "".join(f"s1,{a},{a + 1},old\n" for a in (2, 3, 4))
    d, old = _pair(tmp_path, SHIFTED, rows)
    rep = check_folder(d, against=old)
    assert rep.unexplained == 0
    c, = rep.comparisons
    assert (c.same, c.renumbered, c.new, c.gone) == (1, 3, [], [])


def test_map_rows_about_another_export_are_not_applied(tmp_path: Path):
    rows = "".join(f"s1,{a},{a + 1},some_other_export\n" for a in (2, 3, 4))
    d, old = _pair(tmp_path, SHIFTED, rows)
    rep = check_folder(d, against=old)
    assert rep.unexplained == 3
    assert any("some_other_export" in n for n in rep.against_notes)


def test_a_dropped_cell_and_an_added_one_are_shown_and_do_not_fail(tmp_path: Path):
    # cell 3 removed; a new cell takes label 5 — what a revised cell set does
    d, old = _pair(tmp_path, "roi,time_sec\n1,1.0\n2,2.0\n4,4.0\n5,9.0\n")
    rep = check_folder(d, against=old)
    assert rep.unexplained == 0
    c, = rep.comparisons
    assert (c.same, c.new, c.gone) == (3, ["5"], ["3"])
    assert "look  s1" in format_report(rep)


def test_an_unmapped_roi_reusing_a_label_the_map_moved_away_is_new(tmp_path: Path):
    # 2 became 3 by the map; the new ROI 2 is a different cell, not "changed events"
    d, old = _pair(tmp_path, "roi,time_sec\n1,1.0\n2,8.0\n3,2.0\n4,4.0\n",
                   "s1,2,3,old\n")
    c, = check_folder(d, against=old).comparisons
    assert (c.renumbered, c.changed, c.new, c.gone) == (1, 0, ["2"], ["3"])


def test_a_map_row_naming_an_roi_that_does_not_exist_fails(tmp_path: Path):
    d, old = _pair(tmp_path, EARLIER, "s1,9,4,old\n")
    rep = check_folder(d, against=old)
    assert any("the earlier export has no ROI 9" in u for u in rep.comparisons[0].unexplained)


def test_recordings_on_one_side_only_are_said_once(tmp_path: Path):
    old = _write(tmp_path / "old", s1=EARLIER, s2=EARLIER)
    d = _write(tmp_path / "new", s1=EARLIER, s3=EARLIER)
    rep = check_folder(d, against=old)
    assert rep.against_notes == ["s3 is new: old does not have it",
                                 "s2 is gone: old has it and this folder does not"]


def test_the_command_fails_on_a_moved_label_and_passes_without_one(tmp_path: Path):
    from bugarach.cli import main
    import pytest

    d, old = _pair(tmp_path, SHIFTED)
    with pytest.raises(SystemExit) as e:
        main(["check", str(d), "--against", str(old)])
    assert e.value.code == 1
    with pytest.raises(SystemExit) as e:
        main(["check", str(old), "--against", str(old)])
    assert e.value.code == 0


# ---- --against --tolerance: the same cells segmented differently --------------------

def _cells(times: dict[int, list[float]], jitter: float = 0.0) -> str:
    rows = [f"{roi},{t + jitter:.3f}" for roi, ts in times.items() for t in ts]
    return "roi,time_sec\n" + "\n".join(rows) + "\n"


#: four cells, eight events each, never within a second of one another
CELLS = {r: [10.0 * k + r for k in range(8)] for r in (1, 2, 3, 4)}
SWAPPED = {1: CELLS[1], 2: CELLS[3], 3: CELLS[2], 4: CELLS[4]}     # labels 2 and 3


def _resegmented(tmp_path: Path, new: str):
    old = _write(tmp_path / "old", s1=_cells(CELLS))
    return _write(tmp_path / "new", s1=new), old


def test_a_resegmented_folder_fails_exactly_and_holds_with_a_tolerance(tmp_path: Path):
    d, old = _resegmented(tmp_path, _cells(CELLS, jitter=0.1))
    c, = check_folder(d, against=old).comparisons
    assert c.changed == 4 and c.same == 0           # exact matching sees nothing held
    rep = check_folder(d, against=old, tolerance=0.2)
    c, = rep.comparisons
    assert (c.held, c.unexplained, c.new, c.gone) == (4, [], [], [])
    assert c.own_share == [1.0] * 4
    msg = format_report(rep)
    assert "within 0.2 s" in msg and "4 labels held their cell" in msg


def test_a_swapped_label_is_caught_through_the_jitter(tmp_path: Path):
    d, old = _resegmented(tmp_path, _cells(SWAPPED, jitter=0.1))
    rep = check_folder(d, against=old, tolerance=0.2)
    c, = rep.comparisons
    assert len(c.unexplained) == 2 and c.held == 2
    assert c.unexplained[0].startswith("ROI 2: 8 of its 8 events are within 0.2 s of "
                                       "ROI 3's earlier events and 0 of ROI 2's")
    assert "LABELS MOVED — 2 change(s)" in format_report(rep)


def test_a_few_shared_events_in_a_synchronous_field_do_not_move_a_label(tmp_path: Path):
    # ROI 2 keeps two of its own events and shares four with ROI 3: under five events
    mixed = dict(CELLS)
    mixed[2] = CELLS[2][:2] + CELLS[3][:4]
    d, old = _resegmented(tmp_path, _cells(mixed, jitter=0.1))
    c, = check_folder(d, against=old, tolerance=0.2).comparisons
    assert c.unexplained == [] and c.held == 4


def test_a_map_row_explains_a_move_under_a_tolerance(tmp_path: Path):
    old = _write(tmp_path / "old", s1=_cells(CELLS))
    d = _write(tmp_path / "new", s1=_cells(SWAPPED, jitter=0.1))
    (d / "roi_map.csv").write_text("slice_id,roi_previous,roi,previous_export\n"
                                   "s1,3,2,old\ns1,2,3,old\n")
    c, = check_folder(d, against=old, tolerance=0.2).comparisons
    assert (c.unexplained, c.held, c.renumbered) == ([], 4, 2)


def test_a_dropped_cell_is_gone_under_a_tolerance(tmp_path: Path):
    d, old = _resegmented(tmp_path, _cells({r: CELLS[r] for r in (1, 2, 4)}, jitter=0.1))
    rep = check_folder(d, against=old, tolerance=0.2)
    c, = rep.comparisons
    assert (c.held, c.gone, c.unexplained) == (3, ["3"], [])
    assert "look  s1  3 held · gone ROI 3" in format_report(rep)


def test_tolerance_without_against_is_refused(tmp_path: Path):
    from bugarach.cli import main
    import pytest

    d = _write(tmp_path / "e", s1=GOOD)
    with pytest.raises(SystemExit) as e:
        main(["check", str(d), "--tolerance", "0.2"])
    assert e.value.code == 2


# --- the dead-ROI rule (ADR 2026-12-13-5d0a) ---------------------------------------------------

def _with_manifest(tmp_path: Path, dead_roi) -> Path:
    import json

    d = _write(tmp_path / "e", s1=GOOD, slices="slice_id,frame_interval_sec\ns1,0.05\n")
    man = {"name": "e", "screens": {} if dead_roi is None else {"dead_roi": dead_roi}}
    (d / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    return d


def test_a_windowed_dead_roi_verdict_fails_the_check(tmp_path: Path):
    """The provisional SENK/TTX folder (2026-12-13): windowed, up to 64 live ROIs dropped."""
    d = _with_manifest(tmp_path, {"state": "excluded", "n_roi_removed": 87, "rule":
                                  "if2_pilot_dead_verdict, windowed (ADR 0002), eligible senktide, TTX"})
    rep = check_folder(d)
    assert not rep.ok
    assert any("dead-ROI rule" in e and "full-trace" in e for e in rep.errors)
    assert "NOT CONFORMING" in format_report(rep)


def test_a_full_trace_dead_roi_verdict_passes(tmp_path: Path):
    for dr in ({"mode": "full_trace", "rule": "if2_pilot_dead_verdict"},
               {"mode": "full-trace", "rule": "if2_pilot_dead_verdict"}):
        assert check_folder(_with_manifest(tmp_path, dr)).ok, dr


def test_rule_text_alone_is_not_evidence(tmp_path: Path):
    """Before interface2 PR #69 every manifest's rule text said full-trace whatever ran."""
    d = _with_manifest(tmp_path, {"rule": "if2_pilot_dead_verdict, full-trace mode: one event in "
                                          "fast or slow anywhere in the trace keeps an ROI"})
    rep = check_folder(d)
    assert not rep.ok and any("screens.dead_roi.mode" in e for e in rep.errors)


def test_the_mode_field_wins_over_the_rule_words(tmp_path: Path):
    d = _with_manifest(tmp_path, {"mode": "windowed", "rule": "full-trace once, now windowed"})
    assert not check_folder(d).ok


def test_a_manifest_that_does_not_say_fails(tmp_path: Path):
    rep = check_folder(_with_manifest(tmp_path, None))
    assert not rep.ok and any("screens.dead_roi" in e for e in rep.errors)
    rep = check_folder(_with_manifest(tmp_path, {"rule": "if2_pilot_dead_verdict"}))
    assert not rep.ok


def test_a_folder_with_no_manifest_is_not_judged_on_the_dead_roi_rule(tmp_path: Path):
    """Another producer's folder carries no manifest.json; the rule is this lab's."""
    d = _write(tmp_path / "e", s1=GOOD, slices="slice_id,frame_interval_sec\ns1,0.05\n")
    assert check_folder(d).ok

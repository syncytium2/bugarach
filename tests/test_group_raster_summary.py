"""Per-group, per-treatment rasters: the alignment, the join, and the two inks.

Four claims this figure makes that a reader cannot check by looking, so they are
checked here:

* **t = 0 is the end of that recording's own baseline.** Rows are meant to be read
  down the page against each other, and the alignment is the only thing making
  that legitimate.
* **A red mark means the producer confirmed a field step there.** The join can
  drop rows, and a dropped row costs a mark while the page still looks finished.
* **Row height does not scale with ROI count.** It is constant only if each
  raster carries its own y-dimension — sharing one name links the ranges and
  silently draws every recording against the largest ROI count on the page.
* **A recording on no page is said out loud.** Eight pages look like the corpus.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

pytest.importorskip("holoviews", reason="figure tool; holoviews is the 'ui' extra")

import make_group_raster_summary as mod  # noqa: E402

SLICES = (
    "slice_id,frame_interval_sec,date,mouse_id,group_id,n_roi_recorded\n"
    "s1,0.1,20240101,1,MALE,2\n"
    "s2,0.1,20240102,2,MALE,2\n"
    "s3,0.1,20240103,3,DI,2\n"
    "s4,0.1,20240104,4,MALE,2\n"
)
#: s1/s2 get TTX, s3 senktide, s4 only SB222200 — so s4 lands on no page and the
#: run has to say so rather than leaving it out quietly.
REGIONS = (
    "slice_id,region_idx,label,start_sec,end_sec,analysis_start_sec,analysis_end_sec\n"
    "s1,1,baseline,0,60,0,60\n"
    "s1,2,TTX,60,120,60,120\n"
    "s2,1,baseline,0,30,0,30\n"
    "s2,2,TTX,30,120,30,120\n"
    "s3,1,baseline,0,60,0,60\n"
    "s3,2,senktide,60,120,60,120\n"
    "s4,1,baseline,0,60,0,60\n"
    "s4,2,SB222200,60,120,60,120\n"
)
EVENTS = (
    "roi,time_sec,stream,width_sec,width_def,peak_sec,amp\n"
    "1,10.000000,fast,1.0,halfprom_width_findpeaks_w,10.5,1.0\n"
    "1,70.000000,fast,1.0,halfprom_width_findpeaks_w,70.5,1.0\n"
    "2,10.100000,fast,1.0,halfprom_width_findpeaks_w,10.6,1.0\n"
    "1,10.050000,slow,1.0,rise_interval_peak_minus_t50rise,11.0,1.0\n"
    "2,80.000000,slow,1.0,rise_interval_peak_minus_t50rise,81.0,1.0\n"
)
MANIFEST = (
    "slice_id\troi\tstream\ttime_sec\tonset_sec\tfield_step_id\tregion\tin_analysis_window\n"
    "s1\t1\tfast\t10.000000\t10.000000\ts1@10.0\tbaseline\t1\n"
    "s1\t2\tfast\t10.100000\t10.100000\ts1@10.0\tbaseline\t1\n"
    "s1\t1\tslow\t10.050000\t10.050000\ts1@10.0\tbaseline\t1\n"
)


def _three_streams(events: str) -> str:
    """The same rows with the combined stream beside them, as the producer ships it."""
    head, *rows = events.strip().splitlines()
    out = [head + ",source_stream"]
    out += [f"{r},{r.split(',')[2]}" for r in rows]
    for r in rows:
        c = r.split(",")
        src, c[2], c[4] = c[2], "combined", "per_event_by_source_stream"
        out.append(",".join(c) + f",{src}")
    return "".join(line + chr(10) for line in out)


def _folder(tmp_path: Path, *, manifest: str | None = MANIFEST,
            combined: bool = False) -> Path:
    d = tmp_path / "flagged"
    d.mkdir()
    (d / "slices.csv").write_text(SLICES)
    (d / "regions.csv").write_text(REGIONS)
    for sid in ("s1", "s2", "s3", "s4"):
        (d / f"{sid}.csv").write_text(_three_streams(EVENTS) if combined else EVENTS)
    if manifest is not None:
        (d / mod.MANIFEST).write_text(manifest)
    return d


def test_one_page_per_group_and_treatment_and_stream(tmp_path):
    """A page is one group, one treatment, ONE STREAM (Tony, 2026-09-08).

    fast and slow are different measurements, so a page carrying both invites the
    comparison down the page that "never pooled" exists to prevent — and is twice
    the height while doing it.
    """
    pages, _, skipped = mod.measure(_folder(tmp_path), ("TTX", "senktide"))
    assert sorted(pages) == [("DI", "senktide", "fast"), ("DI", "senktide", "slow"),
                             ("MALE", "TTX", "fast"), ("MALE", "TTX", "slow")]
    assert [s.slice_id
            for s, _ in pages[("MALE", "TTX", "fast")]["members"]] == ["s1", "s2"]
    # s4's only treatment is SB222200, so it is on no page — and named for it.
    assert any(x.startswith("s4 ") for x in skipped)


def test_time_is_re_zeroed_at_each_recordings_own_baseline_end(tmp_path):
    """Different baselines, one origin — which is the whole reason to align."""
    pages, _, _ = mod.measure(_folder(tmp_path), ("TTX",))
    members = dict((sl.slice_id, a) for sl, a in pages[("MALE", "TTX", "fast")]["members"])
    assert members["s1"] == 60.0 and members["s2"] == 30.0

    sl = next(s for s, _ in pages[("MALE", "TTX", "fast")]["members"] if s.slice_id == "s2")
    shifted = mod._shift_stream(sl.streams["fast"], 30.0)
    # the 70 s event sits 40 s into treatment on s2, and 10 s into it on s1
    assert 40.0 in np.concatenate([np.asarray(v) for v in shifted.t50rise])
    # nothing but the times moved
    assert shifted.width_def == sl.streams["fast"].width_def
    assert shifted.n_rois == sl.streams["fast"].n_rois


def test_every_flagged_event_is_drawn_in_the_second_ink(tmp_path):
    """Every flagged event reaches a page — across the two the streams now get.

    A page is one stream, so it draws its own stream's flags and no others. The
    guarantee is unchanged in what it protects (a join that drops rows costs a
    mark while the page still looks finished) and now has to be counted over both
    pages rather than one.
    """
    folder = _folder(tmp_path)
    pages, manifest, _ = mod.measure(folder, ("TTX",))
    drawn = {}
    for sname in ("fast", "slow"):
        spec = pages[("MALE", "TTX", sname)]
        _, drawn[sname] = mod.build_page(spec["members"], ext=spec["ext"],
                                         manifest=manifest, width=600, stream=sname)
    assert drawn == {"fast": 2, "slow": 1}
    assert sum(drawn.values()) == 3 == sum(len(v) for v in manifest.values())


def test_each_raster_carries_its_own_y_dimension(tmp_path):
    """Shared names link y-ranges, which is how constant row height stops being
    constant in the only sense that matters — the ink inside it."""
    folder = _folder(tmp_path)
    pages, manifest, _ = mod.measure(folder, ("TTX",))
    spec = pages[("MALE", "TTX", "fast")]
    blocks, _ = mod.build_page(spec["members"], ext=spec["ext"], manifest=manifest,
                               width=600, stream="fast")
    # One name PER PANEL is expected and required — the invisible `_base` point
    # shares it deliberately, so that the panel has a y-dimension at all. What
    # must not repeat is the name ACROSS panels.
    per_panel = []
    for _, panels in blocks:
        for p in panels:
            names = {d.name for el in p for d in el.vdims}
            assert len(names) == 1, f"panel mixes y-dimensions: {names}"
            per_panel.append(names.pop())
    assert len(set(per_panel)) == len(per_panel), f"y-dimension reused: {per_panel}"


def test_a_gap_in_imaging_is_drawn_in_the_period_lane_and_keyed(tmp_path):
    """Blanked time is a gap (ADR 2026-12-06-da74): a hatched bar across the period lane above
    the raster, never on it, and a key entry that says what it is and how many there are.
    Not solid black, which is the scored window's ink (Tony, 2026-12-07)."""
    import holoviews as hv

    from bugarach.ui.diagnostic import GAP_GROUP, GAP_INK

    folder = _folder(tmp_path)
    (folder / "imaging.csv").write_text(
        "slice_id,stretch_idx,start_sec,end_sec\ns1,1,0,40\ns1,2,45,120\n")
    pages, manifest, _ = mod.measure(folder, ("TTX",))
    spec = pages[("MALE", "TTX", "fast")]
    blocks, _ = mod.build_page(spec["members"], ext=spec["ext"], manifest=manifest,
                               width=600, stream="fast")
    lanes = {sl.slice_id: panels[0] for sl, panels in blocks}
    gap_bars = [el for el in lanes["s1"] if el.group == GAP_GROUP]
    # s1's baseline ends at 60 s, so the 40-45 s gap sits at -20 to -15 on the page
    assert [tuple(el.data.iloc[0][:4]) for el in gap_bars] == [(-20.0, 0.0, -15.0, 1.0)]
    assert not [el for el in lanes["s2"] if el.group == GAP_GROUP]
    # the scored window is solid near-black: a gap must not be a solid dark fill
    style = gap_bars[0].opts.get("style").kwargs
    assert style["color"] != GAP_INK and style.get("line_dash")
    glyphs = [r.glyph for r in hv.render(lanes["s1"]).renderers
              if getattr(r.glyph, "hatch_pattern", None)]
    assert [g.hatch_color for g in glyphs] == [GAP_INK]
    # nothing about the gap reaches the raster: it is the same panel as without imaging.csv
    raster = blocks[0][1][-1]
    assert not [el for el in raster if el.group == GAP_GROUP]
    head = mod.header_html("MALE", "TTX", spec["members"], spec["ext"], folder, stream="fast")
    assert "artifact blanked (1 gap on this page" in head


def test_only_the_last_panel_keeps_an_x_axis(tmp_path):
    """One x-axis per linked group, bottom row only (CLAUDE.md)."""
    folder = _folder(tmp_path)
    pages, manifest, _ = mod.measure(folder, ("TTX",))
    spec = pages[("MALE", "TTX", "fast")]
    blocks, _ = mod.build_page(spec["members"], ext=spec["ext"], manifest=manifest,
                               width=600, stream="fast")
    flat = [p for _, panels in blocks for p in panels]
    assert all(p.opts.get("plot").kwargs.get("xaxis") is None for p in flat[:-1])
    # The bottom row never sets `xaxis` at all — it keeps holoviews' default,
    # which is to draw one. Absent and None are different states here.
    assert "xaxis" not in flat[-1].opts.get("plot").kwargs


def test_it_refuses_a_folder_with_no_manifest(tmp_path):
    """The excluded folder has no red to draw, and drawing it anyway would lie."""
    with pytest.raises(SystemExit) as e:
        mod.resolve_folder(str(_folder(tmp_path, manifest=None)))
    msg = str(e.value)
    assert mod.MANIFEST in msg and "STEPS_EXCLUDED" in msg


def test_an_unscanned_folder_is_drawn_with_no_red_and_says_so(tmp_path):
    """A folder the producer never scanned (export report: step-artifacts UNCHECKED)
    has no manifest because nothing was looked for. It may be drawn — with the
    header saying no scan was run, so no red cannot be read as a clean corpus —
    and only when asked for by name, and never when a manifest IS there."""
    d = _folder(tmp_path, manifest=None)
    assert mod.resolve_folder(str(d), unscanned=True) == d
    pages, manifest, _ = mod.measure(d, ("TTX",), unscanned=True)
    assert manifest == {}
    blocks, red = mod.build_page(pages[("MALE", "TTX", "fast")]["members"],
                                 ext=pages[("MALE", "TTX", "fast")]["ext"],
                                 manifest=manifest, width=400, stream="fast")
    assert red == 0
    head = mod.header_html("MALE", "TTX", pages[("MALE", "TTX", "fast")]["members"],
                           pages[("MALE", "TTX", "fast")]["ext"], d, unscanned=True)
    assert "no field-step scan has been run" in head
    assert "UNCHECKED" in head
    # asked for by name, and refused where it would hide marks that exist
    with pytest.raises(SystemExit):
        mod.resolve_folder(None, unscanned=True)
    (tmp_path / "scanned").mkdir()
    with pytest.raises(SystemExit) as e:
        mod.resolve_folder(str(_folder(tmp_path / "scanned")), unscanned=True)
    assert "drop --unscanned" in str(e.value)


def test_a_hand_reviewed_folder_is_drawn_without_the_no_scan_warning(tmp_path):
    """Tony, 2026-10-12, on the two 2026 pilots: he reviewed every minute of every ROI by
    hand, so "no field-step scan has been run" is false there. Same folder shape as an
    unscanned one (no manifest), drawn the same way, and the page does not carry the warning."""
    d = _folder(tmp_path, manifest=None)
    args = ["--folder", str(d), "--treatments", "TTX", "--signal", "roi",
            "--win", "win20min", "--source", "none", "--thr", "thr4x"]
    assert mod.main(args + ["--hand-reviewed", "--out", str(tmp_path / "reviewed")]) == 0
    pages = list((tmp_path / "reviewed").glob("*.html"))
    assert pages
    # HTML only unless --png is passed (Tony, 2026-10-12); the old --no-png still parses.
    assert not list((tmp_path / "reviewed").glob("*.png"))
    assert mod.main(args + ["--hand-reviewed", "--no-png", "--out", str(tmp_path / "old")]) == 0
    assert all("no field-step scan" not in p.read_text(encoding="utf-8") for p in pages)
    assert mod.main(args + ["--unscanned", "--out", str(tmp_path / "unscanned")]) == 0
    assert all("no field-step scan" in p.read_text(encoding="utf-8")
               for p in (tmp_path / "unscanned").glob("*.html"))
    with pytest.raises(SystemExit):
        mod.main(args + ["--hand-reviewed", "--unscanned"])


def test_a_hand_reviewed_page_keys_only_what_it_draws(tmp_path):
    """Tony, 2026-11-23: a finished study page carries no caveat text. A reviewed folder has
    no red mark to explain and no detector lane to apologise for, so neither is in its key."""
    d = _folder(tmp_path, manifest=None)
    pages, _, _ = mod.measure(d, ("TTX",), unscanned=True)
    page = pages[("MALE", "TTX", "fast")]
    head = mod.header_html("MALE", "TTX", page["members"], page["ext"], d, stream="fast",
                           hand_reviewed=True)
    assert "field-step artifact" not in head
    assert "no detector was run" not in head
    plain = mod.header_html("MALE", "TTX", page["members"], page["ext"], d, stream="fast")
    assert "field-step artifact" in plain and "no detector was run" in plain


def test_the_steps_excluded_folder_is_drawn_with_no_red_and_no_removal_line(tmp_path):
    """The analysis dataset (Tony, 2026-09-15): artifacts already removed, so no red.
    The header carries no count of removed events (Tony, 2026-12-01: the line read as
    events deleted without reason). Refused without the producer's record, and refused
    on the flagged copy, where it would hide marks."""
    d = _folder(tmp_path, manifest=None)
    (d / mod.EXCLUDED_MANIFEST).write_text(MANIFEST)  # same columns as the producer's
    assert mod.resolve_folder(str(d), steps_excluded=True) == d
    pages, manifest, _ = mod.measure(d, ("TTX",), steps_excluded=True)
    assert manifest == {}
    spec = pages[("MALE", "TTX", "fast")]
    _, red = mod.build_page(spec["members"], ext=spec["ext"], manifest=manifest,
                            width=400, stream="fast")
    assert red == 0
    removed = mod.read_removed(d)
    head = mod.header_html("MALE", "TTX", spec["members"], spec["ext"], d,
                           stream="fast", removed=removed)
    assert "removed" not in head and "field-step" not in head

    (tmp_path / "flagged_copy").mkdir()
    with pytest.raises(SystemExit):
        mod.resolve_folder(str(_folder(tmp_path / "flagged_copy")), steps_excluded=True)
    (tmp_path / "bare").mkdir()
    with pytest.raises(SystemExit):
        mod.resolve_folder(str(_folder(tmp_path / "bare", manifest=None)),
                           steps_excluded=True)
    with pytest.raises(SystemExit):
        mod.resolve_folder(str(d), steps_excluded=True, unscanned=True)


def test_raster_height_is_proportional_to_roi_count_and_the_id_never_stretches_it():
    """Same pitch per ROI on every recording (Tony, 2026-09-15). An id longer than
    a small block gets whitespace, never a taller raster."""
    assert mod.raster_px(60) == 6 * mod.raster_px(10)
    data, label = mod.block_heights("20260707_346", 10)
    assert data == mod.REGION_PX + mod.raster_px(10)
    assert label > data                      # the id needs more than 10 ROI give it
    data, label = mod.block_heights("20260707_346", 61)
    assert label == data                     # and a large block needs nothing extra


def test_only_treatment_one_puts_a_recording_on_a_page(tmp_path):
    """A slice given TTX and then senktide is a TTX recording and nothing else
    (Tony, 2026-09-15). Its senktide arrives on a slice already treated."""
    d = _folder(tmp_path)
    (d / "regions.csv").write_text(
        "slice_id,region_idx,label,start_sec,end_sec,analysis_start_sec,analysis_end_sec\n"
        "s1,1,baseline,0,60,0,60\n"
        "s1,2,TTX,60,120,60,120\n"
        "s1,3,senktide,120,180,120,180\n"
        "s3,1,baseline,0,60,0,60\n"
        "s3,2,high K+,60,90,60,90\n"
        "s3,3,senktide,90,120,90,120\n")
    pages, _, skipped = mod.measure(d, ("TTX", "senktide"))
    assert sorted(pages) == [("MALE", "TTX", "fast"), ("MALE", "TTX", "slow")]
    assert any(s.startswith("s3 (treatment 1: high K+)") for s in skipped)


def test_groups_limits_the_pages(tmp_path):
    pages, _, _ = mod.measure(_folder(tmp_path), ("TTX", "senktide"), groups=("DI",))
    assert sorted(pages) == [("DI", "senktide", "fast"), ("DI", "senktide", "slow")]


def test_all_groups_puts_every_group_on_one_page_in_group_order(tmp_path):
    """Tony, 2026-10-05: a small cohort is read as one set, so one page per stream with
    every recording on it — rows in DI, OVX, MALE, ORX order, each saying its group."""
    folder = _folder(tmp_path)
    regions = (folder / "regions.csv").read_text().replace("senktide", "TTX")
    (folder / "regions.csv").write_text(regions)
    pages, _, _ = mod.measure(folder, ("TTX",), all_groups=True)
    assert {k[0] for k in pages} == {mod.ALL_GROUPS}
    members = pages[(mod.ALL_GROUPS, "TTX", "fast")]["members"]
    assert [sl.slice_id for sl, _ in members] == ["s3", "s1", "s2"], "DI before MALE"
    assert mod.row_label(members[0][0], all_groups=True) == "DI · s3"
    assert mod.page_title(mod.ALL_GROUPS, members) == "all groups — 1 DI, 2 MALE recordings"
    head = mod.header_html(mod.ALL_GROUPS, "TTX", members, (0.0, 60.0), folder,
                           stream="fast", figure=2)
    assert "Figure 2. all groups — 1 DI, 2 MALE recordings · TTX · fast" in head


def test_without_all_groups_the_pages_stay_one_per_group(tmp_path):
    pages, _, _ = mod.measure(_folder(tmp_path), ("TTX", "senktide"))
    assert mod.ALL_GROUPS not in {k[0] for k in pages}
    members = pages[("MALE", "TTX", "fast")]["members"]
    assert mod.row_label(members[0][0]) == members[0][0].slice_id


def test_a_recording_with_no_baseline_is_skipped_not_drawn_at_zero(tmp_path):
    """No anchor means no honest x — dropping it beats aligning it on nothing."""
    d = _folder(tmp_path)
    (d / "regions.csv").write_text(
        "slice_id,region_idx,label,start_sec,end_sec,"
        "analysis_start_sec,analysis_end_sec\n"
        "s1,1,TTX,0,120,0,120\n")
    pages, _, skipped = mod.measure(d, ("TTX",))
    assert pages == {} or ("MALE", "TTX") not in pages
    assert any("no baseline region" in s for s in skipped)


def test_the_combined_page_draws_fast_in_the_raster_ink_and_slow_in_the_second(tmp_path):
    """Tony, 2026-09-22: combined rasters "two color". The second ink is the producer's own
    fast/slow partition there, and every onset of both streams is drawn once."""
    from bugarach.ui.diagnostic import RASTER_INK

    pages, _, _ = mod.measure(_folder(tmp_path, manifest=None, combined=True), ("TTX",), steps_excluded=True,
                              combined=True)
    assert ("MALE", "TTX", "combined") in pages
    spec = pages[("MALE", "TTX", "combined")]
    blocks, red = mod.build_page(spec["members"], ext=spec["ext"], manifest={}, width=600,
                                 stream="combined")
    assert red == 0                                   # no field-step marks on this page
    raster = blocks[0][1][-1]
    by_ink = {}
    for el in raster.values():
        color = el.opts.get("style").kwargs.get("color")
        if color in (RASTER_INK, mod.SLOW_INK):
            by_ink[color] = by_ink.get(color, 0) + len(el)
    # s1's fixture: three fast onsets and two slow ones, each drawn once in its own ink.
    assert by_ink == {RASTER_INK: 3, mod.SLOW_INK: 2}


def test_the_combined_page_still_says_no_field_step_scan_was_run(tmp_path):
    """Found rendering the September APV+CNQX+GZ pages (2026-10-05): the combined page's
    slow-ink key took the slot the unscanned warning lived in, so the fast and slow pages
    carried the warning and the combined page silently did not."""
    d = _folder(tmp_path, manifest=None, combined=True)
    pages, _, _ = mod.measure(d, ("TTX",), unscanned=True, combined=True)
    spec = pages[("MALE", "TTX", "combined")]
    head = mod.header_html("MALE", "TTX", spec["members"], spec["ext"], d,
                           stream="combined", unscanned=True)
    assert "slow onset" in head and "no field-step scan has been run" in head


def test_the_combined_page_carries_no_removal_line_either(tmp_path):
    d = _folder(tmp_path, manifest=None, combined=True)
    pages, _, _ = mod.measure(d, ("TTX",), steps_excluded=True, combined=True)
    spec = pages[("MALE", "TTX", "combined")]
    head = mod.header_html("MALE", "TTX", spec["members"], spec["ext"], d, stream="combined",
                           removed={("s1", "fast"): 2, ("s1", "slow"): 1})
    assert "slow onset" in head and "removed" not in head


def test_pages_and_figures_run_fast_slow_combined():
    assert sorted(["combined", "slow", "fast", "x"], key=mod.stream_key) == [
        "fast", "slow", "combined", "x"]


def test_without_combined_there_is_no_combined_page(tmp_path):
    pages, _, _ = mod.measure(_folder(tmp_path, combined=True), ("TTX",))
    assert not any(k[2] == "combined" for k in pages)


def test_a_variant_lane_takes_its_detectors_colour_and_plus_one_is_lighter():
    base = mod.LANE_COLORS["coact"]
    assert mod.lane_color("coact · floor") == base
    plus = mod.lane_color("coact · floor+1")
    assert plus != base and plus.startswith("#") and len(plus) == 7
    assert sum(int(plus[i:i + 2], 16) for i in (1, 3, 5)) > sum(
        int(base[i:i + 2], 16) for i in (1, 3, 5))                  # lighter
    assert mod.lane_color("chorus_norm · floor") == mod.LANE_COLORS["chorus_norm"]
    assert mod.lane_color("coact") == base


def test_the_floors_come_from_detect_with_floors_results(tmp_path):
    import json

    p = tmp_path / "results.json"
    p.write_text(json.dumps({"floors": {"s1": {"1|fast": {"floor": 7}, "2|fast": {"floor": 9},
                                               "2|slow": None}}}))
    got = mod.read_floors(p)
    assert got[("s1", "1", "fast")] == 7 and got[("s1", "2", "fast")] == 9
    assert got[("s1", "2", "slow")] is None


# --- ADR-0010 part 6: every call drawn, its participants and floors in the lane's hover -------

def _calls_csv(tmp_path):
    import csv

    rows = [
        # CoactDetect ran at each floor: only the run at own_floor is drawn.
        dict(slice_id="r1", stream="combined", detector="coact", variant="own_floor",
             onset_sec=10, width_sec=2, participants=12, own_floor=10, baseline_floor=8),
        dict(slice_id="r1", stream="combined", detector="coact", variant="baseline_floor",
             onset_sec=11, width_sec=2, participants=9, own_floor=10, baseline_floor=8),
        # Chorus ran once: every call is drawn, the one under the floor too.
        dict(slice_id="r1", stream="combined", detector="chorus_norm", variant="unfloored",
             onset_sec=30, width_sec=4, participants=15, own_floor=10, baseline_floor=8),
        dict(slice_id="r1", stream="combined", detector="chorus_norm", variant="unfloored",
             onset_sec=60, width_sec=4, participants=4, own_floor=10, baseline_floor=""),
    ]
    p = tmp_path / "calls.csv"
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return p


def test_call_lanes_draw_every_unfloored_call_and_one_floored_run(tmp_path):
    lanes = mod.call_lanes(_calls_csv(tmp_path))
    per = lanes[("r1", "combined")]
    on, wd, info = per["coact"]
    assert on.tolist() == [10.0] and len(info) == 1
    on, wd, info = per["chorus_norm"]
    assert on.tolist() == [30.0, 60.0], "a call under the floor is drawn, not removed"
    assert info[0] == "15 participants · own floor 10 · baseline floor 8 (co-active ROIs)"
    assert "baseline floor —" in info[1]
    assert mod.call_lanes(_calls_csv(tmp_path), "baseline_floor")[("r1", "combined")][
        "coact"][0].tolist() == [11.0]


def test_a_lane_with_hover_lines_puts_them_on_the_lane_only():
    """The number goes in the lane's hover, never on the raster: the lane's bars carry a
    `call` value per call and a hover tool; a lane without lines renders as before."""
    import holoviews as hv

    from bugarach.ui.diagnostic import lane_panel

    hv.extension("bokeh")
    with_info = lane_panel({"chorus_norm": (np.array([30.0, 60.0]), np.array([4.0, 4.0]),
                                            ["15 participants", "4 participants"])},
                           ext=(0.0, 100.0))
    plain = lane_panel({"chorus_norm": (np.array([30.0, 60.0]), np.array([4.0, 4.0]))},
                       ext=(0.0, 100.0))
    rects = [el for el in with_info if isinstance(el, hv.Rectangles)]
    assert rects and rects[0].dimension_values("call").tolist() == ["15 participants",
                                                                   "4 participants"]
    assert not [el for el in plain if isinstance(el, hv.Rectangles) and el.vdims]


def _regions(*bounds):
    from types import SimpleNamespace

    names = ("baseline", "APV+CNQX", "gabazine", "high K+")
    return SimpleNamespace(regions=[SimpleNamespace(name=n, start_sec=a, end_sec=b)
                                    for n, (a, b) in zip(names, bounds)])


def test_pairs5_windows_follow_the_raw_periods_not_the_scored_window():
    """The fireflies windows (Tony, 2026-12-01). On 20261026_455's geometry t1_last5 is
    40-45 min, the last 5 min of the whole APV+CNQX period; the scored window ends at 42."""
    sl = _regions((0, 1200), (1200, 2700), (2700, 4200), (4200, 4500))
    assert mod.pairs5_windows(sl) == [
        (900.0, 1200.0, "base_last5", 1), (1320.0, 1620.0, "t1_first5", 1),
        (2400.0, 2700.0, "t1_last5", 2), (2820.0, 3120.0, "t2_first5", 2)]


def test_pairs5_windows_are_all_four_or_none():
    """A recording that stops at the end of treatment 1 (20261020_439) is left out of
    fireflies' export, so it gets no windows rather than a first pair alone."""
    assert mod.pairs5_windows(_regions((0, 1200), (1200, 2400))) == []


def test_pairs5_strip_carries_the_window_name_for_hover():
    import holoviews as hv

    from bugarach.ui.diagnostic import region_lane_panel

    hv.extension("bokeh")
    sl = _regions((0, 1200), (1200, 2700), (2700, 4200))
    lane = region_lane_panel(sl.regions, ext=(0.0, 4200.0), analysis=[(1320, 2520)],
                             pairs=mod.pairs5_windows(sl))
    names = [v for el in lane if isinstance(el, hv.Rectangles) and el.vdims
             for v in el.dimension_values("window")]
    assert names == ["base_last5", "t1_first5", "t1_last5", "t2_first5"]


def test_each_floor_of_a_detector_gets_its_own_lane(tmp_path):
    """detect_with_floors.py lists a treatment window's calls at its own floor and at the baseline
    floor. Drawn in one lane, the two could not be told apart (pipeline dry run, 2026-12-13)."""
    from bugarach.emit import DetectedEvent, write_detections

    ev = lambda t, v: DetectedEvent(slice_id="rec_a", stream="fast", detector="count_sliding",
                                    mode="threshold", onset_sec=t, width_sec=0.5, strength=None,
                                    strength_unit=None, identity={"variant": v})
    path = write_detections([ev(10.0, "own_floor"), ev(20.0, "own_floor"),
                             ev(20.0, "baseline_floor"), ev(30.0, "unfloored")],
                            tmp_path / "detections.csv")
    lanes = mod.detector_lanes(path)[("rec_a", "fast")]
    assert set(lanes) == {"count_sliding · own_floor", "count_sliding · baseline_floor",
                          "count_sliding"}
    assert list(lanes["count_sliding · own_floor"][0]) == [10.0, 20.0]
    assert list(lanes["count_sliding · baseline_floor"][0]) == [20.0]
    assert list(lanes["count_sliding"][0]) == [30.0]              # ran once: its own lane


def test_the_baseline_floor_lane_is_drawn_lighter_than_the_own_floor_lane():
    own = mod.lane_color("coact · own_floor")
    base = mod.lane_color("coact · baseline_floor")
    assert own == mod.LANE_COLORS["coact"]
    assert sum(int(base[i:i + 2], 16) for i in (1, 3, 5)) > sum(
        int(own[i:i + 2], 16) for i in (1, 3, 5))


def test_with_more_than_one_null_each_floor_under_each_null_gets_its_own_lane(tmp_path):
    """ADR 2026-12-13-c4e1: rigid20, rigid5 and jitter5 are shown side by side for directed review.
    An unfloored call is written once per null and drawn once."""
    from bugarach.emit import DetectedEvent, write_detections

    def ev(t, v, n):
        return DetectedEvent(slice_id="rec_a", stream="fast", detector="count_sliding",
                             mode="threshold", onset_sec=t, width_sec=0.5, strength=None,
                             strength_unit=None, identity={"variant": v, "floor_null": n})
    evs = [ev(10.0, "own_floor", "rigid20"), ev(12.0, "own_floor", "jitter5"),
           ev(20.0, "baseline_floor", "jitter5"),
           ev(30.0, "unfloored", "rigid20"), ev(30.0, "unfloored", "jitter5")]
    lanes = mod.detector_lanes(write_detections(evs, tmp_path / "detections.csv"))[
        ("rec_a", "fast")]
    assert set(lanes) == {"count_sliding · own_floor · rigid20",
                          "count_sliding · own_floor · jitter5",
                          "count_sliding · baseline_floor · jitter5", "count_sliding"}
    assert list(lanes["count_sliding"][0]) == [30.0]
    assert mod.lane_color("count_sliding · baseline_floor · jitter5") == mod.lane_color(
        "count_sliding · baseline_floor")
    assert mod.lane_color("count_sliding · own_floor · jitter5") == mod.lane_color(
        "count_sliding · own_floor")


def test_one_null_keeps_the_lane_names_they_had(tmp_path):
    from bugarach.emit import DetectedEvent, write_detections

    ev = DetectedEvent(slice_id="rec_a", stream="fast", detector="count_sliding", mode="threshold",
                       onset_sec=1.0, width_sec=0.5, strength=None, strength_unit=None,
                       identity={"variant": "own_floor", "floor_null": "rigid20"})
    lanes = mod.detector_lanes(write_detections([ev], tmp_path / "detections.csv"))
    assert set(lanes[("rec_a", "fast")]) == {"count_sliding · own_floor"}


def test_the_floor_header_lists_each_null_when_there_are_several(tmp_path):
    import json as _json

    rec = {"nulls": ["rigid20", "jitter5"],
           "floors": {"rigid20": {"r1": {"1|fast": {"floor": 6}}},
                      "jitter5": {"r1": {"1|fast": {"floor": 9}}}}}
    p = tmp_path / "results.json"
    p.write_text(_json.dumps(rec))
    assert mod.read_floors(p) == {("r1", "1", "fast"): "rigid20 6 / jitter5 9"}


def test_all_stream_lanes_puts_every_streams_calls_on_every_page():
    # Tony, 2026-12-23: the two-ink raster with each design's calls on fast, slow and combined
    a, b = np.array([1.0]), np.array([2.0])
    lanes = {("s1", "fast"): {"A": (a,), "B": (b,)}, ("s1", "combined"): {"A": (b,)},
             ("s1", "slow"): {"B": (a,)}}
    out = mod.all_stream_lanes(lanes)
    want = ["A · fast", "A · combined", "B · fast", "B · slow"]
    for st in ("fast", "slow", "combined"):
        assert list(out[("s1", st)]) == want            # grouped by detector, streams in order
    assert mod.lane_color("B · slow") == mod.STREAM_LANE_INK["slow"]

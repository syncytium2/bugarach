"""tools/make_lit_lineage.py: the narrative chart of a method's lineage."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import make_lit_lineage as mll  # noqa: E402


def seed():
    return mll.load(None, None)


def test_no_thread_passes_between_a_papers_threads():
    L = mll.build(*seed())
    for e in L["events"]:
        inside = [t for t in L["threads"]
                  if (y := L["y_at"](t, e["x"])) is not None and e["ymin"] - 1e-6 <= y <= e["ymax"] + 1e-6]
        assert sorted(inside) == sorted(e["group"]), e["paper"]["id"]


def test_our_work_is_not_where_the_threads_meet():
    """Our nodes are drawn apart, below the threads, and join only the threads they cite."""
    papers, edges, spec = seed()
    L = mll.build(papers, edges, spec)
    band_bottom = max(y for t in L["threads"] for _, y in L["pts"][t])
    assert all(n["y"] > band_bottom for n in L["ours"])
    want = {(n["id"], lk["thread"]) for n in spec["ours"]["nodes"] for lk in n["links"]}
    assert {(lk["node"], lk["thread"]) for lk in L["links"]} == want
    conn = {lk["thread"] for lk in L["links"] if lk["node"] == "connectivity"}
    assert conn == {"sttc"}


def test_a_link_first_made_on_the_identified_day_is_marked_so():
    papers, edges, spec = seed()
    L = mll.build(papers, edges, spec)
    for lk in L["links"]:
        assert (lk["kind"] == "identified") == (lk["since"] >= spec["ours"]["identified"]), lk


def test_one_screen_wide_and_x_never_goes_backwards():
    L = mll.build(*seed(), width=1400)
    xs = [e["x"] for e in L["events"]]
    assert xs == sorted(xs)
    assert max(xs) <= L["x_end"] <= 1400
    for e in L["events"]:
        if e.get("label"):
            assert 0 <= e["label"]["x"] <= 1400


def test_labels_in_one_row_never_overlap():
    L = mll.build(*seed())
    rows = {}
    for e in L["events"]:
        lab = e.get("label")
        if lab:
            w = mll.CHAR_PX * len(lab["text"]) + 4
            rows.setdefault(lab["row"], []).append((lab["x"] - w / 2, lab["x"] + w / 2))
    for spans in rows.values():
        spans.sort()
        for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
            assert a1 <= b0, (a0, a1, b0, b1)


def test_page_has_figure_number_legend_and_held_marks(tmp_path):
    assert mll.main(["--out", str(tmp_path), "--date", "20261216"]) == 0
    page = (tmp_path / "explainer_lit-lineage_20261216.html").read_text(encoding="utf-8")
    assert "<b>Figure 1." in page
    assert 'class="node not-held' in page and 'class="node held' in page
    assert "link identified 2026-12-16" in page
    for abbr in ("JPSTH", "STTC", "KNDy"):
        assert f"({abbr})" in page or f"({abbr}:" in page, abbr


def test_any_graph_folder_renders(tmp_path):
    g = tmp_path / "graph"
    g.mkdir()
    (g / "papers.json").write_text(json.dumps([
        {"id": "a", "title": "A", "first_author": "Ay", "year": 1990, "held": True, "shelf": "", "threads": ["x"]},
        {"id": "b", "title": "B", "first_author": "Bee", "year": 2000, "held": False, "shelf": "", "threads": ["x", "y"]},
        {"id": "c", "title": "C", "first_author": "Cee", "year": 2001, "held": True, "shelf": "", "threads": []},
    ]))
    (g / "edges.json").write_text(json.dumps([["b", "a"]]))
    L = mll.build(*mll.load(g, None))
    assert L["threads"] == ["x", "y"]
    assert [p["id"] for p in L["off"]] == ["c"]
    assert L["cites"] == {"b": ["a"]}


def test_a_long_empty_run_is_cut_from_the_axis():
    papers = [{"id": "a", "first_author": "A", "year": 1950, "held": True, "threads": ["x"]},
              {"id": "b", "first_author": "B", "year": 2000, "held": True, "threads": ["x"]}]
    L = mll.build(papers, [], {})
    assert len(L["breaks"]) == 1 and L["breaks"][0][2:] == (1951, 1999)


def test_an_unrooted_thread_starts_at_the_left_edge():
    spec = {"threads": [{"id": "x"}, {"id": "u", "origin": "not established"}],
            "ours": {"nodes": [{"id": "d", "label": "D", "year": 2026, "links": [{"thread": "u"}]}]}}
    papers = [{"id": "a", "first_author": "A", "year": 2000, "held": True, "threads": ["x"]}]
    L = mll.build(papers, [], spec)
    assert "u" in L["threads"] and L["pts"]["u"][0][0] == mll.MARGIN_L
    assert [lk["paper"] for lk in L["links"]] == [None]


def test_curated_threads_replace_the_graphs_and_missing_papers_are_added():
    graph = [{"id": "https://doi.org/10.1/abc", "first_author": "A. Perkel", "year": 1967,
              "held": True, "threads": ["other"]},
             {"id": "https://doi.org/10.1/xyz", "first_author": "B. Wong", "year": 1993,
              "held": False, "threads": ["sttc"]}]
    curated = [{"id": "p", "first_author": "Perkel", "year": 1967, "threads": ["spike-correlogram"]},
               {"id": "w", "doi": "10.1/XYZ", "first_author": "Wong", "year": 1993, "threads": ["normalised-index"]},
               {"id": "h", "first_author": "Han", "year": 2023, "held": True, "threads": ["kndy-coincidence"]}]
    out, report = mll.overlay(graph, curated)
    assert out[0]["threads"] == ["spike-correlogram"] and out[0]["held"] is True
    assert out[0]["curated_id"] == "p"
    assert out[1]["threads"] == ["normalised-index"]
    assert out[2]["id"] == "h" and out[2]["added_from"] == "curated"
    assert report == []
    assert [p["id"] for p in mll.select(out, [], only_assigned=True)] == [
        "https://doi.org/10.1/abc", "https://doi.org/10.1/xyz", "h"]


def test_a_rule_adds_its_thread_and_can_force_a_paper_in():
    spec = {"threads": [{"id": "x"}, {"id": "mea", "keep": True,
                                      "match": {"authors": ["Ciba"], "since": 2015}}]}
    papers = [{"id": "1", "first_author": "M. Ciba", "year": 2017, "held": False, "threads": []},
              {"id": "2", "first_author": "M. Ciba", "year": 2010, "held": False, "threads": []}]
    keep = mll.apply_rules(papers, spec)
    assert papers[0]["threads"] == ["mea"] and papers[1]["threads"] == []
    assert keep == {"1"}
    assert [p["id"] for p in mll.select(papers, [], min_held_citers=2, keep=keep)] == ["1"]


def test_a_curated_doi_the_graph_lacks_is_added_not_matched_by_name():
    """CICADA's Zenodo record must not take the graph's other Denis 2020."""
    graph = [{"id": "https://doi.org/10.1/deepcinac", "first_author": "J. Denis", "year": 2020,
              "held": False, "threads": ["other"]}]
    curated = [{"id": "denis2020", "doi": "10.5281/zenodo.1", "first_author": "Denis", "year": 2020,
                "threads": ["coincidence"]},
               {"id": "qq", "doi": "10.1/DEEPCINAC", "first_author": "Quian Quiroga", "short": "Quian Quiroga",
                "year": 2020, "threads": ["spike-synch"]}]
    out, _ = mll.overlay(graph, curated)
    assert out[0]["curated_id"] == "qq" and mll.short(out[0]) == "Quian Quiroga"
    assert out[1]["id"] == "denis2020" and out[1]["added_from"] == "curated"


DETECTORS = Path(__file__).resolve().parents[1] / "tools" / "lit_lineage_detectors"


def test_detector_chart_joins_each_detector_to_its_components(tmp_path):
    """Every link of the detector chart is drawn, from a paper that sits on that thread."""
    spec = json.loads((DETECTORS / "threads.json").read_text(encoding="utf-8"))
    curated = mll.canonical(json.loads((DETECTORS / "papers.json").read_text(encoding="utf-8")), spec)
    papers, _ = mll.overlay([], curated)
    L = mll.build(mll.select(papers, [], only_assigned=True), [], spec)
    want = [(n["id"], lk["thread"], lk.get("paper")) for n in spec["ours"]["nodes"] for lk in n["links"]]
    assert [(lk["node"], lk["thread"], lk["paper"]) for lk in L["links"]] == want
    group = {e["paper"]["id"]: e["group"] for e in L["events"]}
    for lk in L["links"]:
        assert lk["paper"] is None or lk["thread"] in group[lk["paper"]], lk
        assert (lk["paper"] is None) == (lk["kind"] == "uncited"), lk
    assert {lk["kind"] for lk in L["links"] if lk["node"] == "locust" and lk["paper"]} == {"port"}
    html_ = mll.page(L, "", spec["title"], spec["reading"])
    assert "port of the published code" in html_ and "uses it, no paper cited" in html_
    for abbr in ("CFAR", "SCE", "ROI", "CICADA", "KNDy"):
        assert f"{abbr}," in html_ or f"({abbr})" in html_, abbr


def test_more_threads_than_colours_refuses():
    papers = [{"id": str(k), "title": "", "first_author": "A", "year": 2000 + k, "held": True,
               "shelf": "", "threads": [f"t{k}"]} for k in range(9)]
    with pytest.raises(SystemExit):
        mll.page(mll.build(papers, [], {}), "", "t", "")

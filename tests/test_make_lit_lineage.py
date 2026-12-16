"""tools/make_lit_lineage.py: the narrative chart of the method's lineage."""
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
    for i, e in enumerate(L["events"]):
        inside = [t for t in L["threads"]
                  for j, y in L["ys"][t] if j == i and e["ymin"] - 1e-6 <= y <= e["ymax"] + 1e-6]
        assert sorted(inside) == sorted(e["group"]), e["paper"]["id"]


def test_only_threads_that_join_pass_through_the_terminus():
    papers, edges, spec = seed()
    L = mll.build(papers, edges, spec)
    term = L["events"][-1]
    assert term.get("terminus")
    apart = {t["id"] for t in spec["threads"] if t.get("terminus") is False}
    assert "kndy-coincidence" in apart
    assert set(term["group"]) == set(L["threads"]) - apart
    # KNDy is still going in the final year: it runs past the terminus, outside the node
    y_kndy = dict(L["ys"]["kndy-coincidence"])[len(L["events"]) - 1]
    assert not term["ymin"] <= y_kndy <= term["ymax"]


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
    assert out[1]["threads"] == ["normalised-index"]
    assert out[2]["id"] == "h" and out[2]["added_from"] == "curated"
    assert report == []


def test_a_rule_adds_its_thread_and_can_force_a_paper_in():
    spec = {"threads": [{"id": "x"}, {"id": "mea", "keep": True,
                                      "match": {"authors": ["Ciba"], "since": 2015}}]}
    papers = [{"id": "1", "first_author": "M. Ciba", "year": 2017, "held": False, "threads": []},
              {"id": "2", "first_author": "M. Ciba", "year": 2010, "held": False, "threads": []}]
    keep = mll.apply_rules(papers, spec)
    assert papers[0]["threads"] == ["mea"] and papers[1]["threads"] == []
    assert keep == {"1"}
    assert [p["id"] for p in mll.select(papers, [], min_held_citers=2, keep=keep)] == ["1"]


def test_x_never_goes_backwards():
    xs = [e["x"] for e in mll.build(*seed())["events"]]
    assert xs == sorted(xs)


def test_page_has_figure_number_legend_and_held_marks(tmp_path):
    assert mll.main(["--out", str(tmp_path), "--date", "20261216"]) == 0
    page = (tmp_path / "explainer_lit-lineage_20261216.html").read_text(encoding="utf-8")
    assert "<b>Figure 1." in page
    assert 'class="node not-held' in page and 'class="node held' in page
    for abbr in ("JPSTH", "STTC", "HWHM", "KNDy"):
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


def test_more_threads_than_colours_refuses():
    papers = [{"id": str(k), "title": "", "first_author": "A", "year": 2000 + k, "held": True,
               "shelf": "", "threads": [f"t{k}"]} for k in range(9)]
    with pytest.raises(SystemExit):
        mll.page(mll.build(papers, [], {}), "")

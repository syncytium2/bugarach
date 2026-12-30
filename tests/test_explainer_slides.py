"""The explainer pages: the page rules hold (10 pt, Arial, nothing colliding, page width), every
deck figure has a legend, and the SVG is embedded where PowerPoint looks for it."""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")
pptx = pytest.importorskip("pptx")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import make_explainer_slides as mes  # noqa: E402
import page_style as ps  # noqa: E402


def small_figure(label_pt=10.0, family="Arial", width=ps.PAGE_W):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ps.setup()
    fig, (a, b) = plt.subplots(1, 2, figsize=(width, 2.5), layout="constrained")
    a.plot([0, 1], [0, 1])
    a.set_ylabel("events per min", fontsize=label_pt, fontfamily=family)
    b.plot([0, 1], [1, 0])
    b.set_xlabel("lag (s)")
    return fig


def test_a_page_figure_that_follows_the_rules_passes():
    assert ps.check(small_figure()) == []


def test_small_type_is_caught():
    assert any("8.0 pt" in p for p in ps.check(small_figure(label_pt=8)))


def test_another_font_is_caught():
    assert any("is in" in p for p in ps.check(small_figure(family="Times New Roman")))


def test_wider_than_the_page_is_caught():
    assert any("wide" in p for p in ps.check(small_figure(width=8)))


def test_colliding_text_is_caught():
    fig = small_figure()
    ax = fig.axes[0]
    ax.text(0.5, 0.5, "here", transform=ax.transAxes)
    ax.text(0.5, 0.5, "there", transform=ax.transAxes)
    assert any("overlaps" in p for p in ps.check(fig))


def test_every_deck_figure_has_a_legend_with_a_title():
    legends = mes.read_legends()
    for script in mes.FIGURES:
        if script in legends:
            assert legends[script]["title"].startswith("Figure ")
            assert legends[script]["panels"]
    assert "make_measures_explainer" in legends


def test_the_svg_is_embedded_as_powerpoint_embeds_it(tmp_path):
    from pptx import Presentation
    from pptx.util import Inches

    fig = small_figure()
    mes.save_page(fig, tmp_path / "f.svg", tmp_path / "f.png")
    assert "<text" in (tmp_path / "f.svg").read_text(encoding="utf-8")   # text stays text
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    mes.add_svg_picture(slide, tmp_path / "f.svg", tmp_path / "f.png",
                        Inches(1), Inches(1), Inches(4), Inches(2))
    prs.save(tmp_path / "d.pptx")
    with zipfile.ZipFile(tmp_path / "d.pptx") as z:
        names = z.namelist()
        types = z.read("[Content_Types].xml").decode()
        slide_xml = z.read("ppt/slides/slide1.xml").decode()
    assert any(n.endswith(".svg") for n in names)
    assert "image/svg+xml" in types
    assert mes.SVG_EXT_URI in slide_xml and "svgBlip" in slide_xml


def test_a_figure_that_breaks_the_rules_does_not_reach_a_slide(tmp_path):
    with pytest.raises(SystemExit, match="page rules"):
        mes.save_page(small_figure(label_pt=8), tmp_path / "f.svg", tmp_path / "f.png")


def test_the_deck_does_not_carry_the_templates_2013_properties():
    import datetime as dt

    from pptx import Presentation

    prs = Presentation()
    assert prs.core_properties.created.year == 2013          # what the template brings
    mes.stamp_properties(prs, "A deck", "some_export")
    p = prs.core_properties
    assert p.created.date() >= dt.date(2026, 12, 8) and p.modified == p.created
    assert p.last_modified_by == p.author == "tools/make_explainer_slides.py"
    assert p.title == "A deck"


def test_a_panel_is_cut_out_alone_at_print_size(tmp_path):
    fig = small_figure()
    a, b = fig.axes
    ps.tag("A", a)
    ps.tag("B", b)
    assert list(ps.panels(fig)) == ["A", "B"]
    fig.canvas.draw()
    where = a.get_position().bounds
    w, h = ps.save_panel(fig, ps.panels(fig)["A"], (tmp_path / "a.svg", tmp_path / "a.png"))
    svg = (tmp_path / "a.svg").read_text(encoding="utf-8")
    assert "events per min" in svg and "lag (s)" not in svg     # A's label, not B's
    assert 0 < w < ps.PAGE_W * 0.7 and 0 < h <= 2.5
    assert b.get_visible()                                       # the figure is left as it was
    assert a.get_position().bounds == pytest.approx(where, abs=1e-9)  # and A was cut where it sits


def test_a_lead_line_is_read_and_printed_before_the_panels(tmp_path):
    from pptx import Presentation

    f = tmp_path / "l.md"
    f.write_text("## s\n\nTitle: Figure 9. X.\nLead: Across all.\nA: One.\nNote: N.\n",
                 encoding="utf-8")
    leg = mes.read_legends(f)["s"]
    assert leg["lead"] == ["Across all."] and leg["panels"] == [("A", "One.")]
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    mes.add_notes(slide, leg, ["Drafts."])
    text = slide.notes_slide.notes_text_frame.text
    assert text.index("Across all.") < text.index("(A) One.") < text.index("N.") < text.index(
        "Drafts.")


def test_an_insets_labels_inside_its_own_panel_are_not_a_collision():
    fig = small_figure()
    inset = fig.axes[0].inset_axes([0.55, 0.1, 0.4, 0.4])
    inset.set_xticks([0, 1], ["lo", "hi"])
    assert ps.check(fig) == []


def test_the_parameters_slide_names_four_and_lands_in_a_deck_powerpoint_has_saved(tmp_path):
    """Tony, 2026-12-08: the slide naming the four parameters comes first. It is added to his
    edited deck, whose notes master PowerPoint saved without placeholders."""
    from pptx import Presentation
    from pptx.util import Pt

    # four measures plus shared rate change ("drift" until 2026-12-10), as Tony's title says
    assert len(mes.PARAMS_ROWS) == 5 and mes.PARAMS_ROWS[4][0].startswith("5. Shared rate change")
    prs = Presentation()
    blank = prs.slide_layouts[6]
    prs.slides.add_slide(blank).notes_slide.notes_text_frame.text = "a figure's notes"
    for sp in list(prs.notes_master.placeholders):       # as PowerPoint left Tony's deck
        sp._element.getparent().remove(sp._element)
    slide = mes.add_parameters_slide(prs, blank, ("extra line",))
    assert slide.notes_slide.notes_text_frame.text.startswith(mes.PARAMS_TITLE)
    assert "extra line" in slide.notes_slide.notes_text_frame.text
    table = next(s for s in slide.shapes if s.has_table).table
    runs = [r for row in table.rows for c in row.cells for p in c.text_frame.paragraphs
            for r in p.runs] + [r for s in slide.shapes if s.has_text_frame
                                for p in s.text_frame.paragraphs for r in p.runs]
    assert runs and all(r.font.size >= Pt(ps.MIN_PT) and r.font.name == ps.FONT for r in runs)


def test_the_deck_runs_in_the_order_the_bridge_reads():
    """2026-12-11, the lab revision: Figure 0, 2, 3, 4, the parameters, 5, then 6 with its tables,
    the order a lab reader put the 2026-12-09 draft in to follow the bridge deck (Tony's
    2026-12-09 order put Figure 2 first)."""
    legends = mes.read_legends()
    order = [mes.figure_number(legends[s]) if s != mes.PARAMETERS else s for s in mes.FIGURES]
    assert order == ["Figure 0", "Figure 2", "Figure 3", "Figure 4", mes.PARAMETERS,
                     "Figure 5", "Figure 6"]


def test_a_row_slide_carries_only_its_own_lines():
    leg = mes.read_legends()["make_measures_explainer"]
    (head, text), = mes.row_caption(leg, 2, ("B", "C"))
    assert head == "Figure 0, row 2."
    assert text.startswith("(B) ") and "(C) " in text and "(A) " not in text
    assert leg["lead"][0] not in text and leg["title"] not in text


def test_a_whole_figure_is_captioned_on_its_face():
    for script, leg in mes.read_legends().items():
        (head, text), = mes.whole_caption(leg)
        assert head.startswith("Figure ") and text == " ".join(leg["lead"]) and text


def test_key_colors_are_set_in_their_color():
    from pptx import Presentation

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    tf = mes.text_box(slide, 0, 0, 100, 100)
    mes._run(tf.paragraphs[0], "the orange line over the gray one")
    runs = {r.text: r for r in tf.paragraphs[0].runs}
    assert str(runs["orange"].font.color.rgb) == "E07B00"
    assert "gray" in runs and runs["the "].font.color.type is None

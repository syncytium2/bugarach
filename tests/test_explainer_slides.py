"""tools/make_explainer_slides.py: rows found from the grid, text kept as text, SVG where
PowerPoint looks for it. The five figure scripts themselves are not run here (three read data)."""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")
pptx = pytest.importorskip("pptx")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import make_explainer_slides as mes  # noqa: E402


def two_row_figure():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec

    fig = plt.figure(figsize=(8, 6))
    gs = GridSpec(2, 1, figure=fig)
    top = GridSpecFromSubplotSpec(2, 2, gs[0])            # a nested grid is still one row
    a, b, c = fig.add_subplot(top[0, 0]), fig.add_subplot(top[1, 0]), fig.add_subplot(top[:, 1])
    d = fig.add_subplot(gs[1])
    d.secondary_yaxis("right")                            # a child axes, drawn with its parent
    for ax, word in ((a, "alpha"), (b, "beta"), (c, "gamma"), (d, "delta")):
        ax.plot([0, 1], [0, 1])
        ax.set_ylabel(word)
    return fig, [a, b, c], [d]


def test_rows_follow_the_top_level_grid():
    fig, first, second = two_row_figure()
    rows = mes.rows_of(fig)
    assert [set(r) for r in rows] == [set(first), set(second)]


def test_a_row_is_saved_alone_with_its_text_as_text(tmp_path):
    import matplotlib

    matplotlib.rcParams["svg.fonttype"] = "none"
    fig, first, second = two_row_figure()
    w, h = mes.save_row(fig, second, tmp_path / "r.svg", tmp_path / "r.png")
    svg = (tmp_path / "r.svg").read_text(encoding="utf-8")
    assert "delta" in svg and "<text" in svg              # a label PowerPoint can edit
    assert "alpha" not in svg                             # the other row is not in the file
    assert all(a.get_visible() for a in first)            # and is shown again afterwards
    assert 0 < h < 6 and 0 < w <= 8.5


def test_the_svg_is_embedded_as_powerpoint_embeds_it(tmp_path):
    from pptx import Presentation
    from pptx.util import Inches

    fig, _, second = two_row_figure()
    mes.save_row(fig, second, tmp_path / "r.svg", tmp_path / "r.png")
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    mes.add_svg_picture(slide, tmp_path / "r.svg", tmp_path / "r.png",
                        Inches(1), Inches(1), Inches(4), Inches(2))
    prs.save(tmp_path / "d.pptx")
    with zipfile.ZipFile(tmp_path / "d.pptx") as z:
        names = z.namelist()
        types = z.read("[Content_Types].xml").decode()
        slide_xml = z.read("ppt/slides/slide1.xml").decode()
    assert any(n.endswith(".svg") for n in names)
    assert "image/svg+xml" in types
    assert mes.SVG_EXT_URI in slide_xml and "svgBlip" in slide_xml


def test_a_shared_x_axis_is_labelled_on_every_row_and_restored(tmp_path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    matplotlib.rcParams["svg.fonttype"] = "none"
    fig, axes = plt.subplots(2, 1, sharex="col")
    axes[1].set_xlabel("lag in seconds")
    mes.save_row(fig, [axes[0]], tmp_path / "r.svg", tmp_path / "r.png")
    assert "lag in seconds" in (tmp_path / "r.svg").read_text(encoding="utf-8")
    assert axes[0].get_xlabel() == ""                     # the page figure is left as it was
    assert not any(t.get_visible() for t in axes[0].get_xticklabels())

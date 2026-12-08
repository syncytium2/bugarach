#!/usr/bin/env python3
"""The five explainer figures as a PowerPoint deck whose drawings can be edited.

    python tools/make_explainer_slides.py [--out DIR] [--only NAME ...]

Tony, 2026-12-08: *"we'll need to remake the five figures into editable powerpoint slides"*, by
route 1: matplotlib to SVG to PowerPoint shapes. The figure scripts are **run, not copied**, so
the slides cannot drift from them. Each script's ``main(["--out", <scratch>])`` draws its figure
as it always does; while it runs, ``Figure.savefig`` is wrapped so the finished figure is kept as
well as saved. The PNGs it writes go to a scratch folder and are thrown away.

**One slide per row of panels.** Rows are the figure's top-level grid rows (``GridSpec`` or
``plt.subplots``), found from each axes' subplot spec, so no script needs to name its panels. A
row is saved alone by hiding every other row's axes and cropping to what is left. Figure 0 is
13 x 19 in; a row of it fits a slide at about its drawn size, where the whole figure would be
shrunk to 3-point text.

**Editable.** Each row goes in as an SVG with its text kept as text (``svg.fonttype = none``, in
Arial so PowerPoint has the font) and a PNG fallback, the way PowerPoint stores an inserted SVG.
The pictures are left for PowerPoint to convert: select one and choose *Convert to Shape*
(right-click, or Graphics Format), and its lines, marks and labels become shapes and text boxes.
That step was scripted first, and it is not: PowerPoint's ``Ungroup`` refuses an SVG through
COM, and its Convert to Shape command, run the same way, stalled on a dialog with nobody to
answer it (2026-12-08). One click per slide is cheaper than a deck that hangs.

**Data.** Three of the five read the default dataset (``dataset.default()``): the participation
position grid's grey points, the real participation grid and the ground-truth twins. The deck
therefore holds real data and goes to the darkroom only, never the repo. The dataset is printed
and written on the first slide.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import importlib
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

# (module, figure name for the slide title). Deck order: the measures first, as ADR
# 2026-12-04-fe4f asks for Figure 0 before the twins.
FIGURES = (
    ("make_measures_explainer", "How the measures are made"),
    ("make_lag_explainer", "The lag plot and the background"),
    ("make_participation_grid", "Participation against background, simulated grid"),
    ("make_participation_grid_real", "Participation against background, real recordings"),
    ("make_ground_truth_twins", "Real recordings beside their simulated twins"),
)

SLIDE_W, SLIDE_H = 13.333, 7.5        # inches, 16:9
MARGIN, TITLE_H = 0.3, 0.55
SVG_EXT_URI = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
SVG_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"


@contextlib.contextmanager
def keep_figures(kept: list):
    """Run a figure script; keep every figure it saves (the script still saves and closes it)."""
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib.figure import Figure

    original = Figure.savefig

    def savefig(self, *a, **k):
        if self not in kept:
            kept.append(self)
        return original(self, *a, **k)

    Figure.savefig = savefig
    try:
        yield
    finally:
        Figure.savefig = original


def rows_of(fig) -> list[list]:
    """The figure's axes, grouped by the top-level grid row they start in, top to bottom.

    Axes with no subplot spec (insets, secondary axes) are children of another axes and are drawn
    with it, so they are not listed here."""
    groups: dict[tuple, list] = {}
    for ax in fig.axes:
        spec = ax.get_subplotspec()
        if spec is None:
            continue
        top = spec.get_topmost_subplotspec()
        key = (id(top.get_gridspec()), top.rowspan.start)
        groups.setdefault(key, []).append(ax)
    # several top-level grids (rare) are ordered by where they sit on the page
    def height(axes):
        return -max(a.get_position().y1 for a in axes)
    return sorted(groups.values(), key=height)


def save_row(fig, row: list, svg: Path, png: Path, pad: float = 0.12) -> tuple[float, float]:
    """Save one row of panels alone, as SVG (text as text) and PNG; return its size in inches."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.transforms import Bbox

    if not hasattr(fig.canvas, "get_renderer"):   # the script closed it: give it a canvas again
        FigureCanvasAgg(fig)
    hidden = [a for a in fig.axes if a not in row and a.get_visible()]
    loose = [t for t in fig.texts + fig.legends + fig.patches + fig.lines if t.get_visible()]
    for a in hidden + loose:
        a.set_visible(False)
    # A column that shares its x axis labels only its bottom panel. Split into rows, every row
    # needs its own: show the ticks and borrow the column's axis title for this save.
    relabelled = []
    for a in row:
        others = [s for s in a.get_shared_x_axes().get_siblings(a) if s is not a]
        if a.xaxis.get_label_text() or not others or any(s in row for s in others):
            continue                      # labelled, unshared, or labelled by a panel below it
        titled = [s for s in a.get_shared_x_axes().get_siblings(a) if s.xaxis.get_label_text()]
        hid_ticks = not any(t.get_visible() for t in a.get_xticklabels())
        if titled or hid_ticks:
            relabelled.append((a, hid_ticks))
            a.tick_params(labelbottom=True)
            if titled:
                a.set_xlabel(titled[0].xaxis.get_label_text())
    try:
        r = fig.canvas.get_renderer()
        box = Bbox.union([a.get_tightbbox(r) for a in row]).transformed(
            fig.dpi_scale_trans.inverted()).padded(pad)
        fig.savefig(svg, format="svg", bbox_inches=box)
        fig.savefig(png, format="png", dpi=200, bbox_inches=box)
    finally:
        for a in hidden + loose:
            a.set_visible(True)
        for a, hid_ticks in relabelled:
            a.set_xlabel("")
            if hid_ticks:
                a.tick_params(labelbottom=False)
    return box.width, box.height


def add_svg_picture(slide, svg: Path, png: Path, left, top, width, height):
    """A picture holding an SVG with its PNG fallback, as PowerPoint stores an inserted SVG."""
    from lxml import etree
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.opc.package import Part
    from pptx.opc.packuri import PackURI

    pic = slide.shapes.add_picture(str(png), left, top, width, height)
    package = slide.part.package
    n = sum(1 for p in package.iter_parts() if str(p.partname).endswith(".svg")) + 1
    part = Part(PackURI(f"/ppt/media/vector{n}.svg"), "image/svg+xml", package, svg.read_bytes())
    rid = slide.part.relate_to(part, RT.IMAGE)
    blip = pic._element.xpath(".//a:blip")[0]
    a = blip.nsmap.get("a") or "http://schemas.openxmlformats.org/drawingml/2006/main"
    r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    ext_lst = etree.SubElement(blip, f"{{{a}}}extLst")
    ext = etree.SubElement(ext_lst, f"{{{a}}}ext", uri=SVG_EXT_URI)
    etree.SubElement(ext, f"{{{SVG_NS}}}svgBlip", nsmap={"asvg": SVG_NS}).set(f"{{{r}}}embed", rid)
    return pic


def text_box(slide, text, left, top, width, height, size, bold=False):
    from pptx.util import Pt

    tf = slide.shapes.add_textbox(left, top, width, height).text_frame
    tf.word_wrap = True
    run = tf.paragraphs[0].add_run()
    run.text = text
    run.font.size, run.font.bold, run.font.name = Pt(size), bold, "Arial"


def build(out: Path, only=None) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    from pptx import Presentation
    from pptx.util import Inches

    from bugarach import dataset
    from naming import artifact_name

    matplotlib.rcParams.update({"svg.fonttype": "none", "font.family": "Arial"})
    stamp = dataset.stamp()
    print(f"dataset: {stamp['name']}", file=sys.stderr)

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SLIDE_W), Inches(SLIDE_H)
    blank = prs.slide_layouts[6]
    first = prs.slides.add_slide(blank)
    text_box(first, "Five explainer figures, one slide per row of panels", Inches(0.8),
             Inches(2.6), Inches(11.5), Inches(1), 28, bold=True)
    text_box(first, f"Drawn {dt.date.today().isoformat()} by tools/make_explainer_slides.py from "
             f"the figure scripts. Real-data panels: dataset {stamp['name']}. Not for public "
             f"release.", Inches(0.8), Inches(3.7), Inches(11.5), Inches(1.2), 14)

    figures = [f for f in FIGURES if not only or f[0] in only or f[1] in only]
    with tempfile.TemporaryDirectory() as scratch:
        scratch = Path(scratch)
        for number, (module, name) in enumerate(figures, 1):
            print(f"Figure {number}. {name} ({module})", file=sys.stderr)
            mod = importlib.import_module(module)
            kept: list = []
            with keep_figures(kept):
                (scratch / module).mkdir()
                mod.main(["--out", str(scratch / module)])
            fig = kept[-1]
            rows = rows_of(fig)
            for i, row in enumerate(rows, 1):
                svg, png = scratch / f"{module}_{i}.svg", scratch / f"{module}_{i}.png"
                w, h = save_row(fig, row, svg, png)
                s = min((SLIDE_W - 2 * MARGIN) / w, (SLIDE_H - TITLE_H - 2 * MARGIN) / h)
                slide = prs.slides.add_slide(blank)
                text_box(slide, f"Figure {number}. {name} (row {i} of {len(rows)})",
                         Inches(MARGIN), Inches(0.1), Inches(SLIDE_W - 2 * MARGIN),
                         Inches(TITLE_H), 16, bold=True)
                add_svg_picture(slide, svg, png,
                                Inches((SLIDE_W - w * s) / 2),
                                Inches(TITLE_H + (SLIDE_H - TITLE_H - h * s) / 2),
                                Inches(w * s), Inches(h * s))
            print(f"  {len(rows)} slides", file=sys.stderr)

    out.mkdir(parents=True, exist_ok=True)
    path = out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="pptx",
                                     topic="five-explainer-figures-as-slides",
                                     date=dt.date.today().strftime("%Y%m%d"))
    prs.save(path)
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="directory (default: the darkroom folder)")
    ap.add_argument("--only", nargs="+", help="module or figure names to include")
    args = ap.parse_args(argv)
    if args.out is None:
        from bugarach import paths
        args.out = paths.darkroom() / "2026-12-01-lag-explainer"
    path = build(args.out, args.only)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

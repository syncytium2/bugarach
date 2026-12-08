#!/usr/bin/env python3
"""The five explainer figures as PowerPoint pages: each figure at journal page width, its legend
under it, every drawing editable.

    python tools/make_explainer_slides.py [--out DIR] [--only NAME ...]

Tony, 2026-12-08: *"we'll need to remake the five figures into editable powerpoint slides"*, then
*"add [the legends] to each slide at the bottom ... These slides will be scrutinized. Ensure that
no font is smaller than 10pt. All fonts Arial. We should probably make these page width for
JNE"*. So each slide is a page: the figure at the size it prints, 174 mm wide (``page_style``),
and its legend below in 10 pt Arial.

**The figures are each script's own ``page_figure()``**, a layout drawn for the page next to the
script's original one and fed by the same analysis, so a slide cannot drift from its figure. A
figure that fails ``page_style.check`` (a font under 10 pt or not Arial, text colliding, wider than
the page) stops the build with the list; nothing half-checked reaches a slide.

**Legends** come from ``docs/learned/runs/2026-12-04-measures-explainer/legends.md``, one section
per script. A script without a legend there stops the build too.

**Editable.** Each figure goes in as an SVG with its text kept as text, plus a PNG fallback, the
way PowerPoint stores an inserted SVG. Select it and choose *Convert to Shape*, and its lines,
marks and labels become shapes and text boxes. That step is not scripted: through COM, ``Ungroup``
refuses an SVG, and the Convert to Shape command stalled on a dialog (2026-12-08).

**Data.** Three of the five read the default dataset (``dataset.default()``), so the deck holds
real data and goes to the darkroom only. The dataset is named on the first slide.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import page_style as ps  # noqa: E402

# Deck order: the measures first, as ADR 2026-12-04-fe4f asks for Figure 0 before the twins.
FIGURES = (
    "make_measures_explainer",
    "make_lag_explainer",
    "make_participation_grid",
    "make_participation_grid_real",
    "make_ground_truth_twins",
)
LEGENDS = HERE.parent / "docs/learned/runs/2026-12-04-measures-explainer/legends.md"

SLIDE_W = 8.5                     # inches: a letter page, portrait
MARGIN = (SLIDE_W - ps.PAGE_W) / 2
LINE_IN = 1.2 * ps.MIN_PT / 72    # one line of legend
CHARS_PER_LINE = 108              # 10 pt Arial across 174 mm, measured on Figure 0
SVG_EXT_URI = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
SVG_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"


def read_legends(path: Path = LEGENDS) -> dict[str, dict]:
    """{script: {"title": str, "panels": [(letter, text)], "notes": [text]}}."""
    out, cur = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            cur = out.setdefault(line[3:].strip(), {"title": "", "panels": [], "notes": []})
        elif cur is not None and (m := re.match(r"^(Title|Note|[A-Z]′?):\s*(.+)$", line)):
            key, text = m.groups()
            if key == "Title":
                cur["title"] = text
            elif key == "Note":
                cur["notes"].append(text)
            else:
                cur["panels"].append((key, text))
    return out


def legend_height(leg: dict) -> float:
    words = len(leg["title"]) + sum(len(t) + 4 for _, t in leg["panels"]) + sum(
        len(t) for t in leg["notes"])
    return (words / CHARS_PER_LINE + 1.5) * LINE_IN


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
    a = "http://schemas.openxmlformats.org/drawingml/2006/main"
    r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    ext = etree.SubElement(etree.SubElement(blip, f"{{{a}}}extLst"), f"{{{a}}}ext", uri=SVG_EXT_URI)
    etree.SubElement(ext, f"{{{SVG_NS}}}svgBlip", nsmap={"asvg": SVG_NS}).set(f"{{{r}}}embed", rid)
    return pic


def _run(par, text, bold=False):
    from pptx.util import Pt

    run = par.add_run()
    run.text = text
    run.font.size, run.font.bold, run.font.name = Pt(ps.MIN_PT), bold, ps.FONT


def text_box(slide, left, top, width, height):
    tf = slide.shapes.add_textbox(left, top, width, height).text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return tf


def add_legend(slide, leg: dict, left, top, width, height):
    """Title in bold, then each panel as '(A) text', all one paragraph, then the notes."""
    tf = text_box(slide, left, top, width, height)
    par = tf.paragraphs[0]
    _run(par, leg["title"] + " ", bold=True)
    for letter, text in leg["panels"]:
        _run(par, f"({letter}) ", bold=True)
        _run(par, text + " ")
    for note in leg["notes"]:
        _run(tf.add_paragraph(), note)


def save_page(fig, svg: Path, png: Path) -> tuple[float, float]:
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    if not hasattr(fig.canvas, "get_renderer"):
        FigureCanvasAgg(fig)
    problems = ps.check(fig)
    if problems:
        raise SystemExit("the figure breaks the page rules:\n  " + "\n  ".join(problems))
    fig.savefig(svg, format="svg")
    fig.savefig(png, format="png", dpi=200)
    return tuple(fig.get_size_inches())


def build(out: Path, only=None) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    from pptx import Presentation
    from pptx.util import Inches

    from bugarach import dataset
    from naming import artifact_name

    ps.setup()
    stamp = dataset.stamp()
    print(f"dataset: {stamp['name']}", file=sys.stderr)
    legends = read_legends()
    scripts = [s for s in FIGURES if not only or s in only]
    missing = [s for s in scripts if s not in legends]
    if missing:
        raise SystemExit(f"no legend in {LEGENDS.name} for: {', '.join(missing)}")

    pages = []
    with tempfile.TemporaryDirectory() as scratch:
        scratch = Path(scratch)
        for script in scripts:
            print(f"{legends[script]['title']} ({script})", file=sys.stderr)
            fig = importlib.import_module(script).page_figure()
            svg, png = scratch / f"{script}.svg", scratch / f"{script}.png"
            w, h = save_page(fig, svg, png)
            pages.append((script, svg.read_bytes(), png.read_bytes(), w, h))

        slide_h = max(h + legend_height(legends[s]) for s, _, _, _, h in pages) + 2.5 * MARGIN
        prs = Presentation()
        prs.slide_width, prs.slide_height = Inches(SLIDE_W), Inches(slide_h)
        blank = prs.slide_layouts[6]
        first = text_box(prs.slides.add_slide(blank), Inches(MARGIN), Inches(2 * MARGIN),
                         Inches(ps.PAGE_W), Inches(3))
        _run(first.paragraphs[0], "Five explainer figures at journal page width", bold=True)
        for line in (
                f"Drawn {dt.date.today().isoformat()} by tools/make_explainer_slides.py. Each "
                f"figure is {ps.PAGE_MM:.0f} mm wide, the size it prints; no text is smaller than "
                f"{ps.MIN_PT:.0f} pt, and all of it is Arial.",
                f"Real-data panels: dataset {stamp['name']}.",
                "To edit a drawing: select it and choose Convert to Shape.",
                "Drafts. Not for public release."):
            _run(first.add_paragraph(), line)
        for script, svg_b, png_b, w, h in pages:
            slide = prs.slides.add_slide(blank)
            svg, png = scratch / f"{script}.svg", scratch / f"{script}.png"
            svg.write_bytes(svg_b)
            png.write_bytes(png_b)
            add_svg_picture(slide, svg, png, Inches(MARGIN), Inches(MARGIN), Inches(w), Inches(h))
            add_legend(slide, legends[script], Inches(MARGIN), Inches(MARGIN + h + 0.2),
                       Inches(ps.PAGE_W), Inches(slide_h - h - 1.5 * MARGIN))
        out.mkdir(parents=True, exist_ok=True)
        path = out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="pptx",
                                         topic="five-explainer-figures-at-page-width",
                                         date=dt.date.today().strftime("%Y%m%d"))
        stamp_properties(prs, "Five explainer figures at journal page width", stamp["name"])
        prs.save(path)
    return path


def stamp_properties(prs, title: str, dataset_name: str) -> None:
    """Replace the document properties python-pptx's built-in template carries.

    Without this every deck says it was created and last saved on 2013-01-27 by the library's
    author, which is what Tony saw in the file's details (2026-12-08)."""
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0, tzinfo=None)
    p = prs.core_properties
    p.created = p.modified = now
    p.author = p.last_modified_by = "tools/make_explainer_slides.py"
    p.title = title
    p.subject = f"Draft figures; real-data panels from {dataset_name}"
    p.revision = 1
    p.comments = p.keywords = p.category = ""



def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="directory (default: the darkroom folder)")
    ap.add_argument("--only", nargs="+", help="figure scripts to include")
    args = ap.parse_args(argv)
    if args.out is None:
        from bugarach import paths
        args.out = paths.darkroom() / "2026-12-01-lag-explainer"
    print("wrote", build(args.out, args.only))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

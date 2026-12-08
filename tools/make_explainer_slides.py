#!/usr/bin/env python3
"""The explainer figures as PowerPoint slides: each figure whole, its legend in the notes, then a
row or a panel per slide with its part of the legend under it, all at print size and editable.

    python tools/make_explainer_slides.py [--out DIR] [--only NAME ...]

Tony, 2026-12-08: *"we'll need to remake the five figures into editable powerpoint slides"*, then
*"add [the legends] to each slide at the bottom ... These slides will be scrutinized. Ensure that
no font is smaller than 10pt. All fonts Arial. We should probably make these page width for
JNE"*. Then, for that day's review: *"we'll stick with one slide per panel element. add the
legend for each element at the bottom of the slide"*, and then *"lets do the figure 0 by row
instead of panel"*. So each slide holds a group of panels, cut from the page figure at the size it
prints (the figure 174 mm wide, ``page_style``), and under it the figure's title, those panels'
lines of the legend and the legend's notes, in 10 pt Arial. A script names its groups in
``PAGE_SLIDES`` (Figure 0: its five rows); without it, each panel gets a slide. Then: *"add a
slide with the full figure on the first slide, full figure legend in the notes"*. So each figure
opens with itself whole, at print size, on a portrait letter slide (Figure 0 is 9.3 in tall and
would not fit a landscape one without shrinking its 10 pt type), and the whole legend is in that
slide's speaker notes, with the dataset and the deck's status after it.

**Panels** are the axes a figure script tags with ``page_style.tag``. Each is saved with every
other axes hidden, so its SVG holds that panel alone. A panel drawn without a legend line, or a
legend line without a panel, stops the build.

**The figures are each script's own ``page_figure()``**, a layout drawn for the page next to the
script's original one and fed by the same analysis, so a slide cannot drift from its figure. A
figure that fails ``page_style.check`` (a font under 10 pt or not Arial, text colliding, wider than
the page) stops the build with the list; nothing half-checked reaches a slide.

**Legends** come from ``docs/learned/runs/2026-12-04-measures-explainer/legends.md``, one section
per script. A script with a ``page_figure()`` but no legend there stops the build; a script with
no ``page_figure()`` yet is skipped and named.

**Editable.** Each figure goes in as an SVG with its text kept as text, plus a PNG fallback, the
way PowerPoint stores an inserted SVG. Select it and choose *Convert to Shape*, and its lines,
marks and labels become shapes and text boxes. That step is not scripted: through COM, ``Ungroup``
refuses an SVG, and the Convert to Shape command stalled on a dialog (2026-12-08).

**Data.** Three of the five read the default dataset (``dataset.default()``), so the deck holds
real data and goes to the darkroom only. The dataset is named in each figure's notes.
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

SLIDE_W, SLIDE_H = 8.5, 11.0      # inches: a letter page, portrait, so a whole figure fits
MARGIN = (SLIDE_W - ps.PAGE_W) / 2
TOP = 0.5
NOTES_PT = 12
LINE_IN = 1.2 * ps.MIN_PT / 72    # one line of legend
CHARS_PER_LINE = 108              # 10 pt Arial across 174 mm, measured on Figure 0
SVG_EXT_URI = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
SVG_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"


def read_legends(path: Path = LEGENDS) -> dict[str, dict]:
    """{script: {"title": str, "lead": [text], "panels": [(letter, text)], "notes": [text]}}."""
    out, cur = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            cur = out.setdefault(line[3:].strip(), {"title": "", "lead": [], "panels": [],
                                                         "notes": []})
        elif cur is not None and (m := re.match(r"^(Title|Lead|Note|[A-Z]′?):\s*(.+)$", line)):
            key, text = m.groups()
            if key == "Title":
                cur["title"] = text
            elif key == "Lead":
                cur["lead"].append(text)
            elif key == "Note":
                cur["notes"].append(text)
            else:
                cur["panels"].append((key, text))
    return out


def legend_height(leg: dict) -> float:
    words = len(leg["title"]) + sum(len(t) for t in leg.get("lead", [])) + sum(len(t) + 4 for _, t in leg["panels"]) + sum(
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
    for lead in leg.get("lead", []):
        _run(par, lead + " ")
    for letter, text in leg["panels"]:
        _run(par, f"({letter}) ", bold=True)
        _run(par, text + " ")
    for note in leg["notes"]:
        _run(tf.add_paragraph(), note)


def add_notes(slide, leg: dict, extra=()):
    """The whole legend in the slide's speaker notes, then ``extra`` lines, in Arial."""
    from pptx.util import Pt

    tf = slide.notes_slide.notes_text_frame
    par = tf.paragraphs[0]

    def run(p, text, bold=False):
        r = p.add_run()
        r.text = text
        r.font.size, r.font.bold, r.font.name = Pt(NOTES_PT), bold, ps.FONT

    run(par, leg["title"] + " ", bold=True)
    for lead in leg.get("lead", []):
        run(par, lead + " ")
    for letter, text in leg["panels"]:
        run(par, f"({letter}) ", bold=True)
        run(par, text + " ")
    for line in [*leg["notes"], *extra]:
        run(tf.add_paragraph(), line)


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
    """Per figure: the whole figure, its legend in the notes; then each group of panels alone, at
    print size, with its legend under it."""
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
    scripts = []
    for script in FIGURES:
        if only and script not in only:
            continue
        if not hasattr(importlib.import_module(script), "page_figure"):
            print(f"skipped {script}: not drawn for the page yet", file=sys.stderr)
            continue
        if script not in legends:
            raise SystemExit(f"no legend in {LEGENDS.name} for {script}")
        scripts.append(script)
    if not scripts:
        raise SystemExit("no figure to put on a slide")

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SLIDE_W), Inches(SLIDE_H)
    blank = prs.slide_layouts[6]
    about = (
        f"Drawn {dt.date.today().isoformat()} by tools/make_explainer_slides.py. The figure is "
        f"shown at the size it prints, {ps.PAGE_MM:.0f} mm wide, and then a row at a time with "
        f"the legend for that row's panels under it; no text is smaller than {ps.MIN_PT:.0f} pt, "
        "and all of it is Arial.",
        f"Real-data panels: dataset {stamp['name']}.",
        "To edit a drawing: select it and choose Convert to Shape.",
        "Drafts. Not for public release.")

    with tempfile.TemporaryDirectory() as scratch:
        scratch = Path(scratch)
        for script in scripts:
            leg = legends[script]
            print(f"{leg['title']} ({script})", file=sys.stderr)
            fig = importlib.import_module(script).page_figure()
            save_page(fig, scratch / "whole.svg", scratch / "whole.png")   # checks the rules
            w, h = tuple(fig.get_size_inches())
            if TOP + h > SLIDE_H:
                raise SystemExit(f"{script}: the whole figure, {h:.2f} in tall, does not fit")
            whole = prs.slides.add_slide(blank)
            add_svg_picture(whole, scratch / "whole.svg", scratch / "whole.png", Inches(MARGIN),
                            Inches(TOP), Inches(w), Inches(h))
            add_notes(whole, leg, about)
            drawn = ps.panels(fig)
            texts = dict(leg["panels"])
            if set(drawn) != set(texts):
                raise SystemExit(f"{script}: panels drawn {sorted(drawn)} but legend has "
                                 f"{sorted(texts)}")
            module = importlib.import_module(script)
            # a group is a string of one-character letters ("BC") or a tuple ("A", "A′")
            groups = [tuple(g) if isinstance(g, str) else g
                      for g in getattr(module, "PAGE_SLIDES", None) or [(k,) for k in drawn]]
            if sorted(k for g in groups for k in g) != sorted(drawn):
                raise SystemExit(f"{script}: PAGE_SLIDES {groups} do not cover the panels "
                                 f"{sorted(drawn)} once each")
            for n, group in enumerate(groups):
                axes = [ax for letter in group for ax in drawn[letter]]
                part = {"title": leg["title"], "lead": leg["lead"],
                        "panels": [(c, texts[c]) for c in group], "notes": leg["notes"]}
                stem = f"{script}_{n}"
                svg, png = scratch / f"{stem}.svg", scratch / f"{stem}.png"
                w, h = ps.save_panel(fig, axes, (svg, png))
                if w > ps.PAGE_W + 0.2 or TOP + h + 0.25 + legend_height(part) > SLIDE_H:
                    raise SystemExit(f"{script} panels {group} do not fit their slide")
                slide = prs.slides.add_slide(blank)
                add_svg_picture(slide, svg, png, Inches(MARGIN), Inches(TOP), Inches(w),
                                Inches(h))
                add_legend(slide, part, Inches(MARGIN), Inches(TOP + h + 0.25),
                           Inches(ps.PAGE_W), Inches(SLIDE_H - TOP - h - 0.25 - TOP))
        out.mkdir(parents=True, exist_ok=True)
        path = out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="pptx",
                                         topic="explainer-figures-whole-and-by-row",
                                         date=dt.date.today().strftime("%Y%m%d"))
        stamp_properties(prs, "Explainer figures, whole and by row", stamp["name"])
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

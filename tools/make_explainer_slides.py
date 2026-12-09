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
    "make_drift_explainer",      # Figure 6, added to the build in the redesign (2026-12-09)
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


# Tony, 2026-12-08, on the first review of the deck: "the main flaw i see at this time is a slide
# that clearly identifies the four parameters we extract from real data to generate the simulated
# data. that should be first". The words are Figure 0's and Figure 5's legends'; the code is
# make_ground_truth_twins.measure / fit and bugarach.simulate.simulate_coordination.
# Tony's own wording from his edit of the deck (2026-12-08), with the missing space restored.
PARAMS_TITLE = ("The parameters each simulated twin takes from its recording: four, plus drift "
                "(new) for simulating coordination")
PARAMS_HEAD = ("Measured on the recording", "How it is measured (Figure 0 panel)",
               "Simulation setting it sets")
PARAMS_ROWS = (
    ("1. Background: events per min per ROI not in a coordinated event",
     "All events per min per ROI, minus coordinated events per min × share of ROIs (H)",
     "Background event rate of each ROI"),
    ("2. Share of ROIs joining each coordinated event",
     "Excess pairs and triples of events sharing a 1 s bin, beyond 20 shuffled copies; if every "
     "coordinated event recruits the same number k of ROIs, k = 3 × triples ÷ pairs + 2; share "
     "= k ÷ number of ROIs (F, G)",
     "Share of ROIs that join each planted event"),
    ("3. Coordinated events per min",
     "From the excess pairs, once k is known (G)",
     "Number of planted events (events per min × duration)"),
    ("4. Half-width of the correlogram's peak (s)",
     "Intervals between events in two different ROIs in 0.1 s bins to ±3 s, minus what each "
     "ROI's event count alone predicts; half-width at half height of the peak (I)",
     "Jitter: standard deviation (SD) of onsets around each planted event (Gaussian)"),
)
PARAMS_AFTER = (
    "Copied from the recording, not fitted: the number of ROIs, the duration, and how much "
    "event rates differ between ROIs (a Gamma distribution fitted to the per-ROI event counts). "
    "Planted events are at least 2 s apart.",
    "Fitted, not copied: the four settings start at the measured values and are corrected 4 "
    "times, each by the ratio of the recording's measurement to the twin's. The share estimate "
    "reads low (Figure 0, J) and a half-width is not a jitter SD, so planting the measured values "
    "would give a twin that measures differently from its recording. The twin is judged by the "
    "same four measures as the recording (Figure 5).",
)


def add_parameters_slide(prs, layout, extra=()):
    """The slide that names the four parameters, as a native table so it edits in PowerPoint."""
    from pptx.util import Inches, Pt

    slide = prs.slides.add_slide(layout)
    left, width = Inches(MARGIN), Inches(ps.PAGE_W)
    tf = text_box(slide, left, Inches(TOP), width, Inches(0.6))
    r = tf.paragraphs[0].add_run()
    r.text, r.font.size, r.font.bold, r.font.name = PARAMS_TITLE, Pt(14), True, ps.FONT
    rows = (PARAMS_HEAD, *PARAMS_ROWS)
    cols = (2.0, 3.05, 1.8)                                     # in; sums to the page width
    shape = slide.shapes.add_table(len(rows), 3, left, Inches(TOP + 0.7), width, Inches(4.5))
    table = shape.table
    for j, w in enumerate(cols):
        table.columns[j].width = Inches(w * ps.PAGE_W / sum(cols))
    for i, row in enumerate(rows):
        table.rows[i].height = Inches(0.3)          # PowerPoint grows each row to its text
        for j, text in enumerate(row):
            cell = table.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.text_frame.word_wrap = True
            par = cell.text_frame.paragraphs[0]
            par.text = ""
            run = par.add_run()
            run.text = text
            run.font.size, run.font.name = Pt(ps.MIN_PT + 1), ps.FONT
            run.font.bold = i == 0 or j == 0
    body = text_box(slide, left, Inches(TOP + 4.5), width, Inches(SLIDE_H - TOP - 4.5 - TOP))
    for k, text in enumerate(PARAMS_AFTER):
        par = body.paragraphs[0] if k == 0 else body.add_paragraph()
        par.space_after = Pt(8)
        r = par.add_run()
        r.text, r.font.size, r.font.name = text, Pt(ps.MIN_PT + 1), ps.FONT
    notes = slide.notes_slide.notes_text_frame
    if notes is None:
        # A deck PowerPoint has saved may keep a notes master without placeholders (Tony's
        # edited deck, 2026-12-08); borrow the notes layout of a slide that has one.
        import copy

        donor = next(s.notes_slide for s in prs.slides
                     if s.has_notes_slide and s.notes_slide.notes_text_frame is not None)
        tree = slide.notes_slide.shapes._spTree
        for sp in donor.shapes._spTree.iterchildren("{*}sp"):
            tree.append(copy.deepcopy(sp))
        notes = slide.notes_slide.notes_text_frame
        notes.clear()
    for k, line in enumerate((PARAMS_TITLE, *PARAMS_AFTER, *extra)):
        par = notes.paragraphs[0] if k == 0 else notes.add_paragraph()
        r = par.add_run()
        r.text, r.font.size, r.font.name, r.font.bold = line, Pt(NOTES_PT), ps.FONT, k == 0
    return slide


def add_table_slide(prs, layout, title: str, head, rows):
    """A figure's values as a native table on a slide of their own, for a figure that keeps them
    off its face (``fig._page_table``; the drift figure, 2026-12-09). The values are made when the
    deck is built, so real ones never pass through the repo."""
    from pptx.util import Inches, Pt

    slide = prs.slides.add_slide(layout)
    left, width = Inches(MARGIN), Inches(ps.PAGE_W)
    tf = text_box(slide, left, Inches(TOP), width, Inches(0.6))
    r = tf.paragraphs[0].add_run()
    r.text, r.font.size, r.font.bold, r.font.name = title, Pt(12), True, ps.FONT
    table = slide.shapes.add_table(len(rows) + 1, len(head), left, Inches(TOP + 0.6), width,
                                   Inches(0.3 * (len(rows) + 1))).table
    widths = (1.55, 0.5, 1.15, 0.75, 1.1, 0.85, 0.85)[:len(head)]
    for j, w in enumerate(widths):
        table.columns[j].width = Inches(w * ps.PAGE_W / sum(widths))
    for i, row in enumerate((head, *rows)):
        for j, text in enumerate(row):
            cell = table.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.04)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            par = cell.text_frame.paragraphs[0]
            par.text = ""
            run = par.add_run()
            run.text = text
            run.font.size, run.font.name = Pt(ps.MIN_PT), ps.FONT
            run.font.bold = i == 0 or j == 0
    return slide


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


def build(out: Path, only=None, topic="explainer-figures-whole-and-by-row") -> Path:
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

    add_parameters_slide(prs, blank, about[1:])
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
            if getattr(fig, "_page_table", None):
                head, rows = fig._page_table
                add_table_slide(prs, blank, leg["title"].split(". ")[0] + ": the measures",
                                head, rows)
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
                                         topic=topic,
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
    ap.add_argument("--topic", default="explainer-figures-whole-and-by-row",
                    help="the deck's topic in its file name; a new one keeps an earlier deck")
    args = ap.parse_args(argv)
    if args.out is None:
        from bugarach import paths
        args.out = paths.darkroom() / "2026-12-01-lag-explainer"
    print("wrote", build(args.out, args.only, args.topic))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

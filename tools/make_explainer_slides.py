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
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import page_style as ps  # noqa: E402

# Deck order (2026-12-11, the lab revision): how the measures are made (Figure 0), why the plain
# excess is not enough (2), what the measures do on simulations (3) and on recordings (4), the
# parameters a twin takes, the twins (5), then shared rate change (6) with its tables. A lab reader
# of the 2026-12-09 draft reordered a copy this way to follow the bridge deck, and found Figure 0
# first easier to read; the 2026-12-09 order put Figure 2 first. Figure numbers stay as they were.
# PARAMETERS marks where the parameters slide goes.
PARAMETERS = "parameters"
FIGURES = (
    "make_measures_explainer",
    "make_lag_explainer",
    "make_participation_grid",
    "make_participation_grid_real",
    PARAMETERS,
    "make_ground_truth_twins",
    "make_drift_explainer",      # Figure 6, added to the build in the redesign (2026-12-09)
)
# Figures with real recordings on them (Figure 3's gray points are recordings too): only these
# name the dataset and say that nothing compares groups or treatments.
READS_DATA = {"make_participation_grid", "make_participation_grid_real",
              "make_ground_truth_twins", "make_drift_explainer"}
LEGENDS = HERE.parent / "docs/learned/runs/2026-12-04-measures-explainer/legends.md"

SLIDE_W, SLIDE_H = 8.5, 11.0      # inches: a letter page, portrait, so a whole figure fits
MARGIN = (SLIDE_W - ps.PAGE_W) / 2
TOP = 0.5
WHOLE_TOP = 0.3                   # a whole figure starts higher, to leave room for its caption
BOTTOM = 0.2
GAP = 0.12                        # between a picture and its caption
CAPTION_MARGIN = 0.4              # a caption runs wider than the figure, to the slide's margins
NOTES_PT = 12
LINE_IN = 1.2 * ps.MIN_PT / 72    # one line of legend
CHARS_PER_LINE = 108              # 10 pt Arial across 174 mm, measured on Figure 0
SVG_EXT_URI = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
SVG_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
# A caption names a color where the figure uses it as a key; the name is set in that color.
KEY_COLORS = {"orange": (0xE0, 0x7B, 0x00), "red": (0xDD, 0x33, 0x33),
              "gray": (0x77, 0x77, 0x77)}
REFERENCES = (
    "Buchmann B, Grübel R (2003). Decompounding: an estimation problem for Poisson random sums. "
    "Annals of Statistics 31:1054–1074. doi:10.1214/aos/1059655905",
    "Cossart R, Aronov D, Yuste R (2003). Attractor dynamics of network UP states in the "
    "neocortex. Nature 423:283–288. doi:10.1038/nature01614",
    "Ehm W, Staude B, Rotter S (2007). Decomposition of neuronal assembly activity via empirical "
    "de-Poissonization. Electronic Journal of Statistics 1:473–495. doi:10.1214/07-EJS095",
    "Gerstein GL, Perkel DH (1972). Mutual temporal relationships among neuronal spike trains. "
    "Biophysical Journal 12:453–473. doi:10.1016/S0006-3495(72)86097-1",
    "Kuhn A, Aertsen A, Rotter S (2003). Higher-order statistics of input ensembles and the "
    "response of simple model neurons. Neural Computation 15:67–101. "
    "doi:10.1162/089976603321043702",
    "Mao BQ, Hamzei-Sichani F, Aronov D, Froemke RC, Yuste R (2001). Dynamics of spontaneous "
    "activity in neocortical slices. Neuron 32:883–898. doi:10.1016/S0896-6273(01)00518-9",
    "Perkel DH, Gerstein GL, Moore GP (1967). Neuronal spike trains and stochastic point "
    "processes. II. Simultaneous spike trains. Biophysical Journal 7:419–440. "
    "doi:10.1016/S0006-3495(67)86597-4",
    "Pipa G, Wheeler DW, Singer W, Nikolić D (2008). NeuroXidence: reliable and efficient "
    "analysis of an excess or deficiency of joint-spike events. Journal of Computational "
    "Neuroscience 25:64–88. doi:10.1007/s10827-007-0065-3",
    "Staude B, Rotter S, Grün S (2010a). CuBIC: cumulant based inference of higher-order "
    "correlations in massively parallel spike trains. Journal of Computational Neuroscience "
    "29:327–350. doi:10.1007/s10827-009-0195-x",
    "Staude B, Grün S, Rotter S (2010b). Higher-order correlations in non-stationary parallel "
    "spike trains: statistical modeling and inference. Frontiers in Computational Neuroscience "
    "4:16. doi:10.3389/fncom.2010.00016",
)
# The deck's opening slide (murderboard 2026-12-09, round 2: the order was explained only on
# the last slide, and a reader met "Figure 2" then "Figure 0" with nothing in between).
ABOUT_TITLE = "About these figures"
ABOUT_DECK = (
    "The problem. A common way to measure coordination among calcium events is to count how often "
    "events in different regions of interest (ROIs, one per cell) happen close together in time, "
    "and to compare that count with chance. That comparison, the excess coincidence, changes with "
    "how busy a recording is as well as with how coordinated it is, so two recordings cannot be "
    "compared on it (Figure 2).",
    "What these figures do instead. They count the events of all ROIs in 1 s bins, and compare "
    "the counts with copies of the recording in which each ROI's events are shifted in time by "
    "their own amount (Figure 0 C). The 1 s bin is a counting unit, not the definition of an "
    "event: the method never marks individual coordinated events. From the pairs and triples of "
    "events that share a bin, beyond what the shifted copies have, it estimates four measures for "
    "the recording as a whole: background (events per min per ROI outside coordinated events), "
    "the share of ROIs that join a coordinated event, coordinated events per min, and the "
    "half-width of the correlogram's peak (how tightly the events of a coordinated event line "
    "up). A fifth, shared rate change, is how much the event rate of the ROIs rises and falls "
    "together over minutes.",
    "The order. Figure 0, how the measures are made. Figure 2, why the plain excess is not "
    "enough. Figure 3, the measures on simulated minutes with a known answer. Figure 4, the "
    "measures on recordings. The parameters slide, what a simulated twin takes from its "
    "recording. Figure 5, two recordings beside their twins. Figure 6, shared rate change, with "
    "Tables 1 and 2. The figure numbers are those planned for the paper, so they do not run in "
    "order here, and Figure 1 is not drawn yet. References are last.",
    "Shared rate change matters because ROIs getting busier together can look like coordination. "
    "The shifted copies remove the slow part of it (Figure 0 C); only change slower than 5 min "
    "has been tested (Table 2).",
    "Each figure is shown whole at the size it prints, 174 mm wide, with its title and general "
    "legend under it, then a row at a time with that row's own legend. The rest of each legend "
    "is in the speaker notes.",
    "Drafts for internal use. The real recordings' preprocessing and detection are still being "
    "revised, and nothing here compares groups or treatments.",
)


def read_legends(path: Path = LEGENDS) -> dict[str, dict]:
    """{script: {"title": str, "lead": [text], "panels": [(letter, text)], "notes": [text],
    "table": str, "table2": str}}. A figure with two tables has a ``Table:`` and a ``Table 2:``
    line."""
    out, cur = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            cur = out.setdefault(line[3:].strip(), {"title": "", "lead": [], "panels": [],
                                                         "notes": [], "table": "",
                                                         "table2": ""})
        elif cur is not None and (
                m := re.match(r"^(Title|Lead|Note|Table(?: 2)?|[A-Z]′?):\s*(.+)$", line)):
            key, text = m.groups()
            if key == "Title":
                cur["title"] = text
            elif key == "Lead":
                cur["lead"].append(text)
            elif key == "Note":
                cur["notes"].append(text)
            elif key.startswith("Table"):
                cur["table2" if key.endswith("2") else "table"] = text
            else:
                cur["panels"].append((key, text))
    return out


def figure_number(leg: dict) -> str:
    """'Figure 0' from 'Figure 0. How the …'."""
    return leg["title"].split(".")[0]


def caption_height(paragraphs, width_in: float) -> float:
    """Inches a caption of these paragraphs takes at 10 pt, wrapped to ``width_in``, with a
    line to spare in each for wrapping at word breaks."""
    import math

    per_line = CHARS_PER_LINE * width_in / ps.PAGE_W
    lines = sum(math.ceil(len(p) / per_line) for p in paragraphs) + 0.6 * len(paragraphs)
    return lines * LINE_IN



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


def _run(par, text, bold=False, size=None):
    """Add ``text`` to ``par`` in Arial, each color the figure uses as a key set in that color
    (murderboard 2026-12-09: a reader matching 'orange' to the figure should not have to guess)."""
    from pptx.dml.color import RGBColor
    from pptx.util import Pt

    pattern = r"\b(" + "|".join(KEY_COLORS) + r")\b"
    for piece in re.split(pattern, text):
        if not piece:
            continue
        run = par.add_run()
        run.text = piece
        run.font.size, run.font.bold, run.font.name = Pt(size or ps.MIN_PT), bold, ps.FONT
        if piece in KEY_COLORS:
            run.font.color.rgb = RGBColor(*KEY_COLORS[piece])
            run.font.bold = True


def text_box(slide, left, top, width, height):
    tf = slide.shapes.add_textbox(left, top, width, height).text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return tf


def add_caption(slide, paragraphs, left, top, width, height):
    """Paragraphs of (bold head, text) pairs: 'Figure N. Title.' in bold, then the text."""
    tf = text_box(slide, left, top, width, height)
    for k, (head, text) in enumerate(paragraphs):
        par = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        if head:
            _run(par, head + " ", bold=True)
        _run(par, text)
    return tf


def whole_caption(leg: dict) -> list[tuple[str, str]]:
    """What a whole figure's slide carries on its face: its title and its lead. The notes are in
    the speaker notes, with the rest of the legend."""
    return [(leg["title"], " ".join(leg["lead"]))]


def row_caption(leg: dict, row: int, group) -> list[tuple[str, str]]:
    """What a row's slide carries: 'Figure N, row X.' and that row's own lines, nothing else
    (Tony, 2026-12-09: "Caption whole, trim rows")."""
    texts = dict(leg["panels"])
    lines = [f"({c}) {texts[c]}" for c in group]
    return [(f"{figure_number(leg)}, row {row}.", " ".join(lines))]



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
PARAMS_TITLE = ("The parameters each simulated twin takes from its recording: four, plus shared rate change "
                "(new) for simulating coordination")
PARAMS_HEAD = ("Measured on the recording", "How it is measured (Figure 0 panel)",
               "Simulation setting it sets")
PARAMS_ROWS = (
    ("1. Background: events per min per region of interest (ROI) not in a coordinated event",
     "All events per min per ROI, minus coordinated events per min × share of ROIs (H)",
     "Background event rate of each ROI"),
    ("2. Share of ROIs joining each coordinated event",
     "Excess pairs and triples of events sharing a 1 s bin, beyond 20 shifted copies; if every "
     "coordinated event recruits the same number k of ROIs, k = 3 × triples ÷ pairs + 2; share "
     "= k ÷ number of ROIs (F, G)",
     "Share of ROIs that join each planted event"),
    ("3. Coordinated events per min",
     "From the excess pairs, once k is known (G)",
     "Number of planted events (events per min × duration)"),
    ("4. Half-width at half height of the correlogram's peak (s)",
     "Lags between events in two different ROIs in 0.1 s bins, as observed ÷ chance − 1 "
     "(chance: what each ROI's event count alone predicts), less its mean at lags of 5 to 10 s; "
     "the half-width of the peak at half its height at lag 0 (I)",
     "Jitter: standard deviation (SD) of onsets around each planted event (Gaussian)"),
    ("5. Shared rate change (new): coefficient of variation (CV) of the rate of all events in 2 min bins, "
     "leaving out time not imaged",
     "Figure 6; not yet in Figure 0",
     "Rate over time: the recording's, smoothed over 1 min, copied. Figure 6's prototype "
     "only; not yet in the twins"),
)
PARAMS_AFTER = (
    "A twin is a simulated recording made to measure like one real recording, so that the "
    "measures can be checked against a known answer in a simulation like that recording. "
    "Copied from the recording, not tuned: the number of ROIs, the duration, and how much "
    "background rates differ between ROIs (the shape of a Gamma distribution, estimated from the "
    "per-ROI event counts less their coordinated events). Planted events are at least 2 s apart.",
    "Tuned, not copied: the share estimate reads low (Figure 0, J) and a half-width is not a "
    "jitter SD, so planting the measured values gives a simulation that measures differently "
    "from its recording (Table 1). The four settings start at the measured values (the jitter SD at "
    "half-width ÷ 1.665) and are corrected four times, each by the ratio of the recording's "
    "measurement to the twin's, limited to between × 0.5 and × 2; each correction measures the "
    "twin on the same run (one random seed throughout). The twin is judged by the same four measures as the recording "
    "(Figure 5).",
)
# Why each constant is what it is, for the speaker notes (murderboard 2026-12-09, round 3: the
# constants were defined and never justified). The reasons are the code's own, where it has one,
# and say so where it has none.
PARAMS_WHY = (
    "Why the constants. The 1 s bin: the answer should not depend on the bin once it is well above "
    "the jitter, and the estimator is run at 1, 2 and 4 s to check (measure_coordination_rates). "
    "For the widest-peaked recordings (half-width near 0.6 s, a jitter SD near 0.4 s) 1 s is not "
    "well above the jitter, and events split across bin edges lower the share there. "
    "Offsets at least 2 s apart: two ROIs of one coordinated event moved by similar amounts stay "
    "together and are subtracted as chance; on the simulation bench, independent shifts lost 35% of "
    "the planted pairs, and distinct offsets recovered 98%. The cost is that offsets span 2 s × the "
    "number of ROIs, so only shared change slower than that survives into the shifted copies, and "
    "partly so below it. 20 shifted copies, lags 5 to 10 s as the correlogram's baseline, four "
    "corrections limited to × 0.5 to × 2, 2 min bins for the rate CV and 1 min smoothing for the "
    "copied rate are settings chosen, not optimized; none has been swept.",
    "Share and events per min are solved for each recording from its own pairs and triples, as a "
    "twin needs. The project's pooled report (measure_coordination_rates) pools the ratio of "
    "triples to pairs across recordings, so its values for the same recording differ.",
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
    # below the table as PowerPoint draws it, which grows each row to its text: about 6.25 in
    # down (murderboard 2026-12-09, round 3: at TOP + 5.7 the first line touched the last row)
    body = text_box(slide, left, Inches(TOP + 6.2), width, Inches(SLIDE_H - TOP - 6.2 - TOP))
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
    for k, line in enumerate((PARAMS_TITLE, *PARAMS_AFTER, *PARAMS_WHY, *extra)):
        par = notes.paragraphs[0] if k == 0 else notes.add_paragraph()
        r = par.add_run()
        r.text, r.font.size, r.font.name, r.font.bold = line, Pt(NOTES_PT), ps.FONT, k == 0
    return slide


def add_table_slide(prs, layout, caption: str, head, rows, widths=None):
    """A figure's values as a native table on a slide of their own, for a figure that keeps them
    off its face (``fig._page_tables``; the drift figure, 2026-12-09), under its caption ('Table to
    Figure N. …', the legend's ``Table:`` line). The values are made when the deck is built, so
    real ones never pass through the repo."""
    from pptx.util import Inches, Pt

    slide = prs.slides.add_slide(layout)
    left, width = Inches(MARGIN), Inches(ps.PAGE_W)
    head_text, _, rest = caption.partition(". ")
    cap_h = caption_height([caption], ps.PAGE_W)
    add_caption(slide, [(head_text + ".", rest)], left, Inches(TOP), width, Inches(cap_h))
    table = slide.shapes.add_table(len(rows) + 1, len(head), left, Inches(TOP + cap_h + 0.15),
                                   width, Inches(0.3 * (len(rows) + 1))).table
    widths = widths or (1.75, 0.45, 1.1, 0.75, 1.05, 0.8, 0.75, 0.7)[:len(head)]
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
        if script == PARAMETERS:
            scripts.append(script)
            continue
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
    def about(script):
        lines = [f"Drawn {dt.date.today().isoformat()} by tools/make_explainer_slides.py. The "
                 f"figure is shown at the size it prints, {ps.PAGE_MM:.0f} mm wide, and then a row "
                 f"at a time with that row's legend under it; no text is smaller than "
                 f"{ps.MIN_PT:.0f} pt, and all of it is Arial."]
        if script in READS_DATA:
            lines.append(f"Recordings from the dataset {stamp['name']}.")
        lines += ["To edit a drawing: select it and choose Convert to Shape.",
                  "Drafts. Not for public release."]
        return lines

    cap_w = SLIDE_W - 2 * CAPTION_MARGIN
    add_about_slide(prs, blank)
    with tempfile.TemporaryDirectory() as scratch:
        scratch = Path(scratch)
        thumb = None
        for script in scripts:
            if script == PARAMETERS:
                add_parameters_slide(prs, blank, [f"Recordings from the dataset {stamp['name']}.",
                                                  "Drafts. Not for public release."])
                continue
            leg = legends[script]
            print(f"{leg['title']} ({script})", file=sys.stderr)
            fig = importlib.import_module(script).page_figure()
            save_page(fig, scratch / "whole.svg", scratch / "whole.png")   # checks the rules
            w, h = tuple(fig.get_size_inches())
            cap = whole_caption(leg)
            cap_h = caption_height([a + " " + b for a, b in cap], cap_w)
            if WHOLE_TOP + h + GAP + cap_h + BOTTOM > SLIDE_H:
                raise SystemExit(f"{script}: the whole figure ({h:.2f} in) and its caption "
                                 f"({cap_h:.2f} in) do not fit a slide")
            whole = prs.slides.add_slide(blank)
            add_svg_picture(whole, scratch / "whole.svg", scratch / "whole.png",
                            Inches((SLIDE_W - w) / 2), Inches(WHOLE_TOP), Inches(w), Inches(h))
            add_caption(whole, cap, Inches(CAPTION_MARGIN), Inches(WHOLE_TOP + h + GAP),
                        Inches(cap_w), Inches(SLIDE_H - WHOLE_TOP - h - GAP - BOTTOM))
            add_notes(whole, leg, about(script))
            if thumb is None:   # the deck's thumbnail is its first figure
                thumb = scratch / "thumb.png"
                shutil.copy(scratch / "whole.png", thumb)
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
                stem = f"{script}_{n}"
                svg, png = scratch / f"{stem}.svg", scratch / f"{stem}.png"
                w, h = ps.save_panel(fig, axes, (svg, png))
                cap = row_caption(leg, n + 1, group)
                cap_h = caption_height([a + " " + b for a, b in cap], cap_w)
                if w > ps.PAGE_W + 0.2 or TOP + h + GAP + cap_h + BOTTOM > SLIDE_H:
                    raise SystemExit(f"{script} panels {group} do not fit their slide")
                slide = prs.slides.add_slide(blank)
                add_svg_picture(slide, svg, png, Inches((SLIDE_W - w) / 2), Inches(TOP),
                                Inches(w), Inches(h))
                add_caption(slide, cap, Inches(CAPTION_MARGIN), Inches(TOP + h + 0.25),
                            Inches(cap_w), Inches(SLIDE_H - TOP - h - 0.25 - BOTTOM))
            # a figure's table follows its rows (Tony, 2026-12-09: "Figure 6 with its table
            # last"), its caption closed by what the values add up to, made with them
            # (round 3: two tables, the measures and then the drift test, each its own slide;
            # a build-time note closes its caption, after the conditions it needs; round 6,
            # roles 5, 8 and 11: the result came before the conditions were defined)
            for t in getattr(fig, "_page_tables", None) or []:
                if not leg[t["legend"]]:
                    raise SystemExit(f"{script}: a table but no {t['legend']} line in "
                                     f"{LEGENDS.name}")
                name, _, rest = leg[t["legend"]].partition(". ")
                caption = " ".join(x for x in (name + ".", rest, t["note"]) if x)
                add_table_slide(prs, blank, caption, t["head"], t["rows"], t.get("widths"))
        add_references_slide(prs, blank)
        out.mkdir(parents=True, exist_ok=True)
        path = out / artifact_name.build(artifact_name.load_codes(), type="explainer", ext="pptx",
                                         topic=topic,
                                         date=dt.date.today().strftime("%Y%m%d"))
        stamp_properties(prs, "Explainer figures", stamp["name"])
        prs.save(path)
        fix_app_properties(path, len(prs.slides), thumb)
    return path


def add_about_slide(prs, layout):
    """The opening slide: what the figures are, why they run in this order, how to read them."""
    from pptx.util import Inches, Pt

    slide = prs.slides.add_slide(layout)
    tf = text_box(slide, Inches(MARGIN), Inches(TOP), Inches(ps.PAGE_W), Inches(0.5))
    _run(tf.paragraphs[0], ABOUT_TITLE, bold=True, size=14)
    body = add_caption(slide, [("", a) for a in ABOUT_DECK], Inches(MARGIN), Inches(TOP + 0.6),
                       Inches(ps.PAGE_W), Inches(SLIDE_H - TOP - 0.6 - TOP))
    for par in body.paragraphs:
        par.space_after = Pt(8)
        for r in par.runs:
            r.font.size = Pt(ps.MIN_PT + 1)
    return slide


def add_references_slide(prs, layout):
    """The papers the captions cite, and what a reader of the whole deck should know about it."""
    slide = prs.slides.add_slide(layout)
    from pptx.util import Inches

    paragraphs = [("References.", ""), *(("", r) for r in REFERENCES)]
    tf = add_caption(slide, paragraphs, Inches(MARGIN), Inches(TOP), Inches(ps.PAGE_W),
                     Inches(SLIDE_H - 2 * TOP))
    from pptx.util import Pt

    for par in tf.paragraphs:
        par.space_after = Pt(6)
    return slide


def fix_app_properties(path: Path, n_slides: int, thumb: Path | None = None) -> None:
    """python-pptx's template says the deck is an on-screen show at 4:3 with no slides, saved by
    Macintosh PowerPoint 14 (docProps/app.xml), and carries a blank landscape thumbnail; say what
    it is: letter paper, portrait, its count of slides and of notes pages, made by this script,
    and its first figure as the thumbnail."""
    import io
    import shutil
    import zipfile

    from PIL import Image

    with zipfile.ZipFile(path) as z:
        n_notes = sum(1 for n in z.namelist()
                      if n.startswith("ppt/notesSlides/") and n.endswith(".xml"))
    jpeg = None
    if thumb is not None:
        im = Image.open(thumb).convert("RGB")
        im.thumbnail((256, 256))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
        jpeg = buf.getvalue()

    tmp = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "docProps/app.xml":
                text = data.decode("utf-8")
                text = re.sub(r"<PresentationFormat>.*?</PresentationFormat>",
                              "<PresentationFormat>Letter Paper (8.5x11 in)</PresentationFormat>",
                              text)
                text = re.sub(r"<Slides>\d+</Slides>", f"<Slides>{n_slides}</Slides>", text)
                text = re.sub(r"<Notes>\d+</Notes>", f"<Notes>{n_notes}</Notes>", text)
                text = re.sub(r"<Application>.*?</Application>",
                              "<Application>tools/make_explainer_slides.py</Application>", text)
                text = re.sub(r"<AppVersion>.*?</AppVersion>", "", text)
                text = re.sub(r"<TotalTime>\d+</TotalTime>", "", text)
                text = re.sub(r"<Words>\d+</Words>", "", text)
                text = re.sub(r"<Paragraphs>\d+</Paragraphs>", "", text)
                data = text.encode("utf-8")
            elif item.filename == "docProps/thumbnail.jpeg" and jpeg is not None:
                data = jpeg
            zout.writestr(item, data)
    shutil.move(tmp, path)


def stamp_properties(prs, title: str, dataset_name: str) -> None:
    """Replace the document properties python-pptx's built-in template carries.

    Without this every deck says it was created and last saved on 2013-01-27 by the library's
    author, which is what Tony saw in the file's details (2026-12-08)."""
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0, tzinfo=None)
    p = prs.core_properties
    p.created = p.modified = now
    p.author = p.last_modified_by = "tools/make_explainer_slides.py"
    p.title = title
    # no export name: it names treatments, and travels with any copy (round 6, role 10)
    p.subject = "Draft figures for internal use"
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

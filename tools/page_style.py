"""The page a journal figure is drawn for, and the checks it has to pass.

Tony, 2026-12-08, on the five explainer figures: *"These slides will be scrutinized. Ensure that no
font is smaller than 10pt. All fonts Arial. We should probably make these page width for JNE"*.
Journal of Neuroendocrinology (Wiley): page width taken as **174 mm (6.85 in)**, Tony's choice the
same day, because Wiley's author page could not be read to confirm it. It is one constant.

A figure drawn by ``page_figure()`` in a figure script is built at ``PAGE_W`` inches wide, at the
size it prints, so a point here is a point on the page. ``check()`` is what "no font smaller than
10pt, all Arial, nothing colliding" means in code; the slide builder refuses a figure that fails it.

Paper figures are Fritz's (ADR 2026-12-07-3f7e). These are drafts made here at Tony's request, to
be handed to Fritz with their legends.
"""
from __future__ import annotations

PAGE_MM = 174.0
PAGE_W = PAGE_MM / 25.4          # inches
MIN_PT = 10.0
LETTER_PT = 12.0                 # panel letters, bold
FONT = "Arial"


def setup():
    """Set matplotlib's defaults for a page figure. Call before drawing."""
    import matplotlib

    matplotlib.rcParams.update({
        "font.family": FONT, "font.size": MIN_PT, "axes.labelsize": MIN_PT,
        "xtick.labelsize": MIN_PT, "ytick.labelsize": MIN_PT, "legend.fontsize": MIN_PT,
        "axes.titlesize": MIN_PT, "svg.fonttype": "none", "pdf.fonttype": 42,
        "axes.linewidth": 0.8, "xtick.major.width": 0.8, "ytick.major.width": 0.8,
        "lines.linewidth": 1.0, "axes.spines.top": False, "axes.spines.right": False,
    })


def letter(ax, s, x=-0.02, y=1.0, fig=None):
    """A panel letter, bold, at the top left of the axes' whole decorated box."""
    ax.text(x, y, s, transform=ax.transAxes if fig is None else fig.transFigure,
            fontsize=LETTER_PT, fontweight="bold", ha="right", va="bottom", fontfamily=FONT)


def tag(s, *axes):
    """Mark the axes that make up panel ``s``, so the panel can be cut out on its own."""
    for ax in axes:
        ax._page_panel = s


def panels(fig) -> dict[str, list]:
    """{letter: [axes]} for every tagged panel, in letter order."""
    out = {}
    for ax in fig.findobj(lambda o: hasattr(o, "_page_panel")):
        out.setdefault(ax._page_panel, [])
        if ax not in out[ax._page_panel]:
            out[ax._page_panel].append(ax)
    return dict(sorted(out.items()))


def save_panel(fig, axes, paths, pad_in: float = 0.06, dpi: int = 200):
    """Save only ``axes`` (and their letters, twins and labels), cropped to them, at print size.

    Every other axes is hidden while saving, so the SVG holds this panel alone and Convert to
    Shape gives nothing from a neighbour. The figure's layout is frozen as drawn. Returns the
    (width, height) in inches."""
    from matplotlib.transforms import Bbox

    fig.canvas.draw()
    # Freeze the layout where the whole page put it: constrained layout runs again on every
    # save and, with the other panels hidden, would move this one out of the box cut for it.
    fig.set_layout_engine("none")
    r = fig.canvas.get_renderer()
    box = Bbox.union([b for ax in axes for a in [ax, *getattr(ax, "child_axes", [])]
                      if (b := a.get_tightbbox(r)) is not None])
    box = box.transformed(fig.dpi_scale_trans.inverted()).padded(pad_in)
    keep = {id(a) for ax in axes for a in [ax, *getattr(ax, "child_axes", [])]}
    others = [ax for ax in fig.findobj(lambda o: hasattr(o, "xaxis") and hasattr(o, "yaxis"))
              if id(ax) not in keep and ax.get_visible()]
    for ax in others:
        ax.set_visible(False)
    try:
        for path in paths:
            fig.savefig(path, bbox_inches=box, transparent=True,
                        **({"dpi": dpi} if str(path).endswith(".png") else {}))
    finally:
        for ax in others:
            ax.set_visible(True)
    return box.width, box.height


def _texts(fig):
    from matplotlib.text import Text


    r = fig.canvas.get_renderer()
    # Tick labels are kept for ticks outside the view as well, with stale boxes; only the ones
    # an axis actually draws count (``Axis._update_ticks``, what ``Axis.draw`` itself uses).
    drawn, all_ticks, owner = set(), set(), {}
    for ax in fig.findobj(lambda o: hasattr(o, "xaxis") and hasattr(o, "yaxis")):
        for axis in (ax.xaxis, ax.yaxis):
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                all_ticks.update((id(tick.label1), id(tick.label2)))
                # an inset's tick labels carry no ``.axes``; remember whose they are
                owner[id(tick.label1)] = owner[id(tick.label2)] = ax
            if not ax.axison or not ax.get_visible():
                continue
            for tick in axis._update_ticks():
                drawn.update((id(tick.label1), id(tick.label2)))
    out = []
    for t in fig.findobj(Text):
        if not t.get_visible() or not t.get_text().strip():
            continue
        if id(t) in all_ticks and id(t) not in drawn:
            continue
        ax = t.axes or owner.get(id(t))
        if ax is not None and not ax.get_visible():
            continue
        out.append((t, t.get_window_extent(r), ax))
    return out


def check(fig, pad_px: float = 0.0) -> list[str]:
    """Every way the figure breaks the page rules, as sentences; empty when it passes.

    Font size below ``MIN_PT``; a font family other than Arial; a figure wider than the page;
    two texts whose boxes overlap; a text that runs into an axes it does not belong to."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    if not hasattr(fig.canvas, "get_renderer"):
        FigureCanvasAgg(fig)
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    problems = []
    w = fig.get_size_inches()[0]
    if w > PAGE_W + 1e-6:
        problems.append(f"figure is {w:.2f} in wide; the page is {PAGE_W:.2f} in")
    texts = _texts(fig)
    for t, _, _ in texts:
        if t.get_fontsize() < MIN_PT - 1e-6:
            problems.append(f"{t.get_text()!r} is {t.get_fontsize():.1f} pt")
        fam = t.get_fontfamily()
        fam = fam[0] if isinstance(fam, (list, tuple)) else fam
        if fam not in (FONT, "sans-serif") or (fam == "sans-serif" and
                                                 _resolved(t) != FONT):
            problems.append(f"{t.get_text()!r} is in {fam}")
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            a, b = texts[i][1], texts[j][1]
            if a.width and b.width and a.expanded(1, 1).overlaps(b) and _area(a, b) > 4:
                problems.append(f"{texts[i][0].get_text()!r} overlaps {texts[j][0].get_text()!r}")
    for t, box, own in texts:
        for ax in fig.axes:
            if not ax.get_visible() or ax is own or (own is not None and _related(ax, own)):
                continue
            if _area(box, ax.get_window_extent(r)) > 4:
                problems.append(f"{t.get_text()!r} runs into another panel")
                break
    return problems


def _resolved(t):
    from matplotlib.font_manager import FontProperties, findfont
    from pathlib import Path

    name = Path(findfont(FontProperties(family=t.get_fontfamily()))).stem.lower()
    return FONT if name.startswith("arial") else name


def _area(a, b) -> float:
    w = min(a.x1, b.x1) - max(a.x0, b.x0)
    h = min(a.y1, b.y1) - max(a.y0, b.y0)
    return w * h if w > 0 and h > 0 else 0.0


def _related(a, b) -> bool:
    """Twins, secondary and inset axes share their parent's box on purpose."""
    return (a in getattr(b, "child_axes", []) or b in getattr(a, "child_axes", [])
            or a.bbox.bounds == b.bbox.bounds)

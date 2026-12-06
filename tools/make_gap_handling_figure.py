"""Figure: how each analysis in the estate treats a gap in a recording (2026-12-06).

A **gap** is time in a recording that holds no usable data: time that was not imaged, or a
window the reviewer blanked. Tony ruled on 2026-12-06 that blanked time is a gap throughout the
estate (ADR 2026-12-06-da74). This figure records what each analysis did with a gap on that day,
so the methods text can point at it and a later reader can see what changed.

It is a schematic, not data: no folder on disk yet declares a gap in ``imaging.csv`` (the DANDI
import predates the fixed importer, and the revised senktide/TTX export has not been re-shipped
with one). Every cell is a statement about code, and ``ROWS`` carries the file and line it came
from, so the figure and ``docs/methods/gap_handling.md`` can be checked against the repositories.

    python tools/make_gap_handling_figure.py --also docs/methods/figures

Writes ``explainer_gap-handling_20261206.png`` (name from ``tools/naming/artifact_name.py``) to
the darkroom by default and to ``--also``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figure_destination import add_arguments, save  # noqa: E402

NAME = "explainer_gap-handling_20261206.png"

# What a cell says happens, by kind. One fill per kind; the cell's text says the specifics.
KINDS = {
    "time":     ("counted as recording time", "#e8a39b"),
    "removed":  ("removed: cut, masked or out of the denominator", "#9fcfa8"),
    "bridged":  ("bridged with a straight line", "#f2d38a"),
    "nan":      ("left as NaN", "#a9c4e8"),
    "zero":     ("filled with zeros", "#c9b3dd"),
    "refused":  ("refused: the analysis does not run", "#9a9a9a"),
    "kept":     ("kept as it is", "#e6e6e6"),
    "na":       ("not seen by this analysis", "#ffffff"),
}

COLUMNS = ["time in the gap", "event inside the gap", "event that runs into the gap",
           "trace samples in the gap"]

# (repository, analysis, status, [(kind, text) per column], sources). Sources are what the
# methods text cites; they are not drawn.
ROWS = [
    ("interface2", "export to fireflies", "default branch",
     [("removed", "out of the duration"), ("removed", "dropped"),
      ("kept", "kept unless peak inside"), ("na", "")],
     "if2_export_pilot_fsw.m:62-69, 190, 232-233; if2_export_pilot_fireflies.m:68, 158-164"),
    ("interface2", "export to bugarach", "default branch",
     [("time", "no imaging.csv written"), ("removed", "dropped, listed"),
      ("kept", "kept unless peak inside"), ("na", "")],
     "if2_pilot_export_eval.m:86-125 (local_blank)"),
    ("interface2", "coordination-rate export", "default branch",
     [("time", "nominal window"), ("kept", ""), ("kept", ""), ("na", "")],
     "run_coord_rate_export.m:123 (no blank handling)"),
    ("interface2", "export to colonel_kernel (v2)", "default branch",
     [("na", ""), ("kept", "spikes kept"), ("kept", "spikes kept"), ("bridged", "")],
     "if2_export_kernel_lab.m:13, 20, 63-65, 211"),
    ("interface2", "reading jsMLspike results", "default branch",
     [("removed", "observed time only"), ("removed", "dropped"), ("na", ""), ("na", "")],
     "if2_jsmlspike_slice.m:147, 152; if2_jsmlspike_rates.m:31, 36"),
    ("fireflies", "rates and mixed models", "default branch",
     [("removed", "duration as exported"), ("removed", "as exported"),
      ("kept", "as exported"), ("na", "")],
     "td/stats-pairs5-joint.R:77, 135; td/fig-pairs5.R:220-223; 01-scripts/load_raw.R:135-137"),
    ("bugarach", "loading a folder", "default branch",
     [("na", ""), ("refused", "folder refused"), ("refused", "folder refused"), ("na", "")],
     "src/bugarach/io.py:710-715; src/bugarach/imaging.py (validate)"),
    ("bugarach", "detection, nulls, rates, viewers", "default branch",
     [("time", "shifts land in it"), ("na", "removed upstream"), ("kept", ""), ("na", "")],
     "no caller of imaging.splice outside tests/test_imaging.py"),
    ("bugarach", "splicing (imaging.splice)", "built, not called",
     [("removed", "spliced out, padded"), ("na", ""), ("na", ""), ("na", "")],
     "src/bugarach/imaging.py (Spliced, splice, pieces)"),
    ("jsMLspike", "default", "default branch",
     [("refused", "window not run"), ("refused", ""), ("refused", ""), ("refused", "")],
     "src/driver.js:145, 232-233"),
    ("jsMLspike", "'as-data'", "default branch",
     [("kept", "not in coverage"), ("kept", "flagged inMask"), ("kept", ""),
      ("bridged", "run as data")],
     "src/driver.js:145, 326, 337-338"),
    ("jsMLspike", "gap mode (opt-in)", "unmerged, PR #5",
     [("removed", "rates on observed time"), ("removed", "counted per gap, no time"),
      ("kept", ""), ("removed", "no likelihood term")],
     "branch gap-mode-973d d949e52: src/mlspike.js:151, 305; src/autocal.js:147-166; "
     "src/driver.js:249, 346-363"),
    ("colonel_kernel", "Tab 2 deconvolution and STA", "default branch",
     [("na", ""), ("na", ""), ("na", ""), ("zero", "0 in fit; NaN in STA")],
     "src/lib/Tab2.svelte:517-522; src/lib/core/region-recovery.js:151-152"),
    ("colonel_kernel", "lab recording, contract v3", "unmerged branch",
     [("na", ""), ("kept", "spikes kept"), ("kept", "spikes kept"),
      ("nan", "masked in fit; F0 bridged")],
     "branch lab-contract-v3 b424333, a9a3999: src/lib/lab/recording.js:229-275, "
     "extraction.js:135, compare.js:20, 48, 70, 137; src/lib/core/sta.js:133-147"),
]


def _min_label(sec: float) -> str:
    m, s = divmod(int(round(sec)), 60)
    if m == 0:
        return f"{s}s"
    return f"{m}m" if s == 0 else f"{m}m{s:02d}s"


def _schematic(ax) -> None:
    """Figure 1A: one stretch of recording, one gap, and the three events the columns name."""
    t_end, g0, g1 = 300.0, 150.0, 180.0
    ax.add_patch(Rectangle((0, 0.35), g0, 0.3, color="black"))
    ax.add_patch(Rectangle((g1, 0.35), t_end - g1, 0.3, color="black"))
    ax.add_patch(Rectangle((g0, 0.35), g1 - g0, 0.3, facecolor="white", edgecolor="black",
                           hatch="////", linewidth=0.8))
    # events: an interval from onset to end of width, in a lane above the recording bar
    events = [(70, 8, "event before the gap"), (140, 18, "event that runs into the gap"),
              (160, 7, "event inside the gap")]
    for i, (on, w, label) in enumerate(events):
        y = 0.95 + 0.32 * i
        ax.plot([on, on + w], [y, y], color="black", linewidth=2.5, solid_capstyle="butt")
        ax.plot([on], [y], marker="v", color="black", markersize=5)
        ax.text(on + w + 4, y, label, va="center", ha="left", fontsize=8)
    ax.text((g0 + g1) / 2, 0.15, "gap", ha="center", va="center", fontsize=8)
    ax.set_xlim(0, t_end)
    ax.set_ylim(0, 2.0)
    ax.set_yticks([])
    ax.set_ylabel("recording", fontsize=8)
    ticks = [0, 60, 120, 180, 240, 300]
    ax.set_xticks(ticks, [_min_label(t) for t in ticks], fontsize=8)
    ax.set_xlabel("time (schematic)", fontsize=8)
    ax.tick_params(direction="out")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)


def _matrix(ax) -> None:
    """Figure 1B: one row per analysis, one column per thing a gap can touch."""
    n = len(ROWS)
    ncol = len(COLUMNS)
    for r, (repo, analysis, status, cells, _src) in enumerate(ROWS):
        y = n - 1 - r
        for c, (kind, text) in enumerate(cells):
            ax.add_patch(Rectangle((c, y), 1, 1, facecolor=KINDS[kind][1], edgecolor="white",
                                   linewidth=2))
            if text:
                ax.text(c + 0.5, y + 0.5, text, ha="center", va="center", fontsize=6.5)
        ax.text(ncol + 0.08, y + 0.5, status, ha="left", va="center", fontsize=7,
                style="normal" if status == "default branch" else "italic")
        ax.text(-0.08, y + 0.5, f"{repo} · {analysis}", ha="right", va="center", fontsize=7.5)
    # a rule between repositories
    for r in range(1, n):
        if ROWS[r][0] != ROWS[r - 1][0]:
            ax.plot([-3.2, ncol + 1.2], [n - r, n - r], color="black", linewidth=0.6,
                    clip_on=False)
    for c, name in enumerate(COLUMNS):
        ax.text(c + 0.5, n + 0.15, name, ha="center", va="bottom", fontsize=7.5)
    ax.text(ncol + 0.08, n + 0.15, "status", ha="left", va="bottom", fontsize=7.5)
    ax.set_xlim(0, ncol)
    ax.set_ylim(0, n)
    ax.axis("off")


def build():
    fig = plt.figure(figsize=(11, 8.6))
    ax_a = fig.add_axes([0.30, 0.80, 0.42, 0.13])
    ax_b = fig.add_axes([0.30, 0.10, 0.52, 0.62])
    _schematic(ax_a)
    _matrix(ax_b)
    fig.text(0.02, 0.965, "Figure 1. How each analysis treats a gap, on 6 December 2026",
             fontsize=11, weight="bold")
    fig.text(0.02, 0.925, "A", fontsize=11, weight="bold")
    fig.text(0.02, 0.745, "B", fontsize=11, weight="bold")
    # legend: the kinds, in two rows under the matrix
    for i, (kind, (label, colour)) in enumerate(KINDS.items()):
        row, col = divmod(i, 4)
        x, y = 0.02 + col * 0.245, 0.055 - row * 0.03
        fig.patches.append(Rectangle((x, y - 0.008), 0.012, 0.016, facecolor=colour,
                                     edgecolor="#555555", linewidth=0.5,
                                     transform=fig.transFigure))
        fig.text(x + 0.016, y, label, fontsize=7, va="center")
    return fig


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    add_arguments(ap)
    a = ap.parse_args(argv)
    fig = build()
    save(fig, NAME, a, subfolder="gap-handling", dpi=200)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

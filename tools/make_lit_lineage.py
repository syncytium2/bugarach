"""Draw how a method's parts evolved through the literature as a narrative chart.

Each *thread* (a methodological tradition, or a component a detector is built from) is a
line running left to right through the years. A paper is a node on the threads it belongs
to: where one paper belongs to several threads, their lines draw together through it and
run apart again after. Every thread runs on to its name at the right edge.

This repository's own work is drawn separately, as nodes on rows below the threads. A node
connects only to the threads it uses, and each connection is drawn from the paper our code
or documents cite for that use, dated by the commit that first cited it. A link first made
on the day named by ``ours.identified`` is dashed, so the chart does not imply the work was
built on it; a resemblance recognised after the design is dotted.

Input is any citation graph in this shape (064 apv's ``graph/`` folder, or a curated set):

    papers.json   [{id, title, first_author, year, held, shelf, threads: [...]}, ...]
    edges.json    [{from, to}, ...]   "from" cites "to"; ends by id or OpenAlex id
    threads.json  {threads: [{id, label, about, aliases, origin, outside, dashed, match}],
                   ours: {label, identified, nodes: [{id, label, year, date, about,
                          links: [{thread, paper, since, source, kind}]}]}}

The chart fits one screen width (``--width``): years are spaced by how many papers they
hold, and a run of empty years is cut out and marked on the axis. Citations sit below the
chart as short labels, staggered over up to four rows, each joined to its node by a thin
leader; a paper whose label does not fit keeps its hover title and is counted in the notes.

    python tools/make_lit_lineage.py                                   # seed, into the darkroom
    python tools/make_lit_lineage.py --graph <dir> --assign tools/lit_lineage_seed/papers.json \\
        --threads tools/lit_lineage_seed/threads.json --min-held-citers 2
    python tools/make_lit_lineage.py --graph <dir> --assign tools/lit_lineage_detectors/papers.json \\
        --threads tools/lit_lineage_detectors/threads.json --only-assigned --topic detector-lineage
"""
from __future__ import annotations

import argparse
import html
import json
import sys
import unicodedata
from datetime import date
from pathlib import Path

SEED = Path(__file__).resolve().parent / "lit_lineage_seed"
OUT_FOLDER = "2026-12-16-lit-lineage"
# Name built with armory tools/naming:
#   artifact_name.py build --type explainer --topic <topic> --ext html --date <YYYYMMDD>
NAME = "explainer_{topic}_{date}.html"

# Categorical slots, fixed order (dataviz reference palette; adjacent pairs validated).
LIGHT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
DARK = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]

WIDTH = 1400        # px, the whole figure
GAP_IN = 7          # px between lines passing through the same paper
GAP_OUT = 22        # px between lines that are not
NODE_R = 4          # px, node half-width
BREAK_RUN = 4       # this many empty years in a row are cut out of the axis
BREAK_PX = 18       # px the cut takes
EMPTY_FRAC = 0.3    # an empty year's width, in paper slots
FAN_DX = 34         # px from the plot's right end to the threads' names
FAN_ROW = 15        # px between thread names
CHAR_PX = 6.1       # px per character at the label size, for fitting
LABEL_ROWS = 4
LABEL_ROW_H = 15
OURS_ROW_H = 19
MARGIN_L, MARGIN_T = 24, 14


# --------------------------------------------------------------------- input
def load(graph: Path | None, threads_file: Path | None):
    src = graph or SEED
    papers = json.loads((src / "papers.json").read_text(encoding="utf-8"))
    edges_path = src / "edges.json"
    raw_edges = json.loads(edges_path.read_text(encoding="utf-8")) if edges_path.exists() else []
    # an edge end may name a paper by its id or by its OpenAlex work id
    alias = {str(p["openalex"]): str(p["id"]) for p in papers if p.get("openalex")}
    edges = []
    for e in raw_edges:
        a, b = (e["from"], e["to"]) if isinstance(e, dict) else (e[0], e[1])
        edges.append((alias.get(str(a), str(a)), alias.get(str(b), str(b))))
    if threads_file is None and graph is None:
        threads_file = SEED / "threads.json"
    if threads_file is None and (src / "threads.json").exists():
        threads_file = src / "threads.json"
    spec = json.loads(threads_file.read_text(encoding="utf-8")) if threads_file else {}
    return papers, edges, spec


def plain(s) -> str:
    """Lower case, accents dropped: 'Grün' and 'Grun' compare equal."""
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()


def surname(name: str) -> str:
    parts = str(name).replace(",", " ").split()
    return parts[-1] if parts else "?"


def short(p) -> str:
    """The name a citation label uses: the paper's own ``short`` if set, else the surname."""
    return p.get("short") or surname(p.get("first_author", ""))


def canonical(papers, spec):
    """Map each paper's thread tags through the aliases declared in threads.json."""
    canon = {a: t["id"] for t in spec.get("threads", []) for a in [t["id"], *t.get("aliases", [])]}
    return [{**p, "threads": [canon.get(t, t) for t in (p.get("threads") or [])]} for p in papers]


def overlay(papers, curated):
    """Curated thread assignments replace the graph's own for the papers they name.

    A curated paper is found in the graph by DOI (the graph's ids are DOI URLs), or else by
    first author's surname and year; when that names several, the one on the shelf. A curated
    paper the graph does not hold is added. The curated id is kept as ``curated_id`` so the
    links in threads.json can name papers by it. Returns (papers, report lines).
    """
    by_doi = {plain(p["id"]).split("doi.org/")[-1]: i for i, p in enumerate(papers)}
    by_name: dict[tuple, list[int]] = {}
    for i, p in enumerate(papers):
        by_name.setdefault((plain(surname(p.get("first_author", ""))), p.get("year")), []).append(i)
    out, report = list(papers), []
    for c in curated:
        hit = by_doi.get(plain(c.get("doi", "")) or "\0")
        # a DOI is decisive: a curated paper with one the graph lacks is added, never matched
        # by name (CICADA's Zenodo record would otherwise take the graph's other Denis 2020)
        if hit is None and not c.get("doi"):
            cands = by_name.get((plain(surname(c.get("first_author", ""))), c.get("year")), [])
            held = [i for i in cands if papers[i].get("held")]
            pick = held if len(held) == 1 else cands if len(cands) == 1 else []
            hit = pick[0] if pick else None
            if len(cands) > 1 and not pick:
                report.append(f"{c['id']}: {len(cands)} graph papers by {c.get('first_author')} "
                              f"{c.get('year')}; none picked, curated paper added")
        if hit is None:
            out.append({**c, "added_from": "curated", "curated_id": c["id"]})
        else:
            out[hit] = {**out[hit], "threads": list(c["threads"]), "curated": True, "curated_id": c["id"],
                        **({"short": c["short"]} if c.get("short") else {})}
    return out, report


def apply_rules(papers, spec):
    """Add a thread to the papers its ``match`` rule names; return the ids a rule force-keeps.

    match: {"authors": [surnames], "title_any": [phrases], "since": year, "until": year}
    A paper matches by first author's surname or by a phrase in its title, within the years.
    With "keep": true the matched papers are shown whatever the citation filter says.
    """
    keep: set[str] = set()
    for t in spec.get("threads", []):
        m = t.get("match")
        if not m:
            continue
        authors = {plain(a) for a in m.get("authors", [])}
        phrases = [plain(s) for s in m.get("title_any", [])]
        lo, hi = m.get("since", -10**6), m.get("until", 10**6)
        for p in papers:
            y = p.get("year")
            if y in (None, "") or not lo <= int(y) <= hi:
                continue
            title = plain(p.get("title", ""))
            if plain(surname(p.get("first_author", ""))) in authors or any(s in title for s in phrases):
                if t["id"] not in p["threads"]:
                    p["threads"] = [*p["threads"], t["id"]]
                if t.get("keep"):
                    keep.add(str(p["id"]))
    return keep


def select(papers, edges, min_cited: int = 0, min_held_citers: int = 0, keep=frozenset(),
           only_assigned: bool = False):
    """Keep papers on the shelf, papers a rule or the curated file names, and papers cited enough.

    min_cited: cited at least N times within the graph.
    min_held_citers: cited by at least N papers on the shelf.
    only_assigned: keep the curated papers and nothing else.
    """
    if only_assigned:
        return [p for p in papers if p.get("curated") or p.get("added_from")]
    if min_cited <= 0 and min_held_citers <= 0:
        return papers
    held = {str(p["id"]) for p in papers if p.get("held")}
    n: dict[str, int] = {}
    nh: dict[str, int] = {}
    for a, b in edges:
        n[b] = n.get(b, 0) + 1
        if a in held:
            nh[b] = nh.get(b, 0) + 1
    out = []
    for p in papers:
        i = str(p["id"])
        if p.get("held") or i in keep or p.get("curated") or p.get("added_from"):
            out.append(p)
        elif min_cited > 0 and n.get(i, 0) >= min_cited:
            out.append(p)
        elif min_held_citers > 0 and nh.get(i, 0) >= min_held_citers:
            out.append(p)
    return out


# -------------------------------------------------------------------- layout
def _smooth(a: float, b: float, t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return a + (b - a) * t * t * (3 - 2 * t)


def build(papers, edges, spec, width: int = WIDTH):
    """Return the layout: x of every paper and of our nodes, thread heights, label rows."""
    tspec = {t["id"]: t for t in spec.get("threads", [])}
    declared = list(tspec)
    labels = {t: tspec[t].get("label", t) for t in declared}
    about = {t: tspec[t].get("about", "") for t in declared}
    unrooted = {t for t in declared if tspec[t].get("origin") == "not established"}
    outside = {t for t in declared if tspec[t].get("outside")}
    dashed = {t for t in declared if tspec[t].get("dashed")}
    ours_spec = spec.get("ours") or {}
    ours = sorted(ours_spec.get("nodes", []), key=lambda n: (str(n.get("date", n["year"])), n["id"]))
    used = {lk["thread"] for n in ours for lk in n.get("links", [])}

    undated = [p for p in canonical(papers, spec) if p.get("year") in (None, "")]
    papers = sorted((p for p in canonical(papers, spec) if p.get("year") not in (None, "")),
                    key=lambda p: (int(p["year"]), str(p["id"])))
    seen: list[str] = []
    for p in papers:
        for t in p.get("threads") or []:
            if t not in seen:
                seen.append(t)
    if declared:
        threads = [t for t in declared if t in seen or t in used or t in unrooted]
        unknown = sorted(set(seen) - set(declared))
    else:
        threads, unknown = list(seen), []
    for t in threads:
        labels.setdefault(t, t)
        about.setdefault(t, "")

    events, off = [], []
    for p in papers:
        g = [t for t in threads if t in (p.get("threads") or [])]
        if g:
            events.append({"paper": p, "group": g, "year": int(p["year"])})
        else:
            off.append(p)
    if not events and not ours:
        raise SystemExit("no paper is on a known thread and no node of ours: nothing to draw")

    # ---- x: one screen wide; years as wide as their papers; long empty runs cut out
    fan_w = FAN_DX + 10 + CHAR_PX * max((len(labels[t]) for t in threads), default=8)
    x_end = width - fan_w
    years = [e["year"] for e in events] + [int(n["year"]) for n in ours]
    y0, y1 = min(years), max(years)
    count: dict[int, int] = {}
    for y in years:
        count[y] = count.get(y, 0) + 1
    segs: list[tuple[str, int, int]] = []      # (kind, first year, last year)
    yr = y0
    while yr <= y1:
        if count.get(yr):
            segs.append(("year", yr, yr))
            yr += 1
            continue
        run_end = yr
        while run_end + 1 <= y1 and not count.get(run_end + 1):
            run_end += 1
        if run_end - yr + 1 >= BREAK_RUN:
            segs.append(("break", yr, run_end))
        else:
            segs.extend(("year", y, y) for y in range(yr, run_end + 1))
        yr = run_end + 1
    n_breaks = sum(1 for s in segs if s[0] == "break")
    units = sum(count.get(a, 0) + EMPTY_FRAC for k, a, _ in segs if k == "year")
    slot = (x_end - MARGIN_L - BREAK_PX * n_breaks) / units
    year_x: dict[int, float] = {}
    breaks: list[tuple[float, float, int, int]] = []
    x = float(MARGIN_L)
    for k, a, b in segs:
        if k == "break":
            breaks.append((x, x + BREAK_PX, a, b))
            for y in range(a, b + 1):
                year_x[y] = x
            x += BREAK_PX
        else:
            year_x[a] = x
            x += slot * (count.get(a, 0) + EMPTY_FRAC)
    k_in_year: dict[int, int] = {}
    for item in [*events, *({"ours": n, "year": int(n["year"])} for n in ours)]:
        k = k_in_year.get(item["year"], 0)
        k_in_year[item["year"]] = k + 1
        item["x"] = year_x[item["year"]] + slot * (EMPTY_FRAC / 2 + k + 0.5)
        if "ours" in item:
            item["ours"]["x"] = item["x"]

    # ---- keyframes: where the order can change (a thread enters, or a paper joins threads)
    first: dict[str, int] = {}
    for i, e in enumerate(events):
        for t in e["group"]:
            first.setdefault(t, i)
    keys = []
    start = [t for t in threads if t in unrooted or t not in first]
    if start:
        keys.append({"x": float(MARGIN_L), "group": [], "enter": start})
    for i, e in enumerate(events):
        enter = [t for t in e["group"] if first.get(t) == i and t not in start]
        if len(e["group"]) > 1 or enter:
            keys.append({"x": e["x"], "group": e["group"], "enter": enter, "event": i})
    order: list[str] = []
    prev: dict[str, float] = {}
    for kf in keys:
        active = order + [t for t in kf["enter"] if t not in order]
        pos = {t: j for j, t in enumerate(order)}
        members = kf["group"]
        known = [pos[t] for t in members if t in pos]
        centre = sum(known) / len(known) if known else len(order)
        key = {}
        for t in active:
            if t in members:
                key[t] = (centre, 0, members.index(t))
            else:
                p = pos.get(t, len(order) + threads.index(t))
                key[t] = (p, -1 if p < centre else 1, threads.index(t))
        order = sorted(active, key=lambda t: key[t])
        y, last_t, laid = 0.0, None, {}
        for t in order:
            if last_t is not None:
                y += GAP_IN if (t in members and last_t in members) else GAP_OUT
            laid[t] = y
            last_t = t
        old = [t for t in order if t in prev]
        if old:
            shift = (sum(prev[t] for t in old) - sum(laid[t] for t in old)) / len(old)
            laid = {t: v + shift for t, v in laid.items()}
        prev = laid
        kf["laid"] = laid
    top = min(min(k["laid"].values()) for k in keys) if keys else 0.0
    bottom = max(max(k["laid"].values()) for k in keys) if keys else 0.0
    band = max(bottom - top, FAN_ROW * (len(threads) - 1), 40)
    pad = (band - (bottom - top)) / 2
    for kf in keys:
        kf["laid"] = {t: v - top + MARGIN_T + pad for t, v in kf["laid"].items()}
    pts: dict[str, list[tuple[float, float]]] = {t: [] for t in threads}
    for kf in keys:
        for t, v in kf["laid"].items():
            pts[t].append((kf["x"], v))
    for t in threads:
        if pts[t]:
            pts[t].append((x_end, pts[t][-1][1]))

    def y_at(t: str, xq: float) -> float | None:
        p = pts.get(t) or []
        if not p or xq < p[0][0] - 1e-6:
            return None
        for (xa, ya), (xb, yb) in zip(p, p[1:]):
            if xa - 1e-6 <= xq <= xb + 1e-6:
                return ya if xb - xa < 1e-9 else _smooth(ya, yb, (xq - xa) / (xb - xa))
        return p[-1][1]

    for e in events:
        ys = [y_at(t, e["x"]) for t in e["group"]]
        e["ymin"], e["ymax"] = min(ys), max(ys)

    # ---- our rows, then citation rows, then the axis
    y_band_end = MARGIN_T + band
    y_ours = y_band_end + 30
    for j, n in enumerate(ours):
        n["y"] = y_ours + j * OURS_ROW_H
    y_lab = (y_ours + (len(ours) - 1) * OURS_ROW_H + 30) if ours else y_band_end + 26

    by_id: dict[str, dict] = {}
    for e in events:
        by_id[str(e["paper"]["id"])] = e
        if e["paper"].get("curated_id"):
            by_id[str(e["paper"]["curated_id"])] = e
    identified = str(ours_spec.get("identified", ""))
    links = []
    for n in ours:
        for lk in n.get("links", []):
            t = lk["thread"]
            if t not in threads:
                continue
            e = by_id.get(str(lk.get("paper", ""))) if lk.get("paper") else None
            if e is not None:
                xs = e["x"]
                ys_ = y_at(t, xs) if t in e["group"] else (e["ymin"] + e["ymax"]) / 2
            else:
                xs = max(MARGIN_L, n["x"] - 30)
                ys_ = y_at(t, xs)
                if ys_ is None:
                    xs, ys_ = (pts[t][0] if pts[t] else (MARGIN_L, y_band_end))
            kind = lk.get("kind") or ("identified" if identified and str(lk.get("since", "")) >= identified
                                      else "cites")
            links.append({"node": n["id"], "thread": t, "paper": e["paper"]["id"] if e else None,
                          "x0": xs, "y0": ys_, "x1": n["x"], "y1": n["y"], "kind": kind,
                          "since": lk.get("since", ""), "source": lk.get("source", ""),
                          "what": lk.get("what", "")})
            if e is not None:
                e["linked"] = True

    # citation labels: linked papers first, then those on the shelf, then the rest
    lo, hi = float(MARGIN_L), x_end + FAN_DX
    rows: list[list[tuple[float, float]]] = [[] for _ in range(LABEL_ROWS)]
    order_lab = sorted(range(len(events)), key=lambda i: (not events[i].get("linked"),
                                                           not events[i]["paper"].get("held"),
                                                           events[i]["x"]))
    unlabelled = 0
    for i in order_lab:
        e = events[i]
        text = f'{short(e["paper"])} {e["paper"].get("year", "")}'
        w = CHAR_PX * len(text) + 4
        a = min(max(e["x"] - w / 2, lo), hi - w)
        for r, row in enumerate(rows):
            if all(a + w + 3 <= b0 or a >= b1 + 3 for b0, b1 in row):
                row.append((a, a + w))
                e["label"] = {"text": text, "x": a + w / 2, "row": r,
                              "y": y_lab + r * LABEL_ROW_H}
                break
        else:
            unlabelled += 1
    y_axis = y_lab + LABEL_ROWS * LABEL_ROW_H + 8
    height = y_axis + 34

    ids = {str(e["paper"]["id"]) for e in events}
    cites: dict[str, list[str]] = {}
    cited: dict[str, list[str]] = {}
    for a, b in edges:
        if a in ids and b in ids:
            cites.setdefault(a, []).append(b)
            cited.setdefault(b, []).append(a)
    return {"threads": threads, "labels": labels, "about": about, "events": events,
            "pts": pts, "y_at": y_at, "outside": outside, "dashed": dashed, "unrooted": unrooted,
            "ours": ours, "ours_label": ours_spec.get("label", "This repository"),
            "identified": identified, "links": links,
            "width": width, "height": height, "x_end": x_end, "year_x": year_x, "breaks": breaks,
            "y0": y0, "y1": y1, "y_axis": y_axis, "y_lab": y_lab, "top": MARGIN_T,
            "off": off, "undated": undated, "unknown": unknown, "unlabelled": unlabelled,
            "cites": cites, "cited": cited, "n_edges": len(edges)}


# -------------------------------------------------------------------- render
def _poly(points) -> str:
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points)


def _thread_points(L, t, x_from: float, x_to: float, step: float = 3.0):
    out, x = [], x_from
    while x < x_to:
        y = L["y_at"](t, x)
        if y is not None:
            out.append((x, y))
        x += step
    y = L["y_at"](t, x_to)
    if y is not None:
        out.append((x_to, y))
    return out


def svg(L) -> str:
    esc = html.escape
    ev, W, H, x_end = L["events"], L["width"], L["height"], L["x_end"]
    out = [f'<svg id="chart" xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" '
           f'viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-labelledby="fig1-cap">']
    ya = L["y_axis"]
    # ticks: decades, plus the first year, never closer than 36 px; breaks marked on the axis
    out.append('<g class="axis">')
    last_tick = -1e9
    for yr, x in sorted(L["year_x"].items()):
        if any(a <= yr <= b for _, _, a, b in L["breaks"]):
            continue
        if (yr % 10 == 0 or yr == L["y0"]) and x - last_tick >= 36:
            out.append(f'<line class="grid" x1="{x:.1f}" x2="{x:.1f}" y1="{L["top"]}" y2="{ya}"/>')
            out.append(f'<text class="tick" x="{x:.1f}" y="{ya + 16}" text-anchor="middle">{yr}</text>')
            last_tick = x
    out.append(f'<line class="base" x1="{MARGIN_L}" x2="{x_end:.1f}" y1="{ya}" y2="{ya}"/>')
    for xa, xb, a, b in L["breaks"]:
        out.append(f'<rect class="brk" x="{xa + 2:.1f}" y="{ya - 4}" width="{xb - xa - 4:.1f}" height="8"/>')
        for dx in (5, 10):
            out.append(f'<line class="brkmark" x1="{xa + dx - 2:.1f}" y1="{ya + 5}" x2="{xa + dx + 2:.1f}" y2="{ya - 5}"/>')
    out.append(f'<text class="tick" x="{x_end:.1f}" y="{ya + 30}" text-anchor="end">year of publication '
               f'(widened where papers are dense; ⫽ marks years cut out)</text>')
    out.append('</g>')

    # leaders under everything else
    out.append('<g class="leaders">')
    for e in ev:
        lab = e.get("label")
        if lab:
            out.append(f'<line class="leader" data-id="{esc(str(e["paper"]["id"]))}" x1="{e["x"]:.1f}" '
                       f'y1="{e["ymax"] + NODE_R:.1f}" x2="{e["x"]:.1f}" y2="{lab["y"] - 10:.1f}"/>')
    out.append('</g>')

    # threads, then their names fanned at the right edge
    ends = {t: L["pts"][t][-1][1] for t in L["threads"] if L["pts"][t]}
    by_end = sorted(ends, key=lambda t: ends[t])
    mid = sum(ends.values()) / len(ends) if ends else 0
    fan = {t: mid + (j - (len(by_end) - 1) / 2) * FAN_ROW for j, t in enumerate(by_end)}
    for t in L["threads"]:
        p = L["pts"][t]
        if not p:
            continue
        cls = L["ink"][t] + (" dashed" if t in L["dashed"] else "")
        x_first_paper = next((e["x"] for e in ev if t in e["group"]), None)
        if t in L["unrooted"]:
            stub_end = x_first_paper if x_first_paper is not None else x_end
            out.append(f'<path class="thread {cls} unrooted" data-thread="{esc(t)}" '
                       f'd="{_poly(_thread_points(L, t, p[0][0], stub_end))}"/>')
            out.append(f'<text class="origin" x="{p[0][0]:.1f}" y="{p[0][1] - 4:.1f}">origin not established</text>')
            solid_from = stub_end
        else:
            solid_from = p[0][0] - 6
        body = _thread_points(L, t, max(solid_from, p[0][0]), x_end)
        if t not in L["unrooted"]:
            body = [(p[0][0] - 6, p[0][1])] + body
        fx = x_end + FAN_DX
        tail = [(x_end + d, _smooth(p[-1][1], fan[t], d / FAN_DX)) for d in range(2, FAN_DX + 1, 2)]
        if body:
            out.append(f'<path class="thread {cls}" data-thread="{esc(t)}" d="{_poly(body + tail)}"/>')
        out.append(f'<text class="tlabel" x="{fx + 6:.1f}" y="{fan[t] + 4:.1f}">{esc(L["labels"][t])}</text>')

    # links from cited papers to our nodes
    for lk in L["links"]:
        x0, y0, x1, y1 = lk["x0"], lk["y0"], lk["x1"], lk["y1"]
        d = (f'M{x0:.1f},{y0:.1f} C{x0:.1f},{(y0 + y1) / 2:.1f} {x1 - (x1 - x0) * 0.25:.1f},{y1:.1f} '
             f'{x1 - 6:.1f},{y1:.1f}')
        out.append(f'<path class="link {L["ink"][lk["thread"]]} {lk["kind"]}" data-node="{esc(lk["node"])}" '
                   f'data-paper="{esc(str(lk["paper"] or ""))}" d="{d}"/>')

    # paper nodes
    for e in ev:
        p = e["paper"]
        pid = esc(str(p["id"]))
        x, a, b = e["x"], e["ymin"], e["ymax"]
        held = "held" if p.get("held") else "not-held"
        out.append(f'<g class="node {held}" data-id="{pid}" tabindex="0">')
        out.append(f'<rect class="hit" x="{x - 6:.1f}" y="{a - 8:.1f}" width="12" height="{b - a + 16:.1f}"/>')
        out.append(f'<rect class="pill" x="{x - NODE_R:.1f}" y="{a - NODE_R:.1f}" width="{2 * NODE_R}" '
                   f'height="{b - a + 2 * NODE_R:.1f}" rx="{NODE_R}"/>')
        out.append('</g>')
        lab = e.get("label")
        if lab:
            out.append(f'<text class="plabel" data-id="{pid}" x="{lab["x"]:.1f}" y="{lab["y"]:.1f}" '
                       f'text-anchor="middle">{esc(lab["text"])}</text>')

    # our nodes
    if L["ours"]:
        y_head = L["ours"][0]["y"] - 14
        x_head = min(o["x"] for o in L["ours"]) + 10
        out.append(f'<text class="ourshead" x="{x_head:.1f}" y="{y_head:.1f}">{esc(L["ours_label"])}</text>')
    for n in L["ours"]:
        out.append(f'<g class="ours" data-ours="{esc(n["id"])}" tabindex="0">')
        out.append(f'<rect class="hit" x="{n["x"] - 9:.1f}" y="{n["y"] - 9:.1f}" width="18" height="18"/>')
        out.append(f'<rect class="onode" x="{n["x"] - 5:.1f}" y="{n["y"] - 5:.1f}" width="10" height="10" '
                   f'transform="rotate(45 {n["x"]:.1f} {n["y"]:.1f})"/>')
        out.append(f'<text class="olabel" x="{n["x"] + 10:.1f}" y="{n["y"] + 4:.1f}">{esc(n["label"])}</text>')
        out.append('</g>')
    out.append('</svg>')
    return "\n".join(out)


CSS = """
.viz-root{color-scheme:light;--surface-1:#fff;--page:#f9f9f9;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--base:#c2c2c2;--lead:#d4d4d4;%LIGHT%}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--surface-1:#191919;--page:#0b0b0b;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--base:#474747;--lead:#3a3a3a;%DARK%}}
:root[data-theme="dark"] .viz-root{color-scheme:dark;--surface-1:#191919;--page:#0b0b0b;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--base:#474747;--lead:#3a3a3a;%DARK%}
body{margin:0;background:var(--page);color:var(--ink);font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
.viz-root{background:var(--page);min-height:100vh}
main{margin:0 auto;padding:16px 20px 60px;max-width:%WIDTH%px}
h1{font-size:19px;margin:0 0 12px}
figure{margin:0;background:var(--surface-1);border:1px solid rgba(11,11,11,.1);border-radius:8px;padding:10px 0 4px}
figcaption{font-size:12.5px;color:var(--ink2);display:flex;flex-wrap:wrap;gap:4px 14px;align-items:center;margin:0 14px 6px}
figcaption b{color:var(--ink)}
.key{display:inline-flex;align-items:center;gap:5px}
.sw{display:inline-block;width:16px;height:3px;border-radius:2px}
.lk{display:inline-block;width:20px;border-top:2px solid var(--ink2)}
.lk.identified{border-top-style:dashed} .lk.convergence{border-top-style:dotted}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;border:2px solid var(--ink);box-sizing:border-box}
.dot.f{background:var(--ink)}
.dia{display:inline-block;width:8px;height:8px;background:var(--ink);transform:rotate(45deg)}
svg{display:block}
.grid{stroke:var(--grid);stroke-width:1}
.base{stroke:var(--base);stroke-width:1}
.brk{fill:var(--surface-1)} .brkmark{stroke:var(--ink2);stroke-width:1.2}
.tick{fill:var(--ink2);font-size:11.5px;font-variant-numeric:tabular-nums}
.thread{fill:none;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round;transition:opacity .15s}
.thread.outside{stroke:var(--ink2);stroke-width:1.8}
.thread.dashed{stroke-dasharray:6 4}
.thread.unrooted{stroke-dasharray:1.5 4;stroke-width:2}
%THREADS%
.origin{fill:var(--ink2);font-size:10.5px;font-style:italic}
.tlabel{fill:var(--ink2);font-size:11.5px}
.leader{stroke:var(--lead);stroke-width:.8}
.plabel{fill:var(--ink);font-size:10.5px;cursor:default}
.link{fill:none;stroke-width:1.6;opacity:.85}
.link.identified{stroke-dasharray:5 4} .link.convergence{stroke-dasharray:1.5 3.5}
.link.port{stroke-width:3.2} .link.uncited{stroke-width:1;opacity:.45}
.lk.port{border-top-width:4px} .lk.uncited{opacity:.45;border-top-width:1px}
.node .pill{stroke:var(--ink);stroke-width:1.5;fill:var(--ink)}
.node.not-held .pill{fill:var(--surface-1)}
.node .hit,.ours .hit{fill:transparent;cursor:pointer}
.node,.ours{outline:none}
.onode{fill:var(--ink)}
.olabel{fill:var(--ink);font-size:12px;font-weight:600}
.ourshead{fill:var(--ink2);font-size:11.5px;font-weight:600}
svg.focus .node,svg.focus .plabel,svg.focus .ours{opacity:.22} svg.focus .thread,svg.focus .link{opacity:.12}
svg.focus .leader{opacity:.3}
svg.focus .on,svg.focus .lit{opacity:1!important}
.leader.on{stroke:var(--ink)}
#tip{position:fixed;pointer-events:none;max-width:380px;background:var(--surface-1);color:var(--ink);border:1px solid var(--base);border-radius:6px;padding:8px 10px;font-size:12.5px;box-shadow:0 2px 10px rgba(0,0,0,.15);display:none;z-index:5}
#tip .t{font-weight:600;margin-bottom:3px}
#tip .m{color:var(--ink2);white-space:pre-line}
section.notes{margin-top:24px;max-width:820px}
section.notes h2{font-size:16px;margin:22px 0 6px}
table{border-collapse:collapse;font-size:12.5px;width:100%}
th,td{text-align:left;padding:3px 8px;border-bottom:1px solid var(--grid);vertical-align:top}
th{color:var(--ink2);font-weight:600}
dt{font-weight:600} dd{margin:0 0 6px 16px;color:var(--ink2)}
"""

JS = """
const D = %DATA%;
const svg = document.getElementById('chart'), tip = document.getElementById('tip');
const q = s => svg.querySelectorAll(s);
function lightPaper(id){
  const p = D.papers[id]; if(!p) return null;
  const linked = new Set([...(D.cites[id]||[]), ...(D.cited[id]||[])]);
  q('.node').forEach(n=>n.classList.toggle('on', n.dataset.id===id || linked.has(n.dataset.id)));
  q('.plabel,.leader').forEach(n=>n.classList.toggle('on', n.dataset.id===id));
  q('.thread').forEach(t=>t.classList.toggle('lit', p.threads.includes(t.dataset.thread)));
  q('.link').forEach(l=>{ const on = l.dataset.paper===id; l.classList.toggle('lit', on);
    if(on) svg.querySelector(`.ours[data-ours="${l.dataset.node}"]`).classList.add('on'); });
  const c = (D.cites[id]||[]).length, b = (D.cited[id]||[]).length;
  const ours = D.links.filter(l=>l.paper===id).map(l=>`→ ${D.oursLabel[l.node]}: ${D.kindText[l.kind]}${l.since?' since '+l.since:''}${l.source?' ('+l.source+')':''}`);
  return [p.title || '(no title)', `${p.first_author} ${p.year} · ${p.held ? 'on the shelf' + (p.shelf ? ' (' + p.shelf + ')' : '') : 'not on the shelf'}\\nthreads: ${p.threads.map(t=>D.labels[t]).join(', ')}` + (c||b ? `\\nin this graph it cites ${c} and is cited by ${b}` : '') + (ours.length ? '\\n' + ours.join('\\n') : '')];
}
function lightOurs(id){
  const n = D.ours[id]; if(!n) return null;
  q('.ours').forEach(o=>o.classList.toggle('on', o.dataset.ours===id));
  const ls = D.links.filter(l=>l.node===id);
  q('.link').forEach(l=>l.classList.toggle('lit', l.dataset.node===id));
  q('.thread').forEach(t=>t.classList.toggle('lit', ls.some(l=>l.thread===t.dataset.thread)));
  q('.node').forEach(nd=>nd.classList.toggle('on', ls.some(l=>l.paper===nd.dataset.id)));
  q('.plabel,.leader').forEach(nd=>nd.classList.toggle('on', ls.some(l=>l.paper===nd.dataset.id)));
  const lines = ls.map(l=>`${D.labels[l.thread]}${l.paper ? ' via ' + D.papers[l.paper].first_author + ' ' + D.papers[l.paper].year : ' (no paper cited)'}: ${D.kindText[l.kind]}${l.since?' since '+l.since:''}${l.what?' — '+l.what:''}${l.source?'\\n    '+l.source:''}`);
  return [n.label, (n.about ? n.about + '\\n' : '') + (lines.length ? lines.join('\\n') : 'no links')];
}
function show(r, ev){
  if(!r) return; svg.classList.add('focus');
  tip.innerHTML = '<div class="t"></div><div class="m"></div>';
  tip.firstChild.textContent = r[0]; tip.lastChild.textContent = r[1];
  tip.style.display = 'block'; move(ev);
}
function move(ev){
  if(!ev || ev.clientX===undefined){ const r = ev.target.getBoundingClientRect(); ev = {clientX:r.right, clientY:r.top}; }
  tip.style.left = Math.min(ev.clientX + 14, window.innerWidth - 400) + 'px';
  tip.style.top = Math.min(ev.clientY + 14, window.innerHeight - 160) + 'px';
}
function hide(){ svg.classList.remove('focus'); tip.style.display='none';
  q('.on,.lit').forEach(n=>n.classList.remove('on','lit')); }
function wire(sel, key, fn){
  q(sel).forEach(n=>{
    n.addEventListener('mouseenter', e=>show(fn(n.dataset[key]), e));
    n.addEventListener('mousemove', move);
    n.addEventListener('mouseleave', hide);
    n.addEventListener('focus', e=>show(fn(n.dataset[key]), e));
    n.addEventListener('blur', hide);
  });
}
wire('.node', 'id', lightPaper); wire('.plabel', 'id', lightPaper); wire('.ours', 'ours', lightOurs);
"""

KIND_TEXT = {"cites": "cited in our code or documents",
             "identified": "link identified",
             "convergence": "resemblance recognised after the design, not a source",
             "port": "port of the published code",
             "uncited": "uses this component; no paper cited"}


def page(L, source_note: str, title: str, reading: str) -> str:
    esc = html.escape
    threads = L["threads"]
    ours_t = [t for t in threads if t not in L["outside"]]
    n = len(ours_t)
    if n > len(LIGHT):
        raise SystemExit(f"{n} coloured threads: the palette holds {len(LIGHT)}; merge threads, "
                         "mark some \"outside\" (drawn grey) or split the chart")
    slot = {t: k for k, t in enumerate(ours_t)}
    L["ink"] = {t: (f"s{slot[t]}" if t in slot else "outside") for t in threads}
    light = ";".join(f"--s{k}:{LIGHT[k]}" for k in range(n))
    dark = ";".join(f"--s{k}:{DARK[k]}" for k in range(n))
    thread_css = "\n".join(f".s{k}{{stroke:var(--s{k})}}" for k in range(n))
    css = (CSS.replace("%LIGHT%", light).replace("%DARK%", dark).replace("%THREADS%", thread_css)
              .replace("%WIDTH%", str(int(L["width"]) + 40)))

    papers = {str(e["paper"]["id"]): {"title": e["paper"].get("title", ""),
                                      "first_author": short(e["paper"]),
                                      "year": e["paper"].get("year"), "held": bool(e["paper"].get("held")),
                                      "shelf": e["paper"].get("shelf", ""), "threads": e["group"]}
              for e in L["events"]}
    kind_text = dict(KIND_TEXT)
    if L["identified"]:
        kind_text["identified"] = f"link identified {L['identified']}, not a source the work was built on"
    data = json.dumps({"papers": papers, "cites": L["cites"], "cited": L["cited"], "labels": L["labels"],
                       "links": [{k: lk[k] for k in ("node", "thread", "paper", "kind", "since", "source", "what")}
                                 for lk in L["links"]],
                       "ours": {o["id"]: {"label": o["label"], "about": o.get("about", "")} for o in L["ours"]},
                       "oursLabel": {o["id"]: o["label"] for o in L["ours"]},
                       "kindText": kind_text}, ensure_ascii=False).replace("</", "<\\/")

    def swatch(t):
        colour = f"var(--s{slot[t]})" if t in slot else "var(--ink2)"
        style = (f"background:repeating-linear-gradient(90deg,{colour} 0 5px,transparent 5px 8px)"
                 if t in L["dashed"] else f"background:{colour}")
        return f'<span class="sw" style="{style}"></span>'
    keys = "".join(f'<span class="key">{swatch(t)}{esc(L["labels"][t])}</span>' for t in threads)
    kinds = {lk["kind"] for lk in L["links"]}
    keys += '<span class="key"><span class="dot f"></span>on the shelf</span>'
    keys += '<span class="key"><span class="dot"></span>not on the shelf</span>'
    if L["ours"]:
        keys += f'<span class="key"><span class="dia"></span>{esc(L["ours_label"])}</span>'
        keys += '<span class="key"><span class="lk"></span>cited in our code or documents</span>'
    if "identified" in kinds:
        keys += f'<span class="key"><span class="lk identified"></span>link identified {esc(L["identified"])}</span>'
    if "convergence" in kinds:
        keys += '<span class="key"><span class="lk convergence"></span>resemblance found after the design</span>'
    if "port" in kinds:
        keys += '<span class="key"><span class="lk port"></span>port of the published code</span>'
    if "uncited" in kinds:
        keys += '<span class="key"><span class="lk uncited"></span>uses it, no paper cited</span>'
    if L["unrooted"] & set(threads):
        keys += '<span class="key"><span class="lk convergence"></span>origin not established</span>'

    n_papers = len(L["events"])
    n_held = sum(1 for e in L["events"] if e["paper"].get("held"))
    rows = "".join(
        f'<tr><td>{esc(str(e["paper"].get("year", "")))}</td><td>{esc(short(e["paper"]))}</td>'
        f'<td>{esc(str(e["paper"].get("title", "")))}</td>'
        f'<td>{esc(", ".join(L["labels"][t] for t in e["group"]))}</td>'
        f'<td>{"yes" if e["paper"].get("held") else "no"}</td></tr>' for e in L["events"])
    link_rows = "".join(
        f'<tr><td>{esc(next(o["label"] for o in L["ours"] if o["id"] == lk["node"]))}</td>'
        f'<td>{esc(L["labels"][lk["thread"]])}</td>'
        f'<td>{esc(papers[str(lk["paper"])]["first_author"] + " " + str(papers[str(lk["paper"])]["year"])) if lk["paper"] else "none cited"}</td>'
        f'<td>{esc(kind_text[lk["kind"]])}</td><td>{esc(str(lk["since"]))}</td>'
        f'<td><code>{esc(lk["source"])}</code>{(" — " + esc(lk["what"])) if lk["what"] else ""}</td></tr>'
        for lk in L["links"])
    links_table = (f"<h2>Links from this repository</h2><table><thead><tr><th>Our node</th><th>Thread</th>"
                   f"<th>Through</th><th>Kind</th><th>First cited</th><th>Where</th></tr></thead>"
                   f"<tbody>{link_rows}</tbody></table>") if L["links"] else ""
    threads_dl = "".join(f'<dt>{esc(L["labels"][t])}</dt><dd>{esc(L["about"][t]) or "—"}</dd>' for t in threads)
    off, und = L["off"], L["undated"]
    notes = ""
    if off:
        notes += (f"<p>{len(off)} paper{'s' if len(off) != 1 else ''} in the input "
                  f"{'are' if len(off) != 1 else 'is'} on no thread this chart draws and left off.</p>")
    if und:
        notes += f"<p>{len(und)} paper{'s' if len(und) != 1 else ''} with no year left off.</p>"
    if L["unlabelled"]:
        notes += (f"<p>{L['unlabelled']} of the {n_papers} papers did not fit in the {LABEL_ROWS} label rows "
                  f"and carry no label; hover over their nodes for them, or see the table.</p>")
    if L["unknown"]:
        notes += f"<p>Thread ids in the papers but not in the thread list, not drawn: {esc(', '.join(L['unknown']))}.</p>"

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<style>{css}</style></head>
<body><div class="viz-root"><main>
<h1>{esc(title)}</h1>
<figure>
<figcaption id="fig1-cap"><b>Figure 1. Lineage, {L['y0']}–{L['y1']}.</b> {keys}</figcaption>
{svg(L)}
</figure>
<div id="tip" role="tooltip"></div>
<section class="notes">
<h2>How to read Figure 1, the lineage</h2>
<p>Each coloured line is one thread, running from its first paper to its name at the right edge; grey
lines are lineages beside ours. Each paper is a node on the threads it belongs to: where one paper
belongs to several threads, their lines draw together through it and run apart again after it. A
filled node is a paper on the lab shelf, a hollow one is not. Citations sit below, each joined to its
node by a thin leader; hover over a node or a citation for its title.</p>
<p>The x axis is the year of publication, widened where papers are dense, so equal distances are not
equal spans of time; a run of {BREAK_RUN} or more years with no paper is cut out and marked ⫽.</p>
{reading}
<h2>The threads</h2>
<dl>{threads_dl}</dl>
{links_table}
<h2>Source</h2>
<p>{source_note} {n_papers} papers on the chart ({n_held} on the shelf), {L['n_edges']} citation links in the input.</p>
{notes}
<h2>Table view</h2>
<table><thead><tr><th>Year</th><th>First author</th><th>Title</th><th>Threads</th><th>On the shelf</th></tr></thead>
<tbody>{rows}</tbody></table>
</section>
</main></div>
<script>{JS.replace('%DATA%', data)}</script>
</body></html>
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--graph", type=Path, help="folder with papers.json and edges.json (default: the seed)")
    ap.add_argument("--threads", type=Path, help="threads.json: threads, our nodes and their links")
    ap.add_argument("--assign", type=Path,
                    help="curated papers.json whose thread assignments replace the graph's for the "
                         "papers it names (and add those the graph lacks)")
    ap.add_argument("--only-assigned", action="store_true", help="draw the curated papers only")
    ap.add_argument("--min-cited", type=int, default=0,
                    help="keep only papers on the shelf or cited at least N times within the graph")
    ap.add_argument("--min-held-citers", type=int, default=0,
                    help="keep only papers on the shelf or cited by at least N papers on the shelf")
    ap.add_argument("--width", type=int, default=WIDTH, help="figure width in px (default %(default)s)")
    ap.add_argument("--out", type=Path, help=f"output folder (default: <darkroom>/{OUT_FOLDER}/)")
    ap.add_argument("--topic", default="lit-lineage", help="naming-scheme topic (file name)")
    ap.add_argument("--date", default=date.today().strftime("%Y%m%d"))
    a = ap.parse_args(argv)

    papers, edges, spec = load(a.graph, a.threads)
    n_in = len(papers)
    papers = canonical(papers, spec)
    report: list[str] = []
    n_curated = n_added = 0
    if a.assign:
        curated = canonical(json.loads(a.assign.read_text(encoding="utf-8")), spec)
        papers, report = overlay(papers, curated)
        n_added = sum(1 for p in papers if p.get("added_from"))
        n_curated = len(curated)
    keep = apply_rules(papers, spec)
    papers = select(papers, edges, a.min_cited, a.min_held_citers, keep, a.only_assigned)
    for line in report:
        print("assign:", line, file=sys.stderr)
    L = build(papers, edges, spec, a.width)

    out = a.out
    if out is None:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
        from bugarach.paths import darkroom, unresolved_message
        root = darkroom()
        if root is None:
            print(unresolved_message(), file=sys.stderr)
            return 2
        out = root / OUT_FOLDER
    out.mkdir(parents=True, exist_ok=True)
    e = html.escape
    if a.graph:
        note = (f"Citation graph: <code>{e(a.graph.parent.name)}/{e(a.graph.name)}/</code> "
                f"(papers.json, edges.json), {n_in} papers. Its thread tags are keyword matches on title "
                f"and abstract, a first pass rather than a reading.")
    else:
        note = "Seed data: <code>tools/lit_lineage_seed/</code>."
    if a.assign:
        note += (f" For the {n_curated} papers in <code>{e(a.assign.parent.name)}/{e(a.assign.name)}</code> "
                 f"the curated threads replace the graph's; {n_added} of them are not in the graph and are "
                 f"added, with no citation links.")
    if any(t.get("match") for t in spec.get("threads", [])):
        note += (" Threads with a matching rule (" +
                 ", ".join(e(t.get("label", t["id"])) for t in spec["threads"] if t.get("match")) +
                 ") also take the papers whose first author or title the rule names.")
    shown = []
    if a.only_assigned:
        shown.append("the curated papers only")
    if a.min_held_citers > 0:
        shown.append(f"papers on the shelf, curated or kept by a rule, and those cited by at least "
                     f"{a.min_held_citers} papers on the shelf")
    if a.min_cited > 0:
        shown.append(f"those cited at least {a.min_cited} times within the graph")
    if shown:
        note += " Shown: " + "; ".join(shown) + "."
    title = spec.get("title", "How the method came together: a lineage through the literature")
    target = out / NAME.format(topic=a.topic, date=a.date)
    target.write_text(page(L, note, title, spec.get("reading", "")), encoding="utf-8")
    print(f"{len(L['events'])} papers on {len(L['threads'])} threads, {len(L['ours'])} nodes of ours, "
          f"{len(L['links'])} links, {L['unlabelled']} unlabelled, {len(L['off'])} off-thread -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

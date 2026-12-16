"""Draw how a method evolved through the literature as a narrative chart.

Each methodological *thread* is a line running left to right through the years.
A paper is a node on the threads it belongs to: where a paper joins several
threads, their lines draw together through it, and they run apart again after.
Every thread ends at one terminal node, the method the chart leads up to.

Input is any citation graph in this shape (064 apv's ``graph/`` folder, or the
seed in ``tools/lit_lineage_seed/``):

    papers.json   [{id, title, first_author, year, held, shelf, threads: [...]}, ...]
    edges.json    [{from, to}, ...]   "from" cites "to"; [from, to] pairs also accepted
    threads.json  {threads: [{id, label, about}], terminus: {id, label, year, title}}

``threads.json`` is optional; without it threads take their ids as labels, in
order of first appearance, and the terminal node is left out. Papers on no known
thread are left off the chart and counted in the page's notes.

Output is one self-contained HTML page with an inline SVG: filled nodes are
papers on the shelf (``held``), hollow nodes are not; hover gives the title and
highlights the papers the node cites and is cited by.

    python tools/make_lit_lineage.py                       # seed, into the darkroom
    python tools/make_lit_lineage.py --graph <dir>          # papers.json + edges.json
    python tools/make_lit_lineage.py --graph <dir> --threads tools/lit_lineage_seed/threads.json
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

GAP_IN = 9      # px between lines passing through the same paper
GAP_OUT = 30    # px between lines that are not
SLOT = 44       # px per paper along x
YEAR_PX = 5     # px per year with no papers
FAN_DX = 70     # px from the last node to where the threads' names start
FAN_ROW = 19    # px between thread names
MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 40, 360, 110, 44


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


def canonical(papers, spec):
    """Map each paper's thread tags through the aliases declared in threads.json."""
    canon = {a: t["id"] for t in spec.get("threads", []) for a in [t["id"], *t.get("aliases", [])]}
    return [{**p, "threads": [canon.get(t, t) for t in (p.get("threads") or [])]} for p in papers]


def overlay(papers, curated):
    """Curated thread assignments replace the graph's own for the papers they name.

    A curated paper is found in the graph by DOI (the graph's ids are DOI URLs), or else by
    first author's surname and year; when that names several, the one on the shelf. A curated
    paper the graph does not hold is added. Returns (papers, report lines).
    """
    by_doi = {plain(p["id"]).split("doi.org/")[-1]: i for i, p in enumerate(papers)}
    by_name: dict[tuple, list[int]] = {}
    for i, p in enumerate(papers):
        by_name.setdefault((plain(surname(p.get("first_author", ""))), p.get("year")), []).append(i)
    out, report = list(papers), []
    for c in curated:
        hit = by_doi.get(plain(c.get("doi", "")) or "\0")
        if hit is None:
            cands = by_name.get((plain(surname(c.get("first_author", ""))), c.get("year")), [])
            held = [i for i in cands if papers[i].get("held")]
            pick = held if len(held) == 1 else cands if len(cands) == 1 else []
            hit = pick[0] if pick else None
            if len(cands) > 1 and not pick:
                report.append(f"{c['id']}: {len(cands)} graph papers by {c.get('first_author')} "
                              f"{c.get('year')}; none picked, curated paper added")
        if hit is None:
            out.append({**c, "added_from": "curated"})
        else:
            out[hit] = {**out[hit], "threads": list(c["threads"]), "curated": True}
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


def select(papers, edges, min_cited: int = 0, min_held_citers: int = 0, keep=frozenset()):
    """Keep papers on the shelf, papers a rule keeps, and papers cited often enough.

    min_cited: cited at least N times within the graph.
    min_held_citers: cited by at least N papers on the shelf.
    """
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


def build(papers, edges, spec):
    """Return the layout: threads, events (x, groups) and per-thread y at each event."""
    declared = [t["id"] for t in spec.get("threads", [])]
    labels = {t["id"]: t.get("label", t["id"]) for t in spec.get("threads", [])}
    about = {t["id"]: t.get("about", "") for t in spec.get("threads", [])}
    joins = {t["id"]: t.get("terminus", True) for t in spec.get("threads", [])}
    outside = {t["id"] for t in spec.get("threads", []) if t.get("outside")}
    dashed = {t["id"] for t in spec.get("threads", []) if t.get("dashed")}

    undated = [p for p in canonical(papers, spec) if p.get("year") in (None, "")]
    papers = [p for p in canonical(papers, spec) if p.get("year") not in (None, "")]
    papers = sorted(papers, key=lambda p: (int(p["year"]), str(p["id"])))
    seen: list[str] = []
    for p in papers:
        for t in p.get("threads") or []:
            if t not in seen:
                seen.append(t)
    threads = [t for t in declared if t in seen] if declared else list(seen)
    unknown = sorted(set(seen) - set(threads)) if declared else []
    for t in threads:
        labels.setdefault(t, t)
        about.setdefault(t, "")

    events, off = [], []
    for p in papers:
        g = [t for t in threads if t in (p.get("threads") or [])]
        if not g:
            off.append(p)
            continue
        events.append({"paper": p, "group": g, "year": int(p["year"])})
    term = spec.get("terminus")
    meet = [t for t in threads if joins.get(t, True)]
    if term and events and meet:
        events.append({"paper": {"id": term.get("id", "terminus"), "title": term.get("title", ""),
                                 "first_author": term.get("label", "This work"),
                                 "year": int(term.get("year", events[-1]["year"])),
                                 "held": True, "shelf": "", "threads": meet},
                       "group": meet, "year": int(term.get("year", events[-1]["year"])),
                       "terminus": True})

    # x: each year with papers is as wide as its papers; empty years are narrow.
    if not events:
        raise SystemExit("no paper is on a known thread: nothing to draw")
    y0, y1 = events[0]["year"], events[-1]["year"]
    per_year: dict[int, int] = {}
    for e in events:
        per_year[e["year"]] = per_year.get(e["year"], 0) + 1
    year_x, x = {}, float(MARGIN_L)
    for yr in range(y0, y1 + 2):
        year_x[yr] = x
        x += YEAR_PX + SLOT * per_year.get(yr, 0)
    k_in_year: dict[int, int] = {}
    for e in events:
        k = k_in_year.get(e["year"], 0)
        k_in_year[e["year"]] = k + 1
        e["x"] = year_x[e["year"]] + YEAR_PX + SLOT * (k + 0.5)
    width = x + MARGIN_R

    # order: start from the declared order, pull each paper's threads together.
    # a thread is drawn from its first paper to its last (the terminus, if it joins it)
    first, last = {}, {}
    for i, e in enumerate(events):
        for t in e["group"]:
            first.setdefault(t, i)
            last[t] = i
    # a thread that does not join but is still going in the final year runs on past the
    # terminus, outside it, to the names at the right edge
    if events[-1].get("terminus"):
        for t in threads:
            if t not in events[-1]["group"] and events[last[t]]["year"] >= events[-1]["year"] - 1:
                last[t] = len(events) - 1
    order: list[str] = []
    ys: dict[str, list[tuple[int, float]]] = {t: [] for t in threads}
    prev_laid: dict[str, float] = {}
    for i, e in enumerate(events):
        active = [t for t in threads if first[t] <= i <= last[t]]
        pos = {t: order.index(t) for t in order}
        members = e["group"]
        known = [pos[t] for t in members if t in pos]
        centre = sum(known) / len(known) if known else len(order)
        # members sort as one block at their centre; a thread sitting exactly at the
        # centre goes after the block, so nothing passes between a paper's threads
        key = {}
        for t in active:
            if t in members:
                key[t] = (centre, 0, members.index(t))
            else:
                p = pos.get(t, len(order) + threads.index(t))
                key[t] = (p, -1 if p < centre else 1, threads.index(t))
        order = sorted(active, key=lambda t: key[t])
        y, prev, laid = 0.0, None, {}
        for t in order:
            if prev is not None:
                y += GAP_IN if (t in members and prev in members) else GAP_OUT
            laid[t] = y
            prev = t
        # anchor: threads already drawn keep their mean height, so lines move only
        # as much as this paper's grouping forces them to
        if i:
            old = [t for t in order if t in prev_laid]
            if old:
                shift = (sum(prev_laid[t] for t in old) - sum(laid[t] for t in old)) / len(old)
                laid = {t: y + shift for t, y in laid.items()}
        prev_laid = laid
        e["laid"] = laid
    top = min(min(e["laid"].values()) for e in events)
    bottom = max(max(e["laid"].values()) for e in events)
    max_h = max(bottom - top, FAN_ROW * (len(threads) - 1))
    height = MARGIN_T + max_h + MARGIN_B + 40
    for i, e in enumerate(events):
        shift = MARGIN_T - top
        for t, y in e["laid"].items():
            ys[t].append((i, y + shift))
        g = [y + shift for t, y in e["laid"].items() if t in e["group"]]
        e["ymin"], e["ymax"] = min(g), max(g)

    ids = {e["paper"]["id"] for e in events}
    cites: dict[str, list[str]] = {}
    cited: dict[str, list[str]] = {}
    for a, b in edges:
        if a in ids and b in ids:
            cites.setdefault(a, []).append(b)
            cited.setdefault(b, []).append(a)
    return {"threads": threads, "labels": labels, "about": about, "events": events, "ys": ys,
            "outside": outside, "dashed": dashed, "last": last,
            "width": width, "height": height, "year_x": year_x, "y0": y0, "y1": y1,
            "off": off, "undated": undated, "unknown": unknown, "cites": cites, "cited": cited,
            "n_edges": len(edges)}


# -------------------------------------------------------------------- render
def _path(points):
    (x0, y0), rest = points[0], points[1:]
    d = [f"M{x0 - 14:.1f},{y0:.1f} L{x0:.1f},{y0:.1f}"]
    for x1, y1 in rest:
        dx = (x1 - x0) / 2
        d.append(f"C{x0 + dx:.1f},{y0:.1f} {x1 - dx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}")
        x0, y0 = x1, y1
    return " ".join(d)


def svg(L) -> str:
    esc = html.escape
    ev, W, H = L["events"], L["width"], L["height"]
    out = [f'<svg id="chart" xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" '
           f'viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-labelledby="fig1-cap">']
    # decade gridlines and axis
    axis_y = H - MARGIN_B
    out.append('<g class="axis">')
    for yr, x in sorted(L["year_x"].items()):
        first_decade = L["y0"] + (-L["y0"]) % 10
        if yr % 10 == 0 or (yr == L["y0"] and L["year_x"].get(first_decade, 1e9) - x > 40):
            out.append(f'<line class="grid" x1="{x:.1f}" x2="{x:.1f}" y1="{MARGIN_T - 40}" y2="{axis_y}"/>')
            out.append(f'<text class="tick" x="{x:.1f}" y="{axis_y + 18}" text-anchor="middle">{yr}</text>')
    out.append(f'<line class="base" x1="{MARGIN_L}" x2="{W - MARGIN_R + 40:.1f}" y1="{axis_y}" y2="{axis_y}"/>')
    out.append(f'<text class="tick" x="{W - MARGIN_R + 44:.1f}" y="{axis_y + 18}">year of publication</text>')
    out.append('</g>')
    # thread lines; past the last node they fan out to their names, one per row
    final = len(ev) - 1
    to_fan = [t for t in L["threads"] if L["last"][t] == final]
    ends = {t: L["ys"][t][-1][1] for t in to_fan}
    by_end = sorted(to_fan, key=lambda t: ends[t])
    mid = sum(ends.values()) / len(ends) if ends else 0
    fan = {t: mid + (j - (len(by_end) - 1) / 2) * FAN_ROW for j, t in enumerate(by_end)}
    x_last = ev[-1]["x"]
    for t in L["threads"]:
        pts = [(ev[i]["x"], y) for i, y in L["ys"][t]]
        if t in fan:
            pts.append((x_last + FAN_DX, fan[t]))
            lx, ly = x_last + FAN_DX + 8, fan[t]
        else:  # a thread that leaves before the end is named where it stops
            pts.append((pts[-1][0] + 18, pts[-1][1]))
            lx, ly = pts[-1][0] + 6, pts[-1][1]
        cls = L["ink"][t] + (" dashed" if t in L["dashed"] else "")
        out.append(f'<path class="thread {cls}" data-thread="{esc(t)}" d="{_path(pts)}"/>')
        out.append(f'<text class="tlabel" x="{lx:.1f}" y="{ly + 4:.1f}">{esc(L["labels"][t])}</text>')
    # nodes
    for e in ev:
        p = e["paper"]
        pid = esc(str(p["id"]))
        x, a, b = e["x"], e["ymin"], e["ymax"]
        held = "held" if p.get("held") else "not-held"
        term = " terminus" if e.get("terminus") else ""
        r = 8 if term else 5.5
        out.append(f'<g class="node {held}{term}" data-id="{pid}" tabindex="0">')
        out.append(f'<rect class="hit" x="{x - 12:.1f}" y="{a - 16:.1f}" width="24" height="{b - a + 32:.1f}"/>')
        out.append(f'<rect class="pill" x="{x - r:.1f}" y="{a - r:.1f}" width="{2 * r:.1f}" '
                   f'height="{b - a + 2 * r:.1f}" rx="{r:.1f}"/>')
        label = f'{surname(p.get("first_author", ""))} {p.get("year", "")}' if not term else p.get("first_author", "")
        out.append(f'<text class="plabel" transform="translate({x + 2:.1f},{a - r - 6:.1f}) rotate(-45)">'
                   f'{esc(str(label))}</text>')
        out.append('</g>')
    out.append('</svg>')
    return "\n".join(out)


CSS = """
.viz-root{color-scheme:light;--surface-1:#fff;--page:#f9f9f9;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--base:#c2c2c2;%LIGHT%}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--surface-1:#191919;--page:#0b0b0b;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--base:#474747;%DARK%}}
:root[data-theme="dark"] .viz-root{color-scheme:dark;--surface-1:#191919;--page:#0b0b0b;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--base:#474747;%DARK%}
body{margin:0;background:var(--page);color:var(--ink);font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
.viz-root{background:var(--page);min-height:100vh}
main{margin:0 auto;padding:20px 24px 60px}
h1{font-size:20px;margin:0 0 14px}
figure{margin:0;background:var(--surface-1);border:1px solid rgba(11,11,11,.1);border-radius:8px;padding:12px 14px}
figcaption{font-size:13px;color:var(--ink2);display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;margin-bottom:6px}
figcaption b{color:var(--ink)}
.key{display:inline-flex;align-items:center;gap:6px}
.sw{display:inline-block;width:18px;height:3px;border-radius:2px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;border:2px solid var(--ink);box-sizing:border-box}
.dot.f{background:var(--ink)}
.scroll{overflow-x:auto}
.grid{stroke:var(--grid);stroke-width:1}
.base{stroke:var(--base);stroke-width:1}
.tick{fill:var(--ink2);font-size:12px;font-variant-numeric:tabular-nums}
.thread{fill:none;stroke-width:2.5;stroke-linecap:round;transition:opacity .15s}
.thread.outside{stroke:var(--ink2);stroke-width:2}
.thread.dashed{stroke-dasharray:7 5}
%THREADS%
.tlabel{fill:var(--ink2);font-size:12px}
.plabel{fill:var(--ink);font-size:11.5px}
.node .pill{stroke:var(--ink);stroke-width:2;fill:var(--ink)}
.node.not-held .pill{fill:var(--surface-1)}
.node.terminus .pill{stroke-width:3}
.node.terminus .plabel{font-weight:600;font-size:13px}
.node .hit{fill:transparent;cursor:pointer}
.node{outline:none}
svg.focus .node{opacity:.25} svg.focus .thread{opacity:.2}
svg.focus .node.on,svg.focus .node.link{opacity:1} svg.focus .thread.on{opacity:1}
.node.on .pill{stroke-width:3.5}
.node.link .pill{stroke:var(--s-link,#6a4ce2)}
#tip{position:fixed;pointer-events:none;max-width:360px;background:var(--surface-1);color:var(--ink);border:1px solid var(--base);border-radius:6px;padding:8px 10px;font-size:12.5px;box-shadow:0 2px 10px rgba(0,0,0,.15);display:none;z-index:5}
#tip .t{font-weight:600;margin-bottom:3px}
#tip .m{color:var(--ink2)}
section.notes{margin-top:26px;max-width:820px}
section.notes h2{font-size:16px;margin:22px 0 6px}
table{border-collapse:collapse;font-size:12.5px;width:100%}
th,td{text-align:left;padding:3px 8px;border-bottom:1px solid var(--grid);vertical-align:top}
th{color:var(--ink2);font-weight:600}
dt{font-weight:600} dd{margin:0 0 6px 16px;color:var(--ink2)}
"""

JS = """
const D = %DATA%;
const svg = document.getElementById('chart'), tip = document.getElementById('tip');
function show(id, ev){
  const p = D.papers[id]; if(!p) return;
  svg.classList.add('focus');
  const linked = new Set([...(D.cites[id]||[]), ...(D.cited[id]||[])]);
  svg.querySelectorAll('.node').forEach(n=>{
    n.classList.toggle('on', n.dataset.id===id);
    n.classList.toggle('link', linked.has(n.dataset.id));
  });
  svg.querySelectorAll('.thread').forEach(t=>t.classList.toggle('on', p.threads.includes(t.dataset.thread)));
  const c = (D.cites[id]||[]).length, b = (D.cited[id]||[]).length;
  tip.innerHTML = '<div class="t"></div><div class="m"></div>';
  tip.firstChild.textContent = p.title || '(no title)';
  tip.lastChild.textContent = `${p.first_author} ${p.year} · ${p.held ? 'on the shelf' + (p.shelf ? ' (' + p.shelf + ')' : '') : 'not on the shelf'} · threads: ${p.threads.map(t=>D.labels[t]).join(', ')}` + (c||b ? ` · in this graph it cites ${c} paper${c===1?'':'s'} and is cited by ${b}` : '');
  tip.style.display = 'block'; move(ev);
}
function move(ev){
  if(!ev || ev.clientX===undefined) { const r = ev.target.getBoundingClientRect(); ev = {clientX:r.right, clientY:r.top}; }
  const x = Math.min(ev.clientX + 14, window.innerWidth - 380);
  tip.style.left = x + 'px'; tip.style.top = (ev.clientY + 14) + 'px';
}
function hide(){ svg.classList.remove('focus'); tip.style.display='none';
  svg.querySelectorAll('.node').forEach(n=>n.classList.remove('on','link'));
  svg.querySelectorAll('.thread').forEach(t=>t.classList.remove('on')); }
svg.querySelectorAll('.node').forEach(n=>{
  n.addEventListener('mouseenter', e=>show(n.dataset.id, e));
  n.addEventListener('mousemove', move);
  n.addEventListener('mouseleave', hide);
  n.addEventListener('focus', e=>show(n.dataset.id, e));
  n.addEventListener('blur', hide);
});
"""


def page(L, source_note: str) -> str:
    esc = html.escape
    threads = L["threads"]
    ours = [t for t in threads if t not in L["outside"]]
    n = len(ours)
    if n > len(LIGHT):
        raise SystemExit(f"{n} coloured threads: the palette holds {len(LIGHT)}; merge threads, "
                         "mark some \"outside\" (drawn grey) or split the chart")
    slot = {t: k for k, t in enumerate(ours)}
    L["ink"] = {t: (f"s{slot[t]}" if t in slot else "outside") for t in threads}
    light = ";".join(f"--s{k}:{LIGHT[k]}" for k in range(n))
    dark = ";".join(f"--s{k}:{DARK[k]}" for k in range(n))
    thread_css = "\n".join(f".s{k}{{stroke:var(--s{k})}}" for k in range(n))
    css = CSS.replace("%LIGHT%", light).replace("%DARK%", dark).replace("%THREADS%", thread_css)

    papers = {str(e["paper"]["id"]): {"title": e["paper"].get("title", ""),
                                      "first_author": e["paper"].get("first_author", ""),
                                      "year": e["paper"].get("year"), "held": bool(e["paper"].get("held")),
                                      "shelf": e["paper"].get("shelf", ""), "threads": e["group"]}
              for e in L["events"]}
    data = json.dumps({"papers": papers, "cites": L["cites"], "cited": L["cited"],
                       "labels": L["labels"]}, ensure_ascii=False).replace("</", "<\\/")

    def swatch(t):
        colour = f"var(--s{slot[t]})" if t in slot else "var(--ink2)"
        style = (f"background:repeating-linear-gradient(90deg,{colour} 0 5px,transparent 5px 8px)"
                 if t in L["dashed"] else f"background:{colour}")
        return f'<span class="sw" style="{style}"></span>'
    keys = "".join(f'<span class="key">{swatch(t)}{esc(L["labels"][t])}</span>' for t in threads)
    n_papers = sum(1 for e in L["events"] if not e.get("terminus"))
    n_held = sum(1 for e in L["events"] if not e.get("terminus") and e["paper"].get("held"))
    rows = "".join(
        f'<tr><td>{esc(str(e["paper"].get("year", "")))}</td><td>{esc(str(e["paper"].get("first_author", "")))}</td>'
        f'<td>{esc(str(e["paper"].get("title", "")))}</td>'
        f'<td>{esc(", ".join(L["labels"][t] for t in e["group"]))}</td>'
        f'<td>{"yes" if e["paper"].get("held") else "no"}</td></tr>'
        for e in L["events"] if not e.get("terminus"))
    threads_dl = "".join(f'<dt>{esc(L["labels"][t])}</dt><dd>{esc(L["about"][t]) or "—"}</dd>'
                         for t in threads)
    off = L["off"]
    listed = (": " + esc(", ".join(f'{surname(p.get("first_author", "?"))} {p.get("year", "")}' for p in off))
              if len(off) <= 20 else "")
    off_note = (f"<p>{len(off)} paper{'s' if len(off) != 1 else ''} in the input "
                f"{'are' if len(off) != 1 else 'is'} on no thread this chart draws and "
                f"{'are' if len(off) != 1 else 'is'} left off{listed}.</p>") if off else ""
    und = L["undated"]
    off_note += (f"<p>{len(und)} paper{'s' if len(und) != 1 else ''} with no year "
                 f"{'are' if len(und) != 1 else 'is'} left off: "
                 + esc(", ".join(str(p.get("title", p.get("id")))[:80] for p in und)) + ".</p>") if und else ""
    unk_note = (f"<p>Thread ids in the papers but not in the thread list, not drawn: "
                f"{esc(', '.join(L['unknown']))}.</p>") if L["unknown"] else ""

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>How the onset correlogram came together: a lineage through the literature</title>
<style>{css}</style></head>
<body><div class="viz-root"><main>
<h1>How the onset correlogram came together: a lineage through the literature</h1>
<figure>
<figcaption id="fig1-cap"><b>Figure 1. Lineage of the method, {L['y0']}–{L['y1']}.</b> {keys}
<span class="key"><span class="dot f"></span>on the shelf</span>
<span class="key"><span class="dot"></span>not on the shelf</span></figcaption>
<div class="scroll">{svg(L)}</div>
</figure>
<div id="tip" role="tooltip"></div>
<section class="notes">
<h2>How to read Figure 1, the lineage</h2>
<p>Each coloured line is one methodological thread, running from its first paper to the right.
Each paper is a node on the threads it belongs to: where one paper belongs to several threads,
their lines draw together through it, and they run apart again after it. The x axis is the year of
publication, widened where papers are dense, so equal distances are not equal spans of time.
A filled node is a paper on the lab shelf; a hollow node is not. Hover over or tab to a node for its
title; the papers it cites, and that cite it, stay lit. Grey lines are lineages beside ours, and a line
that stops before the right edge is named where it stops; the others end at <b>this work</b> (2026):
the folded correlogram of calcium-event onsets divided by chance, the half-width at half-maximum
(HWHM) after the 5–10 s shoulder is subtracted, calibrated to σ (the standard deviation of each
cell's onset around a shared time), a null from shifted copies of each cell's events, and replicants
(simulated recordings built to match each real one).</p>
<h2>The threads</h2>
<dl>{threads_dl}</dl>
<h2>Source</h2>
<p>{source_note} {n_papers} papers ({n_held} on the shelf), {L['n_edges']} citation links in the input.
A paper's threads are assigned in the input, not inferred by this page.</p>
{off_note}{unk_note}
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
    ap.add_argument("--threads", type=Path, help="threads.json: thread order, labels, terminus")
    ap.add_argument("--out", type=Path, help=f"output folder (default: <darkroom>/{OUT_FOLDER}/)")
    ap.add_argument("--min-cited", type=int, default=0,
                    help="keep only papers on the shelf or cited at least N times within the graph")
    ap.add_argument("--min-held-citers", type=int, default=0,
                    help="keep only papers on the shelf or cited by at least N papers on the shelf")
    ap.add_argument("--assign", type=Path,
                    help="curated papers.json whose thread assignments replace the graph's for the "
                         "papers it names (and add those the graph lacks)")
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
    papers = select(papers, edges, a.min_cited, a.min_held_citers, keep)
    for line in report:
        print("assign:", line, file=sys.stderr)
    L = build(papers, edges, spec)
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
    if a.graph:
        note = (f"Citation graph: <code>{html.escape(a.graph.parent.name)}/{html.escape(a.graph.name)}/</code> "
                f"(papers.json, edges.json), {n_in} papers. The graph's thread tags are keyword matches "
                f"on title and abstract, a first pass rather than a reading.")
        if a.assign:
            note += (f" For the {n_curated} papers in <code>{html.escape(a.assign.parent.name)}/"
                     f"{html.escape(a.assign.name)}</code>, read in full for "
                     f"<code>docs/learned/correlogram_literature.md</code>, its threads replace the graph's; "
                     f"{n_added} of them are not in the graph and are added (no citation links).")
        if spec.get("threads") and any(t.get("match") for t in spec["threads"]):
            note += (" Threads with a matching rule in the thread list (" +
                     ", ".join(html.escape(t.get("label", t["id"])) for t in spec["threads"] if t.get("match")) +
                     ") also take the papers whose first author or title the rule names.")
        shown = []
        if a.min_held_citers > 0:
            shown.append(f"cited by at least {a.min_held_citers} papers on the shelf")
        if a.min_cited > 0:
            shown.append(f"cited at least {a.min_cited} times within the graph")
        if shown:
            note += (f" Shown: {len(papers)} papers, those on the shelf, those the record or a rule names, "
                     f"and those {' or '.join(shown)}.")
    else:
        note = ("Seed data: <code>tools/lit_lineage_seed/</code>, transcribed from "
                "<code>docs/learned/correlogram_literature.md</code>; its citation links are only the two "
                "that record states, and four KNDy titles are journal references because the record gives no title.")
    target = out / NAME.format(topic=a.topic, date=a.date)
    target.write_text(page(L, note), encoding="utf-8")
    print(f"{len(L['events'])} nodes on {len(L['threads'])} threads, {len(L['off'])} papers off-thread -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

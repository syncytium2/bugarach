#!/usr/bin/env python3
# instrument: verification
"""Review A for the 2026-12-12 Replicants run: each real recording beside its Replicants.

    python tools/make_replicant_review_a.py measure [--jobs 12]   # reviewA_measures.csv
    python tools/make_replicant_review_a.py pages                  # 8 recording pages + summary

Tony, 2026-12-12: *"move a bunch of slices all the way through the workflow so we see detectors
working on real data"*, and the order *"Characterize the real data. Create simulated data.
Optimize and train the detectors. Run on real data."* Review A is the gate between the second and
third steps (``docs/pipelines/stream-readiness.md``): Tony looks at the simulated recordings beside
the real ones before any tuning is adopted. The run's coordinator asked for this page.

Inputs, all in ``<darkroom>/bugarach/2026-12-12-replicants/``: ``real/`` (observed facts, the
pairs-and-triples estimates, the peaks block and the null floor per recording and stream),
``estimator/`` (six constructions) and ``planted/`` (three), seeds 1-10 each.

**measure** computes, on every Replicant file, the two measure sets one package lacks, so that
all nine constructions are measured alike: the pairs-and-triples estimates
(``make_ground_truth_twins.measure``) on ``planted/``, and the peaks block (the stage 1 instrument
exactly as ``planted/tools/make_planted.py`` runs it: the window's own ADR-0008 floor, 2 s window,
1,000 draws, events merged within 2 s) on ``estimator/``. Where the packages already carry a
measure it is taken from their summaries, not recomputed. A sample of ``planted/`` files is also
put through the peaks block here, as a check that the two computations agree.

**pages** draws one page per recording: per stream, the real raster and then one raster per
construction (seed 1), black on white with nothing drawn on them. Above each Replicant raster a
lane marks its planted events with down-pointing triangles, black when the event has at least as
many ROIs as that Replicant's ADR-0008 floor and red when it has fewer: a planted event below the
floor is one the detectors are not asked to find ("don't care"). Under each raster, its measures;
the real recording's are repeated in every table so a column can be read against it.

Real values go to the darkroom only. Slice IDs, never index numbers. No group labels.
"""
from __future__ import annotations

import argparse
import base64
import csv
import glob
import html
import io
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO / "src", REPO / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

ROLE = "apv-cnqx-then-gz_4x_20261209_v2"
SLICES = ("20261027_468", "20261117_475", "20260924_418", "20261020_439", "20261026_455",
          "20260924_423", "20261117_472", "20260917_411")
WHY = {"20261027_468": "most shared rate change", "20261117_475": "largest shift; busiest",
       "20260924_418": "flat control; highest background",
       "20261020_439": "lowest participation (no peaks events on fast)",
       "20261026_455": "fewest ROIs", "20260924_423": "null floor reacts most to rate change",
       "20261117_472": "most ROIs", "20260917_411": "lowest background, rate-modulated"}
STREAMS = ("fast", "slow", "combined")
EST = ("estimator-flat", "estimator-background", "estimator-events", "estimator-whole",
       "estimator-null", "estimator-null-rate")
PEA = ("peaks-flat", "peaks-background", "peaks-events", "peaks-whole", "peaks-null",
       "peaks-null-rate")
PLA = ("planted-peaks", "planted-clustering", "planted-estimator")
#: the two pipelines (Tony, 2026-12-12: "Repeat this first step with the peaks approach ... Then
#: do 1 and 2 on both pipelines"), each in its own subfolder; then 064's three earlier twin forms
PIPELINES = (("estimator", "Estimator pipeline (pairs and triples)", EST),
             ("peaks", "Peaks pipeline", PEA))
SUB = {**{c: "estimator" for c in EST}, **{c: "peaks" for c in PEA},
       **{c: "planted" for c in PLA}}
CONSTRUCTIONS = EST + PEA + PLA
SEEDS = range(1, 11)
DT = 0.1
WINDOW_SEC = 2.0
DRAWS = 1000
CHECK_PLANTED = 24     # planted/ files re-measured here as a cross-check


def run_dir():
    from bugarach import paths
    return paths.darkroom() / "2026-12-12-replicants"


def frames_of(onsets_s, dur):
    L = int(round(dur / DT))
    fr = [np.unique(np.floor(np.asarray(t, float) / DT + 1e-9).astype(np.int64)) for t in onsets_s]
    return [f[(f >= 0) & (f < L)] for f in fr], L


def peaks_block(onsets_s, dur, key):
    """``planted/tools/make_planted.py``'s peaks_block, the same calls and arguments."""
    import measure_real_intervals as mri
    from bugarach import event_floor as ef

    frames, L = frames_of(onsets_s, dur)
    wf = int(round(WINDOW_SEC / DT))
    try:
        fl = ef.window_floor(frames, L, DT, key=key, draws=DRAWS, window_sec=WINDOW_SEC)
    except ValueError as e:
        return dict(floor=None, n_events=None, note=str(e))
    ev = mri.events_of(ef.coactive_counts(frames, L, wf), fl.floor, DT, wf, 0.0,
                       merge_sec=WINDOW_SEC)
    c = [x for _, x in ev]
    q = np.percentile(c, [25, 50, 75]).tolist() if c else [None] * 3
    return dict(floor=int(fl.floor), n_events=len(c), events_per_hour=len(c) / (dur / 3600.0),
                size_q25=q[0], size_q50=q[1], size_q75=q[2], note="")


def measure_one(task):
    path, do_peaks, pkey = task
    import make_ground_truth_twins as tw

    d = json.load(open(path, encoding="utf-8"))
    frames, L = frames_of(d["onsets_s"], d["duration_s"])
    m = tw.measure(frames, L)
    n = len(frames)
    sizes = [len(p["rois"]) for p in d["planted"]]
    row = dict(slice=d["slice"], stream=d["stream"], construction=d["construction"],
               seed=d["seed"], n_rois=n, duration_s=d["duration_s"],
               events_per_roi_per_min=sum(map(len, frames)) / n / (d["duration_s"] / 60),
               bg=m["bg"], q=m["q"] if m["found"] else None, e=m["e"] if m["found"] else None,
               w=m["w"], found=bool(m["found"]), planted_events=len(sizes),
               planted_size_min=min(sizes) if sizes else None,
               planted_size_median=float(np.median(sizes)) if sizes else None,
               planted_size_max=max(sizes) if sizes else None,
               planted_sizes=";".join(map(str, sizes)))
    if do_peaks:
        pk = peaks_block(d["onsets_s"], d["duration_s"], pkey)
        row.update({f"pk_{k}": v for k, v in pk.items()})
    return row


def cmd_measure(a):
    root = run_dir()
    out = root / "pages" / "reviewA"
    out.mkdir(parents=True, exist_ok=True)
    # Rows already measured are kept: a measure depends only on the file and its seeded key, so
    # adding a pipeline measures that pipeline only.
    path = out / "reviewA_measures.csv"
    old = list(csv.DictReader(open(path, encoding="utf-8"))) if path.exists() else []
    have = {(r["slice"], r["stream"], r["construction"], int(r["seed"])) for r in old}
    subs = [x for x in ("estimator", "peaks", "planted") if (root / x / "DONE.txt").exists()]
    tasks = []
    for sid in SLICES:
        for st in STREAMS:
            for c in CONSTRUCTIONS:
                sub = SUB[c]
                if sub not in subs:
                    continue
                for s in SEEDS:
                    if (sid, st, c, s) in have:
                        continue
                    p = root / sub / f"{sid}_{st}_{c}_seed{s:02d}.json"
                    if not p.exists():
                        raise SystemExit(f"missing {p.name}")
                    key = (f"replicants-{sub}-2026-12-12", sid, st, c, s)
                    tasks.append((str(p), sub != "planted", key))
    if not old:
        rng = np.random.RandomState(20261212)
        pl = [i for i, t in enumerate(tasks) if not t[1]]
        for i in rng.choice(pl, CHECK_PLANTED, replace=False):
            tasks[i] = (tasks[i][0], True, tasks[i][2])
    print(f"{len(tasks)} Replicants; peaks block on {sum(t[1] for t in tasks)}", file=sys.stderr)
    t0 = time.time()
    rows = old
    with ProcessPoolExecutor(a.jobs) as ex:
        for k, r in enumerate(ex.map(measure_one, tasks, chunksize=4), 1):
            rows.append(r)
            if k % 120 == 0:
                print(f"  {k}/{len(tasks)}  {time.time() - t0:.0f} s", file=sys.stderr)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out / "reviewA_measures.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)
    print("wrote", out / "reviewA_measures.csv", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure")
    m.add_argument("--jobs", type=int, default=12)
    p = sub.add_parser("pages")
    p.add_argument("--only", nargs="+", help="these slices only (a check)")
    a = ap.parse_args(argv)
    if a.cmd == "measure":
        return cmd_measure(a)
    return cmd_pages(a)


# ----------------------------------------------------------------------------------------------
# pages
# ----------------------------------------------------------------------------------------------
LABEL = {"real": "Real recording", "estimator-flat": "Estimator · flat",
         "estimator-background": "Estimator · rate change on background",
         "estimator-events": "Estimator · rate change on coordinated events",
         "estimator-whole": "Estimator · rate change on both",
         "estimator-null": "Estimator null · flat", "estimator-null-rate": "Estimator null · rate change",
         "peaks-flat": "Peaks · flat", "peaks-background": "Peaks · rate change on background",
         "peaks-events": "Peaks · rate change on coordinated events",
         "peaks-whole": "Peaks · rate change on both", "peaks-null": "Peaks null · flat",
         "peaks-null-rate": "Peaks null · rate change",
         "planted-peaks": "Planted · peaks", "planted-clustering": "Planted · clustering",
         "planted-estimator": "Planted · at the estimator's values"}
CELL_PX = 330          # displayed width of one raster cell
DPI = 200              # PNGs are drawn at twice the displayed size, for the enlarged view
LANE_IN = 0.30         # the planted-event lane's height: 30 px on the page
RED, INK = "#D55E00", "#000000"


def _f(x, nd=2):
    if x is None or x == "" or (isinstance(x, float) and not np.isfinite(x)):
        return "–"
    x = float(x)
    if abs(x) >= 100:
        return f"{x:.0f}"
    return f"{x:.{nd}f}"


def _band(v, nd=2):
    v = np.array([x for x in v if x is not None and x != "" and np.isfinite(float(x))], float)
    if not v.size:
        return "–"
    lo, md, hi = np.percentile(v, [2.5, 50, 97.5])
    return f"{_f(md, nd)} <span class=r>({_f(lo, nd)}–{_f(hi, nd)})</span>"


def raster_png(trains_s, dur, planted, floor, *, lane=True, span=None):
    """One raster, black on white, with its planted-event lane above (empty for a real one).
    ``span``: the time axis's length in s, the same for every panel of a figure so their scales
    match (a Replicant lasts the recording's imaged seconds, a little under its span)."""
    span = span or dur
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "Arial", "font.size": 10})
    n = len(trains_s)
    order = np.argsort([-len(t) for t in trains_s], kind="stable")
    h_r = max(1.0, 0.022 * n)
    lane_png = None
    if lane:
        # The lane is its own image, the same width and margins as the raster, so the page can
        # hide it in place (visibility, not display) and the raster below does not move.
        fl = plt.figure(figsize=(CELL_PX / 100, LANE_IN), dpi=DPI)
        ax_l = fl.add_axes([0.13, 0.0, 0.81, 1.0])
        for p in planted:
            below = floor is not None and len(p["rois"]) < floor
            ax_l.plot([p["t_s"]], [0.5], marker="v", ms=3.2, color=RED if below else INK, lw=0)
        ax_l.set_xlim(0, span)
        ax_l.set_ylim(0, 1)
        ax_l.axis("off")
        buf = io.BytesIO()
        fl.savefig(buf, format="png", dpi=DPI)
        plt.close(fl)
        lane_png = base64.b64encode(buf.getvalue()).decode()
    fig = plt.figure(figsize=(CELL_PX / 100, h_r + 0.48), dpi=DPI)
    ax = fig.add_axes([0.13, 0.42 / (h_r + 0.48), 0.81, h_r / (h_r + 0.48)])
    for row, i in enumerate(order):
        t = np.asarray(trains_s[i], float)
        if t.size:
            ax.vlines(t, n - row - 0.9, n - row - 0.1, color=INK, lw=0.5)
    ax.set_ylim(0, n)
    ax.set_xlim(0, span)
    ticks = np.arange(0, span + 1, 300)
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{int(t // 60)}m" for t in ticks])
    ax.set_yticks([])
    ax.set_ylabel("ROI")
    ax.set_xlabel("time")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI)
    plt.close(fig)
    return lane_png, base64.b64encode(buf.getvalue()).decode()


def load_tables(root):
    meas = list(csv.DictReader(open(root / "pages" / "reviewA" / "reviewA_measures.csv",
                                    encoding="utf-8")))
    psum = {(r["slice"], r["stream"], r["construction"]): r
            for r in csv.DictReader(open(root / "planted" / "planted_summary.csv", encoding="utf-8"))}
    pk = root / "peaks" / "peaks_summary.csv"
    if pk.exists():
        for r in csv.DictReader(open(pk, encoding="utf-8")):
            psum[(r["slice"], r["stream"], r.get("construction") or r["form"])] = r
    by = {}
    for r in meas:
        by.setdefault((r["slice"], r["stream"], r["construction"]), []).append(r)
    return by, psum


def floor_of(key, rows, psum):
    """The construction's ADR-0008 floor in ROIs: median over its seeds. Where the package's own
    summary gives one it is used, so a Replicant has one floor everywhere: the floor's null is
    seeded by a key, and a different key moves a seed's floor by a ROI now and then."""
    if key[2] in PLA:
        v = psum[key]["floor_median"]
        return float(v) if v != "" else None
    if key[2] in PEA:
        v = psum[key]["replicant_floor_median"]
        return float(v) if v != "" else None
    v = [float(r["pk_floor"]) for r in rows if r.get("pk_floor") not in (None, "")]
    return float(np.median(v)) if v else None


def below_floor(rows, floor):
    """Planted events with fewer ROIs than the floor, over all seeds: (below, total)."""
    if floor is None:
        return None, sum(int(r["planted_events"]) for r in rows)
    sizes = [int(x) for r in rows for x in r["planted_sizes"].split(";") if x]
    return sum(s < floor for s in sizes), len(sizes)


def real_table(obs):
    est, pk, nf = obs["estimates_pairs_and_triples"], obs["peaks"], obs["null_floor"]
    q = pk.get("event_size_quartiles_cells") or [None] * 3
    f = (pk.get("floors_cells") or [None])[0]
    rows = [("ROIs", f"{obs['observed_facts']['n_rois']} ROIs"),
            ("events per ROI per min", _f(obs["observed_facts"]["events_per_roi_per_min"])),
            ("background events per ROI per min", _f(est["background_events_per_roi_per_min"])),
            ("share of ROIs per coordinated event", _f(est["share_of_rois_per_coordinated_event"])),
            ("coordinated events per min", _f(est["coordinated_events_per_min"])),
            ("correlogram half-width (s)", _f(est["correlogram_halfwidth_s"])),
            ("ADR-0008 floor (ROIs)", _f(f, 0)),
            ("peaks events per hour", _f(pk["events_per_hour"], 1)),
            ("peaks event size, quartiles (ROIs)",
             " · ".join(_f(x, 0) for x in q) if q[0] is not None else "no events"),
            (f"null floor, flat: share of {nf['draws']} draws with a find",
             f"{_f(nf['flat']['find_rate'])} <span class=r>({_f(nf['flat']['find_rate_95'][0])}–"
             f"{_f(nf['flat']['find_rate_95'][1])})</span>"),
            (f"null floor, 5 min rate change: share of {nf['draws']} draws with a find",
             f"{_f(nf['p5']['find_rate'])} <span class=r>({_f(nf['p5']['find_rate_95'][0])}–"
             f"{_f(nf['p5']['find_rate_95'][1])})</span>")]
    return rows, f


def rep_table(key, rows, psum, obs, floor):
    est, pk = obs["estimates_pairs_and_triples"], obs["peaks"]
    fr = (pk.get("floors_cells") or [None])[0]
    rq = pk.get("event_size_quartiles_cells") or [None] * 3
    g = lambda m: [r[m] if r[m] != "" else None for r in rows]
    finds = sum(r["found"] == "True" for r in rows)
    if key[2] in PLA:
        s = psum[key]
        pk_rows = [("ADR-0008 floor (ROIs)", f"{_f(s['floor_median'], 0)}", _f(fr, 0)),
                   ("peaks events per hour",
                    f"{_f(s['events_per_hour_median'], 1)} <span class=r>({_f(s['events_per_hour_lo95'], 1)}–"
                    f"{_f(s['events_per_hour_hi95'], 1)})</span>", _f(pk["events_per_hour"], 1)),
                   ("peaks event size, median quartiles (ROIs)",
                    " · ".join(_f(s[f"size_q{k}_median"], 0) for k in (25, 50, 75))
                    if s["size_q50_median"] != "" else "no events",
                    " · ".join(_f(x, 0) for x in rq) if rq[0] is not None else "no events")]
    else:
        def qmed(k):
            v = [float(r[f"pk_size_q{k}"]) for r in rows if r.get(f"pk_size_q{k}") not in ("", None)]
            return _f(np.median(v), 0) if v else None
        qs = [qmed(k) for k in (25, 50, 75)]
        pk_rows = [("ADR-0008 floor (ROIs)", _f(floor, 0), _f(fr, 0)),
                   ("peaks events per hour", _band(g("pk_events_per_hour"), 1),
                    _f(pk["events_per_hour"], 1)),
                   ("peaks event size, median quartiles (ROIs)",
                    " · ".join(qs) if qs[1] else "no events",
                    " · ".join(_f(x, 0) for x in rq) if rq[0] is not None else "no events")]
    b, tot = below_floor(rows, floor)
    sizes = [int(x) for r in rows for x in r["planted_sizes"].split(";") if x]
    planted = ("planted events, all 10 seeds",
               f"{tot} events" + (f", {min(sizes)}–{max(sizes)} ROIs each" if sizes else ""), "")
    bf = ("planted events below the floor (don't care)",
          "–" if b is None else (f"<b class=red>{b} of {tot}</b>" if b else f"0 of {tot}"), "")
    out = [("events per ROI per min", _band(g("events_per_roi_per_min")),
            _f(obs["observed_facts"]["events_per_roi_per_min"])),
           ("background events per ROI per min", _band(g("bg")),
            _f(est["background_events_per_roi_per_min"])),
           ("share of ROIs per coordinated event, seeds with a find", _band(g("q")),
            _f(est["share_of_rois_per_coordinated_event"])),
           ("coordinated events per min, seeds with a find", _band(g("e")),
            _f(est["coordinated_events_per_min"])),
           ("correlogram half-width (s)", _band(g("w")), _f(est["correlogram_halfwidth_s"])),
           ("seeds with a find (of 10)", f"{finds} seeds", "")] + pk_rows + [planted, bf]
    return out, b


def table_html(rows, real_col=True):
    head = "<tr><th>measure</th><th>this</th><th>real</th></tr>" if real_col else \
        "<tr><th>measure</th><th>real</th></tr>"
    body = "".join(f"<tr><td>{html.escape(r[0])}</td>" + "".join(f"<td>{c}</td>" for c in r[1:])
                   + "</tr>" for r in rows)
    return f"<table class=m>{head}{body}</table>"


def seed1(root, sid, st, c):
    sub = SUB[c]
    return json.load(open(root / sub / f"{sid}_{st}_{c}_seed01.json", encoding="utf-8"))


CSS = """
body{font-family:Arial,Helvetica,sans-serif;font-size:14px;color:#111;margin:18px;max-width:1800px}
h1{font-size:20px;margin:0 0 10px}
h2{font-size:16px;margin:26px 0 6px}
.legend{font-weight:normal;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(5,%dpx);gap:14px 12px}
.cell img.ras{width:%dpx;cursor:zoom-in;display:block}
.lane{height:30px}.lane img{width:100%%;height:30px;display:block}
body.lanes-off .lane img,body.lanes-off #ovl{visibility:hidden}
.controls{position:sticky;bottom:0;background:#fff;border-top:2px solid #111;padding:10px 0;
margin-top:24px;font-size:14px;z-index:5}
.controls label{font-weight:bold;cursor:pointer}
.cell .t{font-weight:bold;margin:0 0 2px}
table.m{border-collapse:collapse;font-size:13px;width:100%%;margin-top:4px}
table.m td,table.m th{border-top:1px solid #ddd;padding:2px 3px;text-align:left;vertical-align:top}
table.m th{font-weight:bold}
.r{color:#555}
.red{color:#D55E00}
table.s{border-collapse:collapse;font-size:13px;margin:6px 0 16px}
table.s td,table.s th{border:1px solid #ccc;padding:3px 6px;text-align:left}
.text{max-width:900px;line-height:1.45;margin-top:30px;font-size:14px}
#ov{display:none;position:fixed;inset:0;background:rgba(255,255,255,.97);overflow:auto;z-index:9;
cursor:zoom-out;text-align:center}
#ov img{width:%dpx;margin:0 auto;display:block}
#ovl{height:60px}
""" % (CELL_PX, CELL_PX, CELL_PX * 2)
CONTROLS = """<div class=controls><label><input type=checkbox id=lanes> Show the planted-event
lanes</label> <span class=r>· all lanes on every Review A page at once; they start hidden so that
the first look is the look test (whether a Replicant looks like the recording, judged without being
told where its coordination is), and the setting is kept as you move between pages.</span></div>"""
JS = """<div id=ov onclick="this.style.display='none'"><img id=ovl alt=''><img id=ovi alt=''></div>
<script>(function(){var k='reviewA-lanes',b=document.body,c=document.getElementById('lanes');
function set(on){b.classList.toggle('lanes-off',!on);c.checked=on;
try{localStorage.setItem(k,on?'1':'0')}catch(e){}}
var on=false;try{on=localStorage.getItem(k)==='1'}catch(e){}set(on);
c.onchange=function(){set(c.checked)};
document.querySelectorAll('.cell img.ras').forEach(function(i){i.onclick=function(){
var l=i.parentNode.querySelector('.lane img'),ol=document.getElementById('ovl');
if(l){ol.src=l.src;ol.style.display='block'}else{ol.removeAttribute('src');ol.style.display='block'}
document.getElementById('ovi').src=i.src;document.getElementById('ov').style.display='block'}})})();
</script>"""
LEGEND = ("<span class=legend>Lane above each Replicant (hidden until switched on below): ▼ a "
          "planted event at or above that "
          "Replicant's ADR-0008 floor; <span class=red>▼</span> a planted event below it (don't "
          "care). Seed 1 is drawn; tables are over seeds 1–10, median (2.5–97.5 percentile range).</span>")


def page_name(topic):
    from naming import artifact_name
    return artifact_name.build(artifact_name.load_codes(), type="explainer", ext="html",
                               topic=topic, date="20261212")


def blocks(root, by):
    """(heading, constructions) for each block a page draws: the pipelines whose package is done,
    then 064's three earlier twin forms."""
    out = [(title, forms) for sub, title, forms in PIPELINES
           if (root / sub / "DONE.txt").exists() and all((SLICES[0], "fast", c) in by for c in forms)]
    return out + [("064's earlier twin constructions", PLA)]


def recording_page(sid, real, root, by, psum, stamps):
    parts, summary, k = [], [], 0
    for st in STREAMS:
        obs = json.load(open(root / "real" / f"{sid}_{st}_observed.json", encoding="utf-8"))
        rec = real[st][sid]
        rt, _ = real_table(obs)
        span = max(rec["dur"], 1200.0)
        _, real_png = raster_png(rec["trains_s"], rec["dur"], [], None, lane=False, span=span)
        real_cell = (f"<div class=cell><div class=t>{LABEL['real']}</div><div class=lane></div>"
                     f"<img class=ras src='data:image/png;base64,{real_png}' "
                     f"alt='{sid} {st} real raster'>"
                     f"{table_html(rt, real_col=False)}</div>")
        n = obs["observed_facts"]["n_rois"]
        for title, forms in blocks(root, by):
            cells = [real_cell]
            for i, c in enumerate(forms):
                key = (sid, st, c)
                rows = by[key]
                floor = floor_of(key, rows, psum)
                d = seed1(root, sid, st, c)
                tbl, b = rep_table(key, rows, psum, obs, floor)
                summary.append((st, c, floor, b, below_floor(rows, floor)[1],
                                [int(x) for r in rows for x in r["planted_sizes"].split(";") if x]))
                lane_png, png = raster_png(d["onsets_s"], d["duration_s"], d["planted"], floor,
                                           span=span)
                if i == 4:              # the two nulls start a second row, under the flat form
                    cells.append("<div></div>")
                cells.append(f"<div class=cell><div class=t>{LABEL[c]}</div>"
                             f"<div class=lane><img class=lanei src='data:image/png;base64,{lane_png}' "
                             f"alt='planted events, {c}, seed 1'></div>"
                             f"<img class=ras src='data:image/png;base64,{png}' alt='{sid} {st} {c} seed 1'>"
                             f"{table_html(tbl)}</div>")
            k += 1
            parts.append(f"<h2>Figure {k}. {st.capitalize()} stream, {n} ROIs · {title}: the real "
                         f"recording and {len(forms)} Replicants. {LEGEND}</h2>"
                         f"<div class=grid>{''.join(cells)}</div>")
    body = (f"<h1>Review A · {sid}: {WHY[sid]} · each stream beside its Replicants</h1>"
            + "".join(parts) + CONTROLS + TEXT.format(**stamps) + JS)
    return f"<!DOCTYPE html><html><head><meta charset=utf-8><title>Review A · {sid}</title>"            f"<style>{CSS}</style></head><body class=lanes-off>{body}</body></html>", summary


TEXT = """<div class=text><h2>What this page shows</h2>
<p>Tony's order for this run (2026-12-12): characterize the real data, create simulated data,
optimize and train the detectors, run on real data. This is Review A, the gate between the second and
third steps: the simulated recordings (Replicants) beside the real one, before any detector setting is
searched on them. Dataset {dataset}, baseline analysis window only.</p>
<p><b>Rasters.</b> One row per ROI, busiest at the top, one mark per event onset, black on white,
over the recording's 20 minutes; nothing is drawn on them. The real recording's lane is empty: its
coordination is not known, only estimated. Click a raster to enlarge it.</p>
<p><b>The Replicants.</b> Each pipeline has six forms. The estimator pipeline's twin is fitted to
the real recording's pairs-and-triples estimates (as Figure 5 of the explainer fits it). The peaks
pipeline's is planted at the recording's own peaks values, not fitted (Tony, 2026-12-12: repeat the
first step with the peaks approach): coordinated events at the recording's peaks events per minute,
split equally among three sizes at the 25th, 50th and 75th percentiles of their ROI counts, with the
recording's correlogram jitter; the background is the recording's rate less what is planted. Both
pipelines use the same generator, so they differ only in the instrument that sets the planted
events. In both, the recording's own rate change, smoothed over 5 min, is put on
nothing, on the background, on the coordinated events, or on both, and the two nulls plant nothing:
background at the recording's own rate and per-ROI spread, flat or following the 5 min profile.
Pipelines appear on this page once their package is finished. The three earlier forms are 064's:
the twin records built for this export with the peaks and the clustering participation instruments,
and a twin planted at the estimator's measured values without fitting. Every panel of a figure shares
one time axis, the real recording's 20 minutes; a Replicant lasts the imaged seconds.</p>
<p><b>Measures.</b> Each table gives the Replicant's measure over seeds 1–10 (median and 2.5–97.5
percentile range) beside the real recording's. The pairs-and-triples estimates are
<code>make_ground_truth_twins.measure</code>; share and coordinated events per min are over the seeds
in which the estimator reports a find. The peaks block is the stage 1 instrument (the window's own
ADR-0008 floor from 1,000 draws, 2 s window, events merged within 2 s). The real recording's null
floor is the share of draws with nothing planted in which the estimator still reports a find.</p>
<p><b>The ADR-0008 floor beside the planted event size.</b> A planted event with fewer ROIs than its
Replicant's floor cannot be called by the peaks instrument and is "don't care" to the detectors.
Such events are red in the lane, and each table counts them over all ten seeds.</p>
<p><b>The lanes start hidden.</b> The earlier Review A pages
(<code>make_review_a_pages.py</code>) drew no planted markers, so that the eye judges whether the
simulations look like data without being told where the coordination is. Reading that as the reason,
these pages open with the lanes hidden, so the first look is that look test; the control after the
figures shows them, for the floor question (Tony, 2026-12-12: "can we build a toggle on the html
review"). Hiding a lane blanks it in place, so no raster moves.</p>
<p>Sources: <code>real/</code> (065 ground truth), <code>estimator/</code> (065 explainer, tool
{est_tool}), <code>planted/</code> (064, main {planted_commit}); measures and page by
<code>tools/make_replicant_review_a.py</code> @ {tool}.</p></div>"""


def real_recordings():
    """The real trains, as the Replicants were fitted to them (``make_drift_explainer.survey``)."""
    import make_drift_explainer as mde
    import measure_coordination_rates as mcr

    out = {}
    for st in STREAMS:
        out[st] = {}
        for rec in mde.survey(st):
            if rec["slice"] in SLICES:
                out[st][rec["slice"]] = dict(trains_s=[np.asarray(t) * mcr.DT for t in rec["trains"]],
                                             dur=rec["L"] * mcr.DT)
    return out


def summary_page(allsum, stamps, names, blks):
    tables = []
    for t, (title, forms) in enumerate(blks, 1):
        forms = [c for c in forms if not c.endswith(("-null", "-null-rate"))]
        head = "".join(f"<th>{html.escape(LABEL[c])}</th>" for c in forms)
        rows = []
        for sid in SLICES:
            for st in STREAMS:
                tds = []
                for c in forms:
                    _, _, floor, b, tot, sizes = allsum[(sid, st, c)]
                    if not sizes:
                        tds.append("<td>nothing planted</td>")
                        continue
                    size = f"{min(sizes)}–{max(sizes)}" if min(sizes) != max(sizes) else f"{sizes[0]}"
                    cls = " class=red" if b else ""
                    tds.append(f"<td{cls}>{size} ROIs vs floor {_f(floor, 0)}: "
                               f"{b if b is not None else '–'} of {tot} below</td>")
                rows.append(f"<tr><td><a href='{names[sid]}'>{sid}</a></td><td>{st}</td>"
                            f"{''.join(tds)}</tr>")
        tables.append(
            f"<h2>Table {t}. {title}: planted event size against each Replicant's ADR-0008 floor, "
            f"per recording and stream. <span class=legend>Size range in ROIs over seeds 1–10; floor "
            f"in ROIs, median over seeds; <span class=red>red</span>: some planted events are below "
            f"the floor (don't care to the detectors). The nulls plant nothing and are left out."
            f"</span></h2><table class=s><tr><th>recording</th><th>stream</th>{head}</tr>"
            f"{''.join(rows)}</table>")
    links = " · ".join(f"<a href='{names[s]}'>{s}</a> ({WHY[s]})" for s in SLICES)
    body = (f"<h1>Review A · Replicants run, 2026-12-12 · summary</h1>" + "".join(tables)
            + f"<p>Recording pages: {links}</p>" + CONTROLS + TEXT.format(**stamps) + JS)
    return f"<!DOCTYPE html><html><head><meta charset=utf-8><title>Review A · summary</title>"            f"<style>{CSS}</style></head><body class=lanes-off>{body}</body></html>"


def cmd_pages(a):
    root = run_dir()
    out = root / "pages" / "reviewA"
    by, psum = load_tables(root)
    real = real_recordings()
    from build_estimator_replicants import commit
    e1 = seed1(root, SLICES[0], "fast", "estimator-flat")
    p1 = seed1(root, SLICES[0], "fast", "planted-peaks")
    stamps = dict(dataset=ROLE, est_tool=html.escape(e1["tool"].split("@")[-1].strip()),
                  planted_commit=html.escape(p1["tool"].split("@")[-1].split(";")[0].strip()),
                  tool=commit())
    names = {sid: page_name(f"replicants-review-a-{sid.replace('_', '-')}") for sid in SLICES}
    allsum = {}
    for sid in (a.only or SLICES):
        page, summ = recording_page(sid, real, root, by, psum, stamps)
        for st, c, floor, b, tot, sizes in summ:
            allsum[(sid, st, c)] = (st, c, floor, b, tot, sizes)
        (out / names[sid]).write_text(page, encoding="utf-8")
        print("wrote", names[sid], file=sys.stderr)
    if not a.only:
        sname = page_name("replicants-review-a-summary")
        (out / sname).write_text(summary_page(allsum, stamps, names, blocks(root, by)),
                                 encoding="utf-8")
        print("wrote", sname, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

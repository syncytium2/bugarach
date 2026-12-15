# Quick replicate 1: tuned learned models against the coded detectors, on the fast bench

> ⚠ **Stale, and written after the fact.** See [`STALE.md`](STALE.md). This folder arrived with
> no README; this page, added on 2026-12-08, only says what the files are. It does not interpret
> the numbers, and none of them is quoted as a finding.

**What ran.** `tools/tune_learned_vs_coact.py --quick --replicate 1 --device cuda --gpu-jobs 1
--jobs 12 --detectors coact,loco,rate,sce,sync,cicada`, on WSMIP065 (one RTX A4000 GPU), started
2026-09-18 at 5:24 PM EDT at commit `7a95e8a`. That tool is not on `main`: it lives on the
`tune-bench-comparison` branch and its relatives (PR #642, closed). The `--quick` flag is a
reduced grid: three outer folds, two training seeds per learned model, 58 fits, no errors.

**On what.** Simulated recordings only, on the fast bench as it stood on 2026-09-18 (the quiet and
busy backgrounds, 45-minute recordings of 33 ROIs, planted events at least 120 s apart). The score
is each background's pooled F1, averaged over the two backgrounds. Six coded detectors (CoactDetect,
LoCo, rate+context, binned SCE, SPIKE-synch, cicada) are tuned on a grid; four learned models
(`chorus_norm`, `chorus_gain_norm`, `tube`, `line_length`) are trained and tuned; each is then
scored on recordings it was not tuned on, with and without the false-call gate.

**The files.**

| file or folder | what it holds |
|---|---|
| `meta.json` | the declaration: bench parameters, backgrounds, scoring rule, per-fold false-call budgets, machine and commit, and a note on reproducing gate 1 against the Mac's run |
| `progress.json`, `ran.json` | per-stage progress counts, and every job with its status and seconds |
| `configs/<detector>/` | each configuration tried, one JSON per configuration key |
| `selections/{gated,ungated}/outer<k>/` | per outer fold, the configuration each detector chose, with and without the gate |
| `chosen/{gated,ungated}/outer<k>/` | the chosen settings: `detector_settings.csv` for a coded detector, one JSON per training seed for a learned model |
| `results.json` | per detector and fold: F1 by background, recall, precision, false calls per hour on the probe and on the empty recordings; then paired differences learned minus coded (mean, sd, t over the 3 folds) |

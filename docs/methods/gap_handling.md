---
title: "Methods: how each analysis handles gaps"
subtitle: "Draft for review, 2026-12-06. A record of the code on that day, not of a validated result."
author: "Tony DeFazio"
---

![**Figure 1. How each analysis treats a gap, on 6 December 2026.** **A**, a schematic recording
with one gap and the three kinds of event the columns of B refer to. **B**, one row per analysis,
grouped by repository. Each cell says what the analysis does with that part of a gap. The fill
gives the kind of treatment (legend under the matrix) and the text gives the specifics. *Status*
says whether the code is on the repository's default branch, on a branch not yet merged, or built
but not called by anything. The figure is a schematic: no folder on disk yet declares a gap.
Built by `tools/make_gap_handling_figure.py`, which holds the source file and line for every
row.](figures/explainer_gap-handling_20261206.png)

# Gaps

A **gap** is time in a recording that holds no usable data. There are two sources. A recording
may not have been imaged continuously, as in the DANDI:000219 sessions of the Cossart lab, which are
five movies with 17 to 18 s between them. Or a reviewer may have **blanked** a window, marking a
stretch of an imaged recording as unusable. On 2026-12-06 Tony ruled that blanked time is a gap
throughout the analysis estate, and that a folder declares it in `imaging.csv`, the same way it
declares time that was not imaged
([ADR 2026-12-06-da74](../adr/2026-12-06-da74-blanked-time-is-a-gap.md); export contract
revision 13, [`export_folder_spec.md`](../export_folder_spec.md)).

The analyses below were written before that ruling, and they treat a gap in five different ways
(Figure 1B). An analysis can count it as recording time, remove it from the time it measures,
bridge it with a straight line, leave it as missing values (NaN, not a number), or refuse to run.
This section records which analysis does which, so a result can be read with the right
denominator in mind.

## Where blanked windows come from

The producer, interface2, keeps a register of reviewed blank windows. `if2_blank_windows.m` reads
the register, blanks the first second of every recording (`:20`), and merges overlapping windows so
each blanked second is counted once (`:81-83`). A window covers every region of interest (ROI, one
imaged cell) unless the register names the ROIs it covers. By default an event is inside a window
when its onset or its peak falls inside it. A window marked `onset_only` holds only events whose
onset falls inside. The revised senktide and TTX (tetrodotoxin) export of 2026-12-05 blanks 44
windows across its 14 recordings, 239 s in all (ADR 2026-12-06-da74).

## Exports from interface2 (Figure 1B, first five rows)

- **To fireflies** (`if2_export_pilot_fsw.m`). Events inside a window are dropped, and the blanked
  time is taken out of the window's duration, so the exported rate is events per second actually
  observed (`:62-69`, `:232-233`). Time in an `onset_only` window counts as blanked too (`:190`).
  An event that starts before a window and peaks before it is kept.
- **To bugarach** (`if2_pilot_export_eval.m`, `local_blank`, `:86-125`). Events inside a window
  are removed from the event tables, with the same onset-or-peak rule. Each removed event is listed
  in `review_blanked_excluded.tsv`, and the windows are listed in `review_blank_windows.tsv`. No
  `imaging.csv` is written, so the blanked time reaches bugarach as ordinary recording time.
- **Coordination rates** (`run_coord_rate_export.m`). The duration is the nominal window length
  (`:123`), and the exporter reads no blank windows, so blanked time and the events in it are
  counted.
- **To colonel_kernel** (`if2_export_kernel_lab.m`, contract version 2). Each blanked stretch of
  the trace is bridged with a straight line between its good neighbours (`:13`), the one form
  implemented because it is what colonel_kernel chose (`:63-65`). Spikes inside a blank are kept
  (`:20`).
- **Reading jsMLspike results** (`if2_jsmlspike_slice.m`, `if2_jsmlspike_rates.m`). Events inside
  a mask are dropped (`:147`), and a rate is divided by observed time only (`:31`), with NaN when no
  time was observed (`:36`).

## fireflies

fireflies does no gap handling of its own. Its rates and mixed models take the duration column as
exported: event rate is `n_events / duration` (`td/stats-pairs5-joint.R:135`), and the negative
binomial count model uses `offset(log(duration))` (`:77`). Because the export to fireflies has
already removed blanked time from the duration, these rates are per observed second. The pairs5
figures scale a rate to events per 5 min, so a window shortened by blanking is still compared at the
same rate (`td/fig-pairs5.R:220-223`).

## bugarach

- **Loading a folder.** When a folder has `imaging.csv`, an event that starts in a gap, or whose
  width runs past the end of its stretch, is refused, and the folder does not load
  (`src/bugarach/io.py:710-715`, `imaging.validate`).
- **Every analysis after loading.** Detection, the nulls built from circular shifts and
  surrogates, the rates, the co-modulation measures and the viewers all treat a gap as recording
  time. A null therefore places shifted events in time where the data hold none.
- **Splicing.** `bugarach.imaging` can place the stretches back to back for detection, with a pad
  at each seam that the caller states, and map calls back to the real clock. No analysis calls it
  yet (ADR 2026-11-14-7a3a, Consequences).
- **Benches.** The synthetic benches are continuous and contain no gaps.

## jsMLspike

- **Default.** A window holding any masked sample is refused and not run (`src/driver.js:145`,
  `:232-233`). The pairs5 runs therefore left out every window containing a blank.
- **`as-data`.** The filter runs through the bridged values from interface2 as if they were data.
  Events inside a mask are flagged `inMask` (`:326`), and the output lists the observed frames
  (`:337-338`).
- **Gap mode** (opt-in; branch `gap-mode-973d`, pull request #5, not merged). Gap samples add
  nothing to the likelihood, so the calcium state is carried across the gap without being fitted
  there (`src/mlspike.js:305`). Baseline and noise come from observed samples only (`:151`). No
  event is reported inside a gap: spikes the model infers there are reported per gap as a count,
  with no time (`src/driver.js:346-363`). Rates use observed time.

## colonel_kernel

- **Tab 2, on the default branch.** For deconvolution a missing sample is set to 0
  (`src/lib/Tab2.svelte:517-520`). The spike-triggered average (STA) omits missing samples
  (`:522`).
- **Lab recording contract version 3** (branch `lab-contract-v3`, not merged). A blanked window
  arrives as NaN, and the reader refuses a file unless the NaN covers exactly the blanked frames
  (`src/lib/lab/recording.js:229-275`). It also refuses the version 2 bridged form. For the
  baseline fluorescence F0, and only for it, a NaN run is bridged with a straight line
  (`extraction.js:135`), so the ratio dF/F0 stays NaN over the blank. Kernel fits leave the masked
  frames out without cutting the trace into segments (`compare.js:48-137`). Every spike is kept,
  including spikes inside a mask. The STA voids an event whose pre-spike baseline contains NaN
  (`src/lib/core/sta.js:133-147`).

# What does not yet follow the ruling

Four places treat a gap differently from ADR 2026-12-06-da74:

1. The coordination-rate export counts blanked time and its events as recording time.
2. The export to bugarach removes events in a blanked window but writes no `imaging.csv`, and every
   bugarach analysis after loading counts the gap as recording time.
3. The export to colonel_kernel bridges blanked stretches (contract version 2), while the
   version 3 reader, not yet merged, refuses that form.
4. jsMLspike does not run a window that contains a gap until gap mode is merged and enabled.

When interface2 ships `imaging.csv` with the blanked windows as gaps, bugarach will also refuse to
load until each of the 212 events in the revised export that start before a window and run into it
is resolved by the producer (ADR 2026-12-06-da74).

# Sources

Every line reference was read on 2026-12-06 on these commits: bugarach `main` at 75ad919;
interface2 `main` at f984081; fireflies `main` at c18c900; jsMLspike `main` at 35c1d60 and branch
`gap-mode-973d` at d949e52; colonel_kernel `main` at 0a172e6 and branch `lab-contract-v3` at
a9a3999. The jsMLspike gap-mode and colonel_kernel version 3 descriptions were given by the session
working in each repository and spot-checked against the cited lines. The table behind Figure 1B is
`ROWS` in `tools/make_gap_handling_figure.py`.

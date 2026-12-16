# The onset cross-correlogram: what the literature supports, and what it does not

**Written 2026-12-16**, while the coordination paragraph of the senktide/TTX manuscript's methods
was being revised. The question was simple — *what do we cite for the cross-correlogram of
calcium-event onsets?* — and the repository had no answer beyond the spike-train original. Three
literature searches ran that day. This file is their full record, so that the next person does
not run them again. **Consolidation is still open**: see
[`HANDOFF-correlogram-literature.md`](../../HANDOFF-correlogram-literature.md) at the repository
root until it is done.

**Verification levels used below.** *Full text*: the method was read in the paper itself, at the
location given. *Abstract*: the paper exists (DOI resolved, PubMed record) and the abstract
supports the claim; the location inside the paper was **not** confirmed. *Memory*: the agent
stated it without reading it, so treat it as a lead, not a citation. Nothing marked *abstract*
or *memory* should be cited until someone reads the paper.

## The answer, in three lines

1. **Method**: Perkel, Gerstein & Moore 1967 (already cited in
   [`correlogram_explainer/`](correlogram_explainer/README.md)); **the width statistic** —
   long-lag baseline subtracted, then width at half height — is Kohn & Smith 2005 (p. 3663).
2. **Its use on calcium-event onsets in slices at our frame rate**: Shimazaki et al. 2015 — the
   one close precedent found, from Ikegaya's slice data. Its erratum does not affect it. It shows
   the correlogram and how wide its peak is, but does not describe how the correlogram was
   computed; the method itself is cited to 1 and 3. Bonifazi et al. 2009 is a second slice use
   of onset correlograms, for a different purpose (below).
3. **Peak width as timing spread**: Cohen & Kohn 2011, Figure 3B (qualitative: width "depends
   on" the jitter SD); the σ√2 of two jittered copies is in print in Bair, Zohary & Newsome
   2001, Figure 13A legend.

And the finding that frames the paper: **no arcuate kisspeptin (KNDy) paper uses a
cross-correlogram of event times or a shuffle-based null for synchrony** (all nine checked in
full, 2026-12-16). The field standard is the Herbison lab's coincidence rule (events above 2 SD;
peaks in at least 2 cells within 10 s), at 2 Hz sampling, and no paper justifies the 10 s
window. The correlogram is new for this cell type, and the contrast is worth drawing: the
coincidence rule needs an event definition and a window, the correlogram needs neither, and it
carries its own chance level.

## What reading the papers in full changed (2026-12-16)

Every paper on the list was read in full on 2026-12-16 (four
read-only agents, and Smith & Kohn 2008 by the integrating session once Tony shelved it; the claims that carry the most weight checked again against the PDF text by
the integrating session). The corrections, most consequential first:

- **Our normalisation, observed ÷ independent expectation − 1, is published and was rejected
  for amount.** It is Aertsen et al. 1989's Eq. 6, the "scaled cross-correlation density",
  which they call "clearly unsatisfactory" (p. 907, Fig. 3F) because it is "decompressing too
  strongly in regions corresponding to low firing rates". This record had cited Aertsen as
  *support*. **It does not touch the width**: in our folded, stationary correlogram the expected
  count is nearly the same at every lag, so the ratio is the excess count divided by a constant
  and the half-width is the same either way. It does touch any use of the ratio's **height**,
  such as the "excess pairs" axis on the lag explainer.
- **The dilution we measured on 2026-12-02 is predicted in print, twice.** Wong et al. 1993
  (p. 933): broader, more frequent waves raise chance coincidences "and thus progressively
  reduce the correlation index"; for bursting neighbours the index "is simply the inverse of the
  cells' duty cycle". Cutts & Eglen 2014 Eq. 2 gives it in closed form: with shared rate λ_S
  fixed, i − 1 ≈ λ_S / (2Δt λ_A λ_B), so adding independent background divides it by the rate
  product. Our simulation confirms these; it is not a new finding.
- **Wong's correlation index is exactly our ratio** (p. 937): i = N_AB[±0.05 s] · T /
  (N_A N_B · 0.1 s), expectation from whole-recording mean rates, one value per pair. Pooling
  observed and expected over pairs and recordings before dividing is our own step; it weights
  pairs by expected count, so high-rate pairs dominate.
- **Cutts & Eglen never add uncoordinated events to coordinated trains** in a figure (their rate
  tests: a train against itself, Figs. 3–4; independent trains, Fig. 5A; the criterion is that
  doubling both rates *with the structure kept* leaves the measure unchanged). STTC's rate
  independence holds only in that sense; their own Fig. 6C shows it rising with spikes per
  burst.
- **Shoulder subtraction has a precedent, but the literature prefers a null that keeps the slow
  rate change.** Kohn & Smith 2005 subtract the mean correlogram at 950–1000 ms after removing a
  trial-shift predictor. Grün 2009: "the most efficient generator of false positives is a step
  of coherent firing rates", and features like that belong in the null; shifting whole trains
  keeps them if the shift is shorter than the rate modulation (p. 1133) — which is what our
  shifted copies (1.6–20 s, minutes-scale shared change kept) already do. Sorensen et al. 2017
  remove slow shared activity by band-passing the traces (Fig. 3), the trace-domain analogue.
- **Cohen & Kohn 2011 support width only qualitatively** ("a peak whose width depends on the
  s.d.", Fig. 3B legend; not "follows"), and their slow-drift check is a trial shift on spike
  counts (r_LT), not a correlogram shift predictor. They also show measured correlation tracks
  the **less active** cell of a pair.
- **Width conventions differ.** Kohn & Smith report full width at half maximum, first bin below
  half height, after 5 ms smoothing, no interpolation (ours is half of theirs, interpolated, not
  smoothed). Bair 2001 has no systematic width statistic. **No paper converts width to σ by
  calibration**; Cohen & Kohn and Bair simulate known Gaussian jitter, which is the precedent
  for doing so.
- **Excess area depends on the integration window** (Cohen & Kohn Fig. 3C; Bair's r_CCG(τ),
  Appendix A): any area-type amount we report must state its window.
- **Smith & Kohn 2008 separate sharp from broad with a jitter null, and warn about the broad
  peak.** They subtract the expected correlogram of data whose spikes are resampled within 50 ms
  windows (results unchanged for 25–100 ms), which keeps each cell's rate profile and removes
  everything slower than the window (p. 12593, Fig. 2). Their Discussion (p. 12599) says that
  earlier studies' peak height or area "can overestimate sharp synchrony by including the
  influence of a broad CCG peak". Our 5–10 s shoulder subtraction removes only what is flat
  across 5–10 s, so a shared component a few seconds wide would widen our half-width. A
  jitter-window null is the published way to rule that out. They report the **area within
  ±10 ms**, not a width, so Kohn & Smith 2005 stays the width citation.
- **Their amount is a per-event excess, not our ratio.** The correlogram is in "coincidences per
  spike": the count is divided by the overlap Θ(τ) and the geometric-mean rate (Eq. 2, as in Kohn
  & Smith 2005), and the jitter predictor is subtracted. This is an excess count scaled by the
  cells' counts. Our own reading, not theirs: when a fraction p of each cell's events are shared,
  it scales with p and is bounded, instead of growing as 1 ÷ (rate product) the way the ratio
  does. That makes it a published candidate for the lag explainer's non-diluting y axis.

## How this bears on bugarach's approach

1. **Width stands as the timing measure**, now with a method citation (Kohn & Smith), a
   qualitative one (Cohen & Kohn), a calcium-slice precedent (Shimazaki: about ±0.2 s), and σ√2
   in print (Bair). Calibration by simulation is ours and should be described as such.
2. **The ratio's height should not be used as an amount of coordination.** Three sources predict
   or reject it, and our simulation measures it. That is an argument, not a decision, for
   giving the lag explainer's y axis a quantity that does not dilute: the excess count (Aertsen's
   cross-covariance, Eq. 5; our "difference" candidate), or its split into participation and
   coordinated events per minute (factorial cumulants; see
   `docs/learned/runs/2026-12-02-coordination-axis-literature/` on branch
   `explainer/lag-and-background`). Which one is Tony's call.
3. **The slow correction is better framed as a null than as a subtraction.** Grün's rule names
   the shifted-copy null we already build; the 5–10 s shoulder subtraction can stay as a check
   that the two agree. Smith & Kohn 2008 add a second reason to prefer a null. A shared component
   narrower than the shoulder region widens the half-width, and only a null with a window
   shorter than the shoulder region can remove it. No one has yet tested
   whether our recordings hold such a component.
4. **Against the KNDy field**, the correlogram adds a chance level (Morris & Herbison 2023's own
   unstimulated periods held a coincident event 40% of the time), 0.1 s rather than 0.5 s lag
   resolution, and no window. What it cannot give is cells per event and recruitment order; a
   pooled pairwise correlogram weights a 12-cell event 66 times a 2-cell one. Report
   participation beside it.
5. **A direct comparison is possible**: Eddleston 2026's slice data (Apollo) and Moore 2022's
   in vivo data (OSF, osf.io/m5dxc) are open. Not started; a group comparison would be
   `fireflies`' by default (ADR-0017), a method comparison need not be.

## What our correlogram is (the facts a citation has to fit)

Checked against the code on 2026-12-16, so the sentence written about it is true of what ran.

- **Tool**: [`tools/measure_jitter_correlogram.py`](../../tools/measure_jitter_correlogram.py),
  using `raster` and `_autocorr_rows` from
  [`tools/measure_shared_rate_change.py`](../../tools/measure_shared_rate_change.py).
- **Input**: event onsets (`time_sec`, the t50 point of the rising phase), baseline analysis
  window only.
- **Onsets are frame times.** Every onset in both exports checked sits on the 0.1 s frame grid:
  107,238 onsets in 14 recordings of the APV/CNQX → GZ 4x r5 export
  (`apv-cnqx-then-gz_4x_20261209_v2`), and 228,804 onsets in 66 recordings of the senktide/TTX
  export (`2026-09-23_revised_2v_long_senktide_ttx_STEPS_AND_PINS_EXCLUDED`). The largest
  departure from a frame time is 0.000001 s, which is the six-decimal formatting of the CSV.
  Peak times (`peak_sec`) are on the same grid.
- **Bins are one frame (100 ms), and the correlogram is folded.** Lags run 0 to 10 s (100
  frames); each pair of onsets in **different** ROIs is counted once, at the absolute value of
  its lag. There is no negative side.
- **The zero-lag bin holds onsets in different ROIs detected in the same frame.** It is a frame
  identity, not a time window: "within 100 ms" or "≤ 100 ms" overstate it.
- **Normalised to chance**: each bin's count is divided by the count expected if every ROI were
  independent at its observed event count, so no coordination reads 1 at every lag.
  Observed and expected are pooled over recordings before dividing.
- **Width**: the mean excess at 5–10 s lag (the broad shoulder of shared slow rate change) is
  subtracted; the half-width at half-maximum is the lag at which the curve first falls below
  half its zero-lag value, **linearly interpolated between frames**. A value such as 0.205 s is
  an interpolation on a 100 ms grid, not a measurement at 5 ms resolution.
- **Width is not jitter.** If each participant's onset scatters with SD σ around a shared time,
  the lag between two of them scatters with SD σ√2. The tool converts width to σ by calibration
  on simulated recordings rather than by dividing by √2, because frame quantisation and
  participation also shape the peak.

## Search 1 — cross-correlograms of calcium-event times

Brief: precedents for a correlogram of calcium-event times, pooled over pairs of cells, used to
show coordination; Yuste lab first, because the question was asked about Yuste.

**No Yuste-lab paper uses one.** Ranked candidates, all read in full text:

| # | Reference | Where | What they did | Match to ours |
|---|---|---|---|---|
| 1 | **Shimazaki H, Sadeghi K, Ishikawa T, Ikegaya Y, Toyoizumi T (2015).** Simultaneous silence organizes structured higher-order interactions in neural populations. *Sci Rep* 5:9821. [doi:10.1038/srep09821](https://doi.org/10.1038/srep09821). Erratum, [doi:10.1038/srep14893](https://doi.org/10.1038/srep14893), read 2026-12-16: typographical fixes to the maximum-entropy and dichotomized-Gaussian notation only (a subscript, the silence-term expansion, eq. 2, four Methods formulas); it does not touch Figs. 1D or 5B or anything about events or the correlogram. | Fig. 1D inset, Fig. 5B inset; Results | Onsets of calcium transients (OGB-1, 10 Hz, 100 ms resolution; inspected by eye) in organotypic hippocampal CA3 slices from P7 rats, 20 slices, 2122 cells. Cross-correlogram averaged over all pairs, drawn two-sided; dashed lines at ±2 SD of the correlogram at 1–2 s lags mark chance. The shaded interval where the peak exceeds them is **−0.2 to +0.2 s** (the caption prints "ms", a typo; the Results call it "a ~400 ms timelapse"), and that 400 ms width set their binning window. Picrotoxin (GABA-A block) made the peak much sharper and taller (Fig. 5B inset). **The Methods do not describe the correlogram** (no bin, no normalisation; the inset's y axis is unlabelled), so this is a precedent for *using* it, not a citation for *how*. Full text read 2026-12-16. | **Very close**: slice, onsets, pooled over pairs, same frame rate, width read as timing spread, a drug changes the width |
| 2 | **Spencer NJ, Hibberd TJ, Travis L, Wiklendt L, Costa M, Hu H, Brookes SJ, Wattchow DA, Dinning PG, Keating DJ, Sorensen J (2018).** Identification of a rhythmic firing pattern in the enteric nervous system that generates rhythmic electrical activity in smooth muscle. *J Neurosci* 38:5507–5522. [doi:10.1523/JNEUROSCI.3489-17.2018](https://doi.org/10.1523/JNEUROSCI.3489-17.2018) | Fig. 9; Methods, "Measure 1" | Cross-correlograms of detected calcium-transient times for every pair of neurons, ~86 ms bins; proportion of pairs peaking near zero lag compared between synchronised and desynchronised periods | Method match; ex vivo whole colon (myenteric neurons); per pair, summarised over pairs, not one pooled curve |
| 3 | **Sorensen J, Wiklendt L, Hibberd T, Costa M, Spencer NJ (2017).** Techniques to identify and temporally correlate calcium transients between multiple regions of interest in vertebrate neural circuits. *J Neurophysiol* 117:885–902. [doi:10.1152/jn.00648.2016](https://doi.org/10.1152/jn.00648.2016) | Methods, "Cross-Correlogram"; Figs. 8 and 10 | A methods paper: per-pair histograms of the time differences between detected transient **peaks**, in the form of Windhorst & Johansson (1999), with confidence bounds; a zero-lag peak means synchrony. Says the correlogram fails when events are few or ambiguous. | Useful to justify the method for calcium transients, and its sparse-event caveat applies to us; peaks not onsets, per pair, ex vivo colon |
| 4 | **Muto A, Ohkura M, Kotani T, Higashijima S, Nakai J, Kawakami K (2011).** *PNAS* 108:5425–5430. [doi:10.1073/pnas.1000887108](https://doi.org/10.1073/pnas.1000887108) | Fig. 4C–D | Correlogram, explicitly borrowed from spike trains, applied to GCaMP signals at 10 frames/s in the zebrafish embryo spinal cord; ipsilateral pairs peak at zero lag, contralateral pairs about half a cycle off (6 pairs) | Weak: in vivo, per pair; the text does not say whether event times or traces were correlated |

**Read and ruled out** (no correlogram of event times between cells):

- **Mao BQ, Hamzei-Sichani F, Aronov D, Froemke RC, Yuste R (2001).** *Neuron* 32:883–898,
  [doi:10.1016/S0896-6273(01)00518-9](https://doi.org/10.1016/S0896-6273(01)00518-9). Full
  text, read here: the low event counts *"made standard cross-correlation analysis
  impractical"*, so they built Monte Carlo coactivation tests; correlograms appear only as
  **auto**correlograms, for regularity (Fig. 9). **It is still the precedent for one of our
  choices**: its general correlation test shifts each cell's whole transient train circularly
  at random, the same family as the shifted copies behind the pairs-and-triples background
  (already recorded in `01-lit/bugarach/surrogates/README.md`). The PDF is in
  `01-lit/bugarach/surrogates/`.
- **Cossart R, Aronov D, Yuste R (2003).** *Nature* 423:283–288. No correlogram in the text;
  coactivation threshold by reshuffling. It is the published root of CoactDetect's threshold
  ([`docs/detector_history.md`](../detector_history.md)), not of the correlogram. The PDF is at
  the top level of `01-lit/`, outside the `bugarach/` subfolders.
- **Ikegaya Y et al. (2004).** *Science* 304:559. Onsets from the first derivative of the
  signal and interval-shuffle surrogates; no correlogram.
- **Takahashi N et al. (2010).** *PNAS*, [doi:10.1073/pnas.0914594107](https://doi.org/10.1073/pnas.0914594107).
  A synchrony "surprise" index, not a correlogram.
- **Sasaki T et al. (2014).** *J Physiol*, [doi:10.1113/jphysiol.2014.272864](https://doi.org/10.1113/jphysiol.2014.272864).
  Pairwise correlation coefficients against interval-shuffled surrogates.
- **Hirase H et al. (2004).** *PLoS Biol*. Correlograms of ΔF/F **traces**, in vivo, not event times.
- **Bocchio M et al. (2020).** *Nat Commun*. Correlogram of each cell against assembly activity,
  not between cells.
- **Hashizume et al. (2013)** *Front Neural Circuits*, and **Ozden et al. (2008)**
  *J Neurophysiol*: in vivo cerebellum; trace correlation and clustering of pairwise
  correlations, no correlogram.
- **Thörn Pérez et al. (2020)** *J Neurosci*, arcuate dopamine neurons: autocorrelograms and
  correlation matrices only.

**Bonifazi P, … Cossart R (2009).** *Science* 326:1419,
[doi:10.1126/science.1175509](https://doi.org/10.1126/science.1175509) — read in full with its
supplement, 2026-12-16 (it was listed here as unverified). Hippocampal slices, P5–7, Fura-2,
50–150 ms frames; onsets by custom software (definition deferred to Crepel 2007 and Allene
2008). **Per-pair onset correlograms in a slice**: events of B at lags −800 to +800 ms around A's
onsets (SOM pp. 6–7, citing Palm, Aertsen & Gerstein 1988), tested against a zero-centred
Gaussian (t-test) and uniform (Kolmogorov–Smirnov), p < 0.01; **zero-lag correlations
discarded** as unresolvable at that frame rate; links directed by the mean lag. No pooled curve,
no normalisation, no surrogates, no width. A second slice precedent for *using* onset
correlograms, aimed at directed lag rather than shared timing; ranks below Shimazaki. Its
burst-aligned build-up (10–100% in about 350 ms, Fig. 4A1) is a population timing spread
comparable in scale to Shimazaki's ±0.2 s.

**Rows 2–3 above, read in full 2026-12-16.** Sorensen et al. 2017 record varicosities along
*single spinal afferent axons* (p. 899), not separate cells, at 70 Hz, timing **peaks**; their
correlogram is the Windhorst & Johansson form, a *difference* from the rate product with
analytic Poisson bounds (p. 896) — the citable expectation that our ratio divides by. No bin
width and no event-count threshold are given for the sparse-event warning. Spencer et al. 2018:
70 Hz, peaks, 86 ms bins; "Measure 1" is a yes/no per pair (peak near zero lag), compared
between periods defined from the muscle recording by a paired permutation test over disjoint
pair subsets; significant in only 3 of 15 recordings (Table 2), with event rates doubling
between periods (Table 1).

## Search 2 — how KNDy and GnRH pulse-generator papers measure synchrony

Brief: every synchrony measure used on arcuate kisspeptin (KNDy) calcium imaging, and whether
any is a correlogram of event times.

**None is.** The field uses a coincidence window on event peaks, Pearson correlation of whole
traces, or Spearman correlation of activation order. Ranked:

| # | Reference | Measure | Where | Verified |
|---|---|---|---|---|
| 1 | **Han SY, Morris PG, Kim JC, … Herbison AE (2023).** *Cell Rep* 42:111914. [doi:10.1016/j.celrep.2022.111914](https://doi.org/10.1016/j.celrep.2022.111914) | Slices: event = ΔF/F above 2 SD of the trace mean; a **miniature synchronisation event (mSE)** is events in at least 2 cells whose peaks fall within 10 s, further cells chained in if they peak within 10 s of the previous one; rates per cell per hour. Order of activation: Spearman correlation of peak order (mSEs with ≥5 cells, ≥3 mSEs). In vivo (GRIN-lens miniscope): % of cells in each synchronisation event (mean 81%). | STAR Methods; Fig. 2A, 2D–E; Fig. 1 | Full text |
| 2 | **Morris PG, Herbison AE (2023).** *Endocrinology* 164:bqad167. [doi:10.1210/endocr/bqad167](https://doi.org/10.1210/endocr/bqad167) | Female slices, the same mSE rule; Spearman activation order; binomial tests of coincident events, stimulated against unstimulated periods | Methods, "Brain Slice Calcium Imaging and Analysis"; Fig. 1, Table 1; Figs. 4B, 5 | Full text |
| 3 | **Moore AM, Coolen LM, Lehman MN (2022).** *PNAS* 119:e2117767119. [doi:10.1073/pnas.2117767119](https://doi.org/10.1073/pnas.2117767119) | In vivo GRIN lens, ovariectomised mice. Pearson correlation between every pair of z-scored traces over 60 min, separately for baseline and above-baseline points, R² averaged per animal. "Synchronised episode" = 100% of recorded cells active; % recruited per episode; order of activation from latencies. | Methods, "Correlation matrix construction" (Fig. 3A–B), "Order of cell activation"; Fig. 3C | Full text |
| 4 | **Eddleston T, Morris PG, Herbison AE (2026).** *J Neuroendocrinol* 38:e70170. [doi:10.1111/jne.70170](https://doi.org/10.1111/jne.70170) | The same mSE rule; mSEs per cell per hour and cells per mSE; no correlation analysis | §2.3; Figs. 1–4 | Full text |
| 5 | **Morris PG, … Herbison AE (2026).** *Endocrinology* 167:bqag034. [doi:10.1210/endocr/bqag034](https://doi.org/10.1210/endocr/bqag034) | Restates the mSE rule (serotonin experiments) | Methods; Fig. 3 | Full text |
| 6 | **Qiu J, Stincic TL, … Kelly MJ (2021).** *J Neurosci* 41:9688. [doi:10.1523/JNEUROSCI.0622-21.2021](https://doi.org/10.1523/JNEUROSCI.0622-21.2021) | The abstract claims synchronous calcium oscillations in slices; the methods read report per-slice mean peak and area under the curve, no synchrony metric | Methods | ⚠ Partial: the last third of the page text was not read |
| 7 | **Kim D, … Kim K (2020).** *Neuroendocrinology* 110:1010. [doi:10.1159/000505922](https://doi.org/10.1159/000505922) | Neonatal organotypic cultures, ~3 min oscillation period; synchrony shown qualitatively from rasters; Fourier period and cluster-analysis peak detection, no synchrony statistic | Fig. 1f–g | ⚠ Partial: the last 30k characters were not read |
| 8 | **Clarkson J, … Herbison AE (2017).** *PNAS* 114:E10216. [doi:10.1073/pnas.1713897114](https://doi.org/10.1073/pnas.1713897114) | Fibre photometry: a population signal, cannot resolve synchrony between cells | — | Abstract |

Also checked: **DeFazio RA et al. (2026)** *J Neuroendocrinol* 38:e70298,
[doi:10.1111/jne.70298](https://doi.org/10.1111/jne.70298) — this lab's paper; it analyses each
ROI separately and names coordination between cells as an open question in its Discussion.
**Qiu et al. (2016)** *eLife*, [doi:10.7554/eLife.16246](https://doi.org/10.7554/eLife.16246) —
synchrony from dual whole-cell recordings only, no calcium imaging. **Ivanova & O'Byrne (2024)**,
review, [doi:10.1530/JME-23-0079](https://doi.org/10.1530/JME-23-0079) — no methods of its own.
**Not searched to the end**: the Tsukamura/Uenoyama, Moenter, Constantin/Vanacker and Voliotis
groups; no imaging-synchrony paper from them surfaced.

**Read in full again, 2026-12-16 (all nine KNDy PDFs on the shelf).** The "no correlogram, no
shuffle null" finding holds. Corrections to the table:

- **Sampling**: Han 2023, Morris & Herbison 2023 and Eddleston 2026 image slices at **2 Hz**;
  Moore 2022 at 10 Hz in vivo; Qiu 2021 at 0.5 Hz; Kim 2020 every 2–3 s.
- **Han 2023**: the mSE rule times **peaks**; activity in the same cell within 10 s of its last
  event is dropped as "flicker"; in vivo peak times within one synchronisation event spread up to
  20 s. Nothing in any of the nine justifies the 10 s window.
- **Morris & Herbison 2023** and **Morris 2026** state the rule as "≥2 neurons within 10 s"
  without the chaining clause. Morris & Herbison 2023 **does** use an empirical chance level:
  evoked coincidences tested by binomial test against unstimulated periods of the same length,
  of which 40.5% of 79 held a coincident event. Their mSEs are mostly 2–3 cells.
- **Moore 2022** uses no Spearman test (the header's "Spearman correlation of activation order"
  is the Herbison papers only). Successive activations 2.7 s apart, first to last 31 s; data
  open at osf.io/m5dxc.
- **Qiu 2021** (row 6): no event detection and no synchrony statistic; "synchronous" appears in
  the abstract only. **Kim 2020** (row 7): peaks by the Veldhuis–Johnson Cluster method, period
  by FFT-NLLS; synchrony shown qualitatively only. Both now full text.
- **Eddleston 2026**: data open in Cambridge's Apollo repository.
- **Shelf note**: `01-lit/calcium males arc kndy herbison cell 2025.pdf` is not a 2025 paper; its
  embedded DOI is Han 2023's (10.1016/j.celrep.2022.111914). `01-lit/calcium in vivo gdx
  herbison 2025.pdf` is Chang, Wall, Herbison & Han 2025, *Endocrinology* 166:bqaf099,
  [doi:10.1210/endocr/bqaf099](https://doi.org/10.1210/endocr/bqaf099): fibre photometry, a
  population signal only.

## Search 3 — methods references for three choices in our analysis

Brief: references for (1) dividing each lag by the count expected under independence, (2)
correcting for shared slow rate change, (3) reading timing spread from the peak's half-width.
**No calcium-imaging paper applying these corrections to an onset correlogram was found.**
On the day of the search only two full texts could be read (Cohen & Kohn 2011; Louis et al.
2010). **All the papers below were read in full later the same day** (Smith & Kohn 2008 last);
each row now says what the paper does, and the section above says what changed.

**(1) Dividing by chance, so chance = 1**

- **Wong ROL, Meister M, Shatz CJ (1993).** *Neuron* 11:923–938,
  [doi:10.1016/0896-6273(93)90122-8](https://doi.org/10.1016/0896-6273(93)90122-8). Origin of
  the "correlation index" used in developmental-wave studies (retinal waves, multielectrode
  arrays). Full text: i_AB = N_AB[±0.05 s] · T / (N_A N_B · 0.1 s) (p. 937), observed ÷
  expected for independent trains at whole-recording mean rates; "an index of 1 indicates …
  firing independently" (p. 931). States the dilution itself (p. 933: the index falls as waves
  become broader and more frequent; for bursting neighbours it is the inverse duty cycle).
- **Cutts CS, Eglen SJ (2014).** *J Neurosci* 34:14288,
  [doi:10.1523/JNEUROSCI.2767-14.2014](https://doi.org/10.1523/JNEUROSCI.2767-14.2014).
  Full text: correlation index as Wong (Eq. 1); Eq. 2 gives its dependence on rates in a
  shared-spike Poisson model, i − 1 ≈ λ_S / (2Δt λ_A λ_B); STTC defined in Fig. 1; rate tests
  in Figs. 3–5A and criterion N2 (Table 2) do not add uncoordinated events to coordinated
  trains; STTC rises with spikes per burst (Fig. 6C) and "assumes stationary spiking patterns".
  No universal Δt; fix it to compare (p. 14301). **The caveat to cite beside an
  observed/expected normalisation**, with Eq. 2 as the prediction of our dilution.
- **Aertsen AM, Gerstein GL, Habib MK, Palm G (1989).** *J Neurophysiol* 61:900,
  [doi:10.1152/jn.1989.61.5.900](https://doi.org/10.1152/jn.1989.61.5.900). Full text: the
  expected joint histogram is the product of the two PSTHs (Eq. 4) and the excess is their
  difference (Eq. 5). **Eq. 6, observed ÷ expected − 1 — our normalisation — is tested and
  rejected** as "clearly unsatisfactory" (p. 907, Fig. 3F); they adopt the excess divided by the
  product of the PSTH standard deviations (Eq. 9, bounded ±1). Against the shift predictor:
  as noisy as the raw histogram, and its average equals the PSTH-product predictor
  (pp. 903–904). Trends across trials bias any predictor; screen and slice the record into
  stationary sections (p. 914). **Not support for dividing by chance: the opposite.**

**(2) Shared slow rate change**

- **Cohen MR, Kohn A (2011).** Measuring and interpreting neuronal correlations. *Nat Neurosci*
  14:811, [doi:10.1038/nn.2842](https://doi.org/10.1038/nn.2842). Full text: a review of
  spike-count correlation (r_SC), not of the correlogram. To bound slow internal-state drift it
  computes r_SC between counts on nearby, different trials (p. 815; Box 1's r_LT) — a trial
  shift on counts, **not** a correlogram shift predictor as this row first said. Box 1:
  r_SC is proportional to the area under the correlogram. Measured correlation tracks the
  less active cell (Fig. 2); r_SC is underestimated when the counting window is shorter than
  the jitter (Fig. 3C).
- **Ventura V, Cai C, Kass RE (2005).** *J Neurophysiol* 94:2928,
  [doi:10.1152/jn.00644.2004](https://doi.org/10.1152/jn.00644.2004). Abstract: shared,
  time-varying excitability creates apparent dependency; in two V1 neurons a highly significant
  dependency disappeared once adjusted for.
- **Louis S, Gerstein GL, Grün S, Diesmann M (2010).** *Front Comput Neurosci* 4:127,
  [doi:10.3389/fncom.2010.00127](https://doi.org/10.3389/fncom.2010.00127). Full text (Frontiers):
  in the false-positive / false-negative simulations, dithering destroys exact timing while test
  trains share slow rate profiles, so the dither null keeps the broad shoulder. The PDF of the
  chapter version is `01-lit/bugarach/surrogates/louis_2010_surrogate_methods_chapter17.pdf`.
- **Grün S (2009).** *J Neurophysiol* 101:1126,
  [doi:10.1152/jn.00093.2008](https://doi.org/10.1152/jn.00093.2008). Full text: false positives
  come from rates changing in time, rates differing across trials, non-Poisson trains, and most
  of all rates that co-vary across neurons — "the most efficient generator of false positives
  is a step of coherent firing rates" (p. 1131). "Problems can be avoided by including these
  features in the null hypothesis" (abstract). Surrogates compared in Table 1 (p. 1135): dither
  "currently the most appropriate"; trial shuffling destroys rate co-variation; shifting whole
  trains keeps co-varying features if the shift is shorter than the rate modulation (p. 1133).
  **The citation for our shifted-copy null.**

**(3) Timing spread from peak width**

- **Cohen & Kohn (2011)**, above. Full text, **Figure 3B legend**: shared spikes jittered by a
  Gaussian give "a cross-correlogram with a peak whose width depends on the s.d. of the
  Gaussian distribution" (wording checked against the PDF; not "follows", and the jitter scheme
  is not stated). **A qualitative citation only**: it can carry "width reflects timing spread",
  not a width-to-σ conversion.
- **Kohn A, Smith MA (2005).** *J Neurosci* 25:3661,
  [doi:10.1523/JNEUROSCI.5106-04.2005](https://doi.org/10.1523/JNEUROSCI.5106-04.2005). Full
  text: correlogram normalised by the triangle Θ(τ) = T − |τ| and the geometric-mean rate
  (Eqs. 4–5); a trial i vs i+1 shift predictor subtracted (Eq. 6), chosen over the all-way
  shuffle because that "is affected more strongly by slow fluctuations". **Width (p. 3663)**:
  smooth with a 5 ms kernel, peak height = largest bin within 10 ms of zero **minus the mean at
  950–1000 ms**, width = full width at half maximum at the first bins below half height, no
  interpolation. Narrower peaks at high contrast (11.5 ms vs 24.0 ms; Figs. 4B, 8, 10C).
  **The method citation for a baseline-subtracted half-height width.**
- **Bair W, Zohary E, Newsome WT (2001)** *J Neurosci* 21:1676,
  [doi:10.1523/JNEUROSCI.21-05-01676.2001](https://doi.org/10.1523/JNEUROSCI.21-05-01676.2001).
  Full text: the same normalisation (Eqs. 6–7), an all-way shuffle predictor (Eq. 8), and
  r_CCG(τ), the correlogram area within ±τ over the autocorrelogram areas (Appendix A), whose
  plateau gives the time scale; a narrow window excludes slow correlation (p. 1686). Slow
  drifts per cell were real but not shared (r_LT ≈ 0.01). No systematic width statistic.
- **Smith MA, Kohn A (2008)** *J Neurosci* 28:12591,
  [doi:10.1523/JNEUROSCI.2929-08.2008](https://doi.org/10.1523/JNEUROSCI.2929-08.2008). Full
  text (was ⚠ memory). Uses the 2005 normalisation (Eq. 2), smoothed with a 5 ms kernel. The
  **jitter correction** (Harrison et al. 2007; Harrison & Geman 2008; p. 12593, Fig. 2)
  subtracts the expected correlogram of spikes resampled within 50 ms windows across trials.
  This keeps the PSTH and removes correlation slower than the window, and the results hold from
  25 to 100 ms. Amount of synchrony = **area within ±10 ms** of the jitter-corrected correlogram
  (Fig. 5B). Per-pair significance: a bin within 10 ms of zero above 5 SD of the noise measured
  at lags 200–250 ms (p. 12598), a flank-based reference like our shoulder. r_CCG over growing
  windows plateaus at 200–300 ms (Fig. 4B). **No width statistic.** The Discussion (p. 12599)
  warns that a broad peak inflates sharp-peak height or area. Spike-rate trends were checked
  against de la Rocha 2007 (supplemental Fig. 1). **Cite it for the jitter null and the
  broad-peak caution, not for width.**
- **σ√2 is in print**: Bair et al. 2001, Figure 13A legend — the simulated correlogram
  "approximates a Gaussian of SD 8√2 msec" (checked against the PDF; the legend points to the
  Fig. 7A simulation and does not say in words that both trains were jittered). It is also
  elementary (the difference of two independent Gaussian jitters). GLOSSARY "jitter" states the
  half-width as √(2 ln 2) · σ√2 ≈ 1.67 σ, which agrees.

## Already in hand, not re-searched

Perkel, Gerstein & Moore 1967; Gerstein & Perkel 1972; Brody 1999 (both papers); Amarasingham
2011 and 2012; Harrison 2013; Kuhn, Aertsen & Rotter 2003; Stella 2022; Pipa 2008; Ventura
2005 (trial-to-trial variability) — all in `01-lit/bugarach/surrogates/` or
`synthetic_validation/`, with their READMEs.

## On "Kreuz pointed us to Yuste"

That was the recollection on 2026-12-16; the record does not bear it out. The repository's
summary of Kreuz's April answers
([todo](../todo/2026-08-24-kreuz-answered-the-spike-synch-questions-in-april.md)) has him
pointing to his own SPIKE-synchronization detection with a threshold on the mean calcium
signal, and, for the field at large, to PSTH thresholding (hedged: possibly first used by
Mainen & Sejnowski 1995). The Yuste link in this repository comes from the detector history:
Cossart, Aronov & Yuste 2003, after Mao et al. 2001, as the root of CoactDetect's reshuffle
threshold. If Kreuz named Yuste in other correspondence, that summary does not record it.

## Why this had to be searched at all

The relevant papers were partly already on disk and could not be found. Mao 2001 sits in
`01-lit/bugarach/surrogates/`, filed for its surrogate, not its correlogram (and it turned out
to have none); Cossart 2003 sits at the top level of `01-lit/`, outside every topic folder; no
README in `01-lit/bugarach/` mentions a correlogram precedent for calcium events, because there
was none. [`docs/INDEX.md`](../INDEX.md) now points here.

**Where the PDFs are now (2026-12-16).** The correlogram precedents and method papers are in
`01-lit/bugarach/synchrony/`, whose README has a section "The onset cross-correlogram"; Grün 2009
is in `surrogates/`; the KNDy papers are in Tony's KNDy library, `01-lit/lit/`. Smith & Kohn 2008
arrived in `synchrony/` later that day, with 17 other lineage papers. A paper being on the shelf does not make its row here *full text*: each
verification mark changes only when someone reads the paper.

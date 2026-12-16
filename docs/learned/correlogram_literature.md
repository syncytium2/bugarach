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
   [`correlogram_explainer/`](correlogram_explainer/README.md)).
2. **Its use on calcium-event onsets in slices at our frame rate**: Shimazaki et al. 2015 — the
   one close precedent found, from Ikegaya's slice data. Its erratum does not affect it. It shows
   the correlogram and how wide its peak is, but does not describe how the correlogram was
   computed; the method itself is cited to 1 and 3.
3. **Peak width as timing spread**: Cohen & Kohn 2011, Figure 3B.

And the finding that frames the paper: **no arcuate kisspeptin (KNDy) paper uses a
cross-correlogram of event times or a shuffle-based null for synchrony.** The field standard is
the Herbison lab's coincidence rule (events above 2 SD; peaks in at least 2 cells within 10 s).
The correlogram is new for this cell type, and the contrast is worth drawing: the coincidence
rule needs an event definition and a window, the correlogram needs neither.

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

**Unverified**: **Bonifazi P et al. (2009)** *Science* (hub neurons) built functional
connectivity from the timing of event onsets; the supplementary methods could not be reached, so
whether that was a correlogram is open.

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

## Search 3 — methods references for three choices in our analysis

Brief: references for (1) dividing each lag by the count expected under independence, (2)
correcting for shared slow rate change, (3) reading timing spread from the peak's half-width.
**No calcium-imaging paper applying these corrections to an onset correlogram was found.**
Only two full texts could be read (Cohen & Kohn 2011; Louis et al. 2010); the J Neurosci full
texts and Grün 2009 were blocked (captcha, 403, empty XML), and a PDF download was refused.

**(1) Dividing by chance, so chance = 1**

- **Wong ROL, Meister M, Shatz CJ (1993).** *Neuron* 11:923–938,
  [doi:10.1016/0896-6273(93)90122-8](https://doi.org/10.1016/0896-6273(93)90122-8). Origin of
  the "correlation index" used in developmental-wave studies (retinal waves, multielectrode
  arrays). ⚠ **Memory**: that its formula is observed coincidences ÷ expected for independent
  trains was not read.
- **Cutts CS, Eglen SJ (2014).** *J Neurosci* 34:14288,
  [doi:10.1523/JNEUROSCI.2767-14.2014](https://doi.org/10.1523/JNEUROSCI.2767-14.2014).
  Abstract: the correlation index is widely used but unbounded and confounded by event rate;
  they propose the spike time tiling coefficient. **The caveat to cite beside an
  observed/expected normalisation**, since onset rates differ across ROIs.
- **Aertsen AM, Gerstein GL, Habib MK, Palm G (1989).** *J Neurophysiol* 61:900,
  [doi:10.1152/jn.1989.61.5.900](https://doi.org/10.1152/jn.1989.61.5.900). Abstract, points 2
  and 4: normalising the joint peristimulus scatter diagram separates rate-driven correlation
  from interaction; argued better than the shift predictor. Background for (1) and (2).

**(2) Shared slow rate change**

- **Cohen MR, Kohn A (2011).** Measuring and interpreting neuronal correlations. *Nat Neurosci*
  14:811, [doi:10.1038/nn.2842](https://doi.org/10.1038/nn.2842). Full text: section "Variability
  in internal states can affect r_SC" separates slow fluctuations from fast correlation with
  correlation between shifted trials (a shift predictor); Box 1 defines long-timescale
  correlation for the same purpose.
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
  [doi:10.1152/jn.00093.2008](https://doi.org/10.1152/jn.00093.2008). Review; abstract only:
  changing rates are strong sources of false positives, and surrogates that keep them belong in
  the null.

**(3) Timing spread from peak width**

- **Cohen & Kohn (2011)**, above. Full text, **Figure 3B legend**: shared spikes jittered by a
  Gaussian give a correlogram peak whose width follows the jitter's SD; the main text says the
  timescale of correlation can be read from the correlogram. **The citation for the half-width
  sentence.**
- **Kohn A, Smith MA (2005).** *J Neurosci* 25:3661,
  [doi:10.1523/JNEUROSCI.5106-04.2005](https://doi.org/10.1523/JNEUROSCI.5106-04.2005).
  Abstract: lower contrast reduced the temporal precision of synchrony (a broader peak).
  ⚠ How they measured width (believed half height) is **memory**.
- **Smith MA, Kohn A (2008)** *J Neurosci* 28:12591,
  [doi:10.1523/JNEUROSCI.2929-08.2008](https://doi.org/10.1523/JNEUROSCI.2929-08.2008), and
  **Bair W, Zohary E, Newsome WT (2001)** *J Neurosci* 21:1676,
  [doi:10.1523/JNEUROSCI.21-05-01676.2001](https://doi.org/10.1523/JNEUROSCI.21-05-01676.2001):
  exist; their methods (jitter-corrected correlogram; correlogram normalised by geometric-mean
  rate) are ⚠ **memory**.
- **σ√2** is stated in nothing read. It is elementary (the difference of two independent
  Gaussian jitters); state it as a derivation or cite Kuhn, Aertsen & Rotter 2003, already in
  `01-lit/bugarach/synthetic_validation/`.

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
is in `surrogates/`; the KNDy papers are in Tony's KNDy library, `01-lit/lit/`. Only Smith & Kohn
2008 is not yet on disk. A paper being on the shelf does not make its row here *full text*: each
verification mark changes only when someone reads the paper.

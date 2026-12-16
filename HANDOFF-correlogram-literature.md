# Handoff: consolidate the onset-correlogram literature

**Written 2026-12-16** by the session that revised the coordination paragraph of the
senktide/TTX manuscript's methods. **What is in flight**: three literature searches have been run
and recorded, and nothing has been consolidated. The record is
[`docs/learned/correlogram_literature.md`](docs/learned/correlogram_literature.md) — read it
first and in full; this file only says what is left to do.

**Why it matters.** The methods paragraph cites a cross-correlogram of calcium-event onsets, and
until today the repository could name only the spike-train original (Perkel, Gerstein & Moore
1967). The searches found one close calcium-imaging precedent (Shimazaki et al. 2015), a clear
method citation for peak width as timing spread (Cohen & Kohn 2011, Figure 3B), and the framing
fact that no KNDy paper uses a correlogram at all. Several findings are marked *abstract* or
*memory*: **they are leads, not citations, until someone reads the paper.**

**Not yours to touch**: the manuscript and the PI's review comments. Those live in the lab
Dropbox (`01-kndyca2/`), are private, and Tony is writing the response himself. Nothing from
them goes into this repository (CLAUDE.md, "Other people's words"). This handoff is about the
literature only.

## What to do, in order

1. **Get the PDFs into `01-lit/bugarach/`**, by hand (`01-lit/bugarach/README.md`, "The rule
   for adding one": fetch by hand; murderboard's `fetch_paper.py` is not vendored here). Proposed
   home: a new subfolder **`correlogram/`** — the existing shelves are about surrogates and
   detection, and this one answers "what do we cite for the onset correlogram". Ask Tony before
   creating it if in doubt; `01-lit` is his master library. Papers, most needed first:
   - ~~Shimazaki et al. 2015 *Sci Rep* 5:9821 and its correction~~ — **done 2026-12-16**, both in
     `01-lit/bugarach/synchrony/` (Tony: "put the pdf where it belongs"; no new `correlogram/`
     folder was made, since `synchrony/` already covers "how synchrony is measured")
   - Cohen & Kohn 2011 *Nat Neurosci* 14:811
   - Sorensen et al. 2017 *J Neurophysiol* 117:885; Spencer et al. 2018 *J Neurosci* 38:5507
   - Cutts & Eglen 2014 *J Neurosci* 34:14288; Wong, Meister & Shatz 1993 *Neuron* 11:923
   - Aertsen et al. 1989 *J Neurophysiol* 61:900; Ventura, Cai & Kass 2005 *J Neurophysiol*
     94:2928 (check it is not already in `surrogates/` under another name); Grün 2009
     *J Neurophysiol* 101:1126
   - Kohn & Smith 2005 *J Neurosci* 25:3661; Smith & Kohn 2008 *J Neurosci* 28:12591; Bair,
     Zohary & Newsome 2001 *J Neurosci* 21:1676
   - KNDy field: Han et al. 2023 *Cell Rep* 42:111914; Morris & Herbison 2023 *Endocrinology*
     164:bqad167; Moore, Coolen & Lehman 2022 *PNAS* 119:e2117767119; Morris et al. 2026
     *Endocrinology* 167:bqag034. **Already on disk at the top of `01-lit/`**: Eddleston et al.
     2026 (*J Neuroendocrinology*, GABA receptor modulation of arcuate kisspeptin neuron
     bursting), and two Herbison 2025 calcium papers — check them against the record before
     fetching anything twice.
   - Bonifazi et al. 2009 *Science*, with its supplement (the open question below).
   If a paywall stops you, list what is missing for Tony rather than skipping it silently.

2. **Read what was not read, and fix the record in the same commit.** Every *abstract* and
   *memory* item in the record, specifically:
   - ~~Shimazaki correction~~ — **done 2026-12-16**: typographical only, the recommendation
     stands. Reading the full paper also corrected the record's peak width (±0.2 s, not ±0.4 s)
     and found that its Methods do not describe the correlogram.
   - **Wong 1993**: is the correlation index observed ÷ expected for independent trains?
   - **Kohn & Smith 2005, Smith & Kohn 2008, Bair 2001**: how is width measured; is it jitter
     correction or rate normalisation?
   - **Bonifazi 2009 supplement**: were functional connections built from an onset
     correlogram? If yes, it is a second calcium precedent and outranks the colon papers.
   - **Qiu 2021, Kim 2020**: finish the methods the search did not reach.
   - **σ√2**: GLOSSARY "jitter" already states the half-width as √(2 ln 2) · σ√2 ≈ 1.67 σ;
     find a citable source or keep it as a derivation, and make the record and the glossary
     say the same.
   Change a verification mark only after reading; keep the old mark's history in the commit
   message, not by editing the past into the present.

3. **Write the shelf README** for the new subfolder (one line per paper: author, year, where it
   came from, the decision it bears on), and add a row to `01-lit/bugarach/README.md`'s
   subfolder table. Add one line to `surrogates/README.md`'s Mao 2001 entry: it has **no**
   cross-correlogram and says why, so nobody files it as the correlogram precedent again.

4. **Cross-reference the repository's own prior art**, which the searches did not consult:
   - [`docs/learned/synthetic_validation/prior_art/cross_field_survey.md`](docs/learned/synthetic_validation/prior_art/cross_field_survey.md),
     line 16: the pair-correlation of a Neyman–Scott process, peak **area** = event rate ×
     participation², peak **width** = jitter. Its references are the theory under both the
     correlogram and pairs-and-triples, and belong in the record.
   - [`docs/learned/synthetic_validation/prior_art/order_literature.md`](docs/learned/synthetic_validation/prior_art/order_literature.md):
     Skaggs & McNaughton 1996, marked there as recollection.
   - [`docs/learned/correlogram_explainer/README.md`](docs/learned/correlogram_explainer/README.md):
     its "Reference for the method" names Perkel 1967 only; add the calcium precedent and the
     width citation once read.

5. **Ask Tony, do not decide**: whether Cossart, Aronov & Yuste 2003 (top level of `01-lit/`,
   outside every topic folder) should move into `bugarach/coordination/`. It is the root of
   CoactDetect's threshold and was hard to find for that reason.

6. **Close out.** Update the status line at the top of the record, delete the pointer to this
   file there and in the `docs/INDEX.md` row (its links are tested, so a moved handoff left
   linked is a red suite), and move this file to `docs/handoffs/2026-12-16-correlogram-literature.md` (or
   delete it if nothing in it is still worth reading; `docs/handoffs/README.md`). The root must
   not keep a handoff for finished work.

## Facts already settled today (do not re-derive)

- Onsets in both exports are frame times: 107,238 onsets (14 recordings, APV/CNQX → GZ 4x r5)
  and 228,804 onsets (66 recordings, senktide/TTX), all within 0.000001 s of the 0.1 s grid.
- The correlogram is folded, one frame per bin, 0–10 s; the zero-lag bin is onsets in different
  ROIs detected in the same frame; the half-width is interpolated between frames.
- Mao et al. 2001 and Cossart et al. 2003 have no between-cell correlogram (read in full here).
- The "Kreuz pointed us to Yuste" recollection is not supported by the repository's summary of
  his answers; see the record's last section.

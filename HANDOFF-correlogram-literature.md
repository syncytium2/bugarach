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
   - **Everything else: done 2026-12-16**, Smith & Kohn 2008 last (*J Neurosci* 28:12591,
     doi 10.1523/JNEUROSCI.2929-08.2008; Tony shelved it as
     `synchrony/smith_kohn_2008_spatial_temporal_scales_correlation_v1.pdf`). Each file was identified by
     the DOI inside it, not by its name:
     - `01-lit/bugarach/synchrony/` (rows in its README): Cohen & Kohn 2011, Sorensen 2017,
       Spencer 2018, Cutts & Eglen 2014, Wong 1993, Aertsen 1989, Kohn & Smith 2005, Bair 2001,
       Bonifazi 2009 and its supplement.
     - `01-lit/bugarach/surrogates/`: Grün 2009. Ventura, Cai & Kass 2005 (94:2928) was already
       there as `ventura_2005_trial_to_trial_variability.pdf` ("Ventura 2005b" in its README).
     - KNDy papers are in Tony's KNDy library, `01-lit/lit/`, not in `bugarach/`: Han 2023
       (`Han herbison mechanism kndy sync cell rep 2023.pdf`), Morris & Herbison 2023 (`morris
       herbison mechanism arc kndy brain slice endo 2023.pdf`; also as `herbison arc kiss
       oscillations 2023.pdf`), Moore 2022, Qiu 2021 (`qiu kelly stim1 arc kndy jnsci 2021.pdf`),
       Kim 2020 (`calcium oscillations arc kiss neonatal.pdf`), all already there; Morris 2026
       added as `morris herbison serotonin arc kndy endo 2026.pdf`. Eddleston 2026 and the
       Herbison 2025 calcium papers are at the top of `01-lit/`.

2. **Read what was not read, and fix the record in the same commit.** Every *abstract* and
   *memory* item in the record, specifically:
   - ~~Shimazaki correction~~ — **done 2026-12-16**: typographical only, the recommendation
     stands. Reading the full paper also corrected the record's peak width (±0.2 s, not ±0.4 s)
     and found that its Methods do not describe the correlogram.
   - ~~Wong 1993; Kohn & Smith 2005; Bair 2001; Bonifazi 2009 and supplement; Qiu 2021; Kim
     2020; σ√2~~ — **done 2026-12-16**, and every other paper on the list read in full too. The
     record's new sections "What reading the papers in full changed" and "How this bears on
     bugarach's approach" carry the results. Biggest: Aertsen 1989 rejects our ratio
     normalisation (the record had it as support); σ√2 is in Bair 2001 Fig. 13A and agrees with
     the GLOSSARY.
   - ~~Smith & Kohn 2008~~ — **done 2026-12-16**, read in full once Tony shelved it in
     `synchrony/`. The memory claim "jitter-corrected correlogram" holds (50 ms jitter windows,
     p. 12593). The paper reports the area within ±10 ms, not a width, so the line 1 width
     citation stays Kohn & Smith 2005. New in the record: its broad-peak caution (a shared
     component a few seconds wide would widen our half-width, which is untested), and its
     "coincidences per spike" amount as a published candidate for #963's y axis.
   Change a verification mark only after reading; keep the old mark's history in the commit
   message, not by editing the past into the present.

3. ~~Shelf README~~ — **done 2026-12-16**: rows in `synchrony/README.md` (section "The onset
   cross-correlogram") and `surrogates/README.md` (Grün 2009; the Mao 2001 entry now says it has
   no between-cell correlogram). No new subfolder, so `01-lit/bugarach/README.md`'s table is
   unchanged. When the unread rows there are read, update their `read` column too.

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

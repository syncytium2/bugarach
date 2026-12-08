# A coordination measure that does not move with background: what the literature has

Tony, 2026-12-02: the goal is a measure of coordination independent of background, without the
unexplainable axis label of 2026-12-01's difference measure, and without reinventing a published
one. A literature review (one agent, PubMed and publisher pages, DOIs checked) and one simulation.
Simulation only; nothing here was run on recordings, and nothing is validated (FOUNDATIONS §0).

## What "rate-independent" means in the papers

Cutts & Eglen (2014) test rate independence by comparing a train with itself, and two independent
trains, while one rate changes. Neither test adds uncoordinated onsets to trains that are already
coordinated, which is this preparation's case. Any measure normalised per onset is then diluted by
the coordinated share of onsets, e·q / (b + e·q) for event rate e, participation q and background b.
A ratio to chance falls faster still.

## Simulation (`sim_axes.py`, output `sim_axes_23of40.txt`)

40 ROIs, 23 joining each event (participation 0.575), 1 event per min, jitter SD 0.131 s, 20 min,
12 seeds per background. Medians:

| background, onsets per min per ROI | 0.1 | 1 | 5 | 10 |
|---|---|---|---|---|
| excess pairs, observed / chance − 1 (axis in use) | 70 | 13 | 1.0 | 0.28 |
| mean STTC, Δt 0.2 s (`bugarach.graph.sttc_matrix`) | 0.35 | 0.15 | 0.040 | 0.020 |
| Kistler coincidence factor Γ (implemented here from secondary sources) | 0.39 | 0.17 | 0.047 | 0.021 |
| (observed − chance) per ROI pair per min | 0.27 | 0.27 | 0.26 | 0.25 |
| participation from factorial cumulants (`measure_coordination_rates.solve`); true 0.575 | 0.48 | 0.48 | 0.48 | 0.48 |
| coordinated events per min, same estimator; true 1 | 1.10 | 1.09 | 1.12 | 1.05 |

Rerun: `PYTHONPATH=src python docs/learned/runs/2026-12-02-coordination-axis-literature/sim_axes.py .`
(optional second argument: members per event). The review agent also reported, from runs not saved
here: participation 0.20 reads 0.17 and 0.90 reads 0.74 (a steady under-read of about 16%), and
with 8 of 40 ROIs at background 10 the 10th to 90th percentile spread is 0.17 to 0.33.

## Candidates

1. **Participation from factorial cumulants of the population count** (multiple-interaction model,
   Kuhn et al. 2003; cumulant route as in CuBIC, Staude et al. 2010). Independent onsets add nothing
   to the excess second and third cumulants, so it is flat with background by construction.
   Label: *share of ROIs joining each coordinated event*. Already in the repo
   (`tools/measure_coordination_rates.py`). Open: the under-read, noise at low participation on a
   high background, and it says nothing about how often events happen.
2. **Coordinated events per minute**, same estimator. With 1, it splits the difference measure
   (about rate × participation²) into two quantities that each have a plain name.
3. **STTC** (Cutts & Eglen 2014): familiar, in the repo (`bugarach.graph.sttc`), but diluted 17-fold
   here. Its docstring's "does not inflate with firing rate" holds only in the paper's sense.
4. The axis in use is the pooled **correlation index** of Wong et al. (1993) minus 1, whose fall with
   rate Cutts & Eglen (2014) already showed.

Coincidence factor Γ, SPIKE-synchronization, event synchronization and spike-count correlation
are all normalised per onset or not chance-corrected, and are expected to dilute the same way
(simulated for Γ only). Unitary events and jitter resampling test significance, not amount.
Calcium-imaging-specific indices (network events, GDPs, retinal-wave co-activity) were not reviewed.

## References

- Cutts CS, Eglen SJ (2014) J Neurosci 34:14288–303. doi 10.1523/JNEUROSCI.2767-14.2014
- Wong ROL, Meister M, Shatz CJ (1993) Neuron 11:923–38. doi 10.1016/0896-6273(93)90122-8
- de la Rocha J et al. (2007) Nature 448:802–6. doi 10.1038/nature06028
- Cohen MR, Kohn A (2011) Nat Neurosci 14:811–9. doi 10.1038/nn.2842
- Kreuz T, Mulansky M, Bozanic N (2015) J Neurophysiol 113:3432–45. doi 10.1152/jn.00848.2014
- Satuvuori E et al. (2017) J Neurosci Methods 287:25–38. doi 10.1016/j.jneumeth.2017.05.028
- Quian Quiroga R, Kreuz T, Grassberger P (2002) Phys Rev E 66:041904. doi 10.1103/PhysRevE.66.041904
- Grün S, Diesmann M, Aertsen A (2002) Neural Comput 14:43–80. doi 10.1162/089976602753284455
- Amarasingham A et al. (2012) J Neurophysiol 107:517–31. doi 10.1152/jn.00633.2011
- Okun M et al. (2015) Nature 521:511–5. doi 10.1038/nature14273
- Staude B, Rotter S, Grün S (2010) J Comput Neurosci 29:327–50. doi 10.1007/s10827-009-0195-x
- Kuhn A, Aertsen A, Rotter S (2003) Neural Comput 15:67–101. doi 10.1162/089976603321043702
- Kistler WM, Gerstner W, van Hemmen JL (1997) Neural Comput 9:1015–45. doi 10.1162/neco.1997.9.5.1015 (Γ's definition not seen first-hand)
- Jolivet R et al. (2008) J Neurosci Methods 169:417–24. doi 10.1016/j.jneumeth.2007.11.006
- Eisenman LN et al. (2015) J Neurophysiol 114:1059–71. doi 10.1152/jn.00079.2015
- Ciba M et al. (2018) J Neurosci Methods 293:136–43. doi 10.1016/j.jneumeth.2017.09.008
- Ciba M et al. (2020) Neural Comput 32:887–911. doi 10.1162/neco_a_01277

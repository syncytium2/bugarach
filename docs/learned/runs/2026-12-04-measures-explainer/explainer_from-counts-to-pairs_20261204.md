# From a count in D to pairs in F

Companion to Figure 0, `explainer_how-the-measures-are-made_20261204.png` (this folder), drawn by
`tools/make_measures_explainer.py`. One simulated recording: 40 ROIs, 20 min, 1,494 events.
Simulation only; nothing here is from the embargoed data. Written 2026-12-04 at Tony's request.

**Panel D** counts the events in all ROIs in each of the 1,200 one-second bins. **Panel E** turns
those counts into pairs (steps 1 to 3 below). **Panel F** is the result: excess pairs and triples
per bin, for the recording and its 20 shuffled copies.

1. **Each bin's count becomes pairs.** A bin with *n* events holds *n*(*n*−1)/2 pairs: every two
   events that landed in the same second. A bin with 2 events holds 1 pair; a bin with 20 holds
   190. Every bar in D converts this way.
2. **Average over the 1,200 bins: 6.26 pairs per bin.** Almost all of them come from D's
   right-hand cluster: the 44 bins holding 8 or more events hold 7,262 of the 7,510 pairs. In
   panel E the black line adds the bins up from the quietest, so it stays low through the
   background bins and climbs only in that cluster.
3. **Subtract what chance gives.** There are 1.245 events per bin on average. If every event
   landed independently of every other, a bin would hold on average 1.245² / 2 = 0.78 pairs. The
   excess is 6.26 − 0.78 = 5.48 pairs per bin. In panel E the dashed line is the same sum for
   the shuffled copies, which ends at 0.75, close to chance; the double arrow is the excess.
4. **Repeat on a second grid.** The same count is made on bins shifted by half a second and the
   two are averaged, so an event split across a bin edge is not lost. That gives 5.40, the black
   dot in F's left panel.
5. **Do the same to each shuffled copy** (the grey dots in F). Their mean is −0.03, essentially
   zero, and the recording minus it is the excess that goes on to G.

**Why both chance and shuffles.** The chance figure in step 3 assumes every ROI is equally busy
and that events land at random within each ROI. Real ROIs are not like that. A shuffle keeps each
ROI's own rate and spacing and removes only the alignment between ROIs, so it is the baseline
that is fair to a real recording. In this simulation the two agree, which is why the grey dots
sit at zero; in real recordings they will not.

**Triples go the same way**, with *n*(*n*−1)(*n*−2)/6 per bin, except that the chance
subtraction also removes the triples the excess pairs alone would produce. What is left is
triples beyond what pairs explain, and that ratio is what tells G how many ROIs join each event:
3 × excess triples ÷ excess pairs = *k* − 2, if every coordinated event recruits the same *k*.

**Why E's gap (5.5) and F's dot (5.40) differ slightly.** E uses one grid and subtracts the
shuffles directly; F averages two grids and subtracts Poisson chance before the shuffles are
compared. Both say the same thing: about 5.4 to 5.5 pairs per bin beyond chance.

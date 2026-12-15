# Participation: methods paragraph, draft 4 (2026-12-02, in progress with Tony)

Not reviewed (no murderboard pass yet). Code: `tools/measure_coordination_rates.py`
(`population_cumulants`, `shifted`, `excess_cumulants`, `solve`, fixed-k model); figure:
`tools/make_participation_grid.py`.

> **Participation.** Each calcium event in an ROI has a peak, an onset (the time the signal
> reaches half its rise to the peak), and a width; this measure uses only the onsets. We split
> each recording into 1 s bins that do not overlap and counted the onsets from all ROIs in each
> bin. From these counts we computed two quantities: how many more pairs of onsets shared a bin
> than if every ROI were active independently of the others, and the same for triples (the second
> and third factorial cumulants). Each quantity was averaged over a second set of bins offset by
> 0.5 s, so that events falling across a bin edge were not lost. Background onsets that are
> independent of each other add no excess pairs or triples. A slow rise and fall in activity
> shared by all ROIs does add some, so we subtracted the same quantities computed on 20 shuffled
> copies of the recording. In each copy, every ROI's onsets were moved forward in time by a
> different amount, at least 2 s from any other ROI's, and wrapped around the end. This breaks
> coordination between ROIs but keeps each ROI's own pattern of activity. We assumed every
> coordinated event recruits the same number of ROIs, *k* (Kuhn et al., 2003; Staude et al.,
> 2010). Then the excess pairs per bin are *P* = λ*w* *k*(*k* − 1) and the excess triples
> *T* = λ*w* *k*(*k* − 1)(*k* − 2), where λ is the rate of coordinated events and *w* the bin
> width. It follows that *k* = *T*/*P* + 2. Participation is *k*/*N* for *N* ROIs, and
> coordinated events per minute is 60λ. Where *P* or *T* was not positive, we report no
> estimate. In simulations with 40 ROIs, participation read about 16% below the true value and
> did not change with background from 0.1 to 10 onsets per min per ROI.

## Where we stopped

- **Tony's last note:** the "From these counts we computed two quantities…" sentence is doing a
  lot of work. Split or unpack it next.
- Earlier rounds, already applied: no "train" (jargon), surrogates explained as shuffled copies,
  "cumulants" kept only in parentheses, first sentence names peak, onset (t50 rise) and width.
- "Pairs of onsets" are ordered pairs (a bin with 3 onsets holds 6); the formulas assume that.
- Unchecked: whether any recording falls back to peak times (`st.t50rise or st.locs` in
  `make_lag_axis_candidates.recordings`). If so, the first sentence needs "or the peak".
- The 16% under-read was measured with 40 ROIs only; the recordings have fewer (e.g. 29).
- **2026-12-04, Tony:** figures say "events", never "onsets" (the word will trip readers). The
  methods says once that an event's time is its onset, and that the correlogram counts every
  interval between events in two different ROIs, not only the nearest (an all-order interval
  histogram, Perkel et al. 1967). The paragraph above still says "onsets" throughout; rewrite it
  to match.
- Left out on purpose: the shuffle removes only shared rate changes slower than about N x 2 s.

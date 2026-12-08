# Legends for the five explainer figures

Drafts for the journal page versions (174 mm wide, 10 pt Arial and up; `tools/page_style.py`),
read by `tools/make_explainer_slides.py`, which puts each one under its figure. Tony started the
legend of Figure 0 (panels A to E, 2026-12-07); the rest are drafted from the figure scripts and
from the numbers each script prints. Every number below is from the run that drew the figure;
rerunning a script with another seed or dataset changes them, and the legend has to be redrawn
with it.

Format, for the slide builder: a `## <script>` heading, a `Title:` line, then one line per panel,
`A:` and so on. An optional `Lead:` line is printed after the title and before the panels, for
what holds across them; a `Note:` line is printed after the panels.

## make_measures_explainer

Title: Figure 0. How the four measures are made from a raster, shown on one simulated recording.
A: The whole simulated recording: 40 regions of interest (ROIs), 20 min, 1,494 calcium events; one tick per event, at its onset (the time its signal reaches half its rise). Each ROI has its own background rate (mean 1 event per min per ROI), and 40 coordinated events are planted (2 per min), each joined by 20 of the 40 ROIs with onsets spread by a standard deviation (SD) of 0.131 s. Triangles above the raster mark the planted events. The grey bar under the time axis marks the minute shown in B and C.
B: That minute, and below it the number of events in all ROIs in each 1 s bin. The two peaks are the two planted events in this minute (triangles).
C: A shuffled copy of the same minute. Each ROI's whole train of events is moved in time, circularly, by its own offset (offsets at least 2 s apart), which keeps each ROI's events and their spacing and removes only the alignment between ROIs. The peaks in the count are gone.
D: How often each count occurs over the whole 20 min: the number of 1 s bins (of 1,200, log scale) holding each number of events in all ROIs. Bars, the recording; dashed line, the mean of 20 shuffled copies. Shuffled copies almost never hold more than 7 events in a bin (one bin of 8 in 20 copies); the recording has 44 bins holding 9 to 22 events, made by the planted events.
E: From counts to pairs. A bin holding n events holds n(n−1)/2 pairs of events. Each line adds the bins up from the quietest, so it ends at the mean number of pairs per bin: 6.26 for the recording (solid) and 0.75 for the shuffled copies (dashed). Almost all of the recording's pairs come from the busy bins. The double arrow, 5.51 pairs per bin, is the excess.
F: Excess pairs (left) and triples (right) of events sharing a 1 s bin: the mean number per bin beyond what a count of the same mean would hold by chance (Poisson), for the recording (black) and each of the 20 shuffled copies (grey; horizontal line, their mean). The count is made on two grids half a bin apart and averaged. The recording minus the shuffled copies' mean is the excess carried to G: 5.43 pairs and 27.7 triples per bin.
G: From pairs and triples to participation. If every coordinated event recruits the same number k of ROIs, 3 × excess triples ÷ excess pairs = k − 2 (grey line). Here the ratio is 15.3, so k = 17.3 ROIs per coordinated event; the right axis gives the share of the 40 ROIs, 0.43. Coordinated events per min follow from the excess pairs: 2.30 per min.
H: Events per min per ROI, split into background (black, 0.87) and the share in coordinated events (grey, 1.00 = coordinated events per min × share of ROIs).
I: The correlogram: intervals between events in two different ROIs, counted in 0.1 s bins from −3 to 3 s (black), against what each ROI's event count alone predicts (dashed). The red arrow spans the half-width at half height of the peak above chance, 0.205 s.
J: Planted (open triangle) against measured (filled circle) for the four measures: share of ROIs joining each coordinated event (0.50 planted, 0.43 measured), coordinated events per min (2.0, 2.30), background events per min per ROI (0.87, 0.87) and the correlogram's half-width (0.218 s, 0.205 s). The planted half-width is 1.665 × the jitter SD, the half-width a Gaussian jitter gives before binning.
Note: Simulation only (seed 20261204). The share of ROIs reads 13% below what was planted, a known bias of this estimate; nothing here is a measurement of a recording, and nothing compares groups or treatments.

## make_lag_explainer

Title: Figure 2. What the lag plot and the excess read off a raster, shown on four simulated minutes.
Lead: Each row is one simulated minute of 40 regions of interest (ROIs). Left, the raster: one tick per calcium event, at its onset. Middle, the lag plot measured from exactly these onsets: every pair of events in two different ROIs, counted by the interval between them in 0.1 s bins, as excess pairs (observed ÷ chance − 1, where chance is what each ROI's event count alone predicts, so 0 is chance). Pairs are unordered, so the plot is mirrored about 0. The inset widens ±0.6 s; its diamonds, at ±0.2 s, close the three bins (0, 0.1 and 0.2 s) that the right column sums. Right, that sum as excess (observed ÷ chance − 1 over lags 0 to 0.2 s) against the background: events per min per ROI not planted in a coordinated event (log scale). The grey curve is the most the excess can read at each background, 30 ÷ b for a background of b events per min per ROI, reached when every ROI joins one zero-jitter coordinated event per background event per ROI; it assumes a constant background and one event per ROI in each coordinated event.
A: Independent events only, at a high background: 321 events, 8.03 per min per ROI. The lag plot sits at chance; excess over 0 to 0.2 s, 0.05.
B: Almost no background (5 events, 0.12 per min per ROI) and one coordinated event at 30 s, joined by 20 ROIs with no jitter. All the excess falls in the zero-lag bin (383); excess over 0 to 0.2 s, 75.9.
C: One coordinated event at 30 s at the slow stream's measured values (medians over 14 recordings): background 0.62 per min per ROI (25 events), 23 ROIs joining, onsets spread by a standard deviation (SD) of 0.131 s. The peak spreads over several bins; excess over 0 to 0.2 s, 24.2.
D: The most the excess can read at A's background: 7.85 background events per min per ROI and 8 coordinated events, every ROI in each, with no jitter. The point sits just under the grey curve: excess over 0 to 0.2 s, 3.56, against a ceiling of 3.8, although the zero-lag bin reads 18.6. No recording looks like this.
Note: Simulation only (seed 20261201, plus the row number). No recording is read; the background here counts the events not planted in a coordinated event, and on a recording it has to be estimated.

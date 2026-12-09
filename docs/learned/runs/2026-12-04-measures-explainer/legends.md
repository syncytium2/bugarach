# Legends for the five explainer figures

Drafts for the journal page versions (174 mm wide, 10 pt Arial and up; `tools/page_style.py`),
read by `tools/make_explainer_slides.py`, which puts each one under its figure. Tony started the
legend of Figure 0 (panels A to E, 2026-12-07); the rest are drafted from the figure scripts and
from the numbers each script prints. Every number below is from the run that drew the figure;
rerunning a script with another seed or dataset changes them, and the legend has to be redrawn
with it.

Redesigned 2026-12-09 (Tony: *"Run the full redesign"*), from the proposals in the bridge deck
written for lab colleagues. Tony's rule held: no text on a figure but axis labels. So each legend
now opens with what the figure shows, and keys, formulas and row and column meanings that the
figures could not carry as text are either axis labels on the figure or sentences here.

Format, for the slide builder: a `## <script>` heading, a `Title:` line, then one line per panel,
`A:` and so on. An optional `Lead:` line is printed after the title and before the panels, for
what holds across them; a `Note:` line is printed after the panels.

## make_measures_explainer

Title: Figure 0. How the four measures are made from a raster, shown on one simulated recording.
Lead: The whole method on one simulated recording with an answer key. Read it a row at a time: A to C count events in 1 s bins and compare them with a shuffled copy, which keeps each ROI's events and removes only their alignment; D to F turn the counts into excess pairs and triples of events; G to I turn those into three of the four measures and read the fourth, the half-width, off the correlogram; J sets each measure against what was planted.
A: The whole simulated recording: 40 regions of interest (ROIs), 20 min, 1,494 calcium events; one tick per event, at its onset (the time its signal reaches half its rise). Each ROI has its own background rate (mean 1 event per min per ROI), and 40 coordinated events are planted (2 per min), each joined by 20 of the 40 ROIs with onsets spread by a standard deviation (SD) of 0.131 s. Triangles above the raster mark the planted events. The grey bar under the time axis marks the minute shown in B and C.
B: That minute, and below it the number of events in all ROIs in each 1 s bin. The two peaks are the two planted events in this minute (triangles).
C: A shuffled copy of the same minute. Each ROI's whole train of events is moved in time, circularly, by its own offset (offsets at least 2 s apart), which keeps each ROI's events and their spacing and removes only the alignment between ROIs. The peaks in the count are gone.
D: How often each count occurs over the whole 20 min: the number of 1 s bins (of 1,200, log scale) holding each number of events in all ROIs. Bars, the recording; dashed line, the mean of 20 shuffled copies. Shuffled copies almost never hold more than 7 events in a bin (one bin of 8 in 20 copies); the recording has 44 bins holding 9 to 22 events, made by the planted events.
E: From counts to pairs. A bin holding n events holds n(n−1)/2 pairs of events. Each line adds the bins up from the quietest, so it ends at the mean number of pairs per bin: 6.26 for the recording (solid) and 0.75 for the shuffled copies (dashed). Almost all of the recording's pairs come from the busy bins. The double arrow, 5.51 pairs per bin, is the excess. F reads 5.43, not 5.51, because it averages two grids half a bin apart and counts beyond a Poisson count of the same mean.
F: Excess pairs (left) and triples (right) of events sharing a 1 s bin: the mean number per bin beyond what a count of the same mean would hold by chance (Poisson), for the recording (black) and each of the 20 shuffled copies (grey; horizontal line, their mean). The count is made on two grids half a bin apart and averaged. The recording minus the shuffled copies' mean is the excess carried to G: 5.43 pairs and 27.7 triples per bin.
G: From pairs and triples to participation. If every coordinated event recruits the same number k of ROIs, 3 × excess triples ÷ excess pairs = k − 2 (grey line; the formula is the x-axis label). Here the ratio is 15.3, so k = 17.3 ROIs per coordinated event; the right axis gives the share of the 40 ROIs, 0.43. Coordinated events per min follow from the excess pairs: 2.30 per min.
H: Events per min per ROI: all of them (top bar) and the two parts that sum to it, background (black, 0.87) and events in coordinated events (grey, 1.00 = coordinated events per min × share of ROIs).
I: The correlogram: intervals between events in two different ROIs, counted in 0.1 s bins from −3 to 3 s (black), against what each ROI's event count alone predicts (dashed). The red arrow spans the half-width at half height of the peak above chance, 0.205 s.
J: Planted (open triangle) against measured (filled circle), named under each mark, for the four measures: share of ROIs joining each coordinated event (0.50 planted, 0.43 measured), coordinated events per min (2.0, 2.30), background events per min per ROI (0.87, 0.87) and the correlogram's half-width (0.218 s, 0.205 s). The planted half-width is 1.665 × the jitter SD, the half-width a Gaussian jitter gives before binning; the 6th-grade deck calls this measure "jitter" and the figures call it the half-width.
Note: Simulation only (seed 20261204). The share of ROIs reads 13% below what was planted, a known bias of this estimate; nothing here is a measurement of a recording, and nothing compares groups or treatments.

## make_lag_explainer

Title: Figure 2. What the lag plot and the excess read off a raster, shown on four simulated minutes.
Lead: The same coordination reads as a smaller excess in a busier recording, and at a high background the excess cannot read high at all, which is why Figures 3 to 5 measure share and coordinated events per min against background instead. Each row is one simulated minute of 40 regions of interest (ROIs), and the raster's y-axis label says what it plants. Left, the raster: one tick per calcium event, at its onset. Middle, the lag plot measured from exactly these onsets: every pair of events in two different ROIs, counted by the interval between them in 0.1 s bins, as excess pairs (observed ÷ chance − 1, where chance is what each ROI's event count alone predicts, so 0 is chance). Pairs are unordered, so the plot is mirrored about 0. Each row's lag plot has its own y scale. The inset widens ±0.6 s; its diamonds, at ±0.2 s, close the three bins (0, 0.1 and 0.2 s) that the right column sums. Right, that sum as excess (observed ÷ chance − 1 over lags 0 to 0.2 s) against the background: events per min per ROI not planted in a coordinated event (log scale). The grey curve is the most the excess can read at each background, 30 ÷ b for a background of b events per min per ROI, reached when every ROI joins one zero-jitter coordinated event per background event per ROI; it assumes a constant background and one event per ROI in each coordinated event.
A: Independent events only, at a high background: 321 events, 8.03 per min per ROI. The lag plot sits at chance; excess over 0 to 0.2 s, 0.05.
B: Almost no background (5 events, 0.12 per min per ROI) and one coordinated event at 30 s, joined by 20 ROIs with no jitter. All the excess falls in the zero-lag bin (383); excess over 0 to 0.2 s, 75.9.
C: One coordinated event at 30 s, set near the slow stream's values: background 0.62 per min per ROI (25 events), 23 ROIs joining, onsets spread by a standard deviation (SD) of 0.131 s. The settings were taken from a run on an export since superseded and are to be updated when that run is rebuilt. The peak spreads over several bins; excess over 0 to 0.2 s, 24.2.
D: The most the excess can read at A's background: 7.85 background events per min per ROI and 8 coordinated events, every ROI in each, with no jitter. The point sits just under the grey curve: excess over 0 to 0.2 s, 3.56, against a ceiling of 3.8, although the zero-lag bin reads 18.6. No recording looks like this.
Note: Simulation only (seed 20261201, plus the row number). No recording is read; the background here counts the events not planted in a coordinated event, and on a recording it has to be estimated.

## make_participation_grid

Title: Figure 3. Share of ROIs and coordinated events per min against background, on eight simulated minutes.
Lead: The share of ROIs holds as the background rises; at a high background the estimate can find coordination that was not planted (I) and over-count coordinated events (F). Around the centre, eight simulated minutes of 40 regions of interest (ROIs), each a raster (one tick per calcium event, at its onset) above its correlogram: the intervals between events in two different ROIs per 0.1 s bin out to ±3 s (black), and what each ROI's event count alone predicts (dashed grey). Each correlogram has its own y scale. Columns are background rates of 0.2, 1 and 5 events per min per ROI (left to right, named in the x-axis labels above the top row); in the top row one coordinated event is planted, joined by all 40 ROIs, in the middle row three, each joined by 14 ROIs, and in the bottom row none (named in the left column's y-axis labels). Planted onsets are spread by a standard deviation (SD) of 0.131 s.
A: Background 0.17 per min per ROI; measured share 0.91, 1.09 coordinated events per min.
B: Background 0.82; share 0.92, 1.09 per min.
C: Background 4.45; share 0.93, 1.04 per min. The same coordinated event stands less far above chance at this background, but the share does not move.
D: Background 0.20; share 0.29 (14 of 40 planted, 0.35), 3.57 per min.
E: The centre. Top, the share of ROIs joining each coordinated event; bottom, coordinated events per min; both against background (events per min per ROI not in a coordinated event, log scale), from the excess pairs and triples of events in 1 s bins beyond 20 shuffled copies, every coordinated event taken to have the same size. Lettered circles, the eight simulated minutes, measured from exactly the events drawn; circles closer than their width are pushed apart. Each + is what was planted in that minute, joined to its circle by a line; a + hidden by its circle means the measure read what was planted. Grey, every recording and stream of the default dataset, measured the same way, for scale only.
F: Background 5.35; share 0.28, 5.26 per min.
G: Background 0.33; no coordinated event planted and none found, drawn at 0.
H: Background 1.05; none planted and none found, drawn at 0.
I: Background 5.53; none planted, but the estimate finds share 0.08 and 3.66 per min.
Note: Simulation only for the eight minutes (seed 20261201 plus 97 × the place number). The grey points are real recordings, drawn all in one grey: nothing compares groups or treatments. The jitter SD was taken from a run on an export since superseded and is to be updated.

## make_participation_grid_real

Title: Figure 4. Share of ROIs and coordinated events per min against background, on eight recordings.
Lead: The layout of Figure 3, with real recordings in place of the simulated minutes. Each place holds one recording and one of its three event streams (fast, slow, combined), from the baseline window (20 min) of the default dataset: a raster of 60 s, the minute centred on the 1 s bin holding the most events, above the correlogram of the whole window (intervals between events in two different ROIs per 0.1 s bin out to ±3 s, black; what each ROI's event count alone predicts, dashed grey). Each raster's y axis gives its number of regions of interest (ROIs) and its label names the stream; each correlogram has its own y scale. The places are chosen by rule, and the rule is in the axis labels: the column's third of background above the top row, the row's place by share in the left column. Columns split all recordings and streams into thirds by background, lowest on the left; within a column the top row holds the highest share of ROIs, the middle row the one nearest the column's median and the bottom row the lowest. No recording appears twice.
A: Lowest third of background, highest share.
B: Middle third, highest share.
C: Highest third, highest share.
D: Lowest third, the share nearest the column's median.
E: The centre, as in Figure 3: share of ROIs joining each coordinated event (top) and coordinated events per min (bottom) against background (events per min per ROI not in a coordinated event, log scale). Grey, every recording and stream (14 recordings, 3 streams each); lettered circles, the eight shown, pushed apart where closer than their width.
F: Highest third, the share nearest the column's median.
G: Lowest third, lowest share.
H: Middle third, lowest share.
I: Highest third, lowest share.
Note: Real recordings, embargoed while the blanking and detection are revised: these examples will be redrawn, and no value from them is quoted here. All recordings are drawn in one grey; nothing compares groups or treatments.

## make_ground_truth_twins

Title: Figure 5. Two recordings beside simulated twins that measure the same: how ground truth is simulated.
Lead: A and B are two recordings of Figure 4, its places C and F. Each is shown as a raster of 60 s, the minute centred on its busiest 1 s bin (one tick per calcium event, at its onset; y axis, its number of regions of interest, ROIs), beside its correlogram over the whole 20 min baseline window (intervals between events in two different ROIs per 0.1 s bin out to ±3 s, black; what each ROI's event count alone predicts, dashed grey). Its twin (A′, B′) is a simulated recording with the same number of ROIs and the same duration, whose ROIs differ in rate as the recording's do. The twin's four settings (background rate, share of ROIs joining each coordinated event, coordinated events per min and the jitter of their onsets) start at the recording's measured values and are corrected 4 times, each by the ratio of the recording's measurement to the twin's, so the twin is judged by the same four measures as the recording: background, share, coordinated events per min and the correlogram's half-width at half height. On each correlogram the other one's is drawn as an orange line on the same y scale: the recording's over the twin's and the twin's over the recording's, so the match at the peak and the difference in the shoulders show at once.
A: A recording from the highest third of background with the highest share of ROIs.
A′: Its twin. Triangles above the raster mark the coordinated events planted in this minute: the ground truth a simulation has and a recording does not.
B: A recording from the highest third of background with the share nearest that third's median.
B′: Its twin, as in A′.
C: Share of ROIs joining each coordinated event (left) and coordinated events per min (right) against background (events per min per ROI not in a coordinated event, log scale), for the recordings (white circles) and their twins (grey circles, primed letters), each recording joined to its twin by a line. Circles closer than their width are pushed apart.
Note: The recordings are embargoed while the blanking and detection are revised, and the twins are fitted to them: these examples will be redrawn, and no value from either is quoted here. The twins match on the four measures, not on everything: a correlogram's shape away from its half-width is not fitted. Nothing compares groups or treatments.

## make_drift_explainer

Title: Figure 6. Drift in background rate: four recordings, and four simulations that copy each one's rate over time.
Lead: The rate of all events rises and falls over the 20 min baseline window, together across the ROIs, and a simulation can copy it. Each panel is one recording and its simulation. Top, the rate of all events per min per ROI in 30 s bins, the recording in black and its simulation in orange, on one y scale; grey bands, time not imaged. Below, the recording's raster (one tick per calcium event, at its onset; one row per region of interest, ROI), then the simulation's, with the coordinated events planted in it as triangles in the lane above. The recordings are the three with the most drift in the default dataset (combined stream) and the one with the least. Drift is the coefficient of variation (CV: standard deviation over mean) of the rate in 2 min bins, imaged time only. Each simulation copies its recording's number of ROIs, duration, spread of rates across ROIs and rate over time (smoothed over 1 min), and plants its recording's background, share of ROIs, coordinated events per min and jitter as measured, not fitted. The five measures of each recording, and planted against measured for each simulation, are in the table beside the figure.
A: Recording 1, the most drift, and its simulation.
B: Recording 2 and its simulation.
C: Recording 3 and its simulation.
D: Recording 4, the least drift, and its simulation. At this background the simulation measures far more coordinated events per min than were planted, as Figure 3's busy minutes F and I do.
Note: Real recordings, embargoed while the blanking and detection are revised; the simulations are a prototype outside bugarach.simulate. No value is quoted here: the table is made from the data when the deck is built and stays in the darkroom. Nothing compares groups or treatments.

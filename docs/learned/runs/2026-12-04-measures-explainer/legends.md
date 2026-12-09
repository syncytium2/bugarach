# Legends for the explainer figures

Drafts for the journal page versions (174 mm wide, 10 pt Arial and up; `tools/page_style.py`),
read by `tools/make_explainer_slides.py`. Tony started the legend of Figure 0 (panels A to E,
2026-12-07); the rest are drafted from the figure scripts and from the numbers each script prints.
Every number below is from the run that drew the figure; rerunning a script with another seed or
dataset changes them, and the legend has to be redrawn with it. No value measured on a recording
appears here: the recordings are embargoed and this repository is public.

Redesigned 2026-12-09 (Tony: *"Run the full redesign"*), from the proposals in the bridge deck
written for lab colleagues. Tony's rule held: no text on a figure but axis labels. Then
murderboarded the same day, and rewritten to Tony's four answers: a sentence on drift in Figures 0
C, 4, 5 and 6, and drift-only simulations in Figure 6's table (*"Yes, caption it"*); the deck in
the order Figure 2, 0, 3, 4, the parameters, 5, 6 (*"Reorder as proposed"*); each whole figure
captioned on its face and each row page carrying only its own lines (*"Caption whole, trim
rows"*); US spelling (*"Use gray/center"*).

Format, for the slide builder: a `## <script>` heading, a `Title:` line, a `Lead:` line, then one
line per panel, `A:` and so on, then `Note:` lines, and for a figure with a table a `Table:` line.
The whole figure's slide carries the title and the lead on its face, and the whole legend, notes
included, in its speaker notes; so anything a reader must see goes in the lead or a panel line. A row's slide carries "Figure N, row X." and that row's panel lines.
The table's slide carries the `Table:` line.

## make_lag_explainer

Title: Figure 2. What the correlogram and the excess coincidence read off a raster, on four simulated minutes.
Lead: The same coordination reads as a smaller excess in a busier recording, and at a high background the excess cannot read high at all, so Figures 3 to 5 measure share of ROIs and coordinated events per min against background instead. Each row is one simulated minute of 40 regions of interest (ROIs): its raster, its correlogram as excess coincidence (observed ÷ chance − 1, so 0 is chance), and that excess summed over lags 0 to 0.2 s against background, under the gray ceiling.
A: None planted: independent events only, at a high background, 8.03 events per min per ROI (321 events). The raster has one tick per calcium event, at its onset. The correlogram counts every pair of events in two different ROIs by the interval between them, in 0.1 s bins, against what each ROI's event count alone predicts. Pairs are unordered, so it is mirrored about 0, and each row has its own y scale. The inset widens ±0.6 s; its diamonds, at ±0.2 s, close the three bins (0, 0.1 and 0.2 s) summed in the row's last plot, which sets that sum against background (events per min per ROI not in a coordinated event, log scale). The gray curve is the most the excess can read, 30 ÷ b at a background of b, reached when every ROI joins one zero-jitter coordinated event per background event per ROI; it assumes a constant background and one event per ROI in each coordinated event. Here the correlogram sits at chance, and the sum reads 0.05.
B: Almost no background (5 events, 0.12 per min per ROI) and one coordinated event at 30 s, joined by 20 ROIs with no jitter. All the excess falls in the zero-lag bin (383); the sum over 0 to 0.2 s reads 75.9.
C: One coordinated event at 30 s, joined by 23 ROIs, set near the values of the slow stream (the slow calcium events exported for each ROI): background 0.62 per min per ROI (25 events), onsets spread by a standard deviation (SD) of 0.131 s. These values were measured on an earlier export of the recordings and will be updated. The peak spreads over several bins; the sum over 0 to 0.2 s reads 24.2.
D: The most the excess can read at A's background: 7.85 background events per min per ROI and 8 coordinated events, every ROI in each, with no jitter. The point sits just under the gray curve, 3.56 against a ceiling of 3.8, although the zero-lag bin reads 18.6. No recording looks like this.
Note: Simulation only (seed 20261201 plus the row number). Background here counts the events not planted in a coordinated event; on a recording it has to be estimated (Figure 0).

## make_measures_explainer

Title: Figure 0. How the four measures are made from a raster, on one simulated recording.
Lead: One simulated recording of 40 regions of interest (ROIs), with a known answer, read a row at a time. A to C count events in 1 s bins and set them beside a shuffled copy, which keeps each ROI's events and removes only their alignment. D to F turn the counts into excess pairs and triples of events. G to I turn those into share of ROIs, coordinated events per min and background, and read the half-width off the correlogram. J sets each measure against what was planted.
A: The whole simulated recording: 40 ROIs, 20 min, 1,494 calcium events; one tick per event, at its onset (the time its signal reaches half its rise). Each ROI's background rate is drawn around a mean of 1 event per min per ROI; the rates drawn average 0.87. 40 coordinated events are planted (2 per min), each joined by 20 of the 40 ROIs, with onsets spread by a standard deviation (SD) of 0.131 s; triangles in the lane above mark them. The gray bar under the time axis marks the minute shown in B and C.
B: That minute, and under it the number of events in all ROIs in each 1 s bin. The two peaks are the two coordinated events planted in this minute.
C: A shuffled copy of the same minute. Each ROI's whole train of events is moved in time, circularly, by its own offset. The offsets are at least 2 s apart, so across 40 ROIs they span about 80 s. That keeps each ROI's events and their spacing, removes the alignment between ROIs, and the peaks in the count are gone. A change in rate that the ROIs share and that is slower than the offsets survives in the shuffled copy and is subtracted with it; a faster shared change is counted as coordination.
D: How often each count occurs over the whole 20 min: the number of 1 s bins (of 1,200, log scale) holding each number of events in all ROIs. Bars, the recording; dashed line, the mean of 20 shuffled copies. Shuffled copies almost never hold more than 7 events in a bin (one bin of 8 in 20 copies); the recording has 44 bins holding 9 to 22 events, made by the planted events.
E: From counts to pairs. A bin holding n events holds n(n−1)/2 pairs of events. Each line adds the bins up from the quietest, so it ends at the mean number of pairs per bin: 6.26 for the recording (solid) and 0.75 for the shuffled copies (dashed). Almost all of the recording's pairs come from the busy bins. The double arrow, 5.51 pairs per bin, is the difference. F reads 5.43, not 5.51, because it averages two grids half a bin apart and counts beyond what a Poisson count of the same mean would hold.
F: Excess pairs (first plot) and triples (second plot) of events sharing a 1 s bin: the mean number per bin beyond what a Poisson count of the same mean would hold by chance, for the recording (black) and each of the 20 shuffled copies (gray). The count is made on two grids half a bin apart and averaged. The recording minus the shuffled copies' mean is the excess carried to G: 5.43 pairs and 27.7 triples per bin. Pairs and triples beyond chance are the second and third factorial cumulants of the count.
G: From pairs and triples to participation. If every coordinated event recruits the same number k of ROIs, 3 × excess triples ÷ excess pairs = k − 2 (gray line; the formula is the x-axis label). Here the ratio is 15.3, so k = 17.3 ROIs per coordinated event; the second y axis gives the share of the 40 ROIs, 0.43. Coordinated events per min follow from the excess pairs: 2.30 per min. The same k for every event is an assumption: events of different sizes give a k weighted toward the larger ones. This model is the multiple-interaction process (Kuhn, Aertsen & Rotter, 2003), and inferring it from cumulants follows Staude, Rotter & Grün (2010).
H: Events per min per ROI: all of them, and the two parts that sum to it, background (black, 0.87) and events in coordinated events (gray, 1.00 = coordinated events per min × share of ROIs).
I: The correlogram (Perkel, Gerstein & Moore, 1967): intervals between events in two different ROIs, counted in 0.1 s bins (black; shown from −1 to 1 s), against what each ROI's event count alone predicts (dashed). The half-width is read from observed ÷ chance − 1, less its mean at lags of 5 to 10 s: half the width of the peak at half its height at lag 0. The red arrow spans the whole width at half height, 0.41 s, twice the half-width of 0.205 s.
J: Planted (+) against measured (filled circle) for the four measures: background events per min per ROI (0.87 planted, 0.87 measured), share of ROIs joining each coordinated event (0.50, 0.43), coordinated events per min (2.0, 2.30) and the correlogram's half-width (0.218 s, 0.205 s). The planted half-width is 1.665 × the jitter SD, which is what Gaussian jitter gives before binning. The share reads 13% low here; across jitter and background this estimate reads between 7% and 35% low.
Note: Simulation only (seed 20261204); nothing here is measured on a recording.

## make_participation_grid

Title: Figure 3. Share of ROIs and coordinated events per min against background, on eight simulated minutes.
Lead: The share of ROIs holds steady as background rises from 0.2 to 5 events per min per ROI, though it reads low; at a high background one minute can show coordination that was not planted (I) and too many coordinated events (F). Eight simulated minutes of 40 regions of interest (ROIs) surround E, each a raster above its correlogram. Columns plant a background of 0.2, 1 and 5 events per min per ROI; rows plant one coordinated event of 40 ROIs, three of 14 ROIs, or none, as the axis labels say.
A: Raster: one tick per calcium event, at its onset; planted onsets are spread by a standard deviation (SD) of 0.131 s, a value measured on an earlier export and to be updated. Correlogram: intervals between events in two different ROIs per 0.1 s bin to ±3 s (black), against what each ROI's event count alone predicts (dashed gray); each has its own y scale. Background 0.17 per min per ROI; measured share 0.91 (1.0 planted), 1.09 coordinated events per min.
B: Background 0.82; share 0.92, 1.09 per min.
C: Background 4.45; share 0.93, 1.04 per min. The same coordinated event stands less far above chance at this background, but the share does not move.
D: Background 0.20; share 0.29 (0.35 planted), 3.57 per min.
E: The center. Share of ROIs joining each coordinated event (upper plot) and coordinated events per min (lower plot) against background (events per min per ROI not in a coordinated event, log scale), from the excess pairs and triples of events in 1 s bins beyond 20 shuffled copies, every coordinated event taken to have the same size (Figure 0). Lettered circles, the eight minutes, measured from exactly the events drawn; circles closer than their width are pushed apart. Each + is what was planted in that minute, joined to its circle by a line; a + hidden by its circle means the measure read what was planted. Gray points, every recording and stream of the dataset the lab analyses now, measured the same way, for scale only; a stream is one of the event series exported for each ROI (fast or slow calcium events, or combined, both together).
F: Background 5.35; share 0.28, 5.26 per min.
G: Background 0.33; no coordinated event planted and none found, drawn at 0.
H: Background 1.05; none planted and none found, drawn at 0.
I: Background 5.53; none planted, but the estimate finds share 0.08 and 3.66 per min: in one busy minute, chance coincidences can read as coordination.
Note: Simulation only for the eight minutes: one draw of 60 s each (seed 20261201 plus 97 × the minute's number, 1 to 8 in reading order, skipping E). The gray points are real recordings, all in one gray: nothing compares groups or treatments.

## make_participation_grid_real

Title: Figure 4. Share of ROIs and coordinated events per min against background, on eight recordings.
Lead: The layout of Figure 3, with recordings in place of simulated minutes, from the 20 min baseline window the producer marks in each recording. Each place shows one recording and one stream of its events: 60 s of raster around its busiest 1 s bin, above the correlogram of the whole window. Columns are thirds of background; rows are, by share of ROIs, the highest, the nearest the third's median and the lowest among recordings not already shown.
A: Lowest third of background, highest share. Raster: one tick per calcium event; its y axis gives the number of regions of interest (ROIs) and its label names the stream, one of the event series exported for each ROI (fast or slow calcium events, or combined, both together). Correlogram: intervals between events in two different ROIs per 0.1 s bin to ±3 s (black), against what each ROI's event count alone predicts (dashed gray); each has its own y scale.
B: Middle third: the highest share among recordings not already shown, the second highest in that third.
C: Highest third: the highest share among recordings not already shown, the third highest in that third.
D: Lowest third, the share nearest the third's median.
E: The center, as in Figure 3: share of ROIs joining each coordinated event (upper plot) and coordinated events per min (lower plot) against background (events per min per ROI not in a coordinated event, log scale). Gray, every recording and stream (14 recordings, 3 streams each); lettered circles, the eight shown, pushed apart where closer than their width. A rise and fall in rate shared by the ROIs and slower than the shuffle's offsets (about 2 s × the number of ROIs) is removed with the shuffled copies; a faster one is counted as coordination (Figure 0, C; Figure 6).
F: Highest third, the share nearest the third's median.
G: Lowest third, lowest share. Its busiest bin lies near the end of the baseline window, so its minute is the window's last rather than centered on that bin.
H: Middle third, lowest share.
I: Highest third: the lowest share among recordings not already shown, the second lowest in that third.
Note: Real recordings, embargoed while the blanking and detection are revised; no value from them is quoted here, and all are drawn in one gray: nothing compares groups or treatments.

## make_ground_truth_twins

Title: Figure 5. Two recordings beside simulated twins fitted to them: how ground truth is simulated.
Lead: A twin is a simulated recording made to measure like a real one, so that its planted coordinated events give a ground truth the recording lacks. Each recording (A, B) has a twin (A′, B′) with the same number of regions of interest (ROIs), the same duration and the same spread of background rates across ROIs. The twin's four settings (background rate, share of ROIs joining each coordinated event, coordinated events per min and the jitter of their onsets) start at the recording's measured values, the jitter's standard deviation (SD) at half-width ÷ 1.665, and are corrected 4 times, each by the ratio of the recording's measurement to the twin's, limited to between × 0.5 and × 2, on one seed. The twin is then judged by the same four measures as the recording.
A: The recording in Figure 4 C, from the highest third of background: 60 s of raster around its busiest 1 s bin (one tick per calcium event, at its onset), and its correlogram over the whole 20 min baseline window (intervals between events in two different ROIs per 0.1 s bin to ±3 s, black; what each ROI's event count alone predicts, dashed gray). The orange line is the twin's correlogram, on the same y scale.
A′: Its twin, drawn the same way. Triangles in the lane above the raster mark the coordinated events planted in this minute: the ground truth a twin has and a recording does not.
B: The recording in Figure 4 F, from the highest third of background with the share nearest that third's median, drawn as in A, with its twin's correlogram in orange.
B′: Its twin, as in A′.
C: Share of ROIs joining each coordinated event and coordinated events per min against background (events per min per ROI not in a coordinated event, log scale). Each recording is a lettered circle and its twin an orange ring drawn where the twin measures; where circles are pushed apart, the ring moves with its circle. A ring centered on its circle means the twin measures like its recording. The twins match on the four measures only: a correlogram's shape away from its half-width is not fitted, and the twins have no drift (Figure 6). A rise and fall in rate shared by the ROIs and faster than the shuffle's offsets is counted as coordination in a recording and in its twin alike (Figure 0, C).
Note: Real recordings, embargoed while the blanking and detection are revised; no value is quoted here. Nothing compares groups or treatments.

## make_drift_explainer

Title: Figure 6. Drift in event rate: four recordings, and prototype simulations that copy each one's rate over time.
Lead: The rate of all events rises and falls over the 20 min baseline window. Each panel holds the rate per min per region of interest (ROI) in 30 s bins (recording black, simulation orange; one y scale for A to D), the recording's raster, then the simulation's, with its planted coordinated events in the lane above. Drift is the coefficient of variation (CV) of the rate in 2 min bins. The next slide's table gives each one's measures, and what drift alone reads as coordination.
A: Recording 1, the most drift in the dataset the lab analyses now (combined stream: fast and slow calcium events together), and its simulation. The simulation copies the recording's number of regions of interest (ROIs), duration, spread of rates across ROIs and rate over time (all events, smoothed over 1 min), which scales background and coordinated events alike. It plants the measured background, share of ROIs and coordinated events per min, and jitter with a standard deviation (SD) of half-width ÷ 1.665, without fitting, so it measures somewhat differently from its recording. Gray bands, where drawn, mark time not imaged.
B: Recording 2, the second most drift, and its simulation.
C: Recording 3, the third most drift, and its simulation.
D: Recording 4, the least drift, and its simulation. At this background the simulation's share of ROIs reads low, so its coordinated events per min read high, as in Figure 3 F.
Note: Real recordings, embargoed while the blanking and detection are revised; the values are only in the table, which is made when the deck is built. The simulations are a prototype, outside the lab's simulator. Nothing compares groups or treatments.
Table: Table to Figure 6. The measures of each recording, and planted → measured for each simulation. Background is in events per min per ROI and half-width in s; share of ROIs and the rate CV (standard deviation over mean) have no unit. Drift only plants every event of the recording as background, on its rate over time, with no coordinated events: the share and events per min it measures are what drift alone reads as coordination. Rate CV with no drift is the simulation run again on a flat rate: the CV that counting noise and coordinated events give without drift, so a recording's drift is what its CV shows above it. Whether the ROIs rise and fall together, rather than each on its own, is not measured here. A shared change slower than the shuffle's offsets is removed with the shuffled copies; a faster one is counted as coordination (Figure 0, C).

# Paired simulations of the revised DI and MALE baselines, 2026-12-01

> ⚠ **Stale, 2026-12-02: built on a superseded export.** Everything here was computed from the
> 20261130 export (`apv-cnqx-then-gz_4x_20261130` and `apv-cnqx-then-gz_3x_20261130`), which
> interface2 decision 2026-12-02-a8d8 supersedes: dF/F0 was computed with F0 taken over the human-reviewed artifact windows instead of bridging them before F0 was estimated. The numbers and figures are rebuilt from the superseding
> export when it arrives, and none is quoted until then. The shift is not yet measured on every
> slice; the producer reports it concentrated on two of the 14.

**Use this page when** you want to know how well a simulation built from one recording's own
measured values resembles that recording, or which participation measure the simulations should use.

> Working material, not murderboarded. Nothing here is adopted, no detector ran, and no group is
> compared (ADR-0017). One session, one day.

**Dataset.** `revised_study` (4x) and `revised_study_3x`, read by name: 14 recordings, 8 mice, the
20-minute baseline window, fast and slow streams. Combined is not simulated (ADR 2026-11-24-1063,
open point 4, is Tony's). That record is Proposed; this run builds its twins to measure with, and
does not accept it.

**What ran.** `tools/simulate_twins.py`, 8 simulations per recording, stream and construction
(672 per threshold), from the stage 1 records in `../2026-12-01-revised-study-stage1/`. The
constructions, every input and every fallback are in the tool's docstring. `summarize.py` prints
`summary.txt`; `page.py` draws the darkroom pages
(`bugarach/2026-12-01-revised-study-baseline/paired/`). The full record holds real event times and
stays in that folder.

**How stage 1 was run.** In scratch checkouts whose `current_export.toml` made each folder the
default. The committed default did not change, and the copied stamps were corrected from `input` to
`eval`. The bench sets there are named `_rev`, are not in `docs/learned/bench_sets/`, and their
`sources` fields name the run folder.

## What it shows (4x; median over 14 recordings of simulated / real)

| | pair excess, lag 0 to 0.3 s | excess pairs, 1 s | excess triples, 1 s | events at floor | median peak ROIs |
|---|---|---|---|---|---|
| fast, cumulant | *0.94* | *0.85* | *0.76* | 1.14 | 0.97 |
| fast, peak | 1.00 | 0.88 | 1.14 | *1.00* | *1.00* |
| fast, bench | 0.29 | 0.22 | 0.16 | *1.00* | 0.80 |
| slow, cumulant | *0.91* | *0.82* | *0.71* | 0.91 | 0.90 |
| slow, peak | 1.16 | 1.02 | 1.23 | *1.00* | *0.99* |
| slow, bench | 0.39 | 0.34 | 0.17 | *1.00* | 0.70 |

*Italic*: the construction was built from this quantity, so agreement is expected and is not
evidence. 3x is in `summary.txt` and agrees, except that fast/peak falls to 0.78 on pair excess.

- **The bench's participation is enough to produce the weak simulations** Review A showed. With the
  same events and gaps, planting it in place of the peak participation cuts the pair excess to
  0.29 (fast) and 0.39 (slow) of real. This is one change at a time within these simulations. It is
  not a rerun of the bench sets, whose recordings differ in other ways as well.
- **Medians hide recordings.** `20260924_418` and `20260925_431` on fast: the peak construction
  reaches 0.2 and 0.3 of the real excess (0.37 against 1.88; 0.21 against 0.77), because the floor
  finds 10 to 12 events where the pair and triple counts imply 210 to 251 small ones. Those two
  instruments disagree by 20-fold there. Which is right is not settled: modulation shared over
  about a second, faster than the shifted copies remove, would look the same to the pair count.

## Planted against recovered

The route's gate is 10 % at the median. Each twin's planted values were recovered blind from its
own simulated onsets. 4x, median over recordings; the full table is in `summary.txt`.

- **Pair and triple counts, participants:** 0.92 (fast) and 0.89 (slow) on their own twins, 1.04
  and 1.07 on the peak twins. Event rate: 1.04 and 1.06 on their own, but 0.84 and 0.79 on the peak
  twins, where event sizes vary. **Fails the gate where event sizes vary**, because the adopted
  model assumes every event is the same size.
- **Floor and peak, event count:** 1.00 and 1.00 on the peak twins; 0.66 (fast) and 0.96 (slow) on
  the cumulant twins, whose small fast events sit under the floor. Peak ROIs: 0.98 and 1.02 on the
  peak twins, 1.14 and 1.00 on the cumulant twins. **Passes on events above the floor, and cannot
  see events below it.**

Neither instrument passes everywhere, so participation is still chosen and not measured.

## Limits

- Eight simulations and one seed set. The spread between seeds is in the record and not reported.
- `excess pairs` and `pair excess` are close relatives, so they are not two independent tests.
- Clumping over time is the stream's pooled value and is fitted with the coordinated onsets still
  in, so it is probably too strong. Jitter is pooled where a recording's width could not be read.
- The peak participation subtracts chance using the total rate, which over-subtracts.
- Jitter, gaps, event rate and participation were estimated and tested on the same 20 minutes. There
  is no held-out stretch of recording.

# The export folder — bugarach's input contract

**bugarach needs three facts:** the event times of each ROI, the timing of each
treatment period, and the acquisition frame interval. Nothing here is specific to a
lab, a preparation, a drug or a pipeline. A producer that can state those three is a
conforming producer.

**A fourth and a fifth are asked for and not required:** how long each event lasted
(`width_sec`, with the `width_def` naming your rule) and when it peaked (`peak_sec`). A
producer that can state them should; one that cannot is still conforming, and every
detector still runs in `bugarach detect`. **Of the two, the peak is the one that decides
whether the browser viewer's locust runs at all** — see revision 8, which also says why
the width is worth sending and what it changes.

Two names below are worth fixing before you meet them. **locust** is this project's
coincidence detector — a modified port of the Cossart lab's CICADA, renamed because it is
modified; it still appears as `cicada` in the `detector` column of the output. **The
browser viewer** is the single-page raster viewer served at `raster_viewer.html`, which
needs no install — **not** `bugarach view`, which despite its name is one of the Python
commands. The two read this contract differently, and revision 8 is largely about where.

**This is the whole input.** bugarach reads one folder and nothing else: no data
store, no archive, no environment variable, no network, no companion database. If
a fact is not in the folder, bugarach does not know it and does not guess it.

Everything is CSV, UTF-8, newline-only endings, one header row. Times are
**seconds** on the recording's own clock. Any producer can write these files —
this project's MATLAB exporter, another lab's Python, a spreadsheet exported by
hand.

> **Revision 14** (2026-12-10). **A folder can carry the producer's check that each ROI label
> is bound to its own events, and `bugarach check` holds the folder to it.**
>
> No folder that conformed stops conforming: the record is optional, and a folder without it is
> read as before. A folder with it fails on any recording the record does not PASS. A second,
> separate verdict compares a new folder with the one it replaces (`bugarach check <folder>
> --against <earlier>`): a label that now holds another label's events needs a `roi_map.csv`
> row (revision 12). Both came after a recording shipped with its labels on the wrong cells,
> a fault that passed every shape check here
> ([ADR 2026-12-10-aa08](adr/2026-12-10-aa08-a-new-export-is-checked-for-roi-identity-and-against-the-one.md)).
> See `roi_identity.tsv` below. It is tab-separated, the one file here that is not CSV, and
> its name is the one registered in the lab's naming scheme.

<!-- Keep this comment: it stops Python-Markdown merging this blockquote into revision 13's
     (see the comment below revision 8). -->

> **Revision 13** (2026-12-06). **Blanked time is a gap, and the folder declares it in
> `imaging.csv`.**
>
> Tony, 2026-12-06: *"blanked times are handled as gaps throughout the estate"*
> ([ADR 2026-12-06-da74](adr/2026-12-06-da74-blanked-time-is-a-gap.md)). A window the producer
> blanked for every ROI is time in which the data can hold no events, the same as time that was
> not imaged, so it reaches bugarach the same way: as a break between two `imaging.csv` stretches.
> The rules of that section hold unchanged, the hard one included: **every event lies inside one
> stretch**. How an event that runs into a blanked window is resolved is the producer's call, made
> before export. A folder whose blanked windows are not in `imaging.csv` still loads, and bugarach
> treats its blanked time as recording time, which is wrong for every shuffled null.
> **Detection and the stage-1 measuring tools splice gaps; the other tools that read events do
> not yet** (see "What bugarach does with it" below).

<!-- Keep this comment: it stops Python-Markdown merging this blockquote into revision 12's
     (see the comment below revision 8). -->

> **Revision 12** (2026-11-30). **A folder can say what threshold detected each ROI, and
> how ROI numbers changed since an earlier export.**
>
> No folder that conformed stops conforming. Two optional tables, both reserved names:
> `thresholds.csv` (each ROI's threshold and the noise estimate behind it) and `roi_map.csv`
> (old and new id of every renumbered ROI). See their sections below. Three statements
> come with them, agreed with this lab's producer on 2026-11-30:
>
> - **Each threshold is independent.** A folder exported at a second threshold beside the
>   default has the same recordings, periods and blanking, and every stream in it is at its own
>   threshold. A screen that reads events, the dead-ROI screen here, runs on that threshold's
>   events, so **the two folders may hold different ROIs** (Tony, 2026-12-01,
>   [ADR 2026-12-01-5b0e](adr/2026-12-01-5b0e-each-threshold-is-independent-and-keeps-its-own-live-rois.md)).
>   In the 20261130 pair, `20260917_411` has 29 ROIs at 4 × and 30 at 3 ×: ROI 31 has events
>   only at 3 ×. In this lab the default is 4 × each ROI's noise estimate and the sibling is
>   3 ×, fast and slow alike. The 4 × was chosen by eye; no rung has ground truth (Tony,
>   2026-11-30; interface2 `docs/sigma_est_threshold_ladder.md`).
> - **A folder ships clean.** Exclusions, field steps included, are applied before export
>   (interface2 decisions/0036). A per-event flag column that reads 0 on every row is allowed:
>   it says the events were screened and nothing flagged is left. A column that marks surviving
>   events, so that the consumer would have to act on it, is not part of this contract, and a
>   folder that needs one is a conversation with the consumer first.
> - **Streams that partition one detector's events say how.** In this lab each slow event
>   removes at most one custard event: the nearest by peak time not already removed, and
>   only if the two peaks are less than 2 s apart. Slow events claim in order, so an earlier
>   one can take the custard event nearest a later one. What remains is fast. A fast event
>   left beside a slow one is a separate event in the producer's output, and bugarach counts
>   it as one
>   ([ADR 2026-11-30-4493](adr/2026-11-30-4493-a-slow-event-removes-one-custard-event-and-any-fast-event-le.md)).
>   The detector guarantees **no minimum spacing** between two events of one ROI, and nothing
>   may treat the smallest spacing seen in a folder as a declared dead time.

<!-- Keep this comment: it stops Python-Markdown merging this blockquote into revision 11's
     (see the comment below revision 8). -->

> **Revision 11** (2026-11-14). **A recording that was not imaged without a break says
> where the breaks are, in `imaging.csv`.**
>
> No folder that conformed stops conforming. A recording with no `imaging.csv` rows is one
> continuous stretch, as every recording was assumed to be until now. A producer whose
> recording was imaged in stretches (several movies, say, with time between them) lists
> them, keeps every `time_sec` on the recording's real clock, and splits any event that
> would run across a gap. See "`imaging.csv` — optional" below.
>
> Why: the first outside corpus, DANDI:000219, is five movies per session with 17–18 s
> gaps, and nothing here could say so. Its importer closed the gaps, so later events landed
> up to about 70 s early, and it joined events across them. bugarach splices the stretches
> for detection and reports calls on the real clock
> ([ADR 2026-11-14-7a3a](adr/2026-11-14-7a3a-a-recording-imaged-in-stretches-says-so-in-imaging-csv-detec.md)).

<!-- Keep this comment: it stops Python-Markdown merging this blockquote into revision 10's
     (see the comment below revision 8). -->

> **Revision 10** (2026-11-12). **A stream pooled from other streams is the producer's, and
> each of its rows names where the event came from.**
>
> No folder that conformed stops conforming. A producer whose lab analyses a pooled stream
> — this lab's is `combined`, every fast and every slow event of a ROI — now ships it as a
> stream of its own, with a `source_stream` column. See "A stream pooled from other
> streams" below.
>
> What changed on our side: from 2026-09-22 to 2026-11-12 bugarach built that stream itself
> from the `fast` and `slow` rows, and this contract never mentioned it. Building a stream
> means deciding which events are in it, and that is the producer's statement to make
> (revision 6; ADR-0023). bugarach no longer builds one. A folder without the pooled
> stream is analysed without it.

<!-- Keep this comment: it stops Python-Markdown merging this blockquote into revision 9's
     amber panel (see the comment below revision 8). -->

> ⚠ **Revision 9** (2026-08-29). **The duration you export is the duration. There is no
> longer any way to ask bugarach for a different one.**
>
> Nothing you send changes, and no folder that conformed stops conforming. What changed
> is on our side, and it closes a question this contract had left half-answered.
>
> `width_sec` was always described as yours — revision 5 said bugarach does not define a
> width and will not infer one. But the CICADA port shipped a second duration source
> alongside it, `rise_dur`, which recomputed `locs - t50rise` for itself. That is your
> truncation, re-derived a layer too late by code that cannot see why you made it, and it
> silently **overrode whatever you had actually sent**. It is gone: asking for it now
> raises, and sapper rule SAP012 blocks the arithmetic anywhere in the package.
>
> It was also wrong in a way worth telling you about, because it says what kind of error
> this contract is built to catch. On folder input the field named `locs` holds the
> `t50rise` — the legacy `findpeaks` name, the new value — so the subtraction returned
> **zero for every event**, across all 2,215 of them in the current corpus. Not an error,
> not a NaN: an array of the right length and dtype. A plausible answer instead of an
> error, which is this document's own failure class, arriving from the consumer side for
> once.
>
> **So: whatever is in `width_sec`, under the `width_def` naming your rule for it, is what
> a cell is painted active for.** Nothing here re-derives it, corrects it, second-guesses
> it, or has an opinion about it. Tony, 2026-08-29: *"matlab decides duration. bugarach
> python and webapp is not responsible for what the duration is derived from."*

> ⚠ **Revision 8** (2026-08-28). **What the width is checked against, which reader needs
> what, and the rule that can now reject a folder.**
>
> The 2026-08-28 extension below says the width *is* read, and by which detector. This
> revision is the producer-facing half of that: what bugarach requires of the column, what
> each of the two readers does with it, and what changed under you.
>
> **Two rules changed on 2026-08-23 — five days before this note — and one of them can
> reject a folder that loaded before.** If your export has been failing since then, this
> is why; the rules are not new, only their announcement is.
>
> - **`width_sec` requires `width_def` on the same row.** A width with no rule beside it
>   is now an error naming the file and line, and two different `width_def` values inside
>   one stream are an error naming the recording. Either one stops the whole folder
>   loading **in `bugarach check` and `bugarach detect`**. The browser viewer neither
>   rejects nor warns: where you also send `peak_sec` it **silently uses the undeclared
>   width** as locust's coincidence window, and where you do not, locust declines for want
>   of a peak and never mentions the missing rule. Either way the folder check is the
>   reader that tells you. If you have been sending width without the rule, add the rule
>   before your next export.
> - **Two names, and only two, let a width stand in for an absent `peak_sec`:**
>   `t50rise_to_peak` and `rise_interval_peak_minus_t50rise`. The match is on the exact
>   string — case and all, though surrounding whitespace is trimmed — not on what the rule
>   means. A width that genuinely runs half-rise to peak
>   under any other spelling derives nothing and says nothing. Send `peak_sec` and this
>   never arises; a sent peak is always the one we use. Tell us your
>   spelling and we will add it.
>
> **What supplying width buys, and the answer differs by reader.** The width becomes
> locust's *active duration*: each event keeps its cell counted as active for its own
> duration rather than a fixed one, so the width sets how far apart two cells' events
> can be and still land together.
>
> - **The browser viewer runs per-event by default**, and its locust **refuses to run at
>   all** on a recording with no peak — a sent `peak_sec`, or a `width_sec` whose
>   `width_def` is one of the two names above, are the only two ways to give it one.
>   For that reader, width is not an enhancement; it is the difference between a
>   detector that runs and one that declines. **And if you send `peak_sec` without
>   `width_sec`, that same default gives every event a one-frame active duration** and
>   reports a flood of single-cell "events". The page does count them, under *of those,
>   one cell only* — but it explains them as a sparse recording and never names the
>   missing width, so the count reads as a property of your data. Send the width, or
>   switch the duration control to fixed.
> - **The Python commands use the calibrated fixed duration.** `bugarach detect`,
>   `bugarach view` and the bench all run `active_duration_sec=1.0`, so supplying width
>   changes no number they currently produce. Per-event is an opt-in a caller selects
>   through the API.
>   **⚠ Superseded 2026-09-16 for `bugarach detect` and the bench**, which now run
>   per-event on `width_sec` and decline locust, by name in `run.json`, for a folder
>   that sends no width. `bugarach view` still runs the fixed second.
>
> Both halves have to be said. Giving only the second would repeat the mistake this
> revision is correcting, in the other direction — which is what the first draft of this
> revision did.
>
> **The two readers also differ in what they anchor on, which matters more than the
> duration.** The browser locust anchors on the **peak** and refuses without one. The
> Python locust anchors on the **half-rise** — `time_sec` — and never consumes a peak,
> though the loader still reads and derives one. Both are deliberate. The consequence for
> you is worth stating plainly: the same folder, opened the two ways, gives locust two
> different event sets, and `peak_sec` is what makes the browser reader work rather than
> something the Python reader consumes.
>
> **The peak has to be on every event, not most of them.** Where only some rows carry one,
> the browser locust does not refuse — it scores the subset that has a peak, drops the
> rest, and says nothing about the ones it dropped. A folder that is 48% peaked is scored
> as if it were the whole recording.
>
> **What a widthless folder does, since revision 5 promised the wrong thing.** It
> conforms, and every detector runs in `bugarach detect`; in the browser viewer, locust
> needs a peak, per the bullet above. What no reader can do without a width is score
> per-event durations. Asking the Python detector for that mode anyway is **not refused**
> where the caller names `width`: every event becomes a **one-frame**
> run, and the count that comes back is not comparable to the fixed-duration one — it can
> be far lower, or at a looser percentile far higher, because the surrogate threshold is
> computed from the same collapsed raster. That is this contract's own failure class, a
> plausible answer instead of an error, and it is why `load_folder(require_width=True)`
> exists for a caller who cannot proceed without one.
> *(This paragraph used to offer a second duration field, `rise_dur`. Revision 9
> removed it.)*
>
> **What has not changed.** bugarach still does not define width and still will not infer
> it. The rule is yours, named in `width_def`, and carried without being interpreted. Its
> value is examined in two places only — the two-name match above, which rule 4 (in "The
> rules that make it universal", below) now names as its single exception to inferring
> nothing, and the check that one stream does not carry two different rules.
> `width_sec` is still **asked for and not required**.
>
> **Why this is a revision and not a typo fix.** A stale ⚠ in a contract is what a
> producer reads when deciding whether a column is worth maintaining, and this one
> answered no for five days while the producer-facing page said the width it received was
> *"read from the file and discarded"*. Both documents are corrected together, because
> either one left standing still tells that producer to stop. Recorded under
> `docs/sapper_feedback/`, dated 2026-08-28, along with why the obvious search confirmed
> the wrong answer.

<!-- Keep this comment. Python-Markdown merges ADJACENT blockquotes into one, so
     without a non-blockquote element here the ⚠ on revision 8 promotes every
     revision below it — including the withdrawn revision-5 warning — into one
     amber .warn panel at full ink. The withdrawn claim then renders MORE
     prominently than live contract prose, attributed to the revision that
     withdrew it. Found by the murderboard's fourth blind pass, 2026-08-28,
     after the ⚠ was added to fix the opposite problem. -->

> **Revision 7** (2026-08-23). **Your bounds are scored as sent, and the two folder
> commands cannot disagree about them.**
>
> A region with no `analysis_start_sec`/`analysis_end_sec` used to have this project's
> convention applied to it — baseline backward off a 20-minute cap, a 2-minute wash-in
> delay on every treatment, an exemption for any label containing `hi`. It no longer
> is: **the period is scored whole**, `start_sec` to `end_sec`, and the guards
> requiring a baseline at 0 and contiguous periods are gone from this path. A lab that
> started recording before it started treating, or left the tissue alone between
> conditions, is describing its experiment.
>
> `bugarach detect` was taught that on 2026-08-23 and `bugarach check` was not, so for
> one afternoon a folder whose baseline began at 500 s **failed at the door** and was
> then scored happily by the very next command — the tool contradicting itself, with
> nothing to say which answer was true. Both now ask one resolver, and a test pins the
> two verdicts together rather than trusting them to stay aligned.
>
> The four refusals in "Used as given is not the same as unchecked" below are
> unchanged, and they are now the whole of what "not conforming" means about your
> bounds.

> **Revision 6** (2026-08-20). **Selection is the producer's, and the consumer may
> not second-guess it.**
>
> "bugarach reads one folder and nothing else" was stated from revision 1 and was
> read as a *convenience* — the folder is enough — rather than as the *rule* it is.
> It is the rule. **Which recordings are analysable, and which ROIs are alive, are
> expressed by what the folder contains.** A recording the producer withdrew is
> absent. A dead ROI is not exported. There is nothing for the consumer to filter,
> and filtering anyway is a defect rather than a precaution.
>
> **The incident.** An analysis in this repo read the `.mat` store directly, noticed
> it therefore contained recordings the lab had withdrawn, and "fixed" that by
> reading the lab's workbook to re-derive the exclusions. The workbook keys them on
> (date, mouse, **`slice_order`**). bugarach has no `slice_order`, so it matched on
> date and dropped **a recording the lab had not withdrawn** — one mouse had two
> slices that day and only the first was excluded. The producer's export had it
> right. Every number in a published report was then computed over a set one
> recording smaller than the producer intended, by machinery built to be careful.
>
> **The generalisation.** A consumer re-deriving a producer's decision is working
> from strictly less information than the producer had. It will sometimes agree, and
> when it disagrees it will be wrong. If a folder looks like it contains something it
> should not, that is a **conversation with the producer**, not a filter in the
> consumer. `bugarach.assembly` carries the same note where the deleted code was.

> **Revision 5** (2026-08-18). **An event is located at its half-rise, and the
> contract now asks how big it was.**
>
> `time_sec` is the **`t50rise`** — the time the transient reached half its rise.
> Rev 1–4 said only "when the event began", which is the same thing said loosely, and
> loosely was not enough: a store can hold both an onset and a peak, and they are not
> close together — in **this project's own** stores the gap is roughly 0.3 s in a fast
> stream and 2 s in a slow one. Another producer's gap will differ; that it exists at
> all is the point. A producer reading "when it began" had no way to know which was
> wanted. One rule, named, for every stream and every producer.
>
> `width_sec` is **new, optional, and requested.** With it, `amp` and `peak_sec` may
> also be sent. **`width` is not one quantity** — it is defined differently for a
> fast event than for a slow one, and defining it is the **producer's**
> responsibility, not bugarach's. For this project's own exporter that is
> interface2's call to make and to document; for anyone else it is theirs. So width
> travels with a `width_def` naming the rule that produced it, exactly as `strength`
> travels with `strength_unit` in the output — for the same reason, which is that a
> column meaning two things without saying so yields a plausible wrong answer rather
> than an error.
>
> **Why ask at all.** A coordinated event is currently described by how many cells
> took part and how long the coordination lasted. Nothing says how big the events
> *making it up* were — whether a coordinated event is many small transients or a few
> large ones, and whether that changes under a treatment. That question cannot be
> asked of onset times alone, and it is the reason this revision exists.
>
> **[WITHDRAWN 2026-08-28 by revision 8 — every sentence of this paragraph is false.
> The code arrived 2026-08-23. Left unedited because a producer who read it and dropped
> the column needs to find the words they read.]** It said: "Nothing in bugarach reads
> `width_sec` today — not the loader, not the folder
> check, not any detector. It is not validated, not carried through, and no result
> changes by supplying it; it is an extra column like any other until code is written
> for it. This is a
> contract to build against, stated ahead of the code on purpose so producers can
> begin emitting it — the same posture FOUNDATIONS §4 takes for the folder reader,
> and it is written down here so nobody mistakes the column for a feature."
>
> **Revision 4** (2026-08-18). **Group and subject are named, not merely allowed.**
> `slices.csv` reserves `group_id` (which experimental group this recording belongs
> to) and `subject_id` (which animal it came from). Both were already legal as
> free-form identity columns; naming them is what lets an analysis *split by group*
> and *stop counting two slices from one animal as two independent observations*.
> A producer already writing `mouse_id` or `animal_id` is conforming and need change
> nothing — those spellings are read as `subject_id`. Both columns stay optional.
>
> This revision also narrows one sentence that was too broad. Rev 1–3 said bugarach
> "interprets not at all" and "does not know what a mouse is". That is right about
> **values** and was wrong about **roles**: an app that may not know which column
> says two recordings share an animal cannot produce a group-split result, which
> FOUNDATIONS §9 requires before a folder-level number is admissible. bugarach still never
> interprets a *value* — `DI`, `ORX`, `wildtype`, `cohort-B` mean nothing to it — but
> it now knows which column plays which *role*. Written after an analysis went to a
> spreadsheet outside the folder for group membership that `slices.csv` was already
> carrying.
>
> **Revision 3** (2026-08-17). `regions.csv` gains optional
> `analysis_start_sec` / `analysis_end_sec`: a region now states what happened AND
> what to score, so a producer with its own windowing policy is honoured instead of
> re-windowed. Rev 2's instruction to send raw bounds still holds — that is what
> `start_sec` / `end_sec` are — and the paragraph below records why sending analysis
> windows in their place halted 83 of 85 recordings.
>
> **Revision 2** (2026-08-17). **One file per recording**, rather than one table
> holding every recording. A lab's pipeline runs per recording and writes per
> recording, so a batch table made them concatenate before they could start.
> `slices.csv` and `regions.csv` stay, as the two small tables a lab keeps like a
> notebook: one row per recording, one row per window. And an ROI that was imaged
> and fired nothing is now expressible — one row with no time — which rev 1 could
> not say at all.

## The folder

```
my_export/
  20240708_13.csv     one recording — its ROIs and their event times
  20240708_17.csv
  20240723_22.csv
  ...
  slices.csv          one row per recording: the frame interval, plus identity
  regions.csv         one row per treatment window
  imaging.csv         one row per imaged stretch, only for recordings with gaps
  thresholds.csv      one row per ROI and stream: its detection threshold (revision 12)
  roi_map.csv         one row per renumbered ROI (revision 12)
  roi_identity.tsv    one row per recording: are its labels bound to its events? (revision 14)
```

**Every `.csv` is a recording except six reserved names**: `slices.csv`,
`regions.csv`, `imaging.csv`, `thresholds.csv` and `roi_map.csv`, the input tables shown
above, and `metric_dictionary.csv` — not
shown, because it belongs to the *output* contract further down. It is reserved
anyway, so that shipping it alongside the input does not read as a recording called
"metric_dictionary".

**Result files are skipped too**: `detections.csv` and `detector_settings.csv` (the
output contract below), and `calls.csv` and `windows.csv` (what
`tools/detect_with_floors.py` writes). A run's output saved beside the recordings is
not a recording. The browser viewer reads a `detections.csv` it finds there as
results, and draws its calls above the raster (2026-09-26).

The file's name is the recording's id — no column declares it and nothing parses
the name further. A folder of recording files and nothing else is a valid input;
each input table buys exactly one thing.

**A table that names a recording the folder does not hold is fine** — one batch
table may cover more recordings than any given folder. **The reverse is reported:**
if a table is present and has no row for a recording that *is* in the folder, that
recording silently gets nothing from it, which is almost always one typo in a
`slice_id`. bugarach warns and names the recordings it could not match.

### `<slice_id>.csv` — one per recording, at least one required

One row per detected event, in one ROI.

| column | type | required | meaning |
|---|---|---|---|
| `roi` | text | yes | which ROI. Any string; the same string on every row of that ROI, and used by no other ROI in the recording. |
| `time_sec` | number | yes | **when the event reached half its rise** (`t50rise`), in seconds — **or `NA`**, see below. |
| `stream` | text | no | which signal the event came from. Any name. A single-stream lab may omit the column entirely — every event is then one unnamed stream. |
| `width_sec` | number | **asked for** | how long the event lasted. See below — this is not one quantity. |
| `width_def` | text | with `width_sec` | the name of the rule that produced `width_sec`. Constant within a stream. |
| `peak_sec` | number | **strongly asked for** | when the transient peaked. Not required, but the browser viewer's locust cannot run without it — or without a `width_sec` whose `width_def` reaches the peak. See revision 8. |
| `amp` | number | no | how large the transient was, in the producer's own units |
| `source_stream` | text | on a pooled stream | the stream the event came from. Required on every row of a stream pooled from others (revision 10); elsewhere it repeats `stream` or is absent. |

#### An event is located at its half-rise, and that is not a matter of taste

`time_sec` is the **`t50rise`**: the moment the transient reached half its rise.
Not the peak, not the first sample above threshold, not the midpoint.

It has to be named rather than described because a producer may have several
candidates and they are far apart. In this project's own stores the peak lags the
half-rise by roughly **0.3 s in a fast stream and 2 s in a slow one**. Two seconds is
wider than the tolerance a detection is scored at, so a producer that sent peaks
where onsets were meant would not merely shift the answer — it would change which
events were found to coincide, with nothing anywhere failing.

A producer whose signal has no meaningful half-rise sends the closest thing it has
and says so in its own documentation. One rule, applied consistently, beats each
producer choosing the field whose name it liked.

#### Width is not one quantity, and the producer defines it

A fast transient and a slow one are not the same shape, so "how long it lasted" is
not the same measurement. **bugarach does not define width and will not infer it.**
The producer chooses the rule, applies it consistently within a stream, and names it
in `width_def` — `t50rise_to_peak`, `fwhm`, `above_threshold`, whatever it actually
computed. The string is the producer's; bugarach carries it and does not interpret it.
Its value is examined in two places in each reader, and by name rather than by meaning:
`t50rise_to_peak` and `rise_interval_peak_minus_t50rise` are the two spellings that let a
width stand in for an absent `peak_sec` (revision 8), and one stream carrying two
different rules is refused by `bugarach check` and `bugarach detect` — in the browser
viewer the file loads and only locust declines that stream. Every other string is carried and never examined.

This mirrors `strength_unit` in the output, and for the same reason: **a column that
means two things without saying which yields a plausible wrong answer rather than an
error.** A consumer comparing widths across streams must read `width_def` first, and
where the definitions differ the comparison is not available — which is a fact about
the measurement, not a gap in the file.

For this project's own exporter, defining fast and slow width is **interface2's**
responsibility and belongs in their documentation, not here.

> **Confirmed 2026-08-20 (Tony): width really is different for fast and slow, and the
> current export is right to send two definitions.** The exporter's `PROVENANCE.md`
> raises this itself as `⚠ CONFIRM: width_sec is not the same quantity in both
> streams` — fast carries the real transient width (findpeaks half-prominence), slow
> carries the rise interval `peak_sec − time_sec`, because slow widths run to a median
> of 4.7 s and a maximum of 186.9 s and would swamp any coincidence window. **That ⚠
> is answered: intended behaviour, not a defect.** **[WITHDRAWN 2026-08-28 by revision 8 —
> the sentence that followed is false in both its halves; the code arrived 2026-08-23.]**
> It said: "Nothing in bugarach reads `width_sec` yet, so no code changes." Recorded so
> the question is not reopened and so interface2 can clear its flag.
>
> **[One further note from revision 8, 2026-08-28.]** Read
> "slow widths run to a median of 4.7 s and a maximum of 186.9 s" as the counterfactual
> it was meant as — those are what a full-width rule such as `fwhm` **would** have given
> on slow, and the reason it was not used. The rule actually shipped there,
> `rise_interval_peak_minus_t50rise`, has a median of 2.0 s and a maximum of 5.5 s.
> Everything else in this note stands: the two definitions are still right, and this
> export still sends `peak_sec` on both streams, so revision 8's peak derivation never
> fires on it.

> **Extended 2026-08-28 (Tony) — and the sentence above about nothing reading
> `width_sec` is now FALSE: `src/bugarach/detectors/cicada.py` reads it.** Written down
> here, in full, because Tony asked not to have to explain it again.
>
> **The two definitions are not two measurements.** Event detection in this lab's
> pipeline is **methodically identical** in the fast and slow streams. What differs is
> a preprocessing step applied **only when exporting to bugarach**: the export records
> **FWHM as the duration for the fast stream** and the **rising phase — peak location
> minus t50rise — for the slow stream**. Nothing upstream of the export differs, so
> this is a property of *the file*, not of the recording and not of the detection.
> Anything that describes it as "the two streams are measured differently" is wrong.
>
> **Why.** The duration CICADA receives strongly affects its calls. That is a
> non-question for classical calcium transients of about a second, but slow-stream
> events in this preparation can be very long, and handing over their full extent
> makes the coincidence structure meaningless.
>
> **What it reaches: exactly one detector.** locust is the only one of the six that
> consumes a per-event duration — `cicada.py`'s `duration_field`. Verified 2026-08-28:
> the `width_kind` / `width_sec` names in `coact.py`, `sce.py`, `loco.py`, `rate.py`
> and `sync.py` are **outputs**, describing spans those detectors computed for
> detections they made; none is an input read off the stream. So a change to the
> exported duration moves locust's numbers and nothing else's.
>
> **Not a recommendation to anybody else.** This lab's calcium-imaging pipeline is not
> usable by other labs for the time being, so this is a fact about *this* export rather
> than guidance. Another producer sends whatever it computes and names it in
> `width_def`; the contract above is unchanged and does not need to know.
>
> ⚠ **One wording question, left with the producer rather than resolved here.** The
> 2026-08-20 note above says the fast stream carries *findpeaks half-prominence* width;
> the 2026-08-28 account says *FWHM*. Those are close, and may be the same quantity in
> this pipeline, but they are not the same definition in general. `width_def` is the
> field that settles it: whatever string the exporter writes is the answer.
>
> *[Revision 8 answers the ⚠ by the rule it sets, and corrects its last clause.* **The
> string the exporter actually writes is `halfprom_width_findpeaks_w`**, on every fast
> event of both current export folders — so by this note's own test the fast width is
> the findpeaks half-prominence, and "FWHM" is the loose description. Nothing needs to
> change in the file; the 2026-08-20 wording was right and the ⚠ can close. *And bugarach
> does not quite "never parse" the string: it is matched by name in two places — deciding
> whether a width may stand in for an absent `peak_sec`, and refusing one stream that
> carries two rules. It is never interpreted, which is what the sentence means and what
> revision 8 says instead.]*

#### A stream pooled from other streams

A lab may analyse a stream that pools others: this lab analyses `fast`, `slow` and
`combined`, where `combined` holds every fast and every slow event of a ROI with nothing
removed as a duplicate. **The producer builds such a stream and ships it as rows**, like any
other stream. bugarach does not combine, split or de-duplicate streams (ADR-0023).

- **Every row of a pooled stream names its source** in `source_stream`: the stream the event
  came from. A row of an ordinary stream repeats its own `stream` there, or the column is
  absent.
- **A pooled stream holds every event of each stream it names, and no other.** `bugarach
  check` compares the times per ROI and reports a file where they differ.
- **Each source stream is in the same file.**
- **A pooled event keeps the `width_sec` it has in its own stream.** `width_def` is still one
  value per stream, so the pooled stream carries one token saying the rule is per event
  (this lab's is `per_event_by_source_stream`), and `source_stream` says which rule applies
  to a row.
- **bugarach keeps `source_stream` for drawing and counting only.** No detector reads it.
  The detectors are run on a pooled stream on its own and on the other streams without it,
  so shipping it does not change a call on the others.

A folder without a pooled stream conforms and is analysed without one. Asking bugarach for
a stream the folder does not carry is refused.

#### Sending more than is required

Extra columns are ignored rather than rejected, so a producer may ship one file that
serves several consumers. A producer that already computes the full per-event set is
encouraged to send it — `amp`, `peak_sec`, `t50rise` (as `time_sec`), `width_sec`, and the
`width_def` that must travel with it. `peak_sec` and `width_sec` are no longer questions
for later: revision 8 records what each already does and which reader needs it. `amp` is
the one nobody can ask of today, and a folder is cheaper to write once than to regenerate.

#### An ROI that fired nothing is a row with no time

`roi = 7`, `time_sec = NA` says *ROI 7 was recorded here and produced no event*. An
empty field means the same thing, because that is what a spreadsheet writes.

This is the only way to say it, and it has to be said. One row per event means a
silent ROI otherwise has no rows at all — and *absent* is indistinguishable from
*never imaged*, so the ROI drops out of the population. Every per-ROI quantity
divides by that population: five ROIs recorded with two quiet, counted over three,
comes out **1.67× too high**. The error is largest in the quietest recordings,
which is exactly where quiet is the result.

So `rate == 0` is a measurement, not a gap. bugarach reports the ROIs it was given
and never infers the ones it wasn't — a producer that omits its silent ROIs has
chosen the denominator on the analyst's behalf, and nothing downstream can tell.

**No verdict, no viability, no quality flag.** These files say which ROIs were
recorded and nothing about whether any of them was worth keeping. That judgement
belongs to the producer, who has evidence bugarach does not, and it is applied
before the folder is written. What arrives is simply the population the producer
chose.

### `regions.csv` — optional

One row per region of a recording. **This is how a recording says it has periods.**

| column | type | meaning |
|---|---|---|
| `slice_id` | text | which recording |
| `region_idx` | integer | **1-based, chronological.** This is the ordering, and the only ordering. |
| `label` | text | **the treatment name** — `baseline`, `TTX`, `senktide`, `washout`, `pre-drug`, whatever the period actually was. |
| `start_sec` | number | when the period **began** — raw, untrimmed |
| `end_sec` | number | when the period **ended** — raw, untrimmed |
| `analysis_start_sec` | number | *optional* — the part of it to **score** |
| `analysis_end_sec` | number | *optional* — as above |

### Two windows, because they answer different questions

`start_sec`/`end_sec` are **what happened**: the drug was on from here to here.
`analysis_start_sec`/`analysis_end_sec` are **what to score**, and they exist because
those are rarely the same thing — a wash-in delay before the drug reaches the tissue,
a cap so a long application does not outweigh a short one, a stretch dropped for a
reason only the producer knows.

**Send both when you have a windowing policy.** They are used exactly as given: no
delay, no cap, and no guard on where the baseline starts, because none of that is
bugarach's to apply to your protocol. The raw period travels alongside, so how much
was trimmed stays visible in the output rather than being absorbed into the number.

**Both bounds or neither, and all regions of a recording or none.** Half an analysis
window is a producer bug rather than a partial answer, and a recording scored half on
your windows and half on ours is two policies inside one number — both are refused
rather than guessed at.

**Used as given is not the same as unchecked.** Four things are refused, and they are
the ones that are wrong under anybody's protocol: a period that ends before it begins,
an analysis window that ends before it begins, an analysis start that is not a finite
time, and an analysis window falling outside the period it claims to be part of. That
last one means the two pairs contradict each other, and the file cannot say which of
them is right.

Nothing else about your bounds is judged. In particular a period beginning somewhere
other than 0 and a gap between two periods are both legal here, whatever this project's
own stores would make of them — a lab that started recording before it started
treating, or left the tissue alone between conditions, is describing its experiment
rather than making a mistake.

This paragraph is new because that path had no checks at all. Supplying these columns
routes a folder past the guards on the raw bounds, so the producer who states their
policy — the thing this contract asks for — was the one producer nothing validated. A
recording whose baseline began at 500 s with an 8,899 s gap after it and an analysis
window running `99999` to `-500` passed `bugarach check` and handed the detectors a
window of **−100,499 seconds**, which every detector downstream would have reported as
an absence of coordination. Found by interface2 on 2026-08-18, running our own gates
against a folder they broke on purpose.

**When they are absent, your period is scored whole.** `start_sec` to `end_sec`,
verbatim: no wash-in delay, no duration cap, no baseline measured backward from its
end, no exemption for a label containing `hi`. Those are this project's protocol and
they are no longer applied to yours — send the two columns above if the part you want
scored is narrower than the period itself.

**This is not a derived column of the kind the section above refuses.** A duration
judgement is recomputable from the row and so does not belong in it; an analysis
window is not — it encodes a decision about the preparation that nothing in the file
implies. Send the bounds and the policy; keep the verdicts out.

**`label` is required whenever this file is present, and it must be the real
treatment name.** It is not decoration. Every figure axis, every legend, and every
row of the results is named by it — a region with no name yields a plot nobody can
read and a table nobody can group. Two things a producer must not do: send a
positional placeholder (`region 2`, `treatment 1`), and overwrite the first region's
real name with `baseline`. This project's own MATLAB exporter currently does the
second, discarding whatever the lab actually called that period.

**Five columns, and none of them derived.** A producer may want to send its
judgement that a window is long enough to analyse. It should not: that judgement is
`end_sec - start_sec` compared against a threshold, the duration is already in the
row, and the threshold is **policy, not fact** — one lab's floor is not another's.
Sending it would put two records of one quantity in the same file, which is exactly
what this contract avoids elsewhere by deriving the treatment index at write time
instead of storing it. Send the bounds; let whoever is deciding decide.

**Send the RAW bounds — and if the only bounds you have are already trimmed, send
those.** `start_sec` and `end_sec` are when the period began and ended on the
recording's clock. Raw is better, because the raw period travels alongside the scored
one and how much was trimmed then stays visible in the output instead of being
absorbed into the number. But a producer who has only trimmed bounds is no longer
turned away for it: what you send is what gets scored, so the worst case is a
narrower window and a `raw_*` column that repeats it.

**Two paragraphs here said the opposite of the truth, in turn, and each cost
something.** Until 2026-08-17 this promised bugarach "uses the bounds as given and
never adjusts them", which was false — `region_windows` re-applied this project's
convention and **halted** on a baseline that did not begin at 0 or a gap between
regions. interface2 read that promise, sent pre-trimmed windows, and **83 of 85**
recordings refused to run. The correction went too far the other way: it told
producers their bounds must be zero-based and contiguous, which is aCa5z's protocol
and not a property of a well-formed export, and `bugarach check` was taught to refuse
anything else at the door. A lab that started recording before it started treating
was then told its legal folder was malformed.

Both are settled by scoring what you sent. `region_windows` is unchanged and still
halts on the data it was written for — a `.mat` store, where a baseline not beginning
at 0 really is a defect — and the folder no longer routes into it.

**What bugarach still refuses** is the universal subset, the four things that are
wrong under anybody's protocol: a period that ends before it begins, an analysis
window that ends before it begins, an analysis start that is not a finite time, and
an analysis window falling outside the period it claims to be part of. **`bugarach
check` and `bugarach detect` ask one resolver and cannot disagree** — a folder the
check passes is one detection scores, and a recording it refuses is one detection
refuses for the same stated reason.

**How this handles any number of treatments.** It carries no notion of a treatment
*slot*, so there is nothing to run out of. One region is a recording with no
protocol. Two is a before and an after. Six is a baseline and five conditions.
Ordering is `region_idx`; naming is `label`; neither is a controlled vocabulary and
neither is capped. A lab that runs a wash-in, three doses and a washout writes six
rows and changes nothing else.

**No region is privileged.** bugarach does not assume region 1 is a baseline, does
not treat any label as special, and does not decide which pair of regions is a
comparison. It reports every region separately and the contrast is chosen
downstream, by the person who knows the experiment.

**⚠ A label may be load-bearing upstream, even though it is inert here.** bugarach
interprets no label — but the producer that wrote the bounds may have. This
project's own MATLAB exporter decides a region's treatment by **substring match on
the label**: a name containing `hi` is taken to be a high-potassium condition and
is given raw, untrimmed bounds, while every other treatment gets a two-minute
wash-in delay and a twenty-minute cap. So `high K` and `elevated potassium`
describe the same experiment and produce different windows, and any label
containing those two letters — `chelerythrine`, `histamine`, `washin` — trips the
same rule.

The consequence for a producer: **renaming a region can silently change its
bounds.** The consequence for a reader: the label tells you what a period was
called, not that the bounds were computed the way a similar name elsewhere implies.
That is a reason to receive windows rather than derive them, not a reason to
re-derive them here.

**A label of `baseline` is not evidence of a baseline.** This project's exporter
overwrites the first region's real name with the literal string `baseline` on every
run, so a period the lab called `pre-drug`, `control` or `aCSF` arrives labelled
`baseline` and its original name is lost. Read such a label as *"whatever region 1
was called"*. A producer conforming to this spec should send the real name.

**When the file is absent**, the recording has one region spanning its own extent,
with `region_idx = 1` and **no label**. It is emitted as missing, never as
`baseline` — an unlabelled recording is one nobody has told us about, and calling
it a baseline manufactures a claim about a possibly-treated preparation.

### `slices.csv` — the sidecar

One row per recording. Identity, carried through — plus the one field bugarach
cannot work without.

| column | type | meaning |
|---|---|---|
| `slice_id` | text | the join key; must match a recording file's name |
| `frame_interval_sec` | number | the acquisition sampling interval, the mean time between imaged frames |
| `group_id` | text | **optional, reserved** — which experimental group this recording belongs to. The values are yours; bugarach only needs to know which column names the grouping |
| `subject_id` | text or number | **optional, reserved** — which animal this recording came from. Two recordings sharing one are siblings, never independent observations. `mouse_id` and `animal_id` are read as this |
| *anything else* | text or number | **an open set** — `sex`, `age`, `cohort`, `slice_loc`, whatever the lab records |

**Why those two are named when the rest are not.** Both are optional and neither is
interpreted, but each answers a question an analysis cannot answer for itself.
`group_id` says which comparison the study is about, so a result can be reported per
group instead of pooled across groups that may run in opposite directions.
`subject_id` says which recordings are siblings, so twenty slices from eight animals
are not counted as twenty independent observations. Without them a folder-level number is
still computable and is quietly weaker than it looks — so when they are absent
bugarach says which claims it cannot support, rather than refusing the folder or
pretending it can.

**The interval comes from the sidecar. If it is not there, the app asks for it at
load, and will not proceed until it has one.** Three of the six detectors build
their analysis grid from it, so a wrong or guessed value silently changes what they
count. It is a property of the microscope, it cannot be recovered from onset times,
and it can only be told to us.

Asking is deliberate, and it replaces both a warning and a bare refusal. A warning
fires *after* the number exists — by then the trace is computed, the figure may be
drawn and the file may be on disk, and anyone whose rig genuinely runs at the
default learns to filter the warning away. A bare refusal is honest but useless: it
turns a lab away at the door over a number they know perfectly well. Asking is the
version that is both a gate and a way through. **There is no default**, because a
default here is a guess about somebody else's microscope.

A caller with no interface — a script, a batch run — supplies the value the same way
the prompt would, and gets the same refusal if it does not.

Everything else in this file bugarach **passes through to its output unchanged and
interprets not at all.** Every column present becomes a column in the results, so a
statistician gets their own vocabulary back rather than ours; absent columns are
reported as missing, and a lab with no metadata beyond the interval still gets a
usable file.

**The line between a column's role and its values.** bugarach reads the *role* of
`group_id` and `subject_id` — which column groups, which column identifies the
animal — and never their *values*. It does not know what `ORX` means, what a mouse
is, or which group is a control. It knows only that rows sharing a `subject_id` came
from one animal and that rows differing in `group_id` belong to different groups.
Every other column, including the values in these two, is carried and not read.

### `imaging.csv` — optional

One row per stretch of a recording that was imaged without a break. **This is how a
recording says it has gaps in imaging.** Leave it out, or leave a recording out of it, and
that recording is one continuous stretch, which is what most recordings are.

| column | type | meaning |
|---|---|---|
| `slice_id` | text | which recording |
| `stretch_idx` | integer | **1-based, chronological**, running 1, 2, 3 ... within the recording |
| `start_sec` | number | the time of the stretch's first frame, on the recording's clock |
| `end_sec` | number | the time of its last frame **plus one frame interval** |

**Three rules come with it.**

- **`time_sec` stays on the real clock.** Do not close the gaps yourself. An event in
  the third movie is reported at the time it happened, after the two gaps before it.
- **Every event lies inside one stretch.** An event that starts in a gap, or whose
  `width_sec` runs past the end of its stretch, is refused at load. A run that is active
  at the last frame of one stretch and the first frame of the next is **two events**,
  each closing with its own stretch: the frames are adjacent in the file and seconds
  apart in time.
- **`regions.csv` keeps the real clock too.** A region boundary that falls in a gap is
  fine. For detection it moves to the nearest imaged time on its side.

**What bugarach does with it.** Every null in the package builds its grid over the
recording's extent, and a gap read as recording time is time in which the data hold no
events but a shuffle places some. So detection runs on a **spliced** clock, the stretches
back to back, and every call is mapped back to the real clock before it is reported or
drawn. A detector that counts coincidence in a window gets a short blank stretch at each
seam, at least as long as its window, so the window cannot join two movies. A drawn call
is cut at the gaps. `bugarach.imaging` does all of this, and no detector knows about gaps.
**Status, 2026-12-06.** The loader refuses an event outside its stretch. The route from a
folder to calls (`bugarach detect`, `detect_folder.detect_slice`) splices: each detector runs on
the stretches back to back, with a pad of its own coincidence window at each seam
(`detect_folder.SEAM_WINDOW_KEYS`), and its calls come back on the real clock, cut at the gaps.
The stage-1 measuring tools splice the same way, through `imaging.for_measurement`, and divide
by imaged time. **Every other tool that reads events still reads a gap as recording time**: the
raster pages, the co-modulation figure, and the run-folder scripts. Each needs its own fix
before it runs on a gapped folder
([todo](todo/2026-12-06-gaps-outside-the-detection-route.md)).

### `thresholds.csv` — optional (revision 12)

One row per ROI per stream per recording, for every stream the folder ships, a pooled one
included: **the threshold that detected that ROI's events,
and the noise estimate it was built from.** A producer whose detector sets a threshold per
ROI from that ROI's own noise states both, so a consumer can ask whether a result follows
the noise rather than the cells.

| column | type | meaning |
|---|---|---|
| `slice_id` | text | which recording |
| `roi` | text | which ROI, as in the recording file |
| `stream` | text | which stream, as in the recording file |
| `k` | number | the multiple of the noise estimate used as the threshold |
| `sigma_est` | number | the ROI's noise estimate, in the units the detector thresholds |
| `threshold` | number | the threshold applied, `k × sigma_est`, in the same units |

The units are the producer's and are stated once in the folder's README. In this lab's
export they are dF/F0. The estimate is MLspike's `spk_autosigma` at its defaults (the 3 to
20 Hz band), one value per ROI over the whole recording. The threshold is a floor on peak
amplitude above the local pre-event baseline, and an event must exceed it strictly. The
slow stream uses the fast stream's threshold **values**, applied to amplitudes measured on
the slow-filtered trace, so the noise behind a slow threshold is the unfiltered trace's
(interface2 `docs/sigma_est_threshold_ladder.md`). Where streams share a threshold, as fast,
slow and the pooled stream do here, the same values repeat on each stream's rows, so a
reader never has to know which stream a threshold was borrowed from. **Nothing here is a filter**:
bugarach does not re-threshold, and an event below a row's `threshold` is not dropped.
bugarach reserves the name and does not read the table yet.

### `roi_map.csv` — optional (revision 12)

One row per ROI **whose number changed** since an earlier export of the same recording.
Results are keyed by (recording, ROI), so a renumbered ROI silently becomes another cell to
anything that compares across exports. Recordings whose numbering did not change need no
rows, and a folder that renumbered nothing needs no file.

| column | type | meaning |
|---|---|---|
| `slice_id` | text | which recording |
| `roi_previous` | text | the ROI's id in the earlier export |
| `roi` | text | its id in this folder |
| `previous_export` | text | the earlier export's folder name |

An ROI that was in the earlier export and is not in this one has no row; its absence from
the recording file says so (revision 6). **A map is only for the same segmentation.** If a
recording's ROIs were drawn again (new masks, a new tracking run), no row maps them, and the
folder's README says the recording was re-segmented and renumbered since which export, that
ROI numbers must not be matched to it, and whether cells are shared. Re-segmenting does not
make every cell new: a tracking run may keep and re-centre earlier picks, delete some and add
others, so many cells can be the same under different numbers. Matching ROI *n* to ROI *n*
across a re-segmentation is the error this rule prevents. `roi_previous` is never empty. Within one folder, an ROI id means the same cell
in every stream, and an id that appears in two threshold siblings is the same cell in both.
An id in only one sibling was screened out of the other. bugarach reserves the name and does not
read the table yet, except in `bugarach check --against` (revision 14), which applies the rows
whose `previous_export` is the folder it compares with.

### `roi_identity.tsv` — optional (revision 14)

The producer's own check that every ROI label in a recording file is bound to that cell's
events: one row per recording, **tab-separated**. A `.tsv` is never a recording, so the name
needs no reservation.

| column | type | meaning |
|---|---|---|
| `slice_id` | text | which recording |
| `verdict` | text | `PASS`, or the producer's word for why not |
| `n_shipped` | integer | ROIs in the recording file. Optional; when present it must match |
| `missing`, `extra`, `unbound` | text | what failed, when the verdict is not `PASS`. Optional |
| `consumer` | text | whose folder the row describes. Optional; rows naming another consumer are skipped |

Other columns (`cohort`, `file`, `n_expected`) are the producer's and are carried, not read.
**When the file is present, `bugarach check` fails** a recording with no row, a verdict other
than `PASS`, or an `n_shipped` that is not its ROI count, and fails the folder on a row for a
recording it does not hold. How the producer decides the verdict is the producer's; bugarach
checks that the record and the folder agree.

### `metric_dictionary.csv` — optional

The column contract for the results, shipped alongside the batch so the folder
stays self-describing. When present, bugarach validates its output against it and
refuses to write a frame that does not conform. When absent, it writes the same
frame and says the check was skipped.

## What bugarach emits back

Into the same folder or one the user picks, from **one computation**. **One output
shape, carrying nothing specific to any lab** — including ours. Our own analysis
adapts to read this; it does not get a private dialect.

### `detections.csv` — one row per detected coordinated event

| column | meaning |
|---|---|
| `slice_id` · `stream` | which recording, which signal — the strings you sent |
| `detector` | which detector called it, by its plain name |
| `mode` | `threshold` or `peak` — how it was called, as a value rather than folded into the detector name |
| `region_idx` · `region_label` | which period it fell in — **your** index and **your** name, unchanged |
| `onset_sec` · `width_sec` · `width_def` | when the coordinated event started, how long it lasted, and by which rule **the detector** measured that span (`tightness`, `episode_span`, `half_prominence` where `mode` is `peak`, or `NA`). **This is not your input `width_def`** — it names bugarach's own width, not yours. |
| `n_roi` | how many cells took part |
| `strength` · `strength_unit` | how strong, and **in what units** — because the six detectors do not measure strength in the same thing, the unit travels in the row rather than in a lookup table |
| *identity columns* | every column from `slices.csv`, carried through unchanged |

**It opens again in the browser viewer**, beside the folder it was run on: one lane per
detector above the raster, split by a carried `variant` column where the file has one,
joined to each recording on `slice_id`. Any other carried column is shown when the
pointer rests on a call. A column this table does not list is carried, never required.

### `detector_settings.csv` — one row per parameter

`detector, stream, parameter, value`. Every setting each detector ran with, so a
result can be reproduced from the folder alone.

### What this deliberately does not do

- **No column means different things in different rows.** A single column holding a
  count for one detector and a dimensionless index for another cannot be read
  without a decoder, and a reader who lacks the decoder gets a plausible wrong
  answer rather than an error. Where the meaning varies, the unit is in the row.
- **No name has to be parsed.** Detector, stream and mode are their own columns.
  Nothing is packed into an identifier for a consumer to split apart later.
- **No privileged region, and no protocol vocabulary.** There is no "treatment
  index" and no reserved `baseline`; there is the index you sent and the name you
  gave it. A consumer that needs a baseline-versus-drug contrast picks the two rows
  it wants — it knows which they are and we do not.
- **No lookup file is required to read the output.** Every column is self-describing
  from its header and its unit column.

## Check it yourself

```
bugarach check my_export/
```

Exits 0 when the folder conforms and 1 when it does not, so it drops into a build.
It reads the folder with **the same loader the analysis uses**, so a pass means the
analysis will read what you meant — not that a second implementation agreed with
the first.

```
export folder: my_export
2 recording(s), 2 conforming

  ok   20240708_13     3 ROI (1 with no events)     3 events  streams fast+slow  dt 0.05  windows baseline, TTX
  ok   20240708_17     2 ROI (1 with no events)     1 events  streams events     dt 0.1   windows —
       · no treatment windows — analysed as one whole-recording window
```

Two kinds of line, and the difference between them is the point:

- **`!` is an error.** The folder cannot be read as written, and the message names
  the file and the line — a label in the `region_idx` column, a time that is not a
  time, a frame interval given as a frame *rate*.
- **`·` is a note.** It read fine and may not be what you meant. Notes never fail
  the check, because none of them is decidable from the folder alone. The one worth
  reading every time is **"no ROI declared with no events"**: if every ROI in that
  recording really did fire, ignore it — but if some were quiet, they are missing
  from the population, every per-ROI figure computed from it is too high, and
  nothing downstream can tell those two cases apart.

## Measure it, once it reads

```
bugarach assess my_export/
```

`check` answers *can this be read*. `assess` answers the next question: **how
coordinated are these recordings** — measured with a rate-matched null and **no
detector involved**, so the answer is not one instrument's opinion. Per recording it
reports coactivity excess, coordinated-event rate, participants per event and onset
spread.

Three things it will not do, and each is a rule rather than a limitation:

- **It does not choose `K`** — the floor for how many ROIs make an event. `K` moves
  the headline by an order of magnitude, so every value in the scan is printed and
  none is marked as the answer. Quoting one of these numbers means naming its `K`.
- **It does not measure treatments.** Coordination properties come from untreated
  recordings only; a region whose name is not a baseline is counted and skipped, and
  the count is printed. A folder with no `regions.csv` at all is assessed over its
  whole extent, and the report says that is what happened.
- **It does not turn a measurement into a setting.** That step needs a person who
  has looked at the recording.

A recording whose baseline is shorter than the assessment's floor comes back with no
numbers at all rather than with undefined ones, and the same is true of the tightness
comparison when no cluster forms — it prints as *undefined*, never as a value.

## The rules that make it universal

1. **One folder in, one folder out.** No path outside it is ever read.
2. **Only the recording files are required.** The two tables add fidelity; neither
   is a precondition. A folder holding one CSV of onset times is a valid input —
   bugarach then asks for the frame interval and analyses the recording as one
   unlabelled window. Add `slices.csv` and it stops asking; add `regions.csv` and
   the results split by treatment.
3. **No controlled vocabularies.** Stream names, region labels, ROI ids and slice
   ids are the lab's own strings. bugarach matches them, counts them, and hands
   them back.
4. **Nothing is inferred that was not given**, with one named exception. No window is
   derived, no region is assumed to be a baseline, no viability verdict is computed,
   no missing metadata is invented. The exception is revision 8's: where no `peak_sec`
   was sent and `width_def` is one of two names meaning the width runs to the peak, the
   peak is computed from it. It is guarded by an exact name match rather than by
   interpretation, and a sent `peak_sec` is never overridden.
5. **Extra columns are ignored, not rejected**, so one file can serve several
   consumers.
6. **A quantity different producers define differently travels with its definition**
   — `width_sec` with `width_def`, `strength` with `strength_unit` — and is never
   pooled across definitions. The label is the producer's own string, to be matched
   and carried, never parsed.
7. **Missing is written as missing** — literally `NA`, never an empty field and
   never a plausible substitute.

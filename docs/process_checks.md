<!-- copied from syncytium2/armory @ b07cc04 docs/process_checks.md; do not edit in place -->
# Process checks: what derailed four months of analysis work, and the check that catches each

**Portable.** For any repository where sessions build analyses on data that someone else
produces. Armory hosts it and vendors it out. It names no tool of bugarach except as the example
of where each lesson came from. To adopt it, copy this file whole and put on line 1
`<!-- copied from syncytium2/armory @ <sha> docs/process_checks.md; do not edit in place -->`.
Then, for each check, write down where your repository enforces it, or that it doesn't yet, in
a file your repository owns (see *Adopting this*). A check nobody enforces is a wish.

**Where it comes from.** Bugarach is the origin: written there on 2026-12-08, from a reading of
its whole history, 955 merged PRs from August to December 2026
([`learned/2026-12-08-the-whole-history.md`](https://github.com/syncytium2/bugarach/blob/b956b5d8f1c94bca0a5d05c6e855f4c97e5f5623/docs/learned/2026-12-08-the-whole-history.md)).
The project started over three times. By the third start, almost every result it had produced
stood on data or a simulated benchmark ("bench") that had since been declared history. The work
itself was rarely wrong. **Results stayed tied to inputs after the inputs changed**, and
**decisions lived where the next session did not look**.

Each check below gives the failure, what it cost there, and the check, mechanized where possible.

## 1. Every result names its input, and nothing mixes inputs

**Failure.** The producer's data change under finished work. In bugarach the default dataset
changed 12 times in four months, four exports were stopped for defects, and five exports of one
study arrived in eight days. Each time, results computed on the old export went on being cited.

**Check.**
- Every result records the exact input it was computed from: export name, version and the
  producer's build.
- A tool that combines results refuses inputs from different builds.
- When an input is withdrawn, every result built on it is marked stale **in its own folder**,
  in the same change as the withdrawal.
- Assume the current export is not the last. Build so that re-running costs one command.

## 2. No measured value is copied into code by hand

**Failure.** Benchmark constants were measured from the data, then typed into a source file.
When the data changed, the constants did not, and nothing said so. Months of comparisons ran on
a benchmark that matched no current recording.

**Check.** Code reads a measured value from a record that carries its input (check 1). A test or
start-up check fails when the record's input is not the current one.

## 3. Show the instrument works before using it

**Failure.** Searches and comparisons ran on simulated data that did not resemble the recordings,
or on a validation that scored itself (the benchmark drew its event spacing from the same count
it then scored). The defect surfaced only after the results were in, and every result went with
it.

**Check.**
- Before any search, plant known values in simulated data and confirm the measurement recovers
  them, within a stated tolerance, across the whole range it will be used on.
- Look at one simulated case beside the real recording it imitates.
- Treat two instruments that disagree on the same quantity as a finding to resolve, not an
  average to take.
- A fit made on a single recording from a handful of bins is a flag, not a value.

## 4. Measure the cost before quoting it

**Failure.** Work was held, then restarted, on a cost estimate that was wrong by an order of
magnitude: minutes, not hours.

**Check.** Time one unit of the job and record it before any cost is quoted or any plan depends
on one.

## 5. A measurement is not a decision

**Failure.** A measured value was called "the decided value" in four documents within 42 hours.
The commit that measured it had said the choice was open. Words did the same: "shipped" was read
as "validated", "parity" as "the product", a ranking as a mandate.

**Check.**
- Every claim in a status document carries its strength: measured, decided (by whom, when) or
  evidence only. A checker refuses a claim restated as stronger than its source.
- When building something leaves a choice open, list it in the output's own record as open. It
  goes to the person who decides, not into a default in the code.

## 6. Find the scope boundary before building

**Failure.** Sessions built things that belonged to someone else, and each had to be undone:
- a stream merge that was the producer's job;
- exclusion filters that duplicated the producer's (and dropped a recording the lab had kept);
- group comparisons that belonged to another repository;
- edits made inside another team's repository.

**Check.** Before building, ask who owns the step: the producer, this consumer, another
repository, or the principal investigator's judgment. Write the answer down where the next
session reads first. A request across a boundary states the outcome needed, not the tool or
function to use.

## 7. Record a decision where the next session reads first, in the same change

**Failure.**
- A reversal was recorded in decision records (ADRs) and never carried back to the foundations
  page or the status page. Sessions read those first, and kept building on the reversed position.
- A reset document sat unlanded for four days while 27 files cited it.
- Work and rulings stranded on unmerged branches; 30 pull requests stood open at once.

**Check.**
- A change that alters a canonical fact updates the canonical page in the same pull request.
- A file at the repository root means work in flight. Spent handoffs leave the root.
- Work that exists only on a branch is tagged or merged before any branch cleanup.

## 8. Check your own facts before writing them down

**Failure.**
- Citation IDs were written from memory, and one sent the principal investigator to a wrong
  paper.
- A count with no source was stated as expected.
- A session labeled two days of run records with the wrong machine name, without once
  running `hostname`.

**Check.**
- Every machine name, dataset name, count and identifier in a record comes from a command run
  in that session, not from memory or another session's message.
- Numbers from a quick probe are labeled as probe numbers.

## 9. A known defect in the input stops the work

**Failure.** A producer's own note declared that a correction step had damaged 12 regions in
four recordings. Analyses kept running over them for a week. They disclosed it as a caveat and
rediscovered it four times; nobody asked the producer.

**Check.** A declared contamination makes the data loader refuse, so every analysis inherits
the stop. The question goes to the producer that day. The stop clears when the producer's answer
changes the data or the declaration, not when a session decides the effect is small.

## 10. A check must be shown able to fail

**Failure.** Several guards were found never to have triggered: a missing import, an empty input,
or a pattern that could not match.

**Check.** Every automated check has a self-test that feeds it a case it must reject, run in the
test suite.

## 11. Land small steps; leave nothing local

**Failure.**
- 90% of four months' commits came in the first seven weeks, far ahead of anything checked
  against the data, and nearly all of it became history.
- Finished runs sat on one machine's disk.
- Uncommitted edits from a September session were found in a worktree in December.

**Check.**
- Work proceeds in stages, each landed and inspectable before the next starts.
- Push every completed step.
- A finished run goes to durable shared storage and to the repository the same day.
- Before a session ends, sweep every checkout for uncommitted, unpushed or stashed work.

## 12. The lab's findings outrank textbook priors

**Failure.** A session proposed calibrating detectors so that a drug-treated condition stopped
showing coordination, on the textbook assumption that the drug silences the field. The lab's own
data refute that.

**Check.** Where the lab has a finding about the preparation, it is written in the foundations
page, and a session reads it before reasoning about what a condition does.

## Adopting this

Copy the file and stamp line 1, as above, and leave it unedited. Then write a separate file your
repository owns, for example `docs/process_checks.local.md`, with one row per check saying where
your repository enforces it (a test, a hook, a loader refusal, a review step) or that it does
not yet. Refreshing the copy then never touches your table.

**Worked example: bugarach's.** In bugarach the mechanized ones are:
- check 1, a dataset stamp on every result and a scored-dataset check at start-up;
- check 5, a milestone strength column and its checker;
- check 7, a pre-commit board guard and tested index links;
- check 9, a contamination refusal in the loader;
- check 10, `sapper --selftest`.

Checks 2, 3, 4, 8 and 11 are enforced by review only, and that is where it keeps going wrong.

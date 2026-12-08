# HANDOFF: uncommitted work found in worktree opt-assess-revised-export (WSMIP065)

Found 2026-12-08 during the "nothing dangling on 065" sweep. These edits sat uncommitted in
`bugarach-worktrees/opt-assess-revised-export` (branch `opt-assess-revised-export`, PR merged at
#624 era) since 2026-09-17 and were never on any remote. Pushed here so they are not lost; the
worktree itself was not touched.

## What it is
- `tools/remeasure_bench.py`: two options that main does not have.
  - `--folder PATH`: measure a candidate export the pointer does not declare yet, to see what
    adopting it would do to the bench. Never writes the record (forces `--no-write` when the
    folder is not the declared one).
  - `--exclude SLICE_ID ...`: leave named recordings out, to ask which recordings carry a value.
- `docs/learned/bench_measured.json`: a record rewritten by a run with those options
  (84 -> 80 recordings, commit 5d9f07a). **Do not adopt it**: main has since retuned the bench
  on 66 recordings (65f3ac72, 2026-09-23) and later changes (44b9fff6, 1a719881). It is here only
  as evidence of what the run printed.

## State
Not started as a PR. Main's `remeasure_bench.py` has moved on, so the two options would need
re-applying by hand on current main if they are still wanted. Tony decides whether they are.

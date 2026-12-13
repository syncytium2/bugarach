# ADR 2026-12-13-93c3: Treatment-1 windows may be read to check the instrument

Status: Accepted, 2026-12-13, by Tony. His words were *"You may now examine treat1 for apv cnqx,
senk, and Ttx"*, then, on the question of recording it as a FOUNDATIONS §11 exception: *"Yes"*.

## Context

[ADR-0017](0017-group-and-treatment-comparisons-default-to-fireflies.md) leaves comparisons
between baseline and a treatment to fireflies, except as FOUNDATIONS §11 lists. Until now bugarach
read baseline windows only, so the detectors, the event floor and the coordination measures had
been checked only on baselines. None of them had been checked under the condition they exist to
read: a treatment that changes the event rate.

Senktide is expected to raise the rate. A readout that follows the rate would report a rate change
as a change in coordination, and nothing checked on baselines can show whether it does. A second
session (WSMIP064) held a run on 2026-12-13 because the yes had been relayed rather than recorded.
This record is that yes.

## Decision

1. **The first treatment window after baseline may be read** for APV-CNQX, senktide and TTX, to
   check the instrument. The check is whether the detectors, the event floor's null and the
   coordination measures separate a change in event rate from a change in coordination. The
   same windows are read in a dry run of the whole pipeline on a provisional export, so that it
   works the first time on the final data.
2. **The results are instrument checks, not findings about the preparation.** They stay in the
   darkroom with the tool that made them. No group labels are joined. A per-slice ratio of
   treatment to baseline may be computed to test a measure, and is not reported as a treatment
   effect.
3. **Out of scope:** gabazine, high K+, and any later window.
4. **The finding about the preparation stays fireflies'.** That includes any group or treatment
   comparison made with the measures this check selects.

## Consequences

- FOUNDATIONS §11 lists this beside the coordinated fraction exception.
- Sessions reading these windows for this purpose cite this record and need no fresh yes.
  Reading any other window still needs one.
- The first results are in the darkroom, under
  `2026-12-12-replicants/pages/simple-vs-pipeline/065/`. Under APV-CNQX, calls per minute and
  excess per minute fall with the event rate, and so does the top-eigenvalue excess. Observed ÷
  expected and the coordinated share do not fall.

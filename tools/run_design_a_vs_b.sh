#!/usr/bin/env bash
# Design A against design B on the treatment bench (ADR 2026-12-18-56bd): calibrate, then score,
# for every stream, on the senktide/TTX final twins and the APV+CNQX r5 twins.
#
#   bash tools/run_design_a_vs_b.sh <python> <darkroom/bugarach> <out> [workers]
#
# The senktide/TTX final export lost three ROIs on 2026-12-18 (interface2's F0-displacement drop);
# the first runs read twins from before that and left those three recordings out; the default now
# reads twins rebuilt from the final folders (see the bottom).
set -euo pipefail
PY="$1"; D="$2"; OUT="$3"; WORKERS="${4:-32}"
HERE="$(cd "$(dirname "$0")" && pwd)"
# CoactDetect's tuned settings for design A. Until 2026-12-21 both cohorts read the senk/TTX file
# below; COACT_<COHORT> gives each cohort its own (the full route searches them per cohort), and
# ONLY=<cohort name> runs one cohort, so the two can run side by side.
COACT="$D/2026-12-16-explainer-route/candidates_existing_final_senk.json"
COACT_SENK="${COACT_SENK:-$COACT}"; COACT_APV="${COACT_APV:-$COACT}"
STREAMS=(fast slow combined)
CONDS=(none base part05)
# Extra arguments for both phases, e.g. RWS_EXTRA="--af --configs Af_own_rigid20 ..." (word-split).
read -r -a EXTRA <<< "${RWS_EXTRA:-}"

run() {  # name twins coact [exclude...]
  local name="$1" twins="$2" coact="$3"; shift 3
  if [ -n "${ONLY:-}" ] && [ "$ONLY" != "$name" ]; then return 0; fi
  local ex=()
  [ $# -gt 0 ] && ex=(--exclude "$@")
  local o="$OUT/$name"
  mkdir -p "$o"
  # A finished calibration is kept, and a stopped score resumes from its finished tasks.
  if [ ! -f "$o/calibration_fast+slow+combined.json" ]; then
    echo "[$(date -u +%FT%TZ)] $name calibrate"
    "$PY" "$HERE/rate_window_sweep.py" calibrate --twins "$twins" --out "$o" \
      --streams "${STREAMS[@]}" --workers "$WORKERS" --coact-settings "$coact" "${ex[@]}" "${EXTRA[@]}"
  fi
  echo "[$(date -u +%FT%TZ)] $name score"
  "$PY" "$HERE/rate_window_sweep.py" score --resume --twins "$twins" --out "$o" \
    --streams "${STREAMS[@]}" --workers "$WORKERS" --coact-settings "$coact" \
    --conds "${CONDS[@]}" --calibration "$o/calibration_fast+slow+combined.json" "${ex[@]}" "${EXTRA[@]}"
  echo "[$(date -u +%FT%TZ)] $name done"
}

# FINAL twins (2026-12-19): built from the final folders as they stand, so no recording is left out.
# RWS_TWINS=old reproduces the first runs (2026-12-18), which read twins built before the folders
# were final.
if [ "${RWS_TWINS:-final}" = old ]; then
  run senk-ttx_final "$D/2026-12-15-senk-ttx-final-stage2/twins/Cfloor" "$COACT_SENK" \
    20250731_151 20250806_174 20260629_314
  run apv-cnqx-then-gz_r5 "$D/2026-12-11-participation-options/Cfloor_by_thr/4x" "$COACT_APV"
else
  F="${RWS_FINAL_TWINS:-$D/2026-12-19-final-twins}"   # the merge-window rerun builds its own
  run senk-ttx_final_20261215 "$F/senk-ttx_final_20261215/twins/Cfloor" "$COACT_SENK"
  run apv-cnqx-then-gz_4x_final_20261219 "$F/apv-cnqx-then-gz_4x_final_20261219/twins/Cfloor" "$COACT_APV"
fi

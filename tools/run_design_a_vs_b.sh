#!/usr/bin/env bash
# Design A against design B on the treatment bench (ADR 2026-12-18-56bd): calibrate, then score,
# for every stream, on the senktide/TTX final twins and the APV+CNQX r5 twins.
#
#   bash tools/run_design_a_vs_b.sh <python> <darkroom/bugarach> <out> [workers]
#
# The senktide/TTX final export lost three ROIs on 2026-12-18 (interface2's F0-displacement drop);
# the twins predate that, so the twins of those three recordings are left out.
set -euo pipefail
PY="$1"; D="$2"; OUT="$3"; WORKERS="${4:-32}"
HERE="$(cd "$(dirname "$0")" && pwd)"
COACT="$D/2026-12-16-explainer-route/candidates_existing_final_senk.json"
STREAMS=(fast slow combined)
CONDS=(none base part05)
# Extra arguments for both phases, e.g. RWS_EXTRA="--af --configs Af_own_rigid20 ..." (word-split).
read -r -a EXTRA <<< "${RWS_EXTRA:-}"

run() {  # name twins [exclude...]
  local name="$1" twins="$2"; shift 2
  local ex=()
  [ $# -gt 0 ] && ex=(--exclude "$@")
  local o="$OUT/$name"
  mkdir -p "$o"
  # A finished calibration is kept, and a stopped score resumes from its finished tasks.
  if [ ! -f "$o/calibration_fast+slow+combined.json" ]; then
    echo "[$(date -u +%FT%TZ)] $name calibrate"
    "$PY" "$HERE/rate_window_sweep.py" calibrate --twins "$twins" --out "$o" \
      --streams "${STREAMS[@]}" --workers "$WORKERS" --coact-settings "$COACT" "${ex[@]}" "${EXTRA[@]}"
  fi
  echo "[$(date -u +%FT%TZ)] $name score"
  "$PY" "$HERE/rate_window_sweep.py" score --resume --twins "$twins" --out "$o" \
    --streams "${STREAMS[@]}" --workers "$WORKERS" --coact-settings "$COACT" \
    --conds "${CONDS[@]}" --calibration "$o/calibration_fast+slow+combined.json" "${ex[@]}" "${EXTRA[@]}"
  echo "[$(date -u +%FT%TZ)] $name done"
}

run senk-ttx_final "$D/2026-12-15-senk-ttx-final-stage2/twins/Cfloor" \
  20250731_151 20250806_174 20260629_314
run apv-cnqx-then-gz_r5 "$D/2026-12-11-participation-options/Cfloor_by_thr/4x"

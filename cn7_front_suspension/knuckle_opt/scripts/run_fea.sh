#!/bin/bash
# 사용: run_fea.sh <step|stl 경로> <hmax> <hmin> <work_dir> <job> [field] [nodes]   — 창 없는 PrePoMax 로 모델 구성·해석 후 강성 계산
set -e
KO="$(cd "$(dirname "$0")/.." && pwd -W)"
PPM="$LOCALAPPDATA/Programs/PrePoMax v3.0.0/PrePoMax.com"
GEO="$(cd "$(dirname "$1")" && pwd -W)/$(basename "$1")"
mkdir -p "$4"; WD="$(cd "$4" && pwd -W)"
"$PPM" -f "$GEO" -u MM_TON_S_C --script "$KO/scripts/ppm_knuckle_model.py" --scriptArgs "$2 $3 $5 $6 $7" -g No -x Yes -w "$WD" --report "$WD/$5_run.json" --timeout 3600 > "$WD/$5_ppm.log" 2>&1 || { echo "PrePoMax exit $?"; tail -20 "$WD/$5_ppm.log"; exit 1; }
python "$KO/scripts/parse_dat.py" "$WD" "$5"

#!/bin/bash
# 형상 품질 검사(보고서 3.2절):  geom_check.sh <이름> [기준 이름] [cast_fields.npz]
#   geom/pipe/<이름>.brep → geom/pipe/<이름>_quality.json (+ 테셀레이션 _qtess.stl)
#   기준 이름을 주면 기준의 _qtess.stl 과의 대칭 거리: _dist_<기준>.json(전체 면), _distcast_<기준>.json(가공면 0.5 mm 안 제외)
#   주조성(위상·두께)은 check_cast.py 결과(<이름>_castcheck.json)를 따로 쓴다.
set -eo pipefail
KO="$(cd "$(dirname "$0")/.." && pwd -W)"; cd "$KO"
PY="/c/_PYTHON/0_CK_Project/16. Topology Optimization/.venv/Scripts/python.exe"
FC="/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe"
N=$1
GQ_IN="$KO/geom/pipe/$N.brep" GQ_OUT="$KO/geom/pipe/${N}_quality.json" GQ_TESS="$KO/geom/pipe/${N}_qtess.stl" GQ_FIELDS="${3:+$KO/$3}" KN_KO="$KO" \
  "$FC" scripts/geom_quality.py 2>&1 | grep --line-buffered -E "^\[|Traceback|Error|rror"
test -s "geom/pipe/${N}_quality.json"
if [ -n "$2" ]; then
  "$PY" scripts/geom_dist.py "geom/pipe/${N}_qtess.stl" "geom/pipe/${2}_qtess.stl" "geom/pipe/${N}_dist_${2}.json" 200000 2>&1 | grep -v Warn
  "$PY" scripts/geom_dist.py "geom/pipe/${N}_qtess.stl" "geom/pipe/${2}_qtess.stl" "geom/pipe/${N}_distcast_${2}.json" 200000 0.5 2>&1 | grep -v Warn
fi

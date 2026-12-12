#!/bin/bash
# 주조 형상의 재구성과 주조성 실측만(해석 없이):  cast_geom.sh <이름> <run_dir> <offset_mm> <t_min> [out 이름=<이름>]
set -eo pipefail
KO="$(cd "$(dirname "$0")/.." && pwd -W)"; cd "$KO"
PY="/c/_PYTHON/0_CK_Project/16. Topology Optimization/.venv/Scripts/python.exe"
FC="/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe"
NAME=${5:-$1}
"$PY" scripts/make_shape.py "$2" "$3" "geom/pipe/${NAME}_raw.stl" 1.0 0.8 2>&1 | grep -v "CUDA\|warnings.warn\|RuntimeWarning\|center_mass"
"$PY" scripts/remesh_mmgs.py "geom/pipe/${NAME}_raw.stl" "geom/pipe/${NAME}_mmg.stl" 4.5 2.5 0.4 40 -nr 2>&1 | grep "faces\|실패"
KN_KO="$KO" KN_STL="$KO/geom/pipe/${NAME}_mmg.stl" KN_OUT="$KO/geom/pipe/$NAME" "$FC" scripts/make_cad.py 2>&1 | grep "body:\|machined:\|faces by\|Error\|Traceback"
"$PY" scripts/check_cast.py "geom/pipe/${NAME}_tess.stl" "geom/pipe/${NAME}_castcheck.json" "$4" 2>&1 | grep -v "warn\|Warn"

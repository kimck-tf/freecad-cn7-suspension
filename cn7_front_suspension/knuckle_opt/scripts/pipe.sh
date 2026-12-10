#!/bin/bash
# 형상 → 해석까지 한 번에:  pipe.sh <이름> <hmax> <make_shape 인자...>
#   예) pipe.sh base 4 base            pipe.sh opt_a 4 to/runs/h3_vf15 0.0 [sigma_h=0.35]
# 1) make_shape  음함수 형상(가공 여유 포함) STL        geom/pipe/<이름>_raw.stl
# 2) remesh_mmgs 고른 삼각형으로 재메싱                 geom/pipe/<이름>_mmg.stl
# 3) make_cad    FreeCAD 솔리드 + 공구 절삭              geom/pipe/<이름>.step / .brep
# 4) make_tets   gmsh 2차 사면체                         fea/pipe/<이름>/<이름>_mesh.inp
# 5) run_fea     PrePoMax 모델 구성 + CalculiX           fea/pipe/<이름>/<이름>_stiffness.json
set -eo pipefail
KO="$(cd "$(dirname "$0")/.." && pwd -W)"; cd "$KO"
PY="/c/_PYTHON/0_CK_Project/16. Topology Optimization/.venv/Scripts/python.exe"
FC="/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe"
NAME=$1; HMAX=$2; shift 2
mkdir -p geom/pipe "fea/pipe/$NAME"
rm -f "geom/pipe/${NAME}_raw.stl" "geom/pipe/${NAME}_mmg.stl" "geom/pipe/$NAME.brep" "geom/pipe/$NAME.step" "fea/pipe/$NAME/${NAME}_mesh.inp" "fea/pipe/$NAME/${NAME}_stiffness.json"   # 앞 단계가 실패했는데 옛 파일로 이어가지 않게
if [ "$1" = base ]; then "$PY" scripts/make_shape.py base "geom/pipe/${NAME}_raw.stl" 1.0; else "$PY" scripts/make_shape.py "$1" "$2" "geom/pipe/${NAME}_raw.stl" 1.0 "${3:-0.35}"; fi 2>&1 | grep -v "CUDA\|warnings.warn\|RuntimeWarning\|center_mass"
"$PY" scripts/remesh_mmgs.py "geom/pipe/${NAME}_raw.stl" "geom/pipe/${NAME}_mmg.stl" 4.5 2.5 0.4 40 -nr 2>&1 | grep "faces\|실패"
KN_KO="$KO" KN_STL="$KO/geom/pipe/${NAME}_mmg.stl" KN_OUT="$KO/geom/pipe/$NAME" "$FC" scripts/make_cad.py 2>&1 | grep "body:\|machined:\|faces by\|Error\|Traceback"
"$PY" scripts/make_tets.py "geom/pipe/$NAME.brep" "fea/pipe/$NAME/${NAME}_mesh.inp" "$HMAX" 1.0 | tail -3
bash scripts/run_fea.sh "fea/pipe/$NAME/${NAME}_mesh.inp" "$HMAX" 1 "fea/pipe/$NAME" "$NAME" "" nodes | tail -19

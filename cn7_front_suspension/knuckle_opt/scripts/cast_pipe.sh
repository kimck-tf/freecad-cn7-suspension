#!/bin/bash
# 주조 형상 한 판의 판정:  cast_pipe.sh <이름> <offset_mm> <t_min> [hmax=4] [noeval]   (noeval: 복셀 판정 eval01.json 이 이미 있을 때)
#   to/runs/<이름> (to_cast.py 결과) → 0/1 복셀 판정 → 그림 → 재구성·CalculiX(pipe.sh) → 주조성 실측(check_cast.py) → 강성비(/쌍둥이)
set -eo pipefail
KO="$(cd "$(dirname "$0")/.." && pwd -W)"; cd "$KO"
PY="/c/_PYTHON/0_CK_Project/16. Topology Optimization/.venv/Scripts/python.exe"
NAME=$1; OFF=$2; TMIN=$3; HMAX=${4:-4}
[ "$5" = noeval ] || "$PY" scripts/to_eval.py "to/runs/$NAME" cudss 2>&1 | grep "z =\|k/k0"
"$PY" scripts/cast_view.py "to/runs/$NAME" | tail -1
bash scripts/pipe.sh "$NAME" "$HMAX" "to/runs/$NAME" "$OFF" 0.8
"$PY" scripts/check_cast.py "geom/pipe/${NAME}_tess.stl" "geom/pipe/${NAME}_castcheck.json" "$TMIN" 2>&1 | grep -v "warn\|Warn"
python - "$NAME" <<'EOF'
import json, sys
n = sys.argv[1]
a = json.load(open('fea/pipe/base/base_stiffness.json', encoding='utf-8'))['cases']
b = json.load(open('fea/pipe/%s/%s_stiffness.json' % (n, n), encoding='utf-8'))['cases']
v = json.load(open('to/runs/%s/eval01.json' % n, encoding='utf-8'))['k_ratio']
c = json.load(open('geom/pipe/%s_cad.json' % n, encoding='utf-8'))
r = {k: b[k]['k'] / a[k]['k'] for k in a}
tr = [k for k in r if k in v]
print('mass %.3f kg (V %.0f mm3)   min translational k ratio %.3f (%s)' % (c['mass_kg'], c['volume'], min(r[k] for k in tr), min(tr, key=r.get)))
print('  k/twin : ' + '  '.join('%s %.3f' % (k, r[k]) for k in r))
print('  voxel/CalculiX : ' + '  '.join('%s %.3f' % (k, v[k] / r[k]) for k in tr))
EOF

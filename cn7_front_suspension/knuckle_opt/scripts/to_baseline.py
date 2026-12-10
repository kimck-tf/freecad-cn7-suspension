# -*- coding: utf-8 -*-
"""현재 너클의 복셀 강성 c0 계산 → 케이스 가중치 w = 1/c0 를 cases.csv 에 쓴다 (TO 가상환경 python).

  설계 요소 중 현재 너클 안쪽만 1, 나머지 0 인 밀도장을 같은 격자에서 풀어 케이스별 compliance c0 를 낸다.
  가중 min-max 의 목적값 max(w·c) 가 곧 "가장 많이 저하된 입력점의 c/c0" 가 된다(1 이하면 전 입력점 강성 유지).
사용: python to_baseline.py [h] [backend=auto] [이름] [drop]
  이름을 주면 가중치를 to/cases.csv 대신 to/<이름>/cases.csv(+ problem.yaml)에 쓴다 — 다른 격자의 기록을 덮지 않는다.
  drop 을 주면 void 요소를 풀이에서 뺀다(TO 의 --drop-void 와 같은 요소 집합).
"""
import csv
import json
import os
import sys

import numpy as np

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TO = os.path.join(KO, 'to')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import to_run  # noqa: E402,F401  (TO 소스 경로 추가 + STL 내부 판정 교체)
from problem import load_problem        # noqa: E402
from analysis import analyze_static     # noqa: E402
from geometry import _load_body         # noqa: E402

h = float(sys.argv[1]) if len(sys.argv) > 1 else None
backend = sys.argv[2] if len(sys.argv) > 2 else 'auto'
name = sys.argv[3] if len(sys.argv) > 3 else None
drop = len(sys.argv) > 4 and sys.argv[4] == 'drop'
PENAL = 3.0

# 가중치를 1 로 되돌린 뒤 푼다(이전 실행의 가중치가 남아 있어도 c0 는 같지만, 파일을 한 상태로 둔다)
rows = list(csv.reader(open(os.path.join(TO, 'cases.csv'), encoding='utf-8')))
res = load_problem(os.path.join(TO, 'problem.yaml')).resolve(h=h)
g = res.grid
mask = res.mask.ravel()
print('grid', g.tuple, 'h', g.h, 'origin', g.origin, 'nele', g.nele, 'ndof', g.ndof)
print('mask: design %d  solid %d  void %d' % ((mask == 1).sum(), (mask == 2).sum(), (mask == 0).sum()))
kn = _load_body(os.path.join(KO, 'geom', 'knuckle_base.stl'))
inK = to_run._contains(kn, g.element_centers())
x0 = np.where(mask == 2, 1.0, np.where((mask == 1) & inK, 1.0, 0.0))
vox = g.h ** 3
V0 = x0.sum() * vox
print('voxel knuckle volume %.0f mm3 (CAD 666337, %+.2f %%)  | knuckle voxels outside design mask: %d'
      % (V0, 100 * (V0 / 666337.0 - 1), int((inK & (mask == 0)).sum())))
# 하중이 걸리는 절점이 현재 형상의 요소에 붙어 있는지 확인(떠 있으면 c0 가 무의미해진다)
nelx, nely, nelz = g.tuple
kk, ii, jj = np.meshgrid(np.arange(nelz), np.arange(nelx), np.arange(nely), indexing='ij')
en = (kk * (nelx + 1) * (nely + 1) + ii * (nely + 1) + jj).ravel()[:, None] + np.array([0, 1, nely + 1, nely + 2])
en = np.concatenate([en, en + (nelx + 1) * (nely + 1)], axis=1)
on_solid = np.zeros(g.ndof // 3, bool)
on_solid[en[x0 > 0.5].ravel()] = True
loaded = np.abs(res.F_norm).reshape(-1, 3, res.ncase).sum(axis=(1, 2)) > 0
print('loaded nodes %d, not on current-knuckle elements: %d' % (loaded.sum(), (loaded & ~on_solid).sum()))
if (loaded & ~on_solid).any():
    # 떠 있는 하중 절점은 Emin 요소에만 붙어 그 입력점의 c0 를 수억 배로 만든다(h=2.5 의 LBJ 2개, h=4 의 TRE).
    # 그 절점에 닿는 설계 요소를 채워 현재 너클에 잇는다 — 복셀화가 부착 원통 가장자리에서 만든 틈을 메우는 것이다.
    add = (loaded & ~on_solid)[en].any(axis=1) & (mask == 1) & (x0 < 0.5)
    x0[add] = 1.0
    print('   -> filled %d design elements touching those nodes (+%.0f mm3)' % (add.sum(), add.sum() * vox))
rep = analyze_static(res, x=x0, backend=backend, penal=PENAL, drop_void=drop)
c0 = {}
for c in rep.cases:
    c0[c.name] = float(c.compliance_real)
    print('  %-9s c0 = %.5e N·mm   k = F²/c = %.4e N/mm   %s' % (c.name, c.compliance_real, 1000.0 ** 2 / c.compliance_real, c.verdict))

hdr = [s.strip().lower() for s in rows[0]]
iw, ic = hdr.index('weight'), hdr.index('case')
cmax = max(c0.values())
for r in rows[1:]:
    r[iw] = repr(cmax / c0[r[ic]])           # w ∝ 1/c0, 가장 큰 c0 케이스가 1 (크기만 맞춘다)
OUT = TO if name is None else os.path.join(TO, name)
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'cases.csv'), 'w', newline='', encoding='utf-8') as fh:
    csv.writer(fh).writerows(rows)
if name is not None:
    y = open(os.path.join(TO, 'problem.yaml'), encoding='utf-8').read()
    y = y.replace('design: design_space.stl', 'design: ../design_space.stl').replace('nondesign: [nondesign.stl]', 'nondesign: [../nondesign.stl]')
    assert '../design_space.stl' in y and '../nondesign.stl' in y
    open(os.path.join(OUT, 'problem.yaml'), 'w', encoding='utf-8', newline='\n').write(y)
out = dict(h=g.h, grid=list(g.tuple), origin=list(g.origin), n_design=int((mask == 1).sum()), n_solid=int((mask == 2).sum()),
           V_knuckle_voxel=float(V0), V_nondesign_voxel=float((mask == 2).sum() * vox), V_design_space_voxel=float((mask != 0).sum() * vox),
           volfrac_baseline=float(((mask == 1) & inK).sum() / (mask == 1).sum()), c0=c0, w_scale=cmax,
           k_voxel={k: 1.0e6 / v for k, v in c0.items()})
json.dump(out, open(os.path.join(TO, 'c0_h%g.json' % g.h), 'w', encoding='utf-8'), indent=1)
np.save(os.path.join(TO, 'x0_h%g.npy' % g.h), x0.reshape(g.shape))
print('baseline volfrac (design elements inside current knuckle) = %.4f' % out['volfrac_baseline'])

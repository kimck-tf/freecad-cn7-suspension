# -*- coding: utf-8 -*-
"""위상최적화 결과 판정 (TO 가상환경 python): 밀도장을 0/1 로 잘라 같은 격자에서 다시 풀고 입력점별 c/c0 를 낸다.

  루프가 보고한 값은 회색 밀도 기준이라 판정에 쓰지 않는다. 0.5 에서 자른 0/1 설계를 다시 풀어
  z = max(c/c0) (1 이하면 모든 입력점 강성이 현재 너클 복셀 모델 이상) 와 체적을 낸다.
사용: python to_eval.py <run_dir> [backend=auto]
"""
import json
import os
import sys

import numpy as np

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TO = os.path.join(KO, 'to')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import to_run  # noqa: E402,F401
from problem import load_problem        # noqa: E402
from analysis import analyze_static     # noqa: E402

run = sys.argv[1]
backend = sys.argv[2] if len(sys.argv) > 2 else 'auto'
RHO = 7.1e-9
rec = json.load(open(os.path.join(run, 'sp2_result.json'), encoding='utf-8'))
h = rec['h']
c0 = json.load(open(os.path.join(TO, 'c0_h%g.json' % h), encoding='utf-8'))
res = load_problem(os.path.join(TO, 'problem.yaml')).resolve(h=h)
mask = res.mask.ravel()
x = np.load(os.path.join(run, 'xPhys_minmax.npy')).ravel()
xb = np.where(mask == 2, 1.0, np.where((mask == 1) & (x > 0.5), 1.0, 0.0))
gray = float(((x > 0.1) & (x < 0.9) & (mask == 1)).sum() / max(1, (mask == 1).sum()))
V = xb.sum() * h ** 3
g = res.grid                                                     # 하중 절점이 0/1 설계의 요소에 붙어 있어야 판정이 뜻이 있다
nelx, nely, nelz = g.tuple
kk, ii, jj = np.meshgrid(np.arange(nelz), np.arange(nelx), np.arange(nely), indexing='ij')
en = (kk * (nelx + 1) * (nely + 1) + ii * (nely + 1) + jj).ravel()[:, None] + np.array([0, 1, nely + 1, nely + 2])
en = np.concatenate([en, en + (nelx + 1) * (nely + 1)], axis=1)
on = np.zeros(g.ndof // 3, bool)
on[en[xb > 0.5].ravel()] = True
loaded = np.abs(res.F_norm).reshape(-1, 3, res.ncase).sum(axis=(1, 2)) > 0
if (loaded & ~on).any():
    raise SystemExit('하중 절점 %d개가 0/1 설계의 요소에 붙어 있지 않다 — 부착 선택자를 비설계 안쪽으로 줄일 것' % (loaded & ~on).sum())
rep = analyze_static(res, x=xb, backend=backend, penal=3.0, drop_void=bool(rec.get('drop_void')))
ratio = {c.name: float(c.compliance_real) / c0['c0'][c.name] for c in rep.cases}
z = max(ratio.values())
out = dict(run=run, h=h, volfrac=rec['volfrac'], volfrac_01=float(xb[mask == 1].mean()), gray_fraction=gray, V_voxel=float(V),
           V_ratio_to_baseline=float(V / c0['V_knuckle_voxel']), mass_est_kg=float(V * RHO * 1e3), z=z,
           worst=max(ratio, key=ratio.get), c_over_c0=ratio, k_ratio={k: 1.0 / v for k, v in ratio.items()})
json.dump(out, open(os.path.join(run, 'eval01.json'), 'w', encoding='utf-8'), indent=1)
np.save(os.path.join(run, 'x01.npy'), xb.reshape(res.grid.shape))
print('h %g  volfrac %.3f (0/1 %.3f, gray %.1f %%)  V %.0f mm3 = %.3f x baseline  ->  z = max c/c0 = %.4f (%s)'
      % (h, rec['volfrac'], out['volfrac_01'], 100 * gray, V, out['V_ratio_to_baseline'], z, out['worst']))
print('   k/k0: ' + '  '.join('%s %.3f' % (k, 1.0 / v) for k, v in ratio.items()))

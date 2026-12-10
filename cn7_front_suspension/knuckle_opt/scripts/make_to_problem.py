# -*- coding: utf-8 -*-
"""위상최적화 문제 파일 생성: to/problem.yaml · to/cases.csv · to/knuckle_to.yaml (TO 가상환경 python).

좌표는 차량 좌표(LH). 휠 축이 y 축에서 0.5° 이내라 허브 구속·러그 부착은 y 축 원통, 테이퍼 보스는 z 축 원통,
스트럿 볼트 구멍은 x 축 원통 선택자로 잡는다. 선택자는 격자 허용차(0.5 h)를 더해도 비설계 영역 안쪽에 들도록
반지름과 길이를 줄인다 — 하중 절점이 설계 복셀에만 붙으면 0/1 로 자른 설계에서 허공에 뜬다(h5_vf30 에서 확인).
케이스 가중치는 처음엔 1 이고 `to_baseline.py` 가 1/c0 로 바꾼다.
사용: python make_to_problem.py [h=5]
"""
import csv
import json
import os
import sys

import numpy as np
import yaml

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TO = os.path.join(KO, 'to')
H = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
FORCE = 1000.0
M = 0.5 * H + 0.5                                  # 부착 선택자 길이를 양 끝에서 줄이는 양
pts = json.load(open(os.path.join(KO, 'points.json'), encoding='utf-8'))


def f3(v):
    return [round(float(x), 3) for x in v]


def cyl(center, axis, r, a, b, dof=None):
    d = {'type': 'cylinder', 'center': f3(center), 'axis': axis, 'r': float(r), 'length': [round(float(min(a, b)), 3), round(float(max(a, b)), 3)]}
    if dof:
        d['dof'] = dof
    return d


hub, st, lbj, tre, cal = pts['hub'], pts['strut'], pts['lbj'], pts['tre'], pts['cal']
supports = []
for i, b in enumerate(hub['bolts'], 1):
    c0, c1 = np.asarray(b['c0']), np.asarray(b['c1'])
    supports.append({'id': 'HB%d' % i, **cyl((c0 + c1) / 2, 'y', 11.0, c0[1], c1[1], 'xyz')})
co = np.asarray(hub['c_out'])
supports.append({'id': 'HFACE', **cyl(co, 'y', hub['housing_r'], co[1] - 0.5, co[1] + 4.0, 'xyz')})

rps = []
for i, h in enumerate(st['holes'], 1):
    a0, a1, c = np.asarray(h['a0']), np.asarray(h['a1']), np.asarray(h['c'])
    lo_, hi_ = min(a0[0], a1[0]) + M, max(a0[0], a1[0]) - M
    rps.append({'id': 'S%d' % i, 'coord': f3(c), 'attach': cyl(c, 'x', 11.5, lo_, hi_), 'weights': 'uniform'})
for name, d, r in (('LBJ', lbj, 10.0), ('TRE', tre, 11.0)):
    b0, b1 = np.asarray(d['boss0']), np.asarray(d['boss1'])
    rps.append({'id': name, 'coord': f3(d['rp']), 'attach': cyl((b0 + b1) / 2, 'z', r, b0[2] + M, b1[2] - M), 'weights': 'uniform'})
for name, lug in zip(('CAL_U', 'CAL_L'), cal['lugs']):
    c0, c1, c = np.asarray(lug['c0']), np.asarray(lug['c1']), np.asarray(lug['rp'])
    lo_, hi_ = min(c0[1], c1[1]) + M, max(c0[1], c1[1]) - M
    rps.append({'id': name, 'coord': f3(c), 'attach': cyl(c, 'y', 11.0, lo_, hi_), 'weights': 'uniform'})

problem = {
    'name': 'cn7_knuckle_lh',
    'units': {'length': 'mm', 'force': 'N', 'moment': 'N.mm', 'stress': 'MPa', 'mass': 'tonne', 'time': 's'},
    'grid': {'h': H, 'origin': 'auto', 'margin': 1},
    'geometry': {'design': 'design_space.stl', 'nondesign': ['nondesign.stl'], 'keepout': []},
    'material': {'E': 169000.0, 'nu': 0.275, 'rho': 7.1e-9},
    'supports': supports,
    'reference_points': rps,
    'loads': 'cases.csv',
    'constraints': {},
}
with open(os.path.join(TO, 'problem.yaml'), 'w', encoding='utf-8') as fh:
    yaml.safe_dump(problem, fh, sort_keys=False, allow_unicode=True, default_flow_style=None)

rows = []
for p in ('STRUT', 'LBJ', 'TRE', 'CAL_U', 'CAL_L'):
    for i, d in enumerate('XYZ'):
        F = [0.0, 0.0, 0.0]
        F[i] = FORCE
        if p == 'STRUT':                         # 클램프 중심 하중 = 두 볼트 구멍에 반씩
            rows += [('%s_%s' % (p, d), 'S1', [v / 2 for v in F]), ('%s_%s' % (p, d), 'S2', [v / 2 for v in F])]
        else:
            rows.append(('%s_%s' % (p, d), p, F))
with open(os.path.join(TO, 'cases.csv'), 'w', newline='', encoding='utf-8') as fh:
    wr = csv.writer(fh)
    wr.writerow(['case', 'ref_point', 'Fx', 'Fy', 'Fz', 'Mx', 'My', 'Mz', 'weight', 'group'])
    for name, rp, F in rows:
        wr.writerow([name, rp, *F, 0.0, 0.0, 0.0, 1.0, 'extreme'])

cfg = {
    'KNUCKLE': {
        'material': problem['material'],
        'targets': {'volfrac': 0.30},
        'run': {'h': H, 'rmin': 1.6, 'penal': 3.0, 'move': 0.2, 'max_iter': 100, 'tol': 0.01, 'pnorm': 8.0, 'backend': 'cudss',
                'projection': {'eta': 0.5, 'beta0': 1.0, 'beta_max': 16.0, 'beta_factor': 2.0, 'stage_iter': 30, 'max_iter': 160}},
    }
}
with open(os.path.join(TO, 'knuckle_to.yaml'), 'w', encoding='utf-8') as fh:
    yaml.safe_dump(cfg, fh, sort_keys=False, allow_unicode=True, default_flow_style=None)
print('wrote problem.yaml (%d supports, %d ref points), cases.csv (%d rows), knuckle_to.yaml  h=%.1f' % (len(supports), len(rps), len(rows), H))

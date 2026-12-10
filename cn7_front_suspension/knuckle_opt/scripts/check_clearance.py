# -*- coding: utf-8 -*-
"""최적 너클과 이웃 부품 사이 틈을 조향 37자세에서 확인 — 원본 너클과 나란히 (TO 가상환경 python).

  너클 표면 점(변 2 mm 이하로 세분)을 각 자세의 이웃 부품 좌표로 옮겨 이웃의 부호거리를 본다.
  틈 = 표면 점 중 가장 깊이 들어간 값의 부호를 바꾼 것(음수 = 파고듦). 너클에 조립되는 부품(베어링·스터드·캐리어 등)은
  원본도 맞닿아 있으므로 "원본보다 나빠졌는가"로 판정한다.
사용: python check_clearance.py <shape.stl> [out.json]
"""
import json
import os
import sys

import numpy as np
import trimesh
from pysdf import SDF

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(KO))
import cn7_kinematics as K  # noqa: E402

NPOSE, C, TOL = 37, 5.0, 0.5


def surf_points(path):
    m = trimesh.load(path, force='mesh')
    v, _ = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, 2.0)
    return np.asarray(v)


def rel_T(body, p):
    Tk = p['T']['Knuckle_LH']
    return Tk if body in ('Fixed', 'LCA_LH') else np.linalg.inv(p['T'][body]) @ Tk


shape = sys.argv[1]
P = {'opt': surf_points(shape), 'base': surf_points(os.path.join(KO, 'geom', 'knuckle_base.stl'))}
man = json.load(open(os.path.join(KO, 'geom', 'neighbors', 'manifest.json'), encoding='utf-8'))
poses = [K.pose(float(sw)) for sw in np.linspace(-K.SW_LOCK_DEG, K.SW_LOCK_DEG, NPOSE)]
res, worse = {}, []
print('%-24s %-11s %10s %10s' % ('neighbor', 'body', 'base [mm]', 'opt [mm]'))
for name, info in man.items():
    m = trimesh.load(os.path.join(KO, 'geom', 'neighbors', name + '.stl'), force='mesh')
    v, f = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, 2.0)
    sdf = SDF(v, f)
    b0, b1 = m.bounds[0] - 3 * C, m.bounds[1] + 3 * C
    Ts = [np.eye(4)] if info['body'] == 'Knuckle_LH' else [rel_T(info['body'], p) for p in poses]
    gap = {}
    for key, pts in P.items():
        g = 3 * C                                             # 이보다 먼 것은 "15 이상"으로만 적는다
        for T in Ts:
            Q = pts @ T[:3, :3].T + T[:3, 3]
            sel = np.all((Q >= b0) & (Q <= b1), axis=1)
            if sel.any():
                g = min(g, float(-sdf(Q[sel]).max()))
        gap[key] = g
    res[name] = dict(body=info['body'], poses=len(Ts), **gap)
    flag = ''
    if gap['opt'] < min(gap['base'], C) - TOL:
        flag = '  <-- 원본보다 좁다'
        worse.append(name)
    print('%-24s %-11s %10.2f %10.2f%s' % (name, info['body'], gap['base'], gap['opt'], flag))
print('원본보다 좁아진 이웃(허용 %.1f mm, 기준 틈 %.0f mm): %s' % (TOL, C, worse or '없음'))
if len(sys.argv) > 2:
    json.dump(dict(shape=shape, n_pose=NPOSE, clearance=res, worse=worse), open(sys.argv[2], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

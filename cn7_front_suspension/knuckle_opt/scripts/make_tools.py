# -*- coding: utf-8 -*-
"""가공(절삭) 공구 목록 tools.json 생성 — 체결부의 기능면을 원본 치수로 되살리는 정확한 원통·원뿔·상자.

  음함수 재구성(make_shape.py)은 이 공구 근처에 가공 여유(0.5 mm)를 남기고, FreeCAD(make_cad.py)가 같은 공구로
  잘라 내 구멍 벽·장착면·클램프 면이 해석적 면으로 나온다(주조 후 기계가공과 같은 순서).
  형식: {name, type: cyl, a0, a1, r0, r1}  (원뿔대는 r0 != r1),  {name, type: box, c, ex, ey, ez, half}
사용: python make_tools.py
"""
import json
import os

import numpy as np

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pts = json.load(open(os.path.join(KO, 'points.json'), encoding='utf-8'))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def cyl(name, a0, a1, r0, r1=None):
    return dict(name=name, type='cyl', a0=[float(v) for v in a0], a1=[float(v) for v in a1], r0=float(r0), r1=float(r0 if r1 is None else r1))


hub, st, lbj, tre, cal, ab = pts['hub'], pts['strut'], pts['lbj'], pts['tre'], pts['cal'], pts['abs']
N = unit(hub['axis'])
c_in, c_out = np.asarray(hub['c_in']), np.asarray(hub['c_out'])
T = [cyl('bore', c_in - N * 60, c_out + N * 60, hub['bore_r']),
     cyl('hub_face', c_out, c_out + N * 30, 75.0)]                     # 베어링 플랜지가 앉는 바깥쪽 장착면
for i, b in enumerate(hub['bolts'], 1):
    c0, c1 = np.asarray(b['c0']), np.asarray(b['c1'])
    T.append(cyl('hub_bolt%d' % i, c0 - N * 40, c1 + N * 40, b['r_hole']))
sx, ez = unit(st['axis']), unit(st['strut_axis'])
ey = np.cross(ez, sx)
for i, h in enumerate(st['holes'], 1):
    T.append(cyl('strut_bolt%d' % i, np.asarray(h['c']) - sx * 60, np.asarray(h['c']) + sx * 60, h['r']))
for sgn, nm in ((1, 'p'), (-1, 'm')):                                  # 스트럿 브래킷이 물리는 귀의 양쪽 면(x = ±18)
    T.append(dict(name='ear_face_' + nm, type='box', c=[float(v) for v in (np.asarray(st['rp']) + sx * sgn * 30.0)],
                  ex=sx.tolist(), ey=ey.tolist(), ez=ez.tolist(), half=[12.0, 21.0, 46.0]))
kk = unit(lbj['axis'])
b0, b1 = np.asarray(lbj['boss0']), np.asarray(lbj['boss1'])
T += [cyl('lbj_taper', b0, b1, lbj['r0'], lbj['r1']), cyl('lbj_seat', b0 - kk * 40, b0, 26.0)]
tz = unit(tre['axis'])
b0, b1 = np.asarray(tre['boss0']), np.asarray(tre['boss1'])
T += [cyl('tre_taper', b0, b1, tre['r0'], tre['r1']), cyl('tre_seat_dn', b0 - tz * 35, b0, 20.0), cyl('tre_seat_up', b1, b1 + tz * 45, 17.0)]
for nm, lug in zip(('u', 'l'), cal['lugs']):
    c0, c1 = np.asarray(lug['c0']), np.asarray(lug['c1'])
    u = unit(c1 - c0)
    T += [cyl('lug_%s_face0' % nm, c0 - u * 60, c0, 15.0), cyl('lug_%s_face1' % nm, c1, c1 + u * 60, 15.0)]
an = unit(np.asarray(ab['c1']) - np.asarray(ab['c0']))
T.append(cyl('abs_face', ab['c1'], np.asarray(ab['c1']) + an * 40, 12.0))
json.dump(T, open(os.path.join(KO, 'tools.json'), 'w', encoding='utf-8'), indent=1)
print('tools.json: %d tools' % len(T))

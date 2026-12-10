# -*- coding: utf-8 -*-
"""재메싱한 STL → FreeCAD 솔리드 → 가공 공구로 절삭 → STEP/BREP + 해석용 STL  (freecadcmd 로 실행).

  환경변수 KN_STL(입력 STL), KN_OUT(출력 경로, 확장자 없이). 공구는 knuckle_opt/tools.json.
  면 처리된 주물 몸통에서 (공구 − 원본 너클)을 빼면 공구 범위 안의 면이 원본 너클의 면 그대로가 된다(구멍 벽·장착면·클램프 면).
"""
import json
import os
import time

import FreeCAD
import Mesh
import Part

V = FreeCAD.Vector
KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if '__file__' in globals() else os.environ['KN_KO']
src, out = os.environ['KN_STL'], os.environ['KN_OUT']
RHO = 7.1e-9
t0 = time.time()


def tool_shape(t):
    if t['type'] == 'cyl':
        a0, a1 = V(*t['a0']), V(*t['a1'])
        d = a1 - a0
        if abs(t['r0'] - t['r1']) < 1e-9:
            return Part.makeCylinder(t['r0'], d.Length, a0, d)
        return Part.makeCone(t['r0'], t['r1'], d.Length, a0, d)
    hx, hy, hz = t['half']
    b = Part.makeBox(2 * hx, 2 * hy, 2 * hz, V(-hx, -hy, -hz))
    ex, ey, ez, c = V(*t['ex']), V(*t['ey']), V(*t['ez']), V(*t['c'])
    b.Placement = FreeCAD.Placement(FreeCAD.Matrix(ex.x, ey.x, ez.x, c.x, ex.y, ey.y, ez.y, c.y, ex.z, ey.z, ez.z, c.z, 0, 0, 0, 1))
    return b


tools = json.load(open(os.path.join(KO, 'tools.json'), encoding='utf-8'))
m = Mesh.Mesh(src)
sh = Part.Shape()
sh.makeShapeFromMesh(m.Topology, 0.01)
body = Part.makeSolid(sh.Shells[0])
print('body: facets %d  valid %s  V %.0f  (%.0f s)' % (m.CountFacets, body.isValid(), body.Volume, time.time() - t0))
K = Part.Shape()                                               # 원본 너클: 공구가 원본 살을 깎지 않게 공구에서 뺀다
K.read(os.path.join(KO, 'geom', 'knuckle_base.brep'))           # (목·웹이 보스 면보다 튀어나온 곳이 있다) → 공구 안에서는 원본 면이 그대로 남는다
cutter = Part.makeCompound([tool_shape(t).cut(K) for t in tools])
res = body.cut(cutter)
sol = max(res.Solids, key=lambda q: q.Volume)
print('machined: solids %d  valid %s  V %.0f  removed %.0f  faces %d  (%.0f s)'
      % (len(res.Solids), sol.isValid(), sol.Volume, body.Volume - sol.Volume, len(sol.Faces), time.time() - t0))
sol.exportStep(out + '.step')
sol.exportBrep(out + '.brep')
Mesh.Mesh(sol.tessellate(0.03)).write(out + '_tess.stl')          # 해석용 표면(이후 mmgs 재메싱 → gmsh 사면체)
kinds = {}
for f in sol.Faces:
    k = f.Surface.__class__.__name__
    kinds[k] = kinds.get(k, 0) + 1
info = dict(source=src, facets=m.CountFacets, valid=bool(sol.isValid()), volume=sol.Volume, mass_kg=sol.Volume * RHO * 1e3,
            removed_by_machining=body.Volume - sol.Volume, faces=len(sol.Faces), face_kinds=kinds, n_solids=len(res.Solids),
            bbox=[sol.BoundBox.XMin, sol.BoundBox.YMin, sol.BoundBox.ZMin, sol.BoundBox.XMax, sol.BoundBox.YMax, sol.BoundBox.ZMax])
json.dump(info, open(out + '_cad.json', 'w', encoding='utf-8'), indent=1)
print('faces by kind', kinds, ' mass %.3f kg  (%.0f s)' % (info['mass_kg'], time.time() - t0))

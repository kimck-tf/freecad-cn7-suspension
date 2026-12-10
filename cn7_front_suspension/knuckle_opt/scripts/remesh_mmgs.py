# -*- coding: utf-8 -*-
"""STL 을 PrePoMax 에 들어 있는 MMG 표면 재메셔(mmgs)로 고른 삼각형 메시로 다시 만든다 (TO 가상환경 python).

  등치면(marching cubes) STL 은 삼각형이 1 mm 로 잘고 모서리가 계단져 Netgen STL 메셔가 표면 메싱에서 포기한다.
  mmgs 는 형상 오차(hausd) 안에서 목표 크기의 등방 삼각형으로 바꾸고 모서리(각도 ar 이상)를 능선으로 보존한다.
사용: python remesh_mmgs.py <in.stl> <out.stl> [hmax=3.5] [hmin=1.0] [hausd=0.1] [ar=40] [mmgs 추가 옵션, 예: -nr]
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
import trimesh

MMGS = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'PrePoMax v3.0.0', 'Meshers', 'Mmg', 'mmgs.exe')
src, dst = sys.argv[1], sys.argv[2]
hmax, hmin, hausd, ar = [float(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((3, 3.5), (4, 1.0), (5, 0.1), (6, 40.0))]
m = trimesh.load(src, force='mesh')
tmp = tempfile.mkdtemp(prefix='mmgs_')
fin, fout = os.path.join(tmp, 'in.mesh'), os.path.join(tmp, 'out.mesh')
with open(fin, 'w') as fh:
    fh.write('MeshVersionFormatted 2\nDimension 3\nVertices\n%d\n' % len(m.vertices))
    np.savetxt(fh, np.c_[m.vertices, np.zeros(len(m.vertices), int)], fmt='%.9g %.9g %.9g %d')
    fh.write('Triangles\n%d\n' % len(m.faces))
    np.savetxt(fh, np.c_[m.faces + 1, np.ones(len(m.faces), int)], fmt='%d')
    fh.write('End\n')
r = subprocess.run([MMGS, fin, '-out', fout, '-hmax', str(hmax), '-hmin', str(hmin), '-hausd', str(hausd), '-ar', str(ar), '-hgrad', '1.3', '-v', '1'] + sys.argv[7:],
                   capture_output=True, text=True)
print(r.stdout[-1500:])
if r.returncode != 0 or not os.path.exists(fout):
    raise SystemExit('mmgs 실패: %s' % r.stderr[-500:])
V, T, mode = [], [], None
with open(fout) as fh:
    it = iter(fh.read().split('\n'))
    for ln in it:
        s = ln.strip()
        if s in ('Vertices', 'Triangles'):
            n = int(next(it).split()[0])
            rows = [next(it).split() for _ in range(n)]
            if s == 'Vertices':
                V = np.array([[float(q) for q in r_[:3]] for r_ in rows])
            else:
                T = np.array([[int(q) for q in r_[:3]] for r_ in rows]) - 1
out = trimesh.Trimesh(V, T, process=True)
out.export(dst)
e = np.linalg.norm(out.vertices[out.edges_unique[:, 0]] - out.vertices[out.edges_unique[:, 1]], axis=1)
a = out.face_angles.min(axis=1) * 180 / np.pi
print('%s: faces %d -> %d  V %.0f -> %.0f  watertight %s  edge min/median/max %.2f/%.2f/%.2f  min angle <10deg: %d'
      % (os.path.basename(dst), len(m.faces), len(out.faces), m.volume, out.volume, out.is_watertight, e.min(), np.median(e), e.max(), (a < 10).sum()))

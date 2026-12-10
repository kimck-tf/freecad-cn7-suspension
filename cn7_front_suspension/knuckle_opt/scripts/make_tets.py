# -*- coding: utf-8 -*-
"""솔리드(BREP/STEP) 또는 닫힌 표면 메시(STL) → 2차 사면체(C3D10) 메시 .inp — FreeCAD 에 들어 있는 gmsh 로 만든다.

  PrePoMax 는 면이 수만 개인 솔리드를 가져오는 데 20분 넘게 걸리고, STL 메싱(Netgen·Gmsh)은 이 형상에서 실패한다
  (계획 문서 10절). 그래서 사면체 메시만 gmsh 로 만들고 모델 구성·경계조건·해석은 PrePoMax + CalculiX 로 한다.
  - BREP/STEP: 면마다 메싱한다(면 처리된 주물 면은 삼각형 하나씩, 가공면은 hmax 와 곡률로).
  - STL: 표면 삼각형을 그대로 쓰고 안쪽만 채운다.
사용: python make_tets.py <in.brep|in.step|in.stl> <out.inp> [hmax=4.0] [hmin=1.0]
"""
import os
import subprocess
import sys
import tempfile

GMSH = r'C:\Program Files\FreeCAD 1.1\bin\gmsh.exe'
src, dst = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
hmax = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
hmin = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
geo = os.path.join(tempfile.mkdtemp(prefix='gmsh_'), 'tets.geo')
L = ['Merge "%s";' % src.replace(os.sep, '/')]
if src.lower().endswith('.stl'):
    L += ['Surface Loop(1) = {1};', 'Volume(1) = {1};']
else:
    L += ['Mesh.MeshSizeMin = %g;' % hmin, 'Mesh.MeshSizeFromCurvature = 12;', 'Mesh.Algorithm = 6;']
L += ['Physical Volume("KNUCKLE") = {1};', 'Mesh.MeshSizeMax = %g;' % hmax, 'Mesh.MeshSizeExtendFromBoundary = 1;', 'Mesh.Algorithm3D = 1;',
      'Mesh.Optimize = 1;', 'Mesh.ElementOrder = 2;', 'Mesh.SecondOrderLinear = 1;', 'Mesh.SaveAll = 0;', 'Mesh.SaveGroupsOfNodes = 0;']
open(geo, 'w').write('\n'.join(L) + '\n')
r = subprocess.run([GMSH, geo, '-3', '-format', 'inp', '-o', dst, '-nt', '8'], capture_output=True, text=True)
log = (r.stdout + r.stderr).strip().split('\n')
print('\n'.join(t for t in log if 'Error' in t or 'nodes' in t or 'Wall' in t)[-1500:])
print('warnings: %d' % sum('Warning' in t for t in log))
if r.returncode != 0 or not os.path.exists(dst):
    raise SystemExit('gmsh 실패 (exit %d)' % r.returncode)

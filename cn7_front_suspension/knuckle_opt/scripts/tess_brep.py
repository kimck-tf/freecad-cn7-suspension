# -*- coding: utf-8 -*-
"""BREP/STEP → 고운 테셀레이션 STL (freecadcmd 로 실행). 환경변수 TB_IN, TB_OUT, [TB_DEFL=0.05 mm] [TB_ANG=8°].
원본 너클의 고운 STL(geom/knuckle_base_fine.stl — make_smooth_sdf.py 의 원본 거리장·렌더용)을 만든다."""
import math
import os

import MeshPart
import Part

s = Part.Shape()
s.read(os.environ['TB_IN'])
m = MeshPart.meshFromShape(Shape=s, LinearDeflection=float(os.environ.get('TB_DEFL', 0.05)),
                           AngularDeflection=math.radians(float(os.environ.get('TB_ANG', 8.0))), Relative=False)
m.write(os.environ['TB_OUT'])
print('%s: %d facets, volume %.0f mm3' % (os.environ['TB_OUT'], m.CountFacets, m.Volume))

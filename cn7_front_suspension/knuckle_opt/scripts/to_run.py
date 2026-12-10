# -*- coding: utf-8 -*-
"""TO 저장소(코어 동결)를 고치지 않고 그 스크립트를 실행하는 래퍼 — STL 내부 판정만 바꿔 끼운다.

  TO 코드의 `geometry._contains`(pysdf robust=False)는 이 문제의 STL 에서 표면에서 수십 mm 떨어진 복셀까지
  내부로 판정한다(h=5 에서 설계 공간 69개, 현재 너클 794개 — 보어 안쪽 포함). 광선 기반 판정(robust=True)으로
  바꾸되, 그 판정은 프로세스마다 표면 근처가 달라질 수 있어 결과를 to/_mask_cache 에 저장해 실행 간에 고정한다.

사용: python to_run.py <TO 스크립트 경로> [그 스크립트의 인자...]      (모듈로 import 하면 패치만 적용)
"""
import hashlib
import os
import runpy
import sys

import numpy as np

TO_ROOT = r'C:\_PYTHON\0_CK_Project\16. Topology Optimization'
TO_SRC = os.path.join(TO_ROOT, '사전연구_클로드채팅')
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'to', '_mask_cache')
sys.path.insert(0, TO_SRC)
import geometry  # noqa: E402


def _contains(mesh, pts):
    from pysdf import SDF
    v = np.ascontiguousarray(mesh.vertices, dtype=np.float32)
    f = np.ascontiguousarray(mesh.faces, dtype=np.uint32)
    p = np.ascontiguousarray(pts, dtype=np.float32)
    key = hashlib.md5(v.tobytes() + f.tobytes() + p.tobytes()).hexdigest()
    path = os.path.join(CACHE, key + '.npy')
    if os.path.exists(path):
        return np.load(path)
    inside = np.asarray(SDF(v, f).contains(p), dtype=bool)
    os.makedirs(CACHE, exist_ok=True)
    np.save(path, inside)
    return inside


geometry._contains = _contains

if __name__ == '__main__':
    script = sys.argv[1]
    sys.argv = sys.argv[1:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    runpy.run_path(script, run_name='__main__')

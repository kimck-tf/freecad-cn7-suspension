# -*- coding: utf-8 -*-
"""슬라이드용 너클 형상 렌더: 형상마다·방향마다 투명 배경 PNG 한 장 (TO 가상환경 python, 결과 파일은 읽기만)"""
import os
import sys

import matplotlib
import numpy as np
import trimesh
from PIL import Image

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

GEO = r'C:\_PYTHON\0_CK_Project\20. FreeCad_MCP\cn7_front_suspension\knuckle_opt\geom\pipe'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cap')
SHAPES = {'base': (0.62, 0.64, 0.68), 'h25w2_vf19': (0.37, 0.58, 0.86), 'c8_g': (0.93, 0.55, 0.36), 'c12_e': (0.30, 0.70, 0.62),
          'c8_g_sdf5_fe': (0.55, 0.45, 0.85)}
LATER = {'c8_g_sdf5_fe'}   # 12-14 에 더한 세 번째 결과(해석 솔리드): 기존 그림의 자르기 상자를 바꾸지 않게 상자 계산에서 뺀다
VIEWS = {'fo': (20, -60), 'ri': (20, 120)}
light = np.array([0.3, -0.5, 0.8])
light /= np.linalg.norm(light)
# 같은 축척: 기준 형상의 경계 상자를 모든 형상에 쓴다
b0 = trimesh.load(os.path.join(GEO, 'base_tess.stl'), force='mesh').bounds
c, s = b0.mean(axis=0), (b0[1] - b0[0]).max() / 2 * 0.92
for name, rgb in SHAPES.items():
    m = trimesh.load(os.path.join(GEO, name + '_tess.stl'), force='mesh')
    tri = m.triangles
    shade = 0.30 + 0.70 * np.abs(m.face_normals @ light)
    col = np.c_[np.outer(shade, rgb).clip(0, 1), np.ones(len(shade))]
    for vk, (el, az) in VIEWS.items():
        fig = plt.figure(figsize=(8, 8))
        ax = fig.add_axes([0, 0, 1, 1], projection='3d')
        ax.add_collection3d(Poly3DCollection(tri, facecolors=col, edgecolors='none'))
        ax.set_xlim(c[0] - s, c[0] + s); ax.set_ylim(c[1] - s, c[1] + s); ax.set_zlim(c[2] - s, c[2] + s)
        ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az); ax.set_axis_off()
        p = os.path.join(OUT, 'shape_%s_%s.png' % (name, vk))
        fig.savefig(p, dpi=150, transparent=True)
        plt.close(fig)
        print(p, flush=True)
# 같은 방향끼리 공통 여백으로 자른다
for vk in VIEWS:
    ims = {n: Image.open(os.path.join(OUT, 'shape_%s_%s.png' % (n, vk))) for n in SHAPES}
    boxes = [im.getbbox() for n, im in ims.items() if n not in LATER]   # LATER 는 이 상자에서 1~2 px 나가지만 10 px 여백 안이다
    box = (min(b[0] for b in boxes) - 10, min(b[1] for b in boxes) - 10, max(b[2] for b in boxes) + 10, max(b[3] for b in boxes) + 10)
    for n, im in ims.items():
        im.crop(box).save(os.path.join(OUT, 'shape_%s_%s.png' % (n, vk)))
    print(vk, box)

# -*- coding: utf-8 -*-
"""세 번째 결과 슬라이드용: ../shots_smooth 의 Blender 렌더(1200×1000)를 공통 여백으로 잘라 deck_img/smooth_*.png 로 둔다.
배경(회색)과 RGB 차이 합이 40 넘는 화소의(배경 잡음은 30 이하) 상자를 모든 렌더에 걸쳐 합치고 20 px 여백을 남긴다. TO 가상환경 python, 렌더는 읽기만."""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'shots_smooth')
NAMES = ['knuckle_base_fine_out', 'knuckle_base_fine_in', 'c8_g_tess_out', 'c8_g_tess_in',
         'c8_g_sdf5_out', 'c8_g_sdf5_in', 'c8_g_sc5_out']   # sc5 = 버린 첫 시도(HANDOFF 16절)
ims = {n: np.asarray(Image.open(os.path.join(SRC, 'r_%s.png' % n)).convert('RGB')) for n in NAMES}
bg = ims[NAMES[0]][2, 2].astype(int)
mask = np.any([np.abs(a.astype(int) - bg).sum(-1) > 40 for a in ims.values()], axis=0)
r, c = np.nonzero(mask)
pad = 20
box = (max(c.min() - pad, 0), max(r.min() - pad, 0), min(c.max() + pad + 1, mask.shape[1]), min(r.max() + pad + 1, mask.shape[0]))
for n, a in ims.items():
    Image.fromarray(a).crop(box).save(os.path.join(HERE, 'deck_img', 'smooth_%s.png' % n))
print('box', box)

# -*- coding: utf-8 -*-
"""위상최적화 결과 그림 (TO 가상환경 python): 현재 너클 대비 남긴 곳·뺀 곳·붙인 곳을 세 방향 투영과 단면으로 그린다.

사용: python to_view.py <run_dir>          →  <run_dir>/view.png
"""
import json
import os
import sys

import matplotlib
import numpy as np

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
run = sys.argv[1]
rec = json.load(open(os.path.join(run, 'sp2_result.json'), encoding='utf-8'))
h, o = rec['h'], np.array(rec['origin'])
x = np.load(os.path.join(run, 'x01.npy'))                       # (nelz, nelx, nely), j = 물리 −y
x0 = np.load(os.path.join(KO, 'to', 'x0_h%g.npy' % h))
x, x0 = x[:, :, ::-1] > 0.5, x0[:, :, ::-1] > 0.5                # → y 증가 방향
nz, nx, ny = x.shape
ext = {'x': (o[0], o[0] + nx * h), 'y': (o[1], o[1] + ny * h), 'z': (o[2], o[2] + nz * h)}
# 축 번호: 0=z, 1=x, 2=y.  (투영 축, 가로, 세로)
views = [(2, 'x', 'z', 'Y 방향에서 (차량 옆)'), (1, 'y', 'z', 'X 방향에서 (차량 앞뒤)'), (0, 'x', 'y', 'Z 방향에서 (위)')]
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False
fig, ax = plt.subplots(2, 3, figsize=(17, 11))
for j, (a, hu, hv, title) in enumerate(views):
    for row in range(2):
        if row == 0:                                             # 두께(투영 방향으로 쌓인 재료 길이)
            t1, t0 = x.sum(axis=a) * h, x0.sum(axis=a) * h
            img = t1 - t0
            if a == 0:
                img = img.T                                      # (x, y) → 세로 y
            im = ax[row, j].imshow(img, origin='lower', cmap='RdBu_r', vmin=-40, vmax=40,
                                   extent=ext[hu] + ext[hv], aspect='equal')
            ax[row, j].set_title(title + ' — 두께 변화 [mm] (빨강 = 붙임, 파랑 = 뺌)')
            fig.colorbar(im, ax=ax[row, j], shrink=0.7)
        else:                                                    # 최적 형상 실루엣 + 두께
            img = x.sum(axis=a) * h
            if a == 0:
                img = img.T
            im = ax[row, j].imshow(np.where(img > 0, img, np.nan), origin='lower', cmap='viridis',
                                   extent=ext[hu] + ext[hv], aspect='equal')
            out0 = x0.any(axis=a)
            if a == 0:
                out0 = out0.T
            ax[row, j].contour(out0, levels=[0.5], colors='r', linewidths=0.8, extent=ext[hu] + ext[hv])
            ax[row, j].set_title('최적 형상 두께 [mm], 빨간 선 = 현재 너클 윤곽')
            fig.colorbar(im, ax=ax[row, j], shrink=0.7)
        ax[row, j].set_xlabel(hu.upper())
        ax[row, j].set_ylabel(hv.upper())
ev = json.load(open(os.path.join(run, 'eval01.json'), encoding='utf-8'))
fig.suptitle('%s   h %g mm · 체적 %.3f × 현재 · z = max c/c0 = %.3f (%s)' % (os.path.basename(run), h, ev['V_ratio_to_baseline'], ev['z'], ev['worst']))
fig.tight_layout()
fig.savefig(os.path.join(run, 'view.png'), dpi=70)
print('added %.0f mm3, removed %.0f mm3' % ((x & ~x0).sum() * h ** 3, (~x & x0).sum() * h ** 3))

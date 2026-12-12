# -*- coding: utf-8 -*-
"""주조 형상 최적화 결과 그림 (TO 가상환경 python): 윤곽, Y 방향 두께, 중간면 위·아래 높이.

사용: python cast_view.py <run_dir>          →  <run_dir>/cast_view.png
"""
import os
import sys

import matplotlib
import numpy as np

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
run = sys.argv[1]
f = np.load(os.path.join(run, 'cast_fields.npz'))
h, o = float(f['h']), f['origin']
x0 = np.load(os.path.join(KO, 'to', 'x0_h%g.npy' % h))[:, :, ::-1] > 0.5       # (z, x, y 증가)
fp, top, bot, cl, cu = f['fp'], f['top'], f['bot'], f['cl'], f['cu']
nx, nz = fp.shape
ext = [o[0], o[0] + nx * h, o[2], o[2] + nz * h]
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False
fig, ax = plt.subplots(1, 4, figsize=(25, 6.8))
A = np.zeros((nx, nz))
A[x0.any(2).T] = 1
A[fp] += 2
A[f['K'] & fp] = 4
ax[0].imshow(A.T, origin='lower', extent=ext, cmap='tab10', vmin=0, vmax=9)
ax[0].set_title('윤곽: 1 원본만 · 2 새로 생긴 곳 · 3 둘 다 · 4 뼈대')
for a, v, t in ((ax[1], top - bot, 'Y 방향 두께 [mm]'), (ax[2], top - cu, '위쪽(+Y) 높이 [mm]'), (ax[3], cl - bot, '아래쪽(−Y) 높이 [mm]')):
    im = a.imshow(np.where(fp, v, np.nan).T, origin='lower', extent=ext, cmap='viridis')
    a.set_title(t)
    plt.colorbar(im, ax=a, shrink=0.75)
for a in ax:
    a.set_xlabel('X [mm]')
    a.set_ylabel('Z [mm]')
plt.tight_layout()
plt.savefig(os.path.join(run, 'cast_view.png'), dpi=60)
print('footprint cells %d (%.0f mm2), original %d' % (fp.sum(), fp.sum() * h * h, x0.any(2).sum()))

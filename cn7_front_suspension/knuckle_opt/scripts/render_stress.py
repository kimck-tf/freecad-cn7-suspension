# -*- coding: utf-8 -*-
"""von Mises 응력 분포 그림: 기준·최적 형상을 케이스마다 같은 색 눈금으로 나란히 (TO 가상환경 python).

  표면 삼각형(C3D10 겉면을 4등분)에 절점 응력 평균을 칠한다. 색 눈금 상한은 두 형상의 99.9 백분위 중 큰 값이고,
  통계에서 뺀 구역(구속·하중 절점 둘레 EXCL mm)은 회색으로 칠한다. .frd 에서 뽑은 값은 <job>_vm.npz 로 남겨 다시 쓴다.
사용: python render_stress.py <base_dir> <base_job> <opt_dir> <opt_job> <out.png> <case[,case..]> [elev,azim ...]
"""
import json
import os
import sys

import matplotlib
import numpy as np
from scipy.spatial import cKDTree

from stress_compare import EXCL, nsets, read_frd

matplotlib.use('Agg')
matplotlib.rcParams['font.family'] = 'Malgun Gothic'
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

CMAP = LinearSegmentedColormap.from_list('vm', ['#f3ece6', '#f0b68f', '#d9603f', '#8f1d2c', '#3d0a1c'])
NAME = {'STRUT': '스트럿 클램프', 'LBJ': '하부 볼조인트', 'TRE': '타이로드 엔드', 'CAL_U': '캘리퍼 러그(상)', 'CAL_L': '캘리퍼 러그(하)'}
FACES = ((0, 1, 2, 4, 5, 6), (0, 3, 1, 7, 8, 4), (1, 3, 2, 8, 9, 5), (2, 3, 0, 9, 7, 6))   # 꼭짓점 3 + 변 중간 절점 3


def load(d, job):
    """→ 좌표, 케이스 이름, von Mises[케이스, 절점], 제외 여부, 겉면 삼각형(절점 위치 번호)"""
    cache = os.path.join(d, job + '_vm.npz')
    cases = json.load(open(os.path.join(d, job + '_model.json'), encoding='utf-8'))['cases']
    if os.path.exists(cache):
        z = np.load(cache)
        return z['xyz'], cases, z['vm'], z['near'], z['tri']
    nid, xyz, vms = read_frd(os.path.join(d, job + '.frd'))
    pos = np.full(nid.max() + 1, -1)
    pos[nid] = np.arange(len(nid))
    ex = nsets(os.path.join(d, job + '.inp'))
    seed = pos[ex[ex <= nid.max()]]
    near = cKDTree(xyz[seed[seed >= 0]]).query(xyz, distance_upper_bound=EXCL)[0] <= EXCL
    el, on = [], False
    with open(os.path.join(d, job + '.inp'), encoding='utf-8', errors='replace') as fh:
        for ln in fh:
            if ln.startswith('*'):
                on = ln.lower().startswith('*element') and 'c3d10' in ln.lower()
            elif on:
                el.append([int(t) for t in ln.split(',')[1:11]])
    el = pos[np.array(el)]
    f = np.concatenate([el[:, c] for c in FACES])                      # 면마다 6절점
    key = np.sort(f[:, :3], axis=1)
    _, first, cnt = np.unique(key, axis=0, return_index=True, return_counts=True)
    f = f[first[cnt == 1]]                                             # 한 번만 나오는 면 = 겉면
    tri = np.concatenate([f[:, c] for c in ((0, 3, 5), (3, 1, 4), (5, 4, 2), (3, 4, 5))])
    vm = np.array(vms, dtype=np.float32)
    np.savez_compressed(cache, xyz=xyz, vm=vm, near=near, tri=tri)
    return xyz, cases, vm, near, tri


a = load(sys.argv[1], sys.argv[2])
b = load(sys.argv[3], sys.argv[4])
out, want = sys.argv[5], sys.argv[6].split(',')
views = [tuple(float(t) for t in v.split(',')) for v in sys.argv[7:]] or [(20, 60), (20, -120)]
c0 = (a[0].min(axis=0) + a[0].max(axis=0)) / 2
half = (a[0].max(axis=0) - a[0].min(axis=0)).max() / 2
ncol = 2 * len(views)
fig = plt.figure(figsize=(3.6 * ncol + 0.9, 3.7 * len(want)))
for r, case in enumerate(want):
    k = a[1].index(case)
    lab = '스트럿 모멘트 ' + case.split('_')[1] if '_R' in case else '%s %s' % (NAME[case.rsplit('_', 1)[0]], case[-1])
    top = max(np.percentile(m[2][k][~m[3] & np.isfinite(m[2][k])], 99.9) for m in (a, b))
    for j, (el, az) in enumerate(views):
        e, z = np.radians(el), np.radians(az)
        eye = np.array([np.cos(e) * np.cos(z), np.cos(e) * np.sin(z), np.sin(e)])
        for s, (m, name) in enumerate(((a, '기준'), (b, '채택'))):
            xyz, _, vm, near, tri = m
            p = xyz[tri]
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            n /= np.linalg.norm(n, axis=1)[:, None] + 1e-30
            vis = n @ eye > 0                                           # 뒤를 보는 면은 그리지 않는다
            col = CMAP(np.clip(vm[k][tri].mean(axis=1) / top, 0, 1))
            col[near[tri].any(axis=1), :3] = 0.72
            col[:, :3] *= (0.78 + 0.22 * np.abs(n @ eye))[:, None]
            ax = fig.add_subplot(len(want), ncol, r * ncol + 2 * j + s + 1, projection='3d')
            ax.add_collection3d(Poly3DCollection(p[vis], facecolors=col[vis], edgecolors='none', antialiased=False))
            ax.set_xlim(c0[0] - half, c0[0] + half); ax.set_ylim(c0[1] - half, c0[1] + half); ax.set_zlim(c0[2] - half, c0[2] + half)
            ax.set_box_aspect((1, 1, 1), zoom=1.45); ax.view_init(el, az); ax.set_axis_off()
            ax.set_title('%s · %s' % (lab, name), fontsize=14, y=1.0)
    cax = fig.add_axes([0.95, 1 - (r + 0.82) / len(want), 0.008, 0.62 / len(want)])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=plt.Normalize(0, top), cmap=CMAP), cax=cax)
    cb.set_label('von Mises [MPa]', fontsize=11); cb.ax.tick_params(labelsize=11)
fig.subplots_adjust(left=0, right=0.945, top=1 - 0.045 * 3 / len(want), bottom=0, wspace=0, hspace=0.06)
fig.savefig(out, dpi=110)
print(out)

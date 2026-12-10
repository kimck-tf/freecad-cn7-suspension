# -*- coding: utf-8 -*-
"""STL 음영 렌더(4방향) — python render_stl.py <a.stl> [b.stl ...] <out.png>   (TO 가상환경 python)"""
import os
import sys

import matplotlib
import numpy as np
import trimesh

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

files, out = sys.argv[1:-1], sys.argv[-1]
views = [(20, -60, 'front-outboard'), (20, 60, 'rear-outboard'), (20, 120, 'rear-inboard'), (20, -120, 'front-inboard')]
fig = plt.figure(figsize=(5 * len(views), 5.2 * len(files)))
light = np.array([0.3, -0.5, 0.8])
light /= np.linalg.norm(light)
for r, f in enumerate(files):
    m = trimesh.load(f, force='mesh')
    tri = m.triangles
    shade = 0.35 + 0.65 * np.abs(m.face_normals @ light)
    col = np.c_[shade * 0.75, shade * 0.78, shade * 0.85, np.ones(len(shade))]
    c, s = m.bounds.mean(axis=0), (m.bounds[1] - m.bounds[0]).max() / 2
    for k, (el, az, name) in enumerate(views):
        ax = fig.add_subplot(len(files), len(views), r * len(views) + k + 1, projection='3d')
        ax.add_collection3d(Poly3DCollection(tri, facecolors=col, edgecolors='none'))
        ax.set_xlim(c[0] - s, c[0] + s); ax.set_ylim(c[1] - s, c[1] + s); ax.set_zlim(c[2] - s, c[2] + s)
        ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az); ax.set_axis_off()
        ax.set_title('%s — %s' % (os.path.basename(f), name), fontsize=9)
fig.tight_layout()
fig.savefig(out, dpi=60)

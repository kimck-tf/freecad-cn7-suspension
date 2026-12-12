# -*- coding: utf-8 -*-
"""두 표면 STL 사이 대칭 거리 (TO 가상환경 python) — 형상 품질 검사 3번(피팅 편차).

  표면 위에 고르게 뽑은 점에서 상대 표면까지의 점–삼각형 정확 거리. 후보 삼각형은 상대 표면을 1 mm 이하로 잘게 나눈 뒤
  중심점 KD-트리의 가까운 k 개(rtree 가 없어 trimesh 근접 질의를 못 쓴다).
사용: python geom_dist.py <a.stl> <b.stl> <out.json> [표본 수=200000] [제외: tools 거리 mm, 예 0.5]
      5번째 인자를 주면 가공 공구(tools.json) 안·0.5 mm 안의 점(가공면)은 빼고 주조면만 잰다.
"""
import json
import os
import sys

import numpy as np
import trimesh
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def closest_on_tri(p, a, b, c):
    """점 p 에서 삼각형 abc 까지 가장 가까운 점 (Ericson, 모두 (..., 3) 배열)"""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = np.einsum('...i,...i', ab, ap), np.einsum('...i,...i', ac, ap)
    bp = p - b
    d3, d4 = np.einsum('...i,...i', ab, bp), np.einsum('...i,...i', ac, bp)
    cp = p - c
    d5, d6 = np.einsum('...i,...i', ab, cp), np.einsum('...i,...i', ac, cp)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
    v, w = vb / den, vc / den
    res = a + v[..., None] * ab + w[..., None] * ac                         # 면 안쪽
    t_ab = np.clip(d1 / np.where(np.abs(d1 - d3) < 1e-30, 1e-30, d1 - d3), 0, 1)
    t_ac = np.clip(d2 / np.where(np.abs(d2 - d6) < 1e-30, 1e-30, d2 - d6), 0, 1)
    t_bc = np.clip((d4 - d3) / np.where(np.abs((d4 - d3) + (d5 - d6)) < 1e-30, 1e-30, (d4 - d3) + (d5 - d6)), 0, 1)
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
    res = np.where(m[..., None], a + t_ab[..., None] * ab, res)
    m = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
    res = np.where(m[..., None], a + t_ac[..., None] * ac, res)
    m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
    res = np.where(m[..., None], b + t_bc[..., None] * (c - b), res)
    res = np.where(((d1 <= 0) & (d2 <= 0))[..., None], a, res)
    res = np.where(((d3 >= 0) & (d4 <= d3))[..., None], b, res)
    res = np.where(((d6 >= 0) & (d5 <= d6))[..., None], c, res)
    return res


def surf_dist(q, mesh, k=40, chunk=20000):
    v, f = trimesh.remesh.subdivide_to_size(mesh.vertices, mesh.faces, 1.0)
    tri = v[f]
    tree = cKDTree(tri.mean(axis=1))
    out = np.empty(len(q))
    for s in range(0, len(q), chunk):
        p = q[s:s + chunk]
        _, idx = tree.query(p, k=k)
        t = tri[idx]
        cp = closest_on_tri(p[:, None, :], t[:, :, 0], t[:, :, 1], t[:, :, 2])
        out[s:s + chunk] = np.linalg.norm(cp - p[:, None, :], axis=2).min(axis=1)
    return out


def st(d):
    return dict(mean=float(d.mean()), rms=float(np.sqrt((d ** 2).mean())), p50=float(np.percentile(d, 50)), p95=float(np.percentile(d, 95)),
                p99=float(np.percentile(d, 99)), max=float(d.max()), n=int(len(d)))


def main():
    a, b, out = sys.argv[1:4]
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 200000
    excl = float(sys.argv[5]) if len(sys.argv) > 5 else None
    A, B = trimesh.load(a, force='mesh'), trimesh.load(b, force='mesh')
    rng = np.random.default_rng(0)
    qa, _ = trimesh.sample.sample_surface(A, n, seed=rng)
    qb, _ = trimesh.sample.sample_surface(B, n, seed=rng)
    if excl is not None:
        from make_shape import tools_sdf
        qa, qb = qa[tools_sdf(qa) <= -excl], qb[tools_sdf(qb) <= -excl]
    dab, dba = surf_dist(qa, B), surf_dist(qb, A)
    both = np.concatenate([dab, dba])
    res = dict(a=a, b=b, cast_only=excl is not None, a_to_b=st(dab), b_to_a=st(dba), symmetric=st(both),
               hausdorff=float(max(dab.max(), dba.max())), volume_a=float(A.volume), volume_b=float(B.volume))
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
    s = res['symmetric']
    print('dist %s <-> %s: rms %.3f  p99 %.3f  max %.3f mm (n %d)' % (os.path.basename(a), os.path.basename(b), s['rms'], s['p99'], s['max'], s['n']))


if __name__ == '__main__':
    main()

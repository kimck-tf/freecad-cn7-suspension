# -*- coding: utf-8 -*-
"""음함수(부호거리장) 재구성으로 해석·CAD 용 형상 STL 을 만든다 (TO 가상환경 python).

  base : 현재 너클의 부호거리장 → 등치면.  (이 경로 자체의 오차를 재는 기준 — 최적 형상과 같은 처리를 거친 쌍둥이)
  opt  : f = min( max(TO 0/1 설계의 평활 거리장 + offset, 비설계 체결부), 허용 공간 )
         - 체결부(비설계)는 현재 너클 ∩ 해석적 원통·슬래브다.
  둘 다 가공 공구(tools.json) 안쪽(과 둘레 0.3 mm)에서는 가공 여유 STOCK 만큼 살을 남긴다 → make_cad.py 가 같은 공구로
  잘라 구멍 벽·장착면·클램프 면을 원본 치수의 해석적 면으로 만든다(주조 → 기계가공 순서).
         - offset [mm] 은 TO 가 만든 면만 고르게 살찌우거나 깎는 손잡이다(CalculiX 판정 뒤 치수 보정용).
         - 밀폐 공동은 메우고 떨어진 조각은 버린다(주조 가능 조건의 최소한).

사용: python make_shape.py base <out.stl> [hs=1.0]
      python make_shape.py <run_dir> <offset_mm> <out.stl> [hs=1.0] [sigma_h=0.35]
      sigma_h = 평활 폭 / 복셀 크기. 가장 가는 부재가 복셀 4칸 이상일 때만 키운다(1칸 부재는 0.35 를 넘기면 끊긴다).
      환경변수 KN_FT_MESH=<닫힌 STL> 이면 설계 살 fT 를 그 메시의 부호거리로 쓴다(경로 B3; offset 은 질량 맞춤용 — c8_g 재현에서 0.35).
"""
import json
import os
import sys
import time

import numpy as np
import trimesh
from pysdf import SDF
from scipy import ndimage
from skimage import measure

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pts = json.load(open(os.path.join(KO, 'points.json'), encoding='utf-8'))
RHO = 7.1e-9
STOCK = 0.8                                      # 가공 여유 [mm]


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def mesh_sdf(path):
    m = trimesh.load(path, force='mesh')
    v, f = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, 2.0)     # pysdf 는 큰 삼각형에서 거리가 틀린다
    return SDF(v, f), m


def cyl_in(P, a0, a1, r0, r1=None, ext=(0.0, 0.0)):
    """유한 원통·원뿔대의 안쪽 거리(안쪽 +). ext = (a0 앞, a1 뒤)로 늘리는 길이"""
    a0, a1 = np.asarray(a0, float), np.asarray(a1, float)
    u = unit(a1 - a0)
    L = np.linalg.norm(a1 - a0)
    w = P - a0
    t = w @ u
    rad = np.linalg.norm(w - np.outer(t, u), axis=1)
    r = r0 if r1 is None else r0 + (r1 - r0) * np.clip(t / L, 0.0, 1.0)
    return np.minimum(np.minimum(r - rad, t + ext[0]), L + ext[1] - t)


def tools_sdf(P):
    """가공 공구(tools.json)의 합집합 — 공구 안쪽 +"""
    d = np.full(len(P), -1e9)
    for t in json.load(open(os.path.join(KO, 'tools.json'), encoding='utf-8')):
        if t['type'] == 'cyl':
            d = np.maximum(d, cyl_in(P, t['a0'], t['a1'], t['r0'], t['r1']))
        else:
            loc = np.abs((P - np.asarray(t['c'])) @ np.stack([t['ex'], t['ey'], t['ez']], axis=1))
            d = np.maximum(d, (np.asarray(t['half']) - loc).min(axis=1))
    return d


def with_stock(fK, P):
    """현재 너클 + 공구 둘레의 가공 여유"""
    return np.maximum(fK, np.minimum(fK + STOCK, tools_sdf(P) + 0.3))


def nondesign_prims(P, tmin=0.0):
    """비설계 체결부를 감싸는 해석적 영역(안쪽 +) — make_design_space.py 의 비설계 정의와 같다.
    tmin > 0 이면 벽이 tmin 보다 얇은 체결부(보어 링 5 mm, 볼트 보스 6 mm, 클램프 면판 5.5 mm …)를 모자라는 만큼 벽 두께 방향으로만
    부풀린다(원통은 반경, 판은 두께, 막힌 테이퍼 구멍은 끝 너머로도) — 주조 형상에서 그 둘레에 남길 살의 범위(to_cast.py --keep)."""
    hub, st, lbj, tre, cal, ab = pts['hub'], pts['strut'], pts['lbj'], pts['tre'], pts['cal'], pts['abs']
    g = lambda wall: max(tmin - wall, 0.0)
    N = unit(hub['axis'])
    c_in, c_out = np.asarray(hub['c_in']), np.asarray(hub['c_out'])
    d = cyl_in(P, c_in, c_out, hub['bore_r'] + 5.0 + g(5.0))
    for b in hub['bolts']:
        d = np.maximum(d, cyl_in(P, b['c0'], b['c1'], b['r_boss'] + 0.5 + g(b['r_boss'] + 0.5 - b['r_hole'])))
    d = np.maximum(d, cyl_in(P, c_out - N * (8.0 + g(8.0)), c_out, hub['housing_r'] + 0.5))
    sx, ez = unit(st['axis']), unit(st['strut_axis'])
    ey = np.cross(ez, sx)
    loc = (P - np.asarray(st['rp'])) @ np.stack([sx, ey, ez], axis=1)
    ax = np.abs(loc[:, 0])
    slab = np.minimum(np.minimum(18.5 - ax, ax - 13.0 + g(5.5)), np.minimum(46.5 - np.abs(loc[:, 2]), 21.0 - np.abs(loc[:, 1])))
    d = np.maximum(d, slab)
    for q in st['holes']:
        d = np.maximum(d, cyl_in(P, q['a0'], q['a1'], 15.0 + g(15.0 - q['r'])))
    d = np.maximum(d, cyl_in(P, lbj['boss0'], lbj['boss1'], 17.0 + g(17.0 - lbj['r0']), ext=(0.0, g(0.0))))   # 테이퍼 구멍은 boss1 쪽이 막혀 있다(원본 살 12.5 / 4.5 mm)
    d = np.maximum(d, cyl_in(P, tre['boss0'], tre['boss1'], 14.5 + g(14.5 - tre['r0']), ext=(0.0, g(0.0))))
    for lug in cal['lugs']:
        d = np.maximum(d, cyl_in(P, lug['c0'], lug['c1'], lug['r'] + 0.5))
    an = unit(np.asarray(ab['c1']) - np.asarray(ab['c0']))
    d = np.maximum(d, cyl_in(P, np.asarray(ab['c0']) - an * 2.0, ab['c1'], ab['r'] + 1.0))
    return d


def grid_points(lo, n, hs):
    ax = [lo[i] + np.arange(n[i]) * hs for i in range(3)]
    X, Y, Z = np.meshgrid(*ax, indexing='ij')
    return np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)


def to_mesh(f, lo, n, hs):
    F = f.reshape(n).astype(np.float32)
    for _ in range(2):                                           # 격자로 못 푸는 얇은 살(한 축으로 1~2칸) 제거 —
        S = F > 0                                                # 원본의 보어-볼트 구멍 사이 0.5 mm 벽 같은 것. 남기면 비다양체 변이 생긴다
        thin = np.zeros_like(S)
        for ax in range(3):
            m1, p1, p2 = np.roll(S, 1, ax), np.roll(S, -1, ax), np.roll(S, -2, ax)
            thin |= S & ~m1 & ~p1
            if hs <= 1.0:                                        # 2칸 두께(≤ 2 mm)까지는 격자 1 mm 이하에서만 지운다
                two = S & p1 & ~m1 & ~p2
                thin |= two | np.roll(two, 1, ax)
        if not thin.any():
            break
        F[thin] = -0.3 * hs
        print('   removed thin walls: %d cells' % thin.sum())
    solid = F > 0
    lab, k = ndimage.label(solid)                                # 떨어진 조각 제거(가장 큰 덩어리만)
    if k > 1:
        cnt = np.bincount(lab.ravel())[1:]
        F[solid & (lab != 1 + int(np.argmax(cnt)))] = -hs
        print('   removed %d detached pieces (%d cells)' % (k - 1, cnt.sum() - cnt.max()))
    lab, k = ndimage.label(F <= 0)                               # 밀폐 공동 메움(바깥과 이어지지 않은 빈 곳)
    outside = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(),
                                        lab[:, :, 0].ravel(), lab[:, :, -1].ravel()]))
    cav = (F <= 0) & ~np.isin(lab, outside)
    if cav.any():
        F[cav] = hs
        print('   filled closed cavities: %d cells (%.0f mm3)' % (cav.sum(), cav.sum() * hs ** 3))
    F[np.abs(F) < 0.02 * hs] = 0.02 * hs                         # 등치면이 격자점을 지나면 넓이 0 삼각형이 생겨 mmgs 가 거부한다
    v, faces, _, _ = measure.marching_cubes(F, 0.0, spacing=(hs,) * 3)
    m = trimesh.Trimesh(v + lo, faces[:, ::-1], process=True)      # 안쪽이 + 인 장이라 면 방향을 뒤집는다
    parts = m.split(only_watertight=False)
    if len(parts) > 1:
        m = max(parts, key=lambda q: abs(q.volume))
        print('   dropped %d mesh fragments' % (len(parts) - 1))
    return m


def main():
    t0 = time.time()
    src = sys.argv[1]
    if src == 'base':
        out, hs = sys.argv[2], (float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
    else:
        off, out, hs = float(sys.argv[2]), sys.argv[3], (float(sys.argv[4]) if len(sys.argv) > 4 else 1.0)
        sig_h = float(sys.argv[5]) if len(sys.argv) > 5 else 0.35
    sK, kn = mesh_sdf(os.path.join(KO, 'geom', 'knuckle_base.stl'))
    if src == 'base':
        lo = kn.bounds[0] - 4 * hs
        n = np.ceil((kn.bounds[1] + 4 * hs - lo) / hs).astype(int) + 1
        P = grid_points(lo, n, hs)
        f = with_stock(sK(P), P)
        info = dict(source='base')
    else:
        rec = json.load(open(os.path.join(src, 'sp2_result.json'), encoding='utf-8'))
        h, o = rec['h'], np.asarray(rec['origin'])
        x = np.load(os.path.join(src, 'x01.npy')) > 0.5                      # (nelz, nelx, nely), j = 물리 −y
        x = np.transpose(x[:, :, ::-1], (1, 2, 0))                           # → (x, y, z) 증가 방향
        ds = trimesh.load(os.path.join(KO, 'to', 'design_space.stl'), force='mesh')
        lo = ds.bounds[0] - 4 * hs
        n = np.ceil((ds.bounds[1] + 4 * hs - lo) / hs).astype(int) + 1
        P = grid_points(lo, n, hs)
        ijk = np.floor((P - o) / h).astype(int)
        ok = np.all((ijk >= 0) & (ijk < np.array(x.shape)), axis=1)
        b = np.zeros(len(P), bool)
        b[ok] = x[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
        cf = os.path.join(src, 'cast_fields.npz')
        if os.path.exists(cf):
            # 주조 형상(to_cast.py): 기둥의 구간 끝 [bot, top] 을 복셀 계단이 아니라 연속값 그대로 쓴다(핵 범위 [cl, cu] 안은 복셀값).
            c = np.load(cf)
            i2, k2 = np.clip(ijk[:, 0], 0, x.shape[0] - 1), np.clip(ijk[:, 2], 0, x.shape[2] - 1)
            y, fp = P[:, 1], c['fp'][i2, k2] & ok
            with np.errstate(invalid='ignore'):                               # 기둥이 없는 곳은 NaN → 복셀값 그대로
                b = np.where(y > c['cu'][i2, k2], fp & (y <= c['top'][i2, k2]), np.where(y < c['cl'][i2, k2], fp & (y >= c['bot'][i2, k2]), b))
        B = b.reshape(n)
        # 복셀 계단 평활: 0/1 장을 σ = 0.35 h 로 흐리고, 체적이 복셀 체적과 같아지는 등치값 t 를 쓴다.
        # (부호거리장을 σ = 0.6 h 로 평활하면 1칸 굵기 부재가 사라진다 — vf20 에서 러그·타이로드 암이 끊겼다.)
        sg = sig_h * h / hs
        G = ndimage.gaussian_filter(B.astype(np.float32), sg)
        lo_t, hi_t = 0.05, 0.5
        for _ in range(30):
            t = 0.5 * (lo_t + hi_t)
            if (G > t).sum() > B.sum():
                lo_t = t
            else:
                hi_t = t
        print('   smoothing: sigma %.2f mm, level %.3f, volume %.0f -> %.0f mm3' % (sg * hs, t, B.sum() * hs ** 3, (G > t).sum() * hs ** 3))
        fT = ((G - t) * sg * hs * 2.5066).ravel()                           # 면 근처에서 거리[mm] 꼴(평면 기울기 1/(σ√2π)) — off 는 |off| ≲ σ 에서만 뜻이 있다
        if os.environ.get('KN_FT_MESH'):                                    # 경로 B3: 설계 살을 매끈한 높이장 몸통(make_brep_hf.py 의 _hf.stl)의 부호거리로 바꾼다
            fT = mesh_sdf(os.environ['KN_FT_MESH'])[0](P)
            print('   design body from %s (signed distance; the blurred voxel field is not used)' % os.environ['KN_FT_MESH'])
        fK = with_stock(sK(P), P)
        fND = np.minimum(fK, nondesign_prims(P))
        fA = SDF(ds.vertices, ds.faces)(P)                                  # 허용 공간(설계 공간 STL)
        fKeep = np.minimum(fK, nondesign_prims(P, rec.get('keep', 0.0)))     # 체결부 둘레에 남기는 현재 살(to_cast.py --keep)
        f = np.minimum(np.maximum(fT + off, fKeep), np.maximum(fA, fND))
        if rec.get('keep', 0.0) > 0:
            # 가는 설계 살(돌기, 얇은 막, 뾰족한 끝)을 지운다: 지름 약 2r 의 공이 들어가는 살에서 0.75 mm 넘게 떨어진 곳. 볼록 모서리도 조금 둥글어진다.
            # 경계가 계단이 되지 않게 거리장 gO = (r + 0.75 − 공이 들어가는 속까지의 거리)로 잘라 내고, 비설계 체결부(fND)는 그대로 둔다.
            # 굵기는 가공 구멍·가공면을 메운 형상에서 잰다 — 가공면 밑을 깎으면 그 위의 가공 여유 층이 홀로 떠서 재메싱이 깨지고,
            # 구멍 둘레 보스 벽(원본 치수)을 가는 살로 보면 그 둘레의 원본 살까지 지워진다.
            r = 0.5 * (rec['keep'] - 0.5) - 0.5
            tl = tools_sdf(P)
            S = ((f > 0) | (tl > 0)).reshape(n)
            gO = r + 0.75 - ndimage.distance_transform_edt(~(ndimage.distance_transform_edt(S) * hs > r)).ravel() * hs
            sel = (f > 0) & (tl <= 0) & (gO < f)
            print('   removed slivers (thinner than about %.0f mm): %d cells' % (2 * r, (sel & (np.maximum(gO, fND) <= 0)).sum()))
            f[sel] = np.maximum(gO, fND)[sel]
        info = dict(source=src, h=h, offset=off)
    m = to_mesh(f, lo, n, hs)
    m.export(out)
    info.update(hs=hs, volume=float(m.volume), mass_kg=float(m.volume * RHO * 1e3), watertight=bool(m.is_watertight), faces=int(len(m.faces)),
                volume_base_cad=pts['base']['volume'], volume_ratio=float(m.volume / pts['base']['volume']))
    json.dump(info, open(os.path.splitext(out)[0] + '.json', 'w', encoding='utf-8'), indent=1)
    print('%s: V %.0f mm3 (%.3f x base CAD)  mass %.3f kg  faces %d  watertight %s  %.1f s'
          % (os.path.basename(out), m.volume, info['volume_ratio'], info['mass_kg'], len(m.faces), m.is_watertight, time.time() - t0))


if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
"""주조형 최적 형상을 한 장으로 이어진 매끈한 표면으로 보여 주는 메시 (TO 가상환경 python) — HANDOFF 17절.

  make_shape.py 의 장 f = min( max(fT + off, fKeep), max(fA, fND) ) 을 세 군데 바꾼다:
    · 설계 살 fT: 0/1 장(주조형은 Y 구간 끝 연속값)을 비등방 가우스(σxz, σy)로 흐려 기둥 격자 계단을 지우고, 체적 보존 등치값 t 에서
      (G − t) / |∇G| 로 거리꼴로 만든다(면 근처 1차 재초기화, ±BAND 로 자름 — 방향마다 σ 가 달라도 거리 눈금이 맞는다).
    · 체결부와의 합집합을 다항식 smooth-max(반경 r)로 → 만나는 오목한 곳에 반경 r 안팎의 필렛.
    · 가공: 장 안에서 (공구 − 원본)을 날카롭게 뺀다 f = min(f, max(−공구, 원본)) — make_cad.py 의 OCC 절삭과 같은 뜻, 가공 여유 없음.
  주조형은 기둥 끝 높이 지도(top·bot)를 med × med 중앙값으로 먼저 거른다 — 최적화가 남긴 한 줄 건너 오르내리는 잔물결(주기 약 2 기둥 = 5 mm,
  가우스로는 안 지워짐)을 지우고 포켓 벽 같은 단차는 남긴다.
  허용 공간 거리장(to/design_space.stl — 1.5 mm 복셀의 marching cubes)은 σ sa 로 흐린다 — 격자에 비스듬한 면(스트럿 클램프 안쪽 면 등)에서
  1.5 mm 계단이 약 8 mm 간격 줄무늬로 드러난다(c8_g 는 mmgs 4.5 mm 재메싱이 가렸다). 허용 공간 모서리도 그만큼 둥글어진다.
  원본 거리장은 고운 테셀레이션 geom/knuckle_base_fine.stl(tess_brep.py, 0.05 mm)에서 — 기본 geom/knuckle_base.stl 은 원통이 굵은 패싯이라 보어에 띠가 진다.
  마지막에 장 전체를 σ edge 로 흐린다 — marching cubes 가 날카로운 모서리를 계단으로 씹는 것을 반경 1 mm 안팎의 둥근 모서리로 바꾼다(가공 모서리도 같이 무뎌진다).
  그 뒤 make_shape.to_mesh(얇은 살·떨어진 조각·밀폐 공동 정리 → marching cubes). 결과는 메시다(B-rep 아님).
  원본의 보어–볼트 구멍 사이 벽(0.3~0.5 mm)은 격자로 못 풀어 보어 쪽 틈으로 남는다.
  stock = 1 은 해석용: 장 안에서 깎지 않고 흐린 뒤 비설계 체결부 안의 공구 둘레에만 가공 여유를 더한다(make_shape 의 fND 와 같은 범위 —
  공구 안 전체에 더하면 최적화가 덜어 낸 원본 살이 공구 범위(러그 끝면 공구 60 mm 등) 안에서 되살아난다) →
  remesh_mmgs.py → make_cad.py 가 OCC 로 깎아 가공면을 원본 그대로 되살린다(c8_g 사슬과 같게 — 보어–볼트 구멍 벽도 되살아난다).

사용: python make_smooth_sdf.py <run_dir> <offset_mm> <out.stl> [hs=0.75] [sigma_xz=4.0] [sigma_y=3.0] [r=4.0] [edge=0.75] [med=3] [sa=3.0] [stock=0]
산출: <out>.stl, <out>.json(질량·면 수·수밀·매개변수)
"""
import json
import os
import sys
import time
import warnings

import numpy as np
import trimesh
from pysdf import SDF
from scipy import ndimage

from make_shape import KO, RHO, STOCK, pts, mesh_sdf, tools_sdf, nondesign_prims, grid_points, to_mesh

BAND = 8.0                                                       # 설계 살 거리꼴 장을 자르는 폭 [mm]


def smax(a, b, r):
    """다항식 smooth-max(안쪽 + 장의 매끄러운 합집합) — |a − b| < r 인 곳만 바뀌고 오목한 모서리가 반경 r 안팎으로 둥글어진다"""
    h = np.clip(0.5 + 0.5 * (a - b) / r, 0.0, 1.0)
    return a * h + b * (1.0 - h) + r * h * (1.0 - h)


def main():
    t0 = time.time()
    src, off, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    hs, sxz, sy, r, edge, med, sa, stock = [float(sys.argv[i]) if len(sys.argv) > i else d
                                            for i, d in ((4, 0.75), (5, 4.0), (6, 3.0), (7, 4.0), (8, 0.75), (9, 3), (10, 3.0), (11, 0))]
    log = lambda m: print('[%5.0f s] %s' % (time.time() - t0, m), flush=True)

    rec = json.load(open(os.path.join(src, 'sp2_result.json'), encoding='utf-8'))
    h, o = rec['h'], np.asarray(rec['origin'])
    ds = trimesh.load(os.path.join(KO, 'to', 'design_space.stl'), force='mesh')
    lo = ds.bounds[0] - 4 * hs
    n = np.ceil((ds.bounds[1] + 4 * hs - lo) / hs).astype(int) + 1
    P = grid_points(lo, n, hs)
    log('grid %s = %.1f M points (hs %.2f mm)' % (n.tolist(), len(P) / 1e6, hs))

    # 설계 살 0/1 장 — make_shape.main() 과 같다(주조형은 기둥 구간 끝 [bot, top] 을 연속값으로)
    x = np.load(os.path.join(src, 'x01.npy')) > 0.5                          # (nelz, nelx, nely), j = 물리 −y
    x = np.transpose(x[:, :, ::-1], (1, 2, 0))                               # → (x, y, z) 증가 방향
    ijk = np.floor((P - o) / h).astype(int)
    ok = np.all((ijk >= 0) & (ijk < np.array(x.shape)), axis=1)
    b = np.zeros(len(P), bool)
    b[ok] = x[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
    cf = os.path.join(src, 'cast_fields.npz')
    if os.path.exists(cf):
        c = dict(np.load(cf))
        if med > 1:                                                        # 기둥 끝 높이의 잔물결 거르기(기둥이 있는 칸끼리의 중앙값)
            for k in ('top', 'bot'):
                with np.errstate(all='ignore'), warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    Zm = ndimage.generic_filter(np.where(c['fp'], c[k], np.nan), np.nanmedian, size=int(med), mode='nearest')
                c[k] = np.where(c['fp'], Zm, c[k])
        i2, k2 = np.clip(ijk[:, 0], 0, x.shape[0] - 1), np.clip(ijk[:, 2], 0, x.shape[2] - 1)
        y, fp = P[:, 1], c['fp'][i2, k2] & ok
        with np.errstate(invalid='ignore'):
            b = np.where(y > c['cu'][i2, k2], fp & (y <= c['top'][i2, k2]), np.where(y < c['cl'][i2, k2], fp & (y >= c['bot'][i2, k2]), b))
    del ijk, ok
    B = b.reshape(n)

    # 비등방 가우스 + 체적 보존 등치값 → (G − t) / |∇G|
    G = ndimage.gaussian_filter(B.astype(np.float32), (sxz / hs, sy / hs, sxz / hs))
    lo_t, hi_t = 0.05, 0.95
    for _ in range(30):
        t = 0.5 * (lo_t + hi_t)
        if (G > t).sum() > B.sum():
            lo_t = t
        else:
            hi_t = t
    gn = np.sqrt(sum(g * g for g in np.gradient(G, hs)))
    fT = np.clip((G - t) / np.maximum(gn, 1e-6), -BAND, BAND).ravel()
    log('design body: sigma xz %.1f y %.1f mm, level %.3f, voxel volume %.0f -> %.0f mm3' % (sxz, sy, t, B.sum() * hs ** 3, (G > t).sum() * hs ** 3))
    del G, gn, B, b

    sK, kn = mesh_sdf(os.path.join(KO, 'geom', 'knuckle_base_fine.stl'))
    fK = sK(P).astype(np.float32)
    log('original knuckle distance')
    fKeep = np.minimum(fK, nondesign_prims(P, rec.get('keep', 0.0)))      # 체결부 둘레에 남기는 현재 살
    ND = nondesign_prims(P).astype(np.float32)
    fND = np.minimum(fK, ND)
    fA = SDF(ds.vertices, ds.faces)(P).astype(np.float32)               # 허용 공간
    if sa > 0:
        fA = ndimage.gaussian_filter(fA.reshape(n), sa / hs).ravel()
    log('keep / non-design / allowed-space fields')
    f = np.minimum(smax(fT + off, fKeep, r), np.maximum(fA, fND))
    del fKeep, fND, fA, fT
    T = tools_sdf(P).astype(np.float32)
    del P
    if not stock:
        f = np.minimum(f, np.maximum(-T, fK))                              # 가공: (공구 − 원본) 을 날카롭게 뺀다
    if edge > 0:
        f = ndimage.gaussian_filter(f.reshape(n), edge / hs).ravel()
    if stock:                                                              # 해석용: 비설계 체결부의 공구 둘레에 가공 여유 → make_cad.py 가 깎는다
        f = np.maximum(f, np.minimum(np.minimum(fK + STOCK, T + 0.3), ND))
    del fK, T, ND
    log('field assembled (smooth-max r %.1f mm, %s, edge blur %.2f mm)' % (r, 'machining stock %.1f mm' % STOCK if stock else 'machining subtracted', edge))

    m = to_mesh(f, lo, n, hs)
    m.export(out)
    info = dict(source=src, offset=off, hs=hs, sigma_xz=sxz, sigma_y=sy, r=r, edge=edge, med=med, sa=sa, stock=int(stock), level=float(t), volume=float(m.volume),
                mass_kg=float(m.volume * RHO * 1e3), watertight=bool(m.is_watertight), faces=int(len(m.faces)),
                n_bodies=len(m.split(only_watertight=False)), volume_base_cad=pts['base']['volume'], seconds=time.time() - t0)
    json.dump(info, open(os.path.splitext(out)[0] + '.json', 'w', encoding='utf-8'), indent=1)
    log('%s: mass %.3f kg  faces %d  watertight %s  bodies %d' % (os.path.basename(out), info['mass_kg'], info['faces'], info['watertight'], info['n_bodies']))


if __name__ == '__main__':
    main()

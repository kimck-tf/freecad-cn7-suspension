# -*- coding: utf-8 -*-
"""주조 형상(높이장)을 NURBS B-rep 으로 직접 재구성한다 — 보고서의 경로 B1, 구배·필렛 없이 (freecadcmd 로 실행).

  입력 run_dir/cast_fields.npz (to_cast.py): X–Z 기둥(2.5 mm)마다 살 구간 [bot, top] 과 윤곽 fp.
  1) 높이장 top·bot: 윤곽 밖은 조화 연장 → 칸 안 일정값으로 UPF 배 올림 → 가우스 σ = SIGF → top + OFF, bot − OFF.
     단차(이웃 기둥 높이 차, 최대 55 mm)는 벽 대신 σ 폭의 가파른 경사가 된다 — c8_g 자체가 σ 2 mm 3D 평활의 등치면이라 같은 성질.
     (단차마다 면을 나누는 방식은 성분 몸통 합집합이 0.1 mm 급 모서리와 삼각화 안 되는 면을 만들어 버렸다 — HANDOFF 14절)
  2) 면: top·bot 각각 3차 B-spline 하나(기본은 매듭 간격 HF_KS 의 최소제곱, HF_KS 가 고운 격자 간격 이하면 보간) → 극점을 Greville 점 (x, y, z) 에 놓아 Part.BSplineSurface
     (y = f(x, z) 를 정확히 나타낸다, 축 순환 불필요).
  3) 높이장 몸통 = 윤곽 기둥 − (top 면 위) − (bot 면 아래). 윤곽 기둥: 칸 마스크를 0.5 mm 로 올려 σ = SIGO 로 흐린 뒤
     OFF 만큼 바깥 등치선 → 주기 B-spline 곡선 → Y 로 돌출.
  4) 원본 너클 ∩ 체결부 유지 영역 nondesign_prims(keep) — make_shape 의 fKeep 과 같은 정의의 해석적 솔리드.
     (지금의 B3 사슬은 이 솔리드를 쓰지 않는다 — B-rep 불리언 재시험용으로 내보낸다, HANDOFF 15.4절)
  5) 내보내기: <OUT>_hf.brep/.step(높이장 NURBS 몸통), <OUT>_hf.stl(그 테셀레이션), <OUT>_keep.brep(원본 ∩ 유지 영역), <OUT>_hf.json.
     높이장 몸통 ∪ 유지 영역과 가공 절삭은 OCC 불리언이 실패해 경로 B3 로 한다(KN_FT_MESH=<OUT>_hf.stl bash scripts/cast_geom.sh … — make_shape.py 가 설계 살만 이 몸통으로 바꾼다).
  make_shape 의 허용 공간 자르기·가는 살 제거·가공 여유(STOCK)는 하지 않는다(틈·두께는 따로 실측).

  환경변수 KN_KO(knuckle_opt), HF_RUN(run_dir), HF_OUT(출력 경로, 확장자 없이), [HF_OFF=0.75] [HF_SIGF=1.5] [HF_UPF=2] [HF_SIGO=2.0] [HF_KS=1.875]
"""
import json
import math
import os
import time

import numpy as np
from scipy import ndimage
from scipy.interpolate import RectBivariateSpline
import contourpy
from matplotlib.path import Path as MPath
import FreeCAD
import MeshPart
import Part

V = FreeCAD.Vector
KO = os.environ['KN_KO']
RUN, OUT = os.environ['HF_RUN'], os.environ['HF_OUT']
OFF = float(os.environ.get('HF_OFF', 0.75))
SIGF = float(os.environ.get('HF_SIGF', 1.5))                    # 높이장 평활 σ (mm)
UPF = int(os.environ.get('HF_UPF', 2))                           # 높이장 올림 배수
SIGO = float(os.environ.get('HF_SIGO', 2.0))                    # 윤곽 평활 σ (mm)
KS = float(os.environ.get('HF_KS', 1.875))                      # 면 매듭 간격 (mm) — 고운 격자 간격 이하면 보간(242² 극점), 1.875 면 164² 극점·맞춤 p99 0.16 mm
t0 = time.time()


def log(msg):
    print('[%5.0f s] %s' % (time.time() - t0, msg), flush=True)


def mesh_volume(shp):
    """테셀레이션 체적 — B-spline 면이 많으면 Shape.Volume(가우스 적분)이 수 % 틀린다(실측: 반공간 몸통 +1.4~4 %, 높이장 몸통 +33 %)."""
    m = MeshPart.meshFromShape(Shape=shp, LinearDeflection=0.02, AngularDeflection=math.radians(5.0), Relative=False)
    return m.Volume


if not os.path.isabs(RUN):
    RUN = os.path.join(KO, RUN)
c = np.load(os.path.join(RUN, 'cast_fields.npz'))
rec = json.load(open(os.path.join(RUN, 'sp2_result.json'), encoding='utf-8'))
fp, top, bot = c['fp'], c['top'], c['bot']
h, o = float(c['h']), np.asarray(c['origin'], float)
nx, nz = fp.shape
xc, zc = o[0] + (np.arange(nx) + 0.5) * h, o[2] + (np.arange(nz) + 0.5) * h
info = dict(run=RUN, off=OFF, sigma_field=SIGF, up_field=UPF, sigma_outline=SIGO, knot_spacing=KS, fp_cells=int(fp.sum()))

# ---------------------------------------------------------------- 1. 높이장 → 고운 격자의 매끈한 장
def harmonic_fill(Z, known):
    """known 밖의 칸을 조화 연장(이산 라플라스 = 0, 영역 가장자리는 노이만)으로 채운다.
    가장 가까운 값 채우기는 윤곽 둘레 높이 차가 큰 곳에서 수십 mm 불연속을 만들어 보간 스플라인이 출렁였다."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve
    n1, n2 = Z.shape
    unk = ~known
    num = -np.ones(Z.shape, int)
    num[unk] = np.arange(unk.sum())
    rows, cols, vals = [], [], []
    rhs = np.zeros(unk.sum())
    deg = np.zeros(unk.sum())
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        I, J = np.nonzero(unk)
        A, B = I + di, J + dj
        ok = (A >= 0) & (A < n1) & (B >= 0) & (B < n2)
        r, a, b = num[I[ok], J[ok]], A[ok], B[ok]
        deg[r] += 1
        kn = known[a, b]
        np.add.at(rhs, r[kn], Z[a[kn], b[kn]])
        rows.append(r[~kn]); cols.append(num[a[~kn], b[~kn]]); vals.append(-np.ones((~kn).sum()))
    n = unk.sum()
    rows.append(np.arange(n)); cols.append(np.arange(n)); vals.append(deg)
    M = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
    out = Z.copy()
    out[unk] = spsolve(M, rhs)
    return out


hf = h / UPF                                                     # 고운 격자 간격
xf = o[0] + (np.arange(nx * UPF) + 0.5) * hf
zf = o[2] + (np.arange(nz * UPF) + 0.5) * hf


def smooth_field(field, sign):
    """기둥값(칸 안에서 일정) → UPF 배로 올림 → 가우스 σ = SIGF → ±OFF. 단차는 σ 폭의 가파른 경사가 된다(c8_g 도 σ 2 mm 3D 평활의 등치면)."""
    Z = harmonic_fill(np.where(fp, field, 0.0), fp)
    Z = np.kron(Z, np.ones((UPF, UPF)))
    return ndimage.gaussian_filter(Z, SIGF / hf, mode='nearest') + sign * OFF


FT, FB = smooth_field(top, +1.0), smooth_field(bot, -1.0)
fpf = np.kron(fp, np.ones((UPF, UPF), bool))
thin = (FT - FB)[fpf]
info['field'] = dict(min_thickness_in_fp=float(thin.min()), p1_thickness=float(np.percentile(thin, 1)))
log('smoothed fields on %s grid (%.2f mm): thickness in footprint min %.2f p1 %.2f mm' % (FT.shape, hf, thin.min(), np.percentile(thin, 1)))

# ---------------------------------------------------------------- 2. B-spline 면
def fit_surface(Z):
    """고운 격자의 y = Z(x, z) 를 3차 B-spline 으로 — KS 가 격자 간격 이하면 보간, 크면 매듭 간격 KS 의 최소제곱(텐서곱이라 z·x 방향
    차례로 1차원 최소제곱 = 정확한 2차원 최소제곱). 극점을 Greville 점 (x, y, z) 에 놓는다(x(u) = u, z(v) = v 를 정확히 낸다)."""
    if KS <= hf + 1e-9:
        spl = RectBivariateSpline(xf, zf, Z, kx=3, ky=3, s=0.0)
        tx, tz = spl.get_knots()                                 # 끝 매듭 다중도 4 를 포함한 전체 매듭
        nu, nv = len(tx) - 4, len(tz) - 4
        C = spl.get_coeffs().reshape(nu, nv)
    else:
        from scipy.interpolate import make_lsq_spline, BSpline
        kn = lambda a: np.r_[[a[0]] * 4, np.arange(a[0] + KS, a[-1] - 0.5 * KS, KS), [a[-1]] * 4]
        tx, tz = kn(xf), kn(zf)
        Cz = make_lsq_spline(zf, Z.T, tz, k=3).c                 # (nv, len(xf))
        C = make_lsq_spline(xf, Cz.T, tx, k=3).c                 # (nu, nv)
        nu, nv = C.shape

        class _S:                                                # spl(x, z) 격자 평가만 쓴다
            def __call__(self, x, z):
                return BSpline(tz, BSpline(tx, C, 3)(x).T, 3)(z).T
        spl = _S()
    fit = np.abs(spl(xf, zf) - Z)
    gx = np.array([tx[i + 1:i + 4].mean() for i in range(nu)])
    gz = np.array([tz[j + 1:j + 4].mean() for j in range(nv)])
    poles = [[V(gx[i], C[i, j], gz[j]) for j in range(nv)] for i in range(nu)]
    ku, mu = np.unique(tx, return_counts=True)
    kv, mv = np.unique(tz, return_counts=True)
    srf = Part.BSplineSurface()
    srf.buildFromPolesMultsKnots(poles, mu.tolist(), mv.tolist(), ku.tolist(), kv.tolist(), False, False, 3, 3)
    # 격자 사이(칸 중앙) 넘침과 매개변수 일치 확인
    xm, zm = 0.5 * (xf[1:] + xf[:-1]), 0.5 * (zf[1:] + zf[:-1])
    mid = spl(xm, zm)
    lin = 0.25 * (Z[1:, 1:] + Z[:-1, 1:] + Z[1:, :-1] + Z[:-1, :-1])
    j = [(5, 7), (len(xf) // 2, len(zf) // 3), (len(xf) - 9, len(zf) - 4)]
    sv = spl(xf, zf)
    chk = max(max(abs(srf.value(float(xf[a]), float(zf[b])).x - xf[a]), abs(srf.value(float(xf[a]), float(zf[b])).y - sv[a, b])) for a, b in j)
    return srf, dict(poles=[nu, nv], fit_max=float(fit.max()), fit_p99=float(np.percentile(fit[fpf], 99)), overshoot_mid=float(np.abs(mid - lin).max()), pole_y=[float(C.min()), float(C.max())],
                     data_y=[float(Z.min()), float(Z.max())], param_check=float(chk))


srf_top, it = fit_surface(FT)
srf_bot, ib = fit_surface(FB)
info['surfaces'] = dict(top=it, bot=ib)
log('surfaces: top %s  bot %s' % (it, ib))
raw_t = np.abs(FT[UPF // 2::UPF, UPF // 2::UPF][fp] - (top[fp] + OFF))   # 칸 중심에서 평활 장과 원래 높이의 차
raw_b = np.abs(FB[UPF // 2::UPF, UPF // 2::UPF][fp] - (bot[fp] - OFF))
info['smoothing_dev'] = dict(top_p50=float(np.percentile(raw_t, 50)), top_p99=float(np.percentile(raw_t, 99)),
                             bot_p50=float(np.percentile(raw_b, 50)), bot_p99=float(np.percentile(raw_b, 99)))
log('smoothing deviation at column centres: %s' % info['smoothing_dev'])

# ---------------------------------------------------------------- 3. 윤곽 기둥 ∩ top 아래 ∩ bot 위
Y_LO, Y_HI = float(FB.min()) - 20.0, float(FT.max()) + 20.0
DY = Y_HI - Y_LO
UP = 5
hu = h / UP
xu = o[0] + (np.arange(nx * UP + 2 * 4 * UP) - 4 * UP + 0.5) * hu    # 4칸 여백
zu = o[2] + (np.arange(nz * UP + 2 * 4 * UP) - 4 * UP + 0.5) * hu
LEVEL = 0.5 * math.erfc(OFF / (SIGO * math.sqrt(2.0)))            # 곧은 경계를 흐린 뒤 OFF 만큼 바깥 = Φ(−OFF/σ)


def outline_prism(mask):
    """칸 마스크를 0.5 mm 로 올려 σ = SIGO 로 흐린 뒤 OFF 만큼 바깥 등치선 → 주기 B-spline 곡선 → Y 로 돌출(구멍 고리는 뺀다)"""
    M = np.pad(np.kron(mask, np.ones((UP, UP))), 4 * UP)
    G = ndimage.gaussian_filter(M.astype(float), SIGO / hu)
    gen = contourpy.contour_generator(x=zu, y=xu, z=G, line_type='Separate')   # 배열 축 0 = x, 축 1 = z
    loops = []
    for L in gen.lines(LEVEL):
        if len(L) < 8:
            continue
        P = np.stack([L[:, 1], L[:, 0]], 1)                          # (x, z)
        if np.linalg.norm(P[0] - P[-1]) > 1e-6:
            continue
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(seg)])
        m = max(int(s[-1] / 1.25), 12)                               # 1.25 mm 간격으로 다시 뽑는다
        t = np.linspace(0, s[-1], m, endpoint=False)
        loops.append(np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1))
    depth = [sum(MPath(np.vstack([q2, q2[:1]])).contains_point(q[0]) for j, q2 in enumerate(loops) if j != i) for i, q in enumerate(loops)]
    solid = None
    for Q, d in sorted(zip(loops, depth), key=lambda t: t[1]):
        cv = Part.BSplineCurve()
        cv.interpolate(Points=[V(x, Y_LO, z) for x, z in Q], PeriodicFlag=True)
        pr = Part.Face(Part.Wire(cv.toShape())).extrude(V(0, DY, 0))
        if d % 2 == 0:
            solid = pr if solid is None else solid.fuse(pr)
        elif solid is not None:
            solid = solid.cut(pr)
    return solid, len(loops)


FP, nfp = outline_prism(fp)
log('footprint prism: loops %d  valid %s' % (nfp, FP.isValid()))
H = FP.cut(Part.Face(srf_top).extrude(V(0, DY + 100.0, 0))).cut(Part.Face(srf_bot).extrude(V(0, -(DY + 100.0), 0)))
hs = sorted(H.Solids, key=lambda s: -s.Volume)
VH = mesh_volume(H)
log('heightfield body: solids %d  valid %s  V(mesh) %.0f  faces %d %s' % (len(hs), H.isValid(), VH, len(H.Faces), [f.Surface.__class__.__name__ for f in H.Faces]))
info['heightfield'] = dict(volume=VH, faces=len(H.Faces), valid=bool(H.isValid()), n_solids=len(hs))
H = hs[0]

# ---------------------------------------------------------------- 4. 원본 ∩ 체결부 유지 영역
pts = json.load(open(os.path.join(KO, 'points.json'), encoding='utf-8'))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def cyl(a0, a1, r, ext=(0.0, 0.0)):
    a0, a1 = np.asarray(a0, float), np.asarray(a1, float)
    u = unit(a1 - a0)
    p0, p1 = a0 - u * ext[0], a1 + u * ext[1]
    return Part.makeCylinder(r, float(np.linalg.norm(p1 - p0)), V(*p0), V(*u))


def keep_prims(tmin):
    """make_shape.nondesign_prims(P, tmin) 의 해석적 솔리드 판(합집합)"""
    hub, st, lbj, tre, cal, ab = pts['hub'], pts['strut'], pts['lbj'], pts['tre'], pts['cal'], pts['abs']
    g = lambda wall: max(tmin - wall, 0.0)
    N = unit(hub['axis'])
    c_in, c_out = np.asarray(hub['c_in']), np.asarray(hub['c_out'])
    P = [cyl(c_in, c_out, hub['bore_r'] + 5.0 + g(5.0))]
    for b in hub['bolts']:
        P.append(cyl(b['c0'], b['c1'], b['r_boss'] + 0.5 + g(b['r_boss'] + 0.5 - b['r_hole'])))
    P.append(cyl(c_out - N * (8.0 + g(8.0)), c_out, hub['housing_r'] + 0.5))
    sx, ez = unit(st['axis']), unit(st['strut_axis'])
    ey = np.cross(ez, sx)
    for sgn in (1.0, -1.0):                                      # 클램프 면판 두 장: 13 − g ≤ |x_loc| ≤ 18.5, |y_loc| ≤ 21, |z_loc| ≤ 46.5
        a, b = 13.0 - g(5.5), 18.5
        bx = Part.makeBox(b - a, 42.0, 93.0, V(a, -21.0, -46.5))
        if sgn < 0:
            bx = Part.makeBox(b - a, 42.0, 93.0, V(-b, -21.0, -46.5))
        rp = np.asarray(st['rp'])
        bx.Placement = FreeCAD.Placement(FreeCAD.Matrix(sx[0], ey[0], ez[0], rp[0], sx[1], ey[1], ez[1], rp[1], sx[2], ey[2], ez[2], rp[2], 0, 0, 0, 1))
        P.append(bx)
    for q in st['holes']:
        P.append(cyl(q['a0'], q['a1'], 15.0 + g(15.0 - q['r'])))
    P.append(cyl(lbj['boss0'], lbj['boss1'], 17.0 + g(17.0 - lbj['r0']), ext=(0.0, g(0.0))))
    P.append(cyl(tre['boss0'], tre['boss1'], 14.5 + g(14.5 - tre['r0']), ext=(0.0, g(0.0))))
    for lug in cal['lugs']:
        P.append(cyl(lug['c0'], lug['c1'], lug['r'] + 0.5))
    an = unit(np.asarray(ab['c1']) - np.asarray(ab['c0']))
    P.append(cyl(np.asarray(ab['c0']) - an * 2.0, ab['c1'], ab['r'] + 1.0))
    return P[0].fuse(P[1:])


K = Part.Shape()
K.read(os.path.join(KO, 'geom', 'knuckle_base.brep'))
keep = rec.get('keep', 0.0)
IK = K.common(keep_prims(keep))
log('original ∩ keep(%.1f): V %.0f  faces %d  valid %s' % (keep, mesh_volume(IK), len(IK.Faces), IK.isValid()))
info['keep'] = dict(volume=mesh_volume(IK), faces=len(IK.Faces), n_solids=len(IK.Solids))

# ---------------------------------------------------------------- 5. 내보내기
# 높이장 몸통 ∪ 유지 영역, 가공 절삭은 OCC 불리언으로 하지 않는다: 높이장 B-spline 면 몸통은 IK 6조각 중 2조각(허브·스트럿 클램프)과,
# 해석적 유지 프리미티브(원기둥·상자)와도 합집합이 빈 결과나 엉뚱한 체적을 낸다(퍼지 0.01·0.05, 극점 242²→164² 모두 같음 — HANDOFF 14절).
# 테셀레이션끼리 메시 불리언(manifold3d)으로 (H ∪ (K ∩ P)) − (T − K) 를 만들면 원본 면이 겹치는 곳에 비다양체 모서리·0.05 mm 살이 생겼다.
# → 경로 B3: make_shape.py 에 KN_FT_MESH=<_hf.stl> 을 주어 설계 살 fT 만 이 몸통의 부호거리로 바꾸고 나머지(유지 살·허용 공간·
#   가는 살 제거·가공 여유)는 c8_g 와 같게: KN_FT_MESH=<_hf.stl> bash scripts/cast_geom.sh <이름> <run_dir> <offset: 질량 맞춤, c8_g 는 0.35> 8 <out 이름>.
H.exportBrep(OUT + '_hf.brep')
H.exportStep(OUT + '_hf.step')
IK.exportBrep(OUT + '_keep.brep')
MeshPart.meshFromShape(Shape=H, LinearDeflection=0.05, AngularDeflection=math.radians(5.0), Relative=False).write(OUT + '_hf.stl')
kinds = {}
for f in H.Faces:
    k = f.Surface.__class__.__name__
    kinds[k] = kinds.get(k, 0) + 1
info['heightfield'].update(face_kinds=kinds, step_mb=os.path.getsize(OUT + '_hf.step') / 1e6)
info['seconds'] = time.time() - t0
json.dump(info, open(OUT + '_hf.json', 'w', encoding='utf-8'), indent=1)
log('done: heightfield body %s (%.1f MB STEP), keep V %.0f' % (kinds, info['heightfield']['step_mb'], info['keep']['volume']))

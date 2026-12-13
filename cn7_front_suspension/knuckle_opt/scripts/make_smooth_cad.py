# -*- coding: utf-8 -*-
"""최적 형상(높이장 주조 형상)을 원본 CAD 위에 매끈한 B-spline 면으로 다시 그린 보여 주기용 CAD (freecadcmd 로 실행).

  1) 원본 CAD 의 테셀레이션과 최적 형상 메시를 빼기 방향(Y)으로 투영해 X–Z 격자(SC_HG)마다 Y 외피 [lo, hi] 를 낸다(0 = 원본, 1 = 최적).
  2) 바꿀 영역 = 열림( 두 외피가 다 있고 어느 한쪽 면이라도 SC_DMIN 넘게 다른 기둥 ∪ 한쪽에만 있는 기둥 ) − 보호 기둥(2칸 넓힘),
     연결 영역마다 면적 SC_AMIN 이상. 보호 기둥:
       · Y 축 원기둥 체결부(볼트 보스·캘리퍼 러그·ABS, 반지름 + SC_PROT)와 만나는 기둥 — 벽이 Y 와 나란해서 새 기둥 벽이
         그 옆을 0.0x mm 로 스치면 얇은 조각이 생겨 gmsh 가 실패한다(피처를 원본에 얹던 첫 방식에서 실측).
         허브 하우징은 베어링 구멍 + 5 mm(make_brep_hf.keep_prims 의 반지름)까지만 막는다 — 하우징 벽(반지름 54) 안쪽에 기둥 벽이 서고,
         최적 형상이 하우징 바깥 둘레에 붙인 테두리 살을 살린다(하우징 반지름 + SC_PROT 로 막으면 이것이 빠져 볼조인트·캘리퍼 강성이 떨어졌다).
       · 어느 한쪽 형상이라도 Y 로 두 조각 이상인 기둥(볼조인트·타이로드 구멍 등) — 아래 4) 는 기둥마다 한 구간으로 채우기 때문이다.
         스트럿 클램프 볼트 구멍(X 축) 때문에 두 조각인 띠는 예외로 바꾸고, 4) 끝에서 구멍을 원래 축·반지름으로 다시 뚫는다
         (보호하면 넥을 가로지르는 원본 블록 띠가 남는다).
  3) 영역마다 최적 외피 lo1·hi1 을 양방향 평활(공간 σ SC_BS, 높이 σ SC_BR, 3회 — 바닥 굴곡은 펴고 포켓 벽 같은 단차는 남긴다)하고
     두께 하한 SC_TMIN 을 둔 뒤, 조화 연장 → 가우스 σ SC_SIGF → 매듭 간격 SC_KS 의 3차 최소제곱 B-spline 위·아래 면 St·Sb((u, v) = (x, z)).
     기둥 P = 영역(원본 윤곽 밖 빈 기둥 쪽으로 2칸 넓힘)의 흐린 0.5 등치선 → 주기 B-spline → Y 돌출.
  4) 결과 = (원본 − ΣP) ∪ Σ(P ∩ Sb 위 ∩ St 아래 ∩ O1),  O1 = 최적 형상 윤곽 기둥.
     영역 안의 원본 살은 통째로 들어내고 새 몸통으로 채운다 — 원본과 새 몸통이 만나는 면은 같은 기둥 벽 하나뿐이라, 맞춘 면이 원본 면을
     스치며 생기는 얇은 조각이 없다(면마다 깎고 붙이는 방식은 이것으로 실패했다). 넓힌 기둥 벽은 공기 중에 서고, 새 몸통의 바깥 벽은 O1 이 정한다.
     그다음 스트럿 클램프 볼트 구멍을 다시 뚫는다. 실패한 불리언은 퍼지 허용치를 주어 다시 한다. 떨어져 나간 작은 조각은 버린다.
  보호 기둥과 바뀌지 않은 곳은 원본 CAD 면 그대로다. 포켓 벽은 면의 가파른 경사로, 덧살·웹·관통 절단은 외피 차이로 함께 나온다.
  보여 주기용이다 — c8_g 에 기본값으로 돌린 결과(c8_g_sc5)는 4.302 kg, 강성비 기하평균 0.92·최저 0.61 로 c8_g(1.00·0.54)와 다르다(HANDOFF 16절).

  환경변수 KN_KO(knuckle_opt), SC_OUT(출력 경로, 확장자 없이), [SC_SHAPE=geom/pipe/c8_g_tess.stl]
           [SC_HG=1.25] [SC_DMIN=1] [SC_AMIN=75] [SC_SIGO=2.5] [SC_SIGF=2.5] [SC_KS=8] [SC_BS=6] [SC_BR=3] [SC_TMIN=9] [SC_PROT=2]
  산출: <OUT>.brep/.step/.stl, <OUT>.json(영역·질량·면 수), <OUT>_maps.npz(외피·영역·결과 외피 어림)
"""
import json
import math
import os
import time

import numpy as np
from scipy import ndimage
import contourpy
from matplotlib.path import Path as MPath
import FreeCAD
import Mesh
import MeshPart
import Part

V = FreeCAD.Vector
KO, OUT = os.environ['KN_KO'], os.environ['SC_OUT']
E = lambda k, d: type(d)(os.environ.get('SC_' + k, d))
SHAPE = E('SHAPE', 'geom/pipe/c8_g_tess.stl')
HG, DMIN, AMIN, SIGO, SIGF, KS = E('HG', 1.25), E('DMIN', 1.0), E('AMIN', 75.0), E('SIGO', 2.5), E('SIGF', 2.5), E('KS', 8.0)
BS, BR, TMIN, PROT_M = E('BS', 6.0), E('BR', 3.0), E('TMIN', 9.0), E('PROT', 2.0)
RHO = 7.1e-6                                                     # kg/mm³
t0 = time.time()


def log(msg):
    print('[%5.0f s] %s' % (time.time() - t0, msg), flush=True)


def mesh_volume(shp):
    """테셀레이션 체적 — B-spline 면이 있으면 Shape.Volume 이 틀릴 수 있다(make_brep_hf.py)"""
    return MeshPart.meshFromShape(Shape=shp, LinearDeflection=0.02, AngularDeflection=math.radians(5.0), Relative=False).Volume


# ---------------------------------------------------------------- 1. 외피
base = Part.Shape()
base.read(os.path.join(KO, 'geom', 'knuckle_base.brep'))
bb = base.BoundBox
xs = np.arange(bb.XMin - 5.0 + HG / 2, bb.XMax + 5.0, HG)
zs = np.arange(bb.ZMin - 5.0 + HG / 2, bb.ZMax + 5.0, HG)


def triangles(m):
    pts, fac = m.Topology
    P = np.array([(p.x, p.y, p.z) for p in pts])
    return P[np.array(fac)]


def envelope(T):
    """삼각형 (n, 3, 3) → 격자점마다 Y 의 최소·최대(없으면 ±inf)와 Y 선의 면 교차 수(닫힌 메시면 2 × 구간 수)"""
    lo, hi = np.full((len(xs), len(zs)), np.inf), np.full((len(xs), len(zs)), -np.inf)
    cnt = np.zeros((len(xs), len(zs)), int)
    for t in T:
        q = t[:, [0, 2]]
        i0, i1 = np.searchsorted(xs, q[:, 0].min()), np.searchsorted(xs, q[:, 0].max())
        k0, k1 = np.searchsorted(zs, q[:, 1].min()), np.searchsorted(zs, q[:, 1].max())
        if i0 == i1 or k0 == k1:
            continue
        a, b, c = q
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12:
            continue
        X, Z = np.meshgrid(xs[i0:i1], zs[k0:k1], indexing='ij')
        w0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Z - c[1])) / den
        w1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Z - c[1])) / den
        w2 = 1.0 - w0 - w1
        ins = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
        y = w0 * t[0, 1] + w1 * t[1, 1] + w2 * t[2, 1]
        sl = (slice(i0, i1), slice(k0, k1))
        lo[sl] = np.where(ins, np.minimum(lo[sl], y), lo[sl])
        hi[sl] = np.where(ins, np.maximum(hi[sl], y), hi[sl])
        cnt[sl] += ins
    return lo, hi, cnt


lo0, hi0, n0 = envelope(triangles(MeshPart.meshFromShape(Shape=base, LinearDeflection=0.05, AngularDeflection=math.radians(10.0), Relative=False)))
lo1, hi1, n1 = envelope(triangles(Mesh.Mesh(os.path.join(KO, SHAPE))))
o0, o1 = np.isfinite(lo0), np.isfinite(lo1)
both = o0 & o1
log('envelopes on %d x %d grid (%.2f mm)' % (len(xs), len(zs), HG))

# ---------------------------------------------------------------- 2. 체결부 보호 영역과 바꿀 영역
def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def protection(m):
    """체결부 보호 솔리드 — Y 축 원기둥을 Y 전 범위로: 허브는 베어링 구멍 + 5, 볼트 보스·캘리퍼 러그·ABS 는 make_brep_hf.keep_prims(0) + m"""
    pts = json.load(open(os.path.join(KO, 'points.json'), encoding='utf-8'))
    hub, cal, ab = pts['hub'], pts['cal'], pts['abs']

    def ythrough(c, axis, r):
        a = unit(axis)
        a = a if a[1] > 0 else -a
        c = np.asarray(c, float)
        c0 = c + a * ((bb.YMin - 30.0 - c[1]) / a[1])
        return Part.makeCylinder(r, (bb.YMax - bb.YMin + 60.0) / a[1], V(*c0), V(*a))
    P = [ythrough(hub['c_out'], hub['axis'], hub['bore_r'] + 5.0)]
    for b in hub['bolts']:
        P.append(ythrough(b['c0'], np.subtract(b['c1'], b['c0']), b['r_boss'] + 0.5 + m))
    for lug in cal['lugs']:
        P.append(ythrough(lug['c0'], np.subtract(lug['c1'], lug['c0']), lug['r'] + 0.5 + m))
    P.append(ythrough(ab['c0'], np.subtract(ab['c1'], ab['c0']), ab['r'] + 1.0 + m))
    return P[0].fuse(P[1:])


def strut_holes(dr=0.0, ext=25.0):
    """스트럿 클램프 볼트 구멍(원본과 같은 축·반지름, 양쪽으로 ext 늘림)"""
    out = []
    for q in json.load(open(os.path.join(KO, 'points.json'), encoding='utf-8'))['strut']['holes']:
        a0, a1 = np.asarray(q['a0'], float), np.asarray(q['a1'], float)
        u = unit(a1 - a0)
        out.append(Part.makeCylinder(q['r'] + dr, float(np.linalg.norm(a1 - a0)) + 2 * ext, V(*(a0 - u * ext)), V(*u)))
    return out[0].fuse(out[1:]) if len(out) > 1 else out[0]


PROT = protection(PROT_M)
EX = np.zeros(o0.shape, bool)                                    # 보호 솔리드와 만나는 원본 기둥
for i, k in zip(*np.nonzero(o0)):
    for y in np.linspace(lo0[i, k], hi0[i, k], max(int((hi0[i, k] - lo0[i, k]) / 2.0) + 2, 2)):
        if PROT.isInside(V(xs[i], y, zs[k]), 1e-6, True):
            EX[i, k] = True
            break
HOLES = strut_holes()
HC = np.zeros(o0.shape, bool)                                    # 스트럿 볼트 구멍(반지름 + 1)을 지나는 기둥
H1 = strut_holes(1.0)
for i, k in zip(*np.nonzero(o0)):
    for y in np.linspace(lo0[i, k], hi0[i, k], max(int((hi0[i, k] - lo0[i, k]) / 2.0) + 2, 2)):
        if H1.isInside(V(xs[i], y, zs[k]), 1e-6, True):
            HC[i, k] = True
            break
MULTI = ndimage.binary_opening((n0 >= 4) | (n1 >= 4), iterations=1)   # Y 로 두 조각 이상(모서리에 걸린 한두 칸은 열림으로 뺀다)
lab, n = ndimage.label(MULTI)
MULTI &= ~np.isin(lab, np.unique(lab[HC & MULTI]))               # 스트럿 볼트 구멍 띠는 바꾼다(끝에서 구멍을 다시 뚫는다)
with np.errstate(invalid='ignore'):
    chg = both & ((np.abs(hi1 - hi0) > DMIN) | (np.abs(lo1 - lo0) > DMIN))
M = ndimage.binary_opening(chg | (o0 ^ o1), iterations=1) & ~ndimage.binary_dilation(EX | MULTI, iterations=2)
lab, n = ndimage.label(M)
regs = []
for j in range(1, n + 1):
    R = lab == j
    if R.sum() * HG * HG >= AMIN:
        regs.append(dict(mask=R, area_cm2=float(R.sum() * HG * HG / 100)))
regs.sort(key=lambda r: -r['area_cm2'])
for j, r in enumerate(regs):
    r['name'] = 'R%d' % j
log('protected columns: fasteners %.1f cm2, multi-interval %.1f cm2 (strut-hole bands released); regions %d: %s' % (EX.sum() * HG * HG / 100, MULTI.sum() * HG * HG / 100, len(regs),
    ', '.join('%s %.1f cm2' % (r['name'], r['area_cm2']) for r in regs)))

# ---------------------------------------------------------------- 3. 면과 기둥
def bilateral(Z, valid, iters=3):
    """valid 칸끼리의 양방향 평활(공간 σ BS, 높이 σ BR) — 굴곡은 펴고 BR 의 몇 배 넘는 단차는 남긴다"""
    r = int(math.ceil(2.0 * BS / HG))
    out = np.where(valid, Z, 0.0)
    for _ in range(iters):
        P, Vp = np.pad(out, r), np.pad(valid, r)
        num, den = np.zeros_like(out), np.zeros_like(out)
        for di in range(-r, r + 1):
            for dk in range(-r, r + 1):
                ws = math.exp(-(di * di + dk * dk) * HG * HG / (2.0 * BS * BS))
                if ws < 1e-3:
                    continue
                Zs = P[r + di:r + di + out.shape[0], r + dk:r + dk + out.shape[1]]
                vs = Vp[r + di:r + di + out.shape[0], r + dk:r + dk + out.shape[1]]
                w = ws * np.exp(-(Zs - out) ** 2 / (2.0 * BR * BR)) * vs
                num += w * Zs
                den += w
        out = np.where(valid & (den > 0), num / np.maximum(den, 1e-12), 0.0)
    return out


hb, lb = bilateral(hi1, o1), bilateral(lo1, o1)
with np.errstate(invalid='ignore'):                              # 두께 하한 — 위·아래 면을 따로 맞추면 얇은 웹이 뚫릴 수 있다
    mc, th = 0.5 * (hb + lb), np.maximum(hb - lb, TMIN)
hb, lb = np.where(o1, mc + 0.5 * th, 0.0), np.where(o1, mc - 0.5 * th, 0.0)
log('bilateral smoothing + thickness >= %.1f: |change| p50 %.2f p99 %.2f mm' % (TMIN, np.percentile(np.abs(hb - hi1)[o1], 50), np.percentile(np.abs(hb - hi1)[o1], 99)))


def harmonic_fill(Z, known):
    """known 밖의 칸을 조화 연장(이산 라플라스 = 0, 가장자리 노이만) — make_brep_hf.py 와 같다"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve
    n1, n2 = Z.shape
    unk = ~known
    num = -np.ones(Z.shape, int)
    num[unk] = np.arange(unk.sum())
    rows, cols, vals = [], [], []
    rhs, deg = np.zeros(unk.sum()), np.zeros(unk.sum())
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


MARGIN = int(round(8.0 / HG))
Y_LO, Y_HI = bb.YMin - 15.0, bb.YMax + 15.0


def surface(R, data, known):
    """영역 R 의 data(known 칸)를 조화 연장 → 가우스 → 최소제곱 B-spline 면(극점은 Greville 점). (면, 창, 격자 평가값)"""
    from scipy.interpolate import make_lsq_spline, BSpline
    I, K = np.nonzero(R)
    wi = slice(max(I.min() - MARGIN, 0), min(I.max() + MARGIN + 1, len(xs)))
    wk = slice(max(K.min() - MARGIN, 0), min(K.max() + MARGIN + 1, len(zs)))
    kn = (R & known)[wi, wk]
    Z = ndimage.gaussian_filter(harmonic_fill(np.where(kn, data[wi, wk], 0.0), kn), SIGF / HG, mode='nearest')
    x, z = xs[wi], zs[wk]
    nk = lambda a: max(int(round((a[-1] - a[0]) / KS)), 1)
    kv = lambda a: np.r_[[a[0]] * 4, np.linspace(a[0], a[-1], nk(a) + 1)[1:-1], [a[-1]] * 4]
    tx, tz = kv(x), kv(z)
    C = make_lsq_spline(x, make_lsq_spline(z, Z.T, tz, k=3).c.T, tx, k=3).c
    nu, nv = C.shape
    gx = np.array([tx[i + 1:i + 4].mean() for i in range(nu)])
    gz = np.array([tz[j + 1:j + 4].mean() for j in range(nv)])
    ku, mu = np.unique(tx, return_counts=True)
    kq, mq = np.unique(tz, return_counts=True)
    srf = Part.BSplineSurface()
    srf.buildFromPolesMultsKnots([[V(gx[i], C[i, j], gz[j]) for j in range(nv)] for i in range(nu)], mu.tolist(), mq.tolist(), ku.tolist(), kq.tolist(), False, False, 3, 3)
    return srf, (wi, wk), BSpline(tz, BSpline(tx, C, 3)(x).T, 3)(z).T


def slab(srf, sg):
    """면에서 sg·Y 쪽으로 뻗은 두꺼운 판(기둥 안에서 면 바깥 반공간을 대신한다)"""
    return Part.Face(srf).extrude(V(0, sg * 400.0, 0))


def prism(R):
    """영역 마스크 → 흐린 0.5 등치선(닫힌 고리, 2 mm 간격으로 다시 뽑음) → 주기 B-spline → Y 돌출(구멍 고리는 뺀다)"""
    G = ndimage.gaussian_filter(np.pad(R, 8).astype(float), SIGO / HG)
    xp, zp = xs[0] + (np.arange(G.shape[0]) - 8) * HG, zs[0] + (np.arange(G.shape[1]) - 8) * HG
    loops = []
    for L in contourpy.contour_generator(x=zp, y=xp, z=G, line_type='Separate').lines(0.5):
        P = np.stack([L[:, 1], L[:, 0]], 1)
        if np.linalg.norm(P[0] - P[-1]) > 1e-6:
            continue
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        if s[-1] < 15.0:
            continue
        t = np.linspace(0, s[-1], max(int(s[-1] / 2.0), 10), endpoint=False)
        loops.append(np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1))
    depth = [sum(MPath(np.vstack([q2, q2[:1]])).contains_point(q[0]) for j, q2 in enumerate(loops) if j != i) for i, q in enumerate(loops)]
    solid = None
    for Q, dpt in sorted(zip(loops, depth), key=lambda t: t[1]):
        cv = Part.BSplineCurve()
        cv.interpolate(Points=[V(x, Y_LO, z) for x, z in Q], PeriodicFlag=True)
        pr = Part.Face(Part.Wire(cv.toShape())).extrude(V(0, Y_HI - Y_LO, 0))
        if dpt % 2 == 0:
            solid = pr if solid is None else solid.fuse(pr)
        elif solid is not None:
            solid = solid.cut(pr)
    return solid, len(loops)


O1, nO1 = prism(ndimage.binary_opening(o1, iterations=1))
log('optimized-shape outline prism: loops %d valid %s' % (nO1, O1.isValid()))
Ftop, Fbot = np.where(o0, hi0, np.nan), np.where(o0, lo0, np.nan)   # 결과의 Y 외피 어림(격자)
for r in regs:
    R = r['mask']
    r['prism'], r['loops'] = prism(R | (ndimage.binary_dilation(R, iterations=2) & ~o0))
    st, (wi, wk), et = surface(R, hb, o1)
    sb, _, eb = surface(R, lb, o1)
    r['body'] = r['prism'].common(slab(sb, 1.0)).common(slab(st, -1.0)).common(O1)
    r['poles'] = [[st.NbUPoles, st.NbVPoles], [sb.NbUPoles, sb.NbVPoles]]
    kn = (R & o1)[wi, wk]
    r['fit_abs_p50_p99'] = [[float(np.percentile(np.abs(e - f[wi, wk])[kn], q)) for q in (50, 99)] for e, f in ((et, hi1), (eb, lo1))]
    m = (ndimage.gaussian_filter(R.astype(float), SIGO / HG) > 0.5)[wi, wk]
    Ftop[wi, wk][m], Fbot[wi, wk][m] = et[m], eb[m]
    log('%-3s loops %d  poles top %s bot %s  body valid %s solids %d  |surface - optimized| p50/p99 top %.2f/%.2f bot %.2f/%.2f mm' % (
        r['name'], r['loops'], r['poles'][0], r['poles'][1], r['body'].isValid(), len(r['body'].Solids), *r['fit_abs_p50_p99'][0], *r['fit_abs_p50_p99'][1]))

# ---------------------------------------------------------------- 4. (원본 − 기둥) ∪ 새 몸통
def apply(res, t, op):
    """불리언 하나 — 결과가 유효하지 않으면 퍼지 1e-3, 1e-2 로 다시. (결과 또는 None, 퍼지)"""
    for fz in (0.0, 1e-3, 1e-2):
        try:
            r2 = (res.fuse(t, fz) if op == 'fuse' else res.cut(t, fz)) if fz else (res.fuse(t) if op == 'fuse' else res.cut(t))
        except Exception:
            continue
        if r2.isValid():
            return r2, fz
    return None, None


res = base
for op, key in (('cut', 'prism'), ('fuse', 'body')):
    for r in regs:
        t = r[key]
        if not t.Solids or (op == 'fuse' and not r.get('cut_ok')):
            continue
        r2, fz = apply(res, t, op)
        r[op + '_ok'] = r2 is not None
        if r2 is not None:
            res = r2
            if fz:
                r[op + '_fuzzy'] = fz
        log('%-4s %-3s: %s' % (op, r['name'], 'valid solids %d faces %d%s' % (len(r2.Solids), len(r2.Faces), ' fuzzy %g' % fz if fz else '') if r2 is not None else 'FAILED'))
r2, fz = apply(res, HOLES, 'cut')
holes_ok = r2 is not None
if holes_ok:
    res = r2
log('re-drill strut holes: %s' % ('valid solids %d faces %d%s' % (len(r2.Solids), len(r2.Faces), ' fuzzy %g' % fz if fz else '') if holes_ok else 'FAILED'))
sol = sorted(res.Solids, key=lambda s: -s.Volume)
extra = sum(s.Volume for s in sol[1:])
if len(sol) > 1:
    log('dropping %d small solids (%.0f mm3)' % (len(sol) - 1, extra))
    res = sol[0]
try:
    rr = res.removeSplitter()
    if rr.isValid() and len(rr.Solids) == 1:
        res = rr
except Exception:
    pass

VB, VR = mesh_volume(base), mesh_volume(res)
with np.errstate(invalid='ignore'):
    web = (Ftop - Fbot)[M & o1]
info = dict(shape=SHAPE, params=dict(hg=HG, dmin=DMIN, amin=AMIN, sigo=SIGO, sigf=SIGF, ks=KS, bs=BS, br=BR, tmin=TMIN, prot=PROT_M),
            regions=[{k: v for k, v in r.items() if k not in ('mask', 'prism', 'body')} for r in regs], dropped_solids_mm3=float(extra), holes_redrilled=holes_ok,
            valid=bool(res.isValid()), n_solids=len(res.Solids), faces=len(res.Faces), face_kinds={},
            V_base=VB, V=VR, mass_kg=VR * RHO, mass_base_kg=VB * RHO, dmass_pct=100 * (VR / VB - 1),
            web_min=float(np.nanmin(web)), web_p1=float(np.nanpercentile(web, 1)), seconds=0.0)
for f in res.Faces:
    info['face_kinds'][f.Surface.__class__.__name__] = info['face_kinds'].get(f.Surface.__class__.__name__, 0) + 1
log('result: valid %s solids %d faces %d %s  mass %.3f kg (base %.3f, %+.1f %%)  web in regions min %.1f p1 %.1f' % (
    info['valid'], info['n_solids'], info['faces'], info['face_kinds'], info['mass_kg'], info['mass_base_kg'], info['dmass_pct'], info['web_min'], info['web_p1']))
res.exportBrep(OUT + '.brep')
res.exportStep(OUT + '.step')
MeshPart.meshFromShape(Shape=res, LinearDeflection=0.05, AngularDeflection=math.radians(8.0), Relative=False).write(OUT + '.stl')
info['seconds'] = time.time() - t0
json.dump(info, open(OUT + '.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
labs = np.zeros(o0.shape, int)
for j, r in enumerate(regs):
    labs[r['mask']] = j + 1
np.savez_compressed(OUT + '_maps.npz', xs=xs, zs=zs, lo0=lo0, hi0=hi0, lo1=lo1, hi1=hi1, n0=n0, n1=n1, EX=EX, MULTI=MULTI, labels=labs, Ftop=Ftop, Fbot=Fbot)
log('wrote %s.{brep,step,stl,json} and _maps.npz' % OUT)

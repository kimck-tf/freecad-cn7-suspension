# -*- coding: utf-8 -*-
"""형상 품질 검사 — B-rep 쪽 항목 (freecadcmd 로 실행). 보고서 reports/너클 최적화 고도화와 양산 곡면화.md 3.2절의 1·4·5·6·7·8·10번.

  환경변수  GQ_IN     입력 .brep / .step
            GQ_OUT    결과 json
            GQ_TESS   (선택) 거리·주조성 실측용 테셀레이션 stl 출력 경로
            GQ_FIELDS (선택) cast_fields.npz — 있으면 분할면 y_p = (top + bot)/2 를 기준으로 부호 있는 구배도 잰다
            GQ_ROUNDTRIP=0 이면 STEP 왕복(10번)을 건너뛴다

  면 분류: 면(또는 테셀레이션 삼각형)의 대표점이 가공 공구(tools.json) 안 또는 0.5 mm 안이면 '가공면', 나머지는 '주조면'.
           대각 20 mm 넘는 면은 UV 7×7 격자점의 과반으로 정한다(면 몇 장짜리 NURBS 몸통에서 한 점 분류는 면 전체를 가공면으로 만든다).
  5번 연속성: 두 면이 공유하는 모서리마다 3점에서 양쪽 면의 바깥 법선 사이 각. 0.5° 미만 = G1, 10° 초과 = 날카로운 모서리.
  7번 구배: 주조면 삼각형의 법선 n 과 빼기 방향 Y 사이 — 구배각 = asin(|n·ŷ|) (벽이 Y 와 평행하면 0°).
           GQ_FIELDS 가 있으면 부호 = sign(y − y_p)·(n·ŷ) — 음수는 분할면에서 빠지지 않는 면(언더컷 쪽).
           패싯 형상에서는 구배 0° 인 수직 벽의 삼각형 법선이 ± 로 흩어져 '< 0°'·'< −1°' 비율의 대부분이 잡음이다 — 실제 언더컷 후보는 '< −5°' 로 본다.
  8번 곡률 반경: 평면이 아닌 면의 UV 격자 표본(약 1 mm 간격, 면당 최대 300²) 가운데 주조면 위의 점에서 1/max|κ|
           (표본점마다 가공면 여부를 가린다. 평면 패싯의 꺾임은 5번의 날카로운 모서리로 센다).
  10번 STEP 왕복: 체적은 같은 조건의 테셀레이션 체적끼리 비교한다(B-spline 면이 많으면 Shape.Volume 이 틀려 가짜 차이가 난다).
"""
import json
import math
import os
import tempfile
import time

import numpy as np
import FreeCAD
import MeshPart
import Part

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if '__file__' in globals() else os.environ['KN_KO']
RHO = 7.1e-9
t0 = time.time()
src, out = os.environ['GQ_IN'], os.environ['GQ_OUT']
tess_out, fields = os.environ.get('GQ_TESS'), os.environ.get('GQ_FIELDS')


def log(msg):
    print('[%5.0f s] %s' % (time.time() - t0, msg), flush=True)


def tools_sdf(P):
    """가공 공구 합집합의 안쪽 거리(안쪽 +) — make_shape.tools_sdf 와 같은 정의"""
    P = np.atleast_2d(P)
    d = np.full(len(P), -1e9)
    for t in json.load(open(os.path.join(KO, 'tools.json'), encoding='utf-8')):
        if t['type'] == 'cyl':
            a0, a1 = np.asarray(t['a0'], float), np.asarray(t['a1'], float)
            L = np.linalg.norm(a1 - a0)
            u = (a1 - a0) / L
            w = P - a0
            s = w @ u
            rad = np.linalg.norm(w - np.outer(s, u), axis=1)
            r = t['r0'] + (t['r1'] - t['r0']) * np.clip(s / L, 0.0, 1.0)
            d = np.maximum(d, np.minimum(np.minimum(r - rad, s), L - s))
        else:
            loc = np.abs((P - np.asarray(t['c'])) @ np.stack([t['ex'], t['ey'], t['ez']], axis=1))
            d = np.maximum(d, (np.asarray(t['half']) - loc).min(axis=1))
    return d


def stats(a, w=None):
    a = np.asarray(a, float)
    if len(a) == 0:
        return None
    return dict(n=int(len(a)), min=float(a.min()), p1=float(np.percentile(a, 1)), p5=float(np.percentile(a, 5)),
                p50=float(np.percentile(a, 50)), max=float(a.max()))


shape = Part.read(src)
sols = shape.Solids
sol = max(sols, key=lambda s: s.Volume) if sols else shape
FACES = sol.Faces                                         # sol.Faces 는 부를 때마다 목록을 새로 만든다 — 한 번만
log('read %s: solids %d shells %d faces %d' % (os.path.basename(src), len(sols), len(shape.Shells), len(shape.Faces)))
info = dict(source=src)

# --- 1. 유효·수밀
try:
    shape.check(False)
    chk = 'ok'
except Exception as e:                                   # BRepCheck 가 찾은 문제를 문자열로 남긴다
    chk = str(e)[:400]
info['valid'] = dict(isValid=bool(shape.isValid()), check=chk, n_solids=len(sols), n_shells=len(shape.Shells),
                     shells_closed=[bool(s.isClosed()) for s in shape.Shells])

# --- 4·6. 체적·질량, 면 수와 종류
kinds = {}
for f in FACES:
    k = f.Surface.__class__.__name__
    kinds[k] = kinds.get(k, 0) + 1
info['volume'] = dict(volume=sol.Volume, mass_kg=sol.Volume * RHO * 1e3, area=sol.Area)
info['faces'] = dict(n=len(FACES), kinds=kinds, n_edges=len(sol.Edges))
log('valid %s  V %.0f  faces %d' % (info['valid']['isValid'], sol.Volume, len(sol.Faces)))

# --- 면 분류(가공면 / 주조면): 면 위의 한 점(UV 중앙이 면 밖이면 첫 모서리 중점), 대각 20 mm 넘는 면은 UV 7×7 격자점의 과반
fpt, fidx = [], []
for fi, f in enumerate(FACES):
    u0, u1, v0, v1 = f.ParameterRange
    q = []
    if f.BoundBox.DiagonalLength > 20.0:
        q = [f.valueAt(u, v) for u in np.linspace(u0, u1, 9)[1:-1] for v in np.linspace(v0, v1, 9)[1:-1] if f.isPartOfDomain(u, v)]
    if not q:
        um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        q = [f.valueAt(um, vm) if f.isPartOfDomain(um, vm) else f.Edges[0].valueAt(0.5 * sum(f.Edges[0].ParameterRange))]
    fpt += [(p.x, p.y, p.z) for p in q]
    fidx += [fi] * len(q)
fidx = np.asarray(fidx)
machined = np.bincount(fidx, weights=tools_sdf(np.asarray(fpt)) > -0.5, minlength=len(FACES)) > 0.5 * np.bincount(fidx, minlength=len(FACES))
info['faces'].update(n_machined=int(machined.sum()), n_cast=int((~machined).sum()))

# --- 5. 면 사이 연속성
emap = {}
for fi, f in enumerate(FACES):
    for e in f.Edges:
        emap.setdefault(e.hashCode(), [e, set()])[1].add(fi)
nonmanifold, rows = 0, []
for e, fs in emap.values():
    if len(fs) != 2:
        nonmanifold += len(fs) > 2
        continue
    if e.Degenerated or e.Length < 1e-6:
        continue
    fa, fb = (FACES[i] for i in fs)
    a0, a1 = e.ParameterRange
    worst = 0.0
    for t in (0.25, 0.5, 0.75):
        p = e.valueAt(a0 + t * (a1 - a0))
        try:
            na = fa.normalAt(*fa.Surface.parameter(p))
            nb = fb.normalAt(*fb.Surface.parameter(p))
            worst = max(worst, math.degrees(math.acos(max(-1.0, min(1.0, na.dot(nb))))))
        except Exception:
            worst = max(worst, 180.0)
    ia, ib = sorted(fs)
    rows.append((worst, e.Length, int(machined[ia]) + int(machined[ib])))
A = np.asarray(rows) if rows else np.zeros((0, 3))
cont = dict(n_shared_edges=len(rows), n_nonmanifold_edges=nonmanifold)
for name, sel in (('cast_cast', A[:, 2] == 0), ('cast_machined', A[:, 2] == 1), ('machined_machined', A[:, 2] == 2)):
    a = A[sel]
    cont[name] = dict(n=int(len(a)), length=float(a[:, 1].sum()),
                      g1_n=int((a[:, 0] < 0.5).sum()), g1_len=float(a[a[:, 0] < 0.5, 1].sum()),
                      soft_n=int(((a[:, 0] >= 0.5) & (a[:, 0] <= 10.0)).sum()),
                      sharp_n=int((a[:, 0] > 10.0).sum()), sharp_len=float(a[a[:, 0] > 10.0, 1].sum()),
                      angle_p50=float(np.percentile(a[:, 0], 50)) if len(a) else None,
                      angle_max=float(a[:, 0].max()) if len(a) else None)
info['continuity'] = cont
log('continuity: cast-cast edges %d, G1 %d, sharp %d' % (cont['cast_cast']['n'], cont['cast_cast']['g1_n'], cont['cast_cast']['sharp_n']))

# --- 테셀레이션(구배·거리·주조성 실측용)
mesh = MeshPart.meshFromShape(Shape=sol, LinearDeflection=0.02, AngularDeflection=math.radians(5.0), Relative=False)
pts, tri = mesh.Topology
P = np.asarray([(p.x, p.y, p.z) for p in pts])
T = np.asarray(tri, int)
if tess_out:
    mesh.write(tess_out)
v0, v1, v2 = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
cr = np.cross(v1 - v0, v2 - v0)
ar = 0.5 * np.linalg.norm(cr, axis=1)
if np.sum(np.einsum('ij,ij->i', v0, np.cross(v1, v2))) < 0:   # 바깥 방향이 되게
    cr = -cr
nrm = cr / np.maximum(2.0 * ar, 1e-30)[:, None]
cen = (v0 + v1 + v2) / 3.0
tcast = tools_sdf(cen) <= -0.5
vol_mesh = abs(np.einsum('ij,ij->i', v0, np.cross(v1, v2)).sum()) / 6.0
info['tessellation'] = dict(n_triangles=int(len(T)), deflection=0.02, closed=bool(mesh.isSolid()), components=int(mesh.countComponents()),
                            cast_area=float(ar[tcast].sum()), machined_area=float(ar[~tcast].sum()))
# B-spline 면이 많으면 Shape.Volume(가우스 적분)이 수 % 틀린다 → 닫힌 테셀레이션의 체적을 함께 적고, 닫혔으면 질량은 그것으로
info['volume'].update(volume_mesh=vol_mesh, mass_kg_mesh=vol_mesh * RHO * 1e3)
if mesh.isSolid():
    info['volume']['mass_kg'] = vol_mesh * RHO * 1e3
log('tessellation %d triangles  closed %s  V(mesh) %.0f  V(brep) %.0f' % (len(T), mesh.isSolid(), vol_mesh, sol.Volume))

# --- 7. 구배
ny = nrm[tcast, 1]
w, Ac = ar[tcast], ar[tcast].sum()
dr = np.degrees(np.arcsin(np.clip(np.abs(ny), 0.0, 1.0)))
draft = dict(cast_area=float(Ac), unsigned_area_frac={'<%g' % th: float(w[dr < th].sum() / Ac) for th in (0.5, 1.0, 2.0, 3.0)})
if fields:
    c = np.load(fields)
    fp, h, o = c['fp'], float(c['h']), np.asarray(c['origin'], float)
    yp = np.where(fp, 0.5 * (c['top'] + c['bot']), np.nan)
    from scipy import ndimage
    idx = ndimage.distance_transform_edt(~fp, return_distances=False, return_indices=True)
    yp = yp[idx[0], idx[1]]
    ix = np.clip(np.floor((cen[tcast, 0] - o[0]) / h).astype(int), 0, fp.shape[0] - 1)
    iz = np.clip(np.floor((cen[tcast, 2] - o[2]) / h).astype(int), 0, fp.shape[1] - 1)
    s = np.sign(cen[tcast, 1] - yp[ix, iz]) * ny
    ds = np.degrees(np.arcsin(np.clip(s, -1.0, 1.0)))
    draft['signed_area_frac'] = {'<%g' % th: float(w[ds < th].sum() / Ac) for th in (0.0, 0.5, 1.0, 2.0)}
    draft['signed_negative_beyond_1deg_frac'] = float(w[ds < -1.0].sum() / Ac)
    draft['signed_negative_beyond_5deg_frac'] = float(w[ds < -5.0].sum() / Ac)   # 패싯 잡음을 넘는 실제 언더컷 후보
info['draft'] = draft
log('draft: unsigned <1deg area %.1f %%' % (100 * draft['unsigned_area_frac']['<1']))

# --- 8. 곡률 반경(평면이 아닌 면의 표본점 가운데 주조면 위의 것 — 면 단위 분류는 큰 면에서 틀리므로 점마다 가린다)
rad, rpt, nfc = [], [], 0
for f in FACES:
    if isinstance(f.Surface, Part.Plane):
        continue
    u0, u1, v0_, v1_ = f.ParameterRange
    n = int(np.clip(f.BoundBox.DiagonalLength / 1.0, 6, 300))      # 약 1 mm 간격(면 넓이 Area 는 B-spline 면에서 음수로도 나와 쓰지 않는다)
    n0 = len(rad)
    for u in np.linspace(u0, u1, n):
        for v in np.linspace(v0_, v1_, n):
            if not f.isPartOfDomain(u, v):
                continue
            try:
                k = max(abs(x) for x in f.curvatureAt(u, v))
            except Exception:
                continue
            p = f.valueAt(u, v)
            rpt.append((p.x, p.y, p.z))
            rad.append(1.0 / k if k > 1e-12 else 1e12)
    nfc += len(rad) > n0
rad = np.asarray(rad)[tools_sdf(np.asarray(rpt)) <= -0.5] if rad else rad
info['curvature_radius'] = dict(sampled=stats(rad), n_nonplanar_faces_sampled=nfc,
                                sharp_cast_edges=cont['cast_cast']['sharp_n'], sharp_cast_edge_len=cont['cast_cast']['sharp_len'])
log('curvature samples on cast surface %d (non-planar faces %d)' % (len(rad), nfc))

# --- 10. STEP 왕복
if os.environ.get('GQ_ROUNDTRIP', '1') != '0':
    tmp = os.path.join(tempfile.gettempdir(), 'gq_roundtrip_%d.step' % os.getpid())
    sol.exportStep(tmp)
    r = Part.read(tmp)
    rs = max(r.Solids, key=lambda q: q.Volume) if r.Solids else r
    pr, tr = MeshPart.meshFromShape(Shape=rs, LinearDeflection=0.02, AngularDeflection=math.radians(5.0), Relative=False).Topology   # 위 테셀레이션과 같은 조건·같은 식
    Pr, Tr = np.asarray([(p.x, p.y, p.z) for p in pr]), np.asarray(tr, int)
    vr = abs(np.einsum('ij,ij->i', Pr[Tr[:, 0]], np.cross(Pr[Tr[:, 1]], Pr[Tr[:, 2]])).sum()) / 6.0
    info['step_roundtrip'] = dict(valid=bool(r.isValid()), n_solids=len(r.Solids), faces=len(rs.Faces),
                                  volume_rel_diff=float(abs(vr - vol_mesh) / vol_mesh), volume_rel_diff_brep=float(abs(rs.Volume - sol.Volume) / abs(sol.Volume)),
                                  step_mb=os.path.getsize(tmp) / 1e6)
    os.remove(tmp)
    log('roundtrip: %s' % info['step_roundtrip'])

info['seconds'] = time.time() - t0
json.dump(info, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
log('wrote %s' % out)

# -*- coding: utf-8 -*-
"""주조성 제약 실측 (TO 가상환경 python): 최종 솔리드의 표면 STL 에서 위상·빼기 방향·최소 두께를 잰다.

  1) 위상 (1 mm 복셀): 덩어리 수 b0, 밀폐 공동 수 b2, 관통 구멍 수 b1 = b0 + b2 − χ.
     기능 구멍(가공 공구 가운데 보어·볼트 구멍·테이퍼 구멍)을 메운 뒤에도 남는 관통 구멍 = "기능 구멍 외 관통 개구부".
     메우는 범위는 공구 축을 따라 구멍 둘레의 3/4 이상이 살로 둘러싸인 구간만이다(부품 밖으로 나간 공구 부분은 메우지 않는다).
     그 위치는 반경 2 → 11 mm 의 닫기(closing)로 막히는 곳으로 찾고, 기준 형상에도 같은 자리(15 mm 안)에 있으면 원본의 것으로 표시한다.
     막는 데 20칸(20 mm³)이 안 드는 것은 복셀 크기의 흠(가공면 위 0.5 mm 살 조각 등)으로 보고 새 개구부 수에서 빼 따로 적는다.
  2) 빼기 방향 Y: Y 기둥마다 살 구간 수(2 이상 = 언더컷), Y 투영 윤곽의 구멍 수·크기. 기준 형상과 기둥별로 비교한다.
  3) 두께: 설계 영역(체결부·가공면에서 1 mm 넘게 떨어진) 표면의 점에서 안쪽 법선으로 쏜 광선이 반대쪽 면에 닿는 거리.
     반대쪽 면의 법선이 마주 보는 경우(내적 < −0.5)만 벽 두께로 센다 — 모서리를 비스듬히 지나는 광선은 뺀다.
     벽의 양쪽 면이 모두 "늘릴 수 없는 면"이면 따로 센다(최적화가 만든 두께가 아니다): 기준 형상의 표면 그대로이거나(0.7 mm 안),
     설계 공간의 경계이거나, 체결부·가공면(1 mm 안)인 면.
     한쪽 면만 그런 면인 얇은 벽은, 기준 형상에서 그 면부터 같은 방향으로 잰 살(3 mm 이상)보다 얇지 않으면 "원본에서 물려받은 벽"으로
     따로 센다(예: 볼트 구멍 둘레 보스 벽 — 원본 5.8 mm 에 살이 덧붙어 7.5 mm 가 된 곳은 최적화가 만든 얇은 벽이 아니다).

사용: python check_cast.py <shape_tess.stl> <out.json> [t_min=8] [기준 STL=geom/pipe/base_tess.stl]
      기준 형상 자신을 먼저 한 번 돌려 둔다(geom/pipe/base_castcheck.json·.npz 가 비교 기준).
"""
import json
import os
import sys

import numpy as np
import trimesh
from scipy import ndimage as ndi
from skimage.measure import euler_number

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_shape import cyl_in, mesh_sdf, nondesign_prims, tools_sdf  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
tmin = float(sys.argv[3]) if len(sys.argv) > 3 else 8.0
base_stl = sys.argv[4] if len(sys.argv) > 4 else os.path.join(KO, 'geom', 'pipe', 'base_tess.stl')
is_base = os.path.abspath(src) == os.path.abspath(base_stl)
basef = os.path.splitext(base_stl)[0].replace('_tess', '_castcheck')       # 기준의 .json / .npz
HS = 1.0
sdf, m = mesh_sdf(src)
ds = trimesh.load(os.path.join(KO, 'to', 'design_space.stl'), force='mesh')
lo = ds.bounds[0] - 4 * HS
n = np.ceil((ds.bounds[1] + 4 * HS - lo) / HS).astype(int) + 1
ax = [lo[i] + np.arange(n[i]) * HS for i in range(3)]
holes = [t for t in json.load(open(os.path.join(KO, 'tools.json'), encoding='utf-8'))
         if t['type'] == 'cyl' and (t['name'] == 'bore' or 'bolt' in t['name'] or 'taper' in t['name'])]
B, PL = np.zeros(n, bool), np.zeros(n, bool)
Y, Z = np.meshgrid(ax[1], ax[2], indexing='ij')
for i in range(n[0]):                                                      # 층별로(메모리)
    B[i] = sdf.contains(np.stack([np.full(Y.size, ax[0][i]), Y.ravel(), Z.ravel()], axis=1)).reshape(n[1], n[2])


def at(P):
    """점들이 살 안인지(복셀)"""
    q = np.round((P - lo) / HS).astype(int)
    ok = np.all((q >= 0) & (q < n), axis=1)
    v = np.zeros(len(P), bool)
    v[ok] = B[q[ok, 0], q[ok, 1], q[ok, 2]]
    return v


plugs = []                                                                 # 기능 구멍을 메울 원통(축 구간)
for t in holes:
    p0, p1 = np.asarray(t['a0']), np.asarray(t['a1'])
    L = np.linalg.norm(p1 - p0)
    u = (p1 - p0) / L
    e1 = np.cross(u, [1.0, 0.0, 0.0] if abs(u[0]) < 0.9 else [0.0, 1.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(u, e1)
    e = 15.0 if 'taper' in t['name'] else 0.0                              # 테이퍼는 양 끝으로 15 mm 늘려서 본다
    st = np.arange(-e, L + e + 0.5, 1.0)
    rr = max(t['r0'], t['r1'])
    ang = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    ring = (rr + 1.5) * (np.cos(ang)[:, None] * e1 + np.sin(ang)[:, None] * e2)
    sur = np.array([at(p0 + q * u + ring).mean() for q in st]) >= 0.75
    if sur.any():
        plugs.append((p0 + (st[sur].min() - 2.5) * u, p0 + (st[sur].max() + 2.5) * u, rr + 0.8))   # 끝을 2.5 mm 넘겨 메운다(구멍 끝을 반쯤 가린 살과 사이에 1칸 틈이 남지 않게)
for i in range(n[0]):
    P = np.stack([np.full(Y.size, ax[0][i]), Y.ravel(), Z.ravel()], axis=1)
    d = np.full(len(P), -1e9)
    for q0, q1, r in plugs:
        d = np.maximum(d, cyl_in(P, q0, q1, r))
    PL[i] = (d > 0).reshape(n[1], n[2])
res = dict(shape=src, volume_mesh=float(m.volume), watertight=bool(m.is_watertight), voxel=HS, volume_voxel=float(B.sum() * HS ** 3))


def topo(A):
    b0 = ndi.label(A, structure=np.ones((3, 3, 3)))[1]
    b2 = ndi.label(~np.pad(A, 1))[1] - 1
    return int(b0), int(b2), int(b0 + b2 - euler_number(A, connectivity=3))


def closing(A, r):
    p = int(r) + 2
    D = ndi.distance_transform_edt(~np.pad(A, p)) <= r
    return (ndi.distance_transform_edt(D) > r)[p:-p, p:-p, p:-p] | A


# --- 1) 위상
b0, b2, b1 = topo(B)
A = B | PL                                                                 # 기능 구멍을 메운 것
a1 = topo(A)[2]
others = []
for r in (2.0, 4.0, 7.0, 11.0):
    if topo(A)[2] == 0:
        break
    lab, k = ndi.label(closing(A, r) & ~A)
    for i, s in enumerate(ndi.find_objects(lab), 1):
        s = tuple(slice(max(q.start - 3, 0), q.stop + 3) for q in s)
        c = lab[s] == i
        dd = topo(A[s])[2] - topo(A[s] | c)[2]
        if dd > 0:
            w = np.argwhere(lab == i)
            others.append(dict(at=(lo + w.mean(0) * HS).round(1).tolist(), cells=int(len(w)), closes=int(dd), radius=r))
            A[lab == i] = True
res['topology'] = dict(bodies=b0, cavities=b2, through_holes=b1, through_holes_not_functional=a1, not_functional_unlocated=topo(A)[2], other_openings=others)
res['functional_holes'] = {}
for t in holes:                                                            # 구멍 축을 따라 살이 없는지(공구 길이 안 / 양 끝 15 mm 연장)
    p0, p1 = np.asarray(t['a0']), np.asarray(t['a1'])
    L = np.linalg.norm(p1 - p0)
    s = np.arange(-15.0, L + 15.0, 0.5)
    ins = at(p0 + s[:, None] * (p1 - p0) / L)
    res['functional_holes'][t['name']] = dict(blocked_mm_in_tool=float(ins[(s >= 0) & (s <= L)].sum() * 0.5), blocked_mm_in_extension=float(ins[(s < 0) | (s > L)].sum() * 0.5))

# --- 2) 빼기 방향 Y
d = np.diff(np.concatenate([np.zeros((n[0], 1, n[2]), np.int8), B.astype(np.int8)], axis=1), axis=1)
runs = (d == 1).sum(1)
fp = B.any(1)
hl, hk = ndi.label(~np.pad(fp, 1))
res['draw_y'] = dict(columns=int(fp.sum()), multi_interval_columns=int((runs > 1).sum()), footprint_holes=int(hk - 1),
                     footprint_hole_cells=sorted(np.bincount(hl.ravel())[2:].tolist(), reverse=True))
if is_base:
    np.savez_compressed(basef + '.npz', runs=runs)
else:
    bj = json.load(open(basef + '.json', encoding='utf-8'))
    more = runs > np.maximum(np.load(basef + '.npz')['runs'], 1)
    res['draw_y'].update(base_multi_interval_columns=bj['draw_y']['multi_interval_columns'], columns_with_more_intervals_than_base=int(more.sum()),
                         more_interval_patches=sorted(np.bincount(ndi.label(more)[0].ravel())[1:].tolist(), reverse=True)[:10])
    for o in others:
        o['in_base'] = bool(any(np.linalg.norm(np.subtract(o['at'], b['at'])) < 15.0 for b in bj['topology']['other_openings']))
    res['topology'].update(base_through_holes=bj['topology']['through_holes'], base_not_functional=bj['topology']['through_holes_not_functional'],
                           new_openings=int(sum(o['closes'] for o in others if not o['in_base'] and o['cells'] >= 20)) + res['topology']['not_functional_unlocated'],
                           tiny_new_openings=int(sum(o['closes'] for o in others if not o['in_base'] and o['cells'] < 20)))

# --- 3) 두께 (광선)
pts, fid = trimesh.sample.sample_surface(m, 150000, seed=1)
nrm = m.face_normals[fid]
dsg = (nondesign_prims(pts) < -1.0) & (tools_sdf(pts) < -1.0)
P, N = pts[dsg], nrm[dsg]
t = np.full(len(P), 0.05)
T = np.full(len(P), np.nan)
live = np.ones(len(P), bool)
for _ in range(400):
    idx = np.flatnonzero(live)
    if idx.size == 0:
        break
    dd = sdf(P[idx] - N[idx] * t[idx, None])
    hit = dd < 0.01
    T[idx[hit]] = t[idx[hit]] + np.maximum(dd[hit], 0.0)
    live[idx[hit]] = False
    t[idx[~hit]] += np.maximum(dd[~hit], 0.02)
    live[idx[~hit]] &= t[idx[~hit]] < 200.0
Q = P - N * T[:, None]                                                     # 반대쪽 면의 점과 그 바깥 법선(−∇sdf)
e = 0.05
G = np.stack([sdf(Q + e * np.eye(3)[i]) - sdf(Q - e * np.eye(3)[i]) for i in range(3)], axis=1)
G /= np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-12)
opp = (np.einsum('ij,ij->i', N, -G) < -0.5) & np.isfinite(T)
Pw, Qw, Tw = P[opp], Q[opp], T[opp]
inh = np.zeros(len(Tw), bool)
if is_base:
    orig = np.zeros(len(Tw), bool)
else:
    sb, sa = mesh_sdf(base_stl)[0], mesh_sdf(os.path.join(KO, 'to', 'design_space.stl'))[0]
    fixed = lambda X: (np.abs(sb(X)) < 0.7) | (np.abs(sa(X)) < 0.7) | (nondesign_prims(X) > -1.0) | (tools_sdf(X) > -1.0)
    fP, fQ = fixed(Pw), fixed(Qw)
    orig = fP & fQ                                                         # 양쪽 면이 모두 늘릴 수 없는 면
    one = (fP ^ fQ) & (Tw < max(tmin, 12.0))                                        # 한쪽만 — 기준 형상의 같은 자리 벽과 견준다
    X = np.where(fQ[:, None], Qw, Pw)[one]
    U = ((Pw - Qw) / Tw[:, None] * np.where(fQ, 1.0, -1.0)[:, None])[one]
    t0 = np.full(len(X), 0.8)
    live = sb(X + 0.8 * U) > 0
    t0[~live] = 0.0
    for _ in range(300):
        idx = np.flatnonzero(live)
        if idx.size == 0:
            break
        dd = sb(X[idx] + U[idx] * t0[idx, None])
        live[idx[dd < 0.01]] = False
        t0[idx[dd >= 0.01]] += np.maximum(dd[dd >= 0.01], 0.02)
    inh[np.flatnonzero(one)] = (t0 >= 3.0) & (t0 <= Tw[one] + 0.3)
Tn, Pn = Tw[~orig & ~inh], Pw[~orig & ~inh]
res['thickness'] = dict(t_min_required=tmin, samples_design=int(len(P)), samples_wall=int(opp.sum()), samples_original_wall=int(orig.sum()),
                        original_wall_below=int((Tw[orig] < tmin).sum()), inherited_wall_below=int((inh & (Tw < tmin)).sum()), original_wall_min=float(Tw[orig].min()) if orig.any() else None,
                        min=float(Tn.min()), p0_1=float(np.percentile(Tn, 0.1)), p1=float(np.percentile(Tn, 1)), p5=float(np.percentile(Tn, 5)),
                        median=float(np.median(Tn)), frac_below=float((Tn < tmin).mean()), frac_below_minus_half=float((Tn < tmin - 0.5).mean()),
                        frac_below_8=float((Tn < 8.0).mean()), frac_below_12=float((Tn < 12.0).mean()),
                        thinnest=[dict(p=Pn[i].round(1).tolist(), t=float(Tn[i])) for i in np.argsort(Tn)[:8]])
np.savez_compressed(os.path.splitext(out)[0] + '_pts.npz', P=Pw.astype(np.float32), T=Tw.astype(np.float32), orig=orig | inh)
json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
tp, dy, th = res['topology'], res['draw_y'], res['thickness']
print('%s: V %.0f mm3' % (os.path.basename(src), m.volume))
print('  topology: bodies %d  cavities %d  through-holes %d, not functional %d' % (tp['bodies'], tp['cavities'], tp['through_holes'], tp['through_holes_not_functional'])
      + ('' if is_base else '  (base %d, %d)  new %d (+%d under 20 mm3)' % (tp['base_through_holes'], tp['base_not_functional'], tp['new_openings'], tp['tiny_new_openings'])))
for o in others:
    print('     opening at %s  cells %d  closing radius %g' % (o['at'], o['cells'], o['radius']) + ('' if is_base else '  in base: %s' % o['in_base']))
print('  functional holes blocked [mm in tool / in 15 mm extensions]: ' + '  '.join('%s %g/%g' % (k, v['blocked_mm_in_tool'], v['blocked_mm_in_extension'])
                                                                                  for k, v in res['functional_holes'].items()))
print('  draw Y : multi-interval columns %d' % dy['multi_interval_columns'] + ('' if is_base else '  (base %d, more than base at %d columns, patches %s)'
      % (dy['base_multi_interval_columns'], dy['columns_with_more_intervals_than_base'], dy['more_interval_patches']))
      + '  footprint holes %d %s' % (dy['footprint_holes'], dy['footprint_hole_cells'][:6]))
print('  thickness (design surfaces, %d wall samples; %d on walls that cannot be thickened, %d of those below %g; %d more thin walls inherited from the original): min %.2f  0.1%% %.2f  1%% %.2f  5%% %.2f  median %.1f mm'
      '   below %g mm: %.2f %%  (below %g: %.2f %%)' % (th['samples_wall'], th['samples_original_wall'], th['original_wall_below'], tmin, th['inherited_wall_below'], th['min'], th['p0_1'], th['p1'],
                                                    th['p5'], th['median'], tmin, 100 * th['frac_below'], tmin - 0.5, 100 * th['frac_below_minus_half']))

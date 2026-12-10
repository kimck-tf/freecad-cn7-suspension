# -*- coding: utf-8 -*-
"""위상최적화용 설계 공간·비설계 STL 생성 (TO 가상환경 python 으로 실행).

  설계 공간 = 현재 너클 ∪ { 너클 표면에서 바깥으로 d 이내 ∩ 이웃 부품에서 c 이상 ∩ 공구·축 접근 공간 밖 }
  비설계    = 체결부(허브 볼트 보스·보어 라이너·장착면, 스트럿 귀의 구멍·접촉면, 볼조인트·타이로드 보스 라이너, 캘리퍼 러그, ABS 보스) ∩ 너클

좌표는 차량 좌표(LH, 자세 0). 움직이는 이웃(로어암·타이로드·스태빌라이저·고정부)은 조향 37자세를 너클 기준으로 쓸어 낸다.
사용: python make_design_space.py [d=12] [c=5] [hf=1.5]
"""
import json
import os
import sys
import time

import numpy as np
import trimesh
from pysdf import SDF
from scipy.ndimage import gaussian_filter
from skimage import measure

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONT = os.path.dirname(KO)
sys.path.insert(0, FRONT)
import cn7_kinematics as K  # noqa: E402

D = float(sys.argv[1]) if len(sys.argv) > 1 else 12.0       # 설계 공간 확장 [mm]
C = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0        # 이웃 부품과의 틈 [mm]
HF = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5       # 표본 간격 [mm]
NPOSE = 37
OUT = os.path.join(KO, 'to')
os.makedirs(OUT, exist_ok=True)
pts = json.load(open(os.path.join(KO, 'points.json'), encoding='utf-8'))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def in_cyl(p, a0, a1, r, r_in=0.0):
    a0, a1 = np.asarray(a0, float), np.asarray(a1, float)
    u = unit(a1 - a0)
    L = np.linalg.norm(a1 - a0)
    w = p - a0
    t = w @ u
    rad = np.linalg.norm(w - np.outer(t, u), axis=1)
    return (t >= 0) & (t <= L) & (rad <= r) & (rad >= r_in)


def load(name):
    m = trimesh.load(name, force='mesh')
    return m


def sdf_of(m):
    # pysdf 는 가까운 꼭짓점에 붙은 삼각형만 보므로 FreeCAD 가 낸 큰 삼각형(변 100 mm)에서는 거리가 수 mm 틀린다
    # (볼조인트 구멍 축에서 정확 거리와 대조해 확인). 변을 2 mm 이하로 쪼개면 정확 거리와 일치한다.
    v, f = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, 2.0)
    return SDF(v, f)


t0 = time.time()
kn = load(os.path.join(KO, 'geom', 'knuckle_base.stl'))
print('knuckle stl watertight', kn.is_watertight, 'V', round(kn.volume, 0))
lo = kn.bounds[0] - (D + 3 * HF)
hi = kn.bounds[1] + (D + 3 * HF)
n = np.ceil((hi - lo) / HF).astype(int)
axes = [lo[i] + (np.arange(n[i]) + 0.5) * HF for i in range(3)]
X, Y, Z = np.meshgrid(*axes, indexing='ij')
P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
print('samples', n, len(P))

sk = sdf_of(kn)(P)                       # 안쪽이 +
inK = sk > 0
band = (~inK) & (sk > -D)
print('inside knuckle %d (V %.0f)  band %d' % (inK.sum(), inK.sum() * HF ** 3, band.sum()))

# ---------------------------------------------------------------- 이웃 부품과의 틈
man = json.load(open(os.path.join(KO, 'geom', 'neighbors', 'manifest.json'), encoding='utf-8'))
lock = K.SW_LOCK_DEG
poses = [K.pose(float(sw)) for sw in np.linspace(-lock, lock, NPOSE)]


def rel_T(body, p):
    """너클 좌표의 점을 그 자세에서 이웃 부품 좌표(자세 0 형상)로 옮기는 변환"""
    Tk = p['T']['Knuckle_LH']
    if body in ('Fixed', 'LCA_LH'):
        return Tk
    return np.linalg.inv(p['T'][body]) @ Tk


idx = np.flatnonzero(band)
Pb = P[idx]
blocked = np.zeros(len(idx), bool)
hit = {}
for name, info in man.items():
    m = load(os.path.join(KO, 'geom', 'neighbors', name + '.stl'))
    f = sdf_of(m)
    b0, b1 = m.bounds[0] - C, m.bounds[1] + C
    Ts = [np.eye(4)] if info['body'] == 'Knuckle_LH' else [rel_T(info['body'], p) for p in poses]
    cnt = 0
    for T in Ts:
        Q = Pb @ T[:3, :3].T + T[:3, 3]
        sel = np.flatnonzero(np.all((Q >= b0) & (Q <= b1), axis=1) & ~blocked)
        if sel.size == 0:
            continue
        s = f(Q[sel])
        bad = (np.abs(s) < C) | (s > 0)
        blocked[sel[bad]] = True
        cnt += int(bad.sum())
    hit[name] = cnt
    print('  %-22s %-11s poses %2d  blocked %7d' % (name, info['body'], len(Ts), cnt))

# ---------------------------------------------------------------- 공구·축 접근 공간 (해석적)
hub, st, lbj, tre, cal = pts['hub'], pts['strut'], pts['lbj'], pts['tre'], pts['cal']
N = unit(hub['axis'])
WC = np.asarray(pts['frame']['WC'])
acc = np.zeros(len(idx), bool)
acc |= in_cyl(Pb, WC - N * 220, WC + N * 40, 46.0)                              # 보어·드라이브샤프트(CV 조인트) 공간
for b in hub['bolts']:                                                          # 베어링 볼트 머리·소켓 (안쪽에서 체결)
    c0 = np.asarray(b['c0'])
    acc |= in_cyl(Pb, c0 - N * 70, c0 + N * 1, 15.0)
sx = unit(st['axis'])
for h in st['holes']:                                                           # 스트럿 볼트·너트·소켓 (양쪽)
    c = np.asarray(h['c'])
    acc |= in_cyl(Pb, c - sx * 90, c + sx * 90, 17.0)
kk = unit(lbj['axis'])
acc |= in_cyl(Pb, np.asarray(lbj['boss1']) - kk * 1, np.asarray(lbj['boss1']) + kk * 50, 19.0)   # 볼조인트 너트·소켓 (위)
acc |= in_cyl(Pb, np.asarray(lbj['boss0']) - kk * 40, np.asarray(lbj['boss0']) + kk * 1, 26.0)   # 볼조인트 부트·소켓 (아래)
tz = unit(tre['axis'])
acc |= in_cyl(Pb, np.asarray(tre['boss1']) - tz * 1, np.asarray(tre['boss1']) + tz * 45, 17.0)   # 타이로드 엔드 너트 (위)
acc |= in_cyl(Pb, np.asarray(tre['boss0']) - tz * 35, np.asarray(tre['boss0']) + tz * 1, 20.0)   # 타이로드 엔드 부트 (아래)
for lug in cal['lugs']:                                                         # 캘리퍼 볼트 머리·소켓 (안쪽), 캐리어 자리(바깥쪽)
    c = np.asarray(lug['rp'])
    acc |= in_cyl(Pb, c - N * 60, c - N * 5, 15.0)
    acc |= in_cyl(Pb, c + N * 5, c + N * 30, 15.0)
ab = pts['abs']
an = unit(np.asarray(ab['c1']) - np.asarray(ab['c0']))
acc |= in_cyl(Pb, np.asarray(ab['c1']) - an * 1, np.asarray(ab['c1']) + an * 40, 12.0)           # ABS 센서 장착 방향
print('blocked by neighbors %d, by access %d (band %d)' % (blocked.sum(), (acc & ~blocked).sum(), len(idx)))

design = inK.copy()
design[idx[~(blocked | acc)]] = True

# ---------------------------------------------------------------- 비설계(보존) 영역
nd = np.zeros(len(P), bool)
ik = np.flatnonzero(inK)
Pk = P[ik]
q = np.zeros(len(ik), bool)
c_in, c_out = np.asarray(hub['c_in']), np.asarray(hub['c_out'])
for b in hub['bolts']:
    q |= in_cyl(Pk, b['c0'], b['c1'], b['r_boss'] + 0.5)                         # 볼트 보스 전체
q |= in_cyl(Pk, c_in, c_out, hub["bore_r"] + 5.0)                                # 보어 라이너 5 mm
q |= in_cyl(Pk, c_out - N * 8.0, c_out, hub['housing_r'] + 0.5)                  # 바깥쪽 장착면 8 mm
ec = np.asarray(st['rp'])
ex, ez = sx, unit(st['strut_axis'])
ey = np.cross(ez, ex)
loc = (Pk - ec) @ np.stack([ex, ey, ez], axis=1)                                 # 귀 국부 좌표(중심 기준): x 두께, z 스트럿 축
in_ear = (np.abs(loc[:, 0]) <= 18.5) & (np.abs(loc[:, 2]) <= 46.5) & (np.abs(loc[:, 1]) <= 21.0)
q |= in_ear & (np.abs(loc[:, 0]) >= 13.0)                                        # 브래킷 접촉면 5 mm (양쪽)
for h in st['holes']:
    q |= in_cyl(Pk, h['a0'], h['a1'], 15.0)                                      # 볼트 구멍 둘레
q |= in_cyl(Pk, lbj['boss0'], lbj['boss1'], 17.0)                                # 볼조인트 테이퍼 라이너
q |= in_cyl(Pk, tre['boss0'], tre['boss1'], 14.5)                                # 타이로드 엔드 테이퍼 라이너
for lug in cal['lugs']:
    q |= in_cyl(Pk, lug['c0'], lug['c1'], lug['r'] + 0.5)                        # 캘리퍼 러그 전체
q |= in_cyl(Pk, np.asarray(ab['c0']) + an * (-2.0), ab['c1'], ab['r'] + 1.0)     # ABS 센서 보스
nd[ik[q]] = True
print('volumes [mm3]: knuckle %.0f  design space %.0f (x%.2f)  nondesign %.0f (%.1f %% of knuckle)'
      % (inK.sum() * HF ** 3, design.sum() * HF ** 3, design.sum() / inK.sum(), nd.sum() * HF ** 3, 100.0 * nd.sum() / inK.sum()))


# ---------------------------------------------------------------- STL
def to_mesh(field, smooth=0.6):
    f = gaussian_filter(field.reshape(n).astype(np.float32), smooth)
    f = np.pad(f, 1)
    v, faces, _, _ = measure.marching_cubes(f, 0.5, spacing=(HF,) * 3)
    v = v + lo + (0.5 - 1.0) * HF
    m = trimesh.Trimesh(v, faces, process=True)
    comps = m.split(only_watertight=False)
    if len(comps) > 1:                                    # 부스러기 제거: 가장 큰 덩어리만
        comps = sorted(comps, key=lambda c: -abs(c.volume))
        print('   components', len(comps), [round(abs(c.volume)) for c in comps[:5]])
        m = comps[0]
    trimesh.repair.fix_normals(m)
    return m


md = to_mesh(design)
mn_all = gaussian_filter(nd.reshape(n).astype(np.float32), 0.6)
mn_all = np.pad(mn_all, 1)
v, faces, _, _ = measure.marching_cubes(mn_all, 0.5, spacing=(HF,) * 3)
mn = trimesh.Trimesh(v + lo - 0.5 * HF, faces, process=True)
trimesh.repair.fix_normals(mn)
md.export(os.path.join(OUT, 'design_space.stl'))
mn.export(os.path.join(OUT, 'nondesign.stl'))
np.savez_compressed(os.path.join(OUT, 'design_fields.npz'), lo=lo, n=n, hf=HF, design=design.reshape(n), nondesign=nd.reshape(n), knuckle=inK.reshape(n))
summ = dict(d=D, c=C, hf=HF, n_pose=NPOSE, V_knuckle=float(inK.sum() * HF ** 3), V_design=float(design.sum() * HF ** 3),
            V_nondesign=float(nd.sum() * HF ** 3), design_stl=dict(watertight=bool(md.is_watertight), volume=float(md.volume), bounds=md.bounds.tolist()),
            nondesign_stl=dict(watertight=bool(mn.is_watertight), volume=float(mn.volume), parts=len(mn.split(only_watertight=False))),
            blocked=hit)
json.dump(summ, open(os.path.join(OUT, 'design_space.json'), 'w', encoding='utf-8'), indent=1)
print('design stl: watertight %s V %.0f | nondesign stl: watertight %s V %.0f parts %d | %.1f s'
      % (md.is_watertight, md.volume, mn.is_watertight, mn.volume, summ['nondesign_stl']['parts'], time.time() - t0))

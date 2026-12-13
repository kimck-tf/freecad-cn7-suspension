# -*- coding: utf-8 -*-
"""P3 강도 기준선 — 코너 정역학 + 기존 18개 단위하중 해석(.frd)의 중첩 (TO 가상환경 python, 새 해석 없음).

  1) 코너 정역학(설계 자세, cn7_kinematics 의 LH 하드포인트): 타이어가 노면에서 받는 힘(접지점 CP 또는 휠 센터 WC)을
     너클 + 스트럿 통(한 강체)에 걸고 연결점 반력 6개를 푼다.
       로어 볼조인트 2 (로어암은 두 부시 축 둘레로 돌므로 암 평면에 수직인 힘은 못 받는다) + 타이로드 1 (축력) + 스트럿 상부 마운트 3.
     제동 케이스는 휠 축 둘레 모멘트를 캘리퍼 패드 마찰력(유효 반경 0.82 R_disc, 두 러그의 이등분 방향)이 받고 두 러그가 나눠 든다.
  2) 해석 모델(허브 고정, 연결점 5곳의 단위하중 18개)에 대응: 스트럿 클램프 RP 에 힘 T 와 모멘트 (TOP − RP) × T, 볼조인트·타이로드·러그 RP 에 힘.
     허브 고정단의 반력이 곧 휠 베어링이 전하는 하중이다. 응력 텐서와 변위를 계수로 중첩한다(선형).
  3) 형상마다: 케이스별 von Mises 99.9 백분위(구속 절점 집합 + 4 mm 제외, stress_compare.py 와 같은 규칙)와 변형 에너지 U = ½ aᵀ(DC)a.
     C 는 RP 5곳의 변위·회전(강체 구속 절점들의 변위에서 맞춤)으로 만든 18×18 유연도. 접지점 단일 성분 하중에서 U_기준/U 는
     그 방향의 접지점 강성비(너클 몫)다. 응력비 = 형상 / 기준, 강성비 = U_기준 / U.
     out.json 의 shapes[i].flexibility 가 DC (18×18, N·mm, 단위하중 순서 = UNIT_CASES), loads[케이스].a 가 계수다.
  코너 정하중 W 는 가정값(비에는 영향 없음). g 배수는 Chen et al. 2019 가 쓴 값(노면 충격 3.5 g, 제동 1.5 g + 1.5 g, 선회 2 g + 2 g).

사용: python strength_baseline.py <out.json> <기준 폴더> <형상 폴더> …      (폴더 = 필드 출력이 있는 fea/pipe/<job>, 예 base_s c8_g_s)
"""
import json
import mmap
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
KO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(KO))
from stress_compare import EXCL, nsets          # noqa: E402
import cn7_kinematics as kin                    # noqa: E402

W = 4000.0                                       # N, 코너 정하중 가정(전축 하중 비 약 0.62 × 1,300 kg ÷ 2)
FORCE, MOMENT = 1000.0, 1.0e6                    # 해석의 단위하중 (N, N·mm)
POINTS = ('STRUT', 'LBJ', 'TRE', 'CAL_U', 'CAL_L')
UNIT_CASES = ['%s_%s' % (p, d) for p in POINTS for d in 'XYZ'] + ['STRUT_R' + d for d in 'XYZ']
# 타이어가 노면에서 받는 하중 [W 배수]. X = 후방 +, Y = 우측 +(LH 는 차량 안쪽), Z = 상방 +
CASES = {
    'BUMP_3.5G': dict(F=(0.0, 0.0, 3.5)),
    'BRAKE_1.5G': dict(F=(1.5, 0.0, 1.5), brake=True),
    'CORNER_2G_IN': dict(F=(0.0, 2.0, 2.0)),              # 우선회 바깥 바퀴: 횡력이 차량 안쪽으로
    'CORNER_2G_OUT': dict(F=(0.0, -2.0, 2.0)),            # 횡력 방향만 뒤집은 참고 케이스
    'CP_FX_BRAKE': dict(F=(1.0, 0.0, 0.0), brake=True),   # 아래 다섯은 접지점 강성비용 단일 성분(1 W, Mz 는 100 N·m)
    'WC_FX': dict(F=(1.0, 0.0, 0.0), at='WC'),            # 제동 없는 전후력(휠이 자유로이 도므로 휠 센터에 걸린다)
    'CP_FY': dict(F=(0.0, 1.0, 0.0)),
    'CP_FZ': dict(F=(0.0, 0.0, 1.0)),
    'CP_MZ': dict(M=(0.0, 0.0, 1.0e5)),
}


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def corner_loads(pts):
    """케이스별 (단위하중 18개의 계수 a, 반력 요약). 계수 = 하중 ÷ 단위하중."""
    hp = kin.HP_LH
    cp, wc, n = hp['CP'], hp['WC'], unit(hp['N'])
    lbj, top, otr = hp['LBJ'], hp['TOP'], hp['OTR']
    e1 = unit(hp['LCA_G'] - hp['LCA_A'])
    e2 = unit((lbj - hp['LCA_A']) - ((lbj - hp['LCA_A']) @ e1) * e1)
    t = unit(hp['ITR'] - otr)
    A = np.zeros((6, 6))                                   # 미지수 [α, β, τ, T]: F_L = α e1 + β e2, F_T = τ t
    for k, (p, d) in enumerate(((lbj, e1), (lbj, e2), (otr, t), (top, [1, 0, 0]), (top, [0, 1, 0]), (top, [0, 0, 1]))):
        A[:3, k], A[3:, k] = d, np.cross(p, d)
    rp = dict(STRUT=pts['strut']['rp'], LBJ=pts['lbj']['rp'], TRE=pts['tre']['rp'], CAL_U=pts['cal']['lugs'][0]['rp'], CAL_L=pts['cal']['lugs'][1]['rp'])
    rp = {k: np.asarray(v, float) for k, v in rp.items()}
    assert np.linalg.norm(rp['LBJ'] - lbj) < 0.01 and np.linalg.norm(rp['TRE'] - otr) < 0.01
    perp = lambda v: v - (v @ n) * n
    ru, rl = perp(rp['CAL_U'] - wc), perp(rp['CAL_L'] - wc)
    pad = wc + 0.82 * kin.SPEC['front_disc_dia'] / 2 * unit(unit(ru) + unit(rl))    # 패드 마찰 중심
    tp = unit(np.cross(n, pad - wc))
    out = {}
    for name, c in CASES.items():
        F = W * np.asarray(c.get('F', (0, 0, 0)), float)
        M = np.cross(wc if c.get('at') == 'WC' else cp, F) + np.asarray(c.get('M', (0, 0, 0)), float)   # 원점 기준 모멘트
        x = np.linalg.solve(A, -np.r_[F, M])
        FL, FT, T = x[0] * e1 + x[1] * e2, x[2] * t, x[3:]
        load = dict(STRUT=T, LBJ=FL, TRE=FT, CAL_U=np.zeros(3), CAL_L=np.zeros(3))
        Ms = np.cross(top - rp['STRUT'], T)
        if c.get('brake'):                                 # 휠 축 둘레: 노면 힘의 모멘트 = 패드 마찰력의 모멘트
            f = -(np.cross(cp - wc, F) @ n) / (np.cross(pad - wc, tp) @ n)
            Fk = -f * tp                                   # 캘리퍼가 너클(러그)에 주는 힘
            mid, dv = 0.5 * (ru + rl) + wc, ru - rl
            e, s = unit(dv), unit(np.cross(n, dv))
            cc = (np.cross(pad - mid, Fk) @ n) / (np.linalg.norm(dv) * (np.cross(e, s) @ n))
            load['CAL_U'], load['CAL_L'] = 0.5 * Fk + cc * s, 0.5 * Fk - cc * s
        a = np.r_[np.concatenate([load[p] for p in POINTS]) / FORCE, Ms / MOMENT]
        out[name] = dict(a=a, ground_force=F.tolist(), strut_force=T.tolist(), strut_moment=Ms.tolist(), lbj_force=FL.tolist(), tierod_force=FT.tolist(),
                         cal_u_force=load['CAL_U'].tolist(), cal_l_force=load['CAL_L'].tolist())
    return out, rp


def read_frd(path):
    """→ 절점 번호 (N,), 좌표 (N, 3), 변위 [스텝] (N, 3), 응력 [스텝] (N, 6: xx yy zz xy yz zx). 블록의 고정 폭 줄을 통째로 읽는다."""
    fh = open(path, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    p = mm.find(b'    2C')
    N = int(mm[p:mm.find(b'\n', p)].split()[1])

    def block(a, ncol):
        L = mm.find(b'\n', a) - a + 1
        buf = np.frombuffer(mm, dtype='S1', count=N * L, offset=a).reshape(N, L)
        assert mm[a + N * L:a + N * L + 3] == b' -3', path
        ids = np.ascontiguousarray(buf[:, 3:13]).view('S10').ravel().astype(np.int64)
        val = np.ascontiguousarray(buf[:, 13:13 + 12 * ncol]).view('S12').astype(np.float32).reshape(N, ncol)
        return ids, val, a + N * L

    nid, xyz, pos = block(mm.find(b'\n', p) + 1, 3)
    U, S = [], []
    while True:
        p = mm.find(b'\n -4  ', pos)
        if p < 0:
            break
        name = mm[p + 6:p + 14].strip()
        pos = p + 1
        if name in (b'DISP', b'STRESS'):
            ids, val, pos = block(mm.find(b'\n -1', p) + 1, 3 if name == b'DISP' else 6)
            assert np.array_equal(ids, nid)
            (U if name == b'DISP' else S).append(val)
    return nid, xyz.astype(float), U, S


def rb_sets(inp):
    """PrePoMax 가 쓴 .inp 의 강체 구속 절점 집합 {연결점: 절점 번호}"""
    out, cur = {}, None
    with open(inp, encoding='utf-8', errors='replace') as fh:
        for ln in fh:
            if ln.startswith('*'):
                low = ln.strip().lower()
                cur = low.split('_rb_')[1].upper() if low.startswith('*nset') and '_rb_' in low else None
                if cur:
                    out[cur] = []
            elif cur:
                out[cur] += [int(v) for v in ln.replace(',', ' ').split()]
    return out


def mises(s):
    return np.sqrt(0.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2) + 3.0 * (s[:, 3] ** 2 + s[:, 4] ** 2 + s[:, 5] ** 2))


def evaluate(d, loads, rp):
    job = os.path.basename(os.path.normpath(d))
    nid, xyz, U, S = read_frd(os.path.join(d, job + '.frd'))
    cases = json.load(open(os.path.join(d, job + '_model.json'), encoding='utf-8'))['cases']
    assert cases == UNIT_CASES and len(U) == len(S) == 18, (cases, len(U), len(S))
    inp = os.path.join(d, job + '.inp')
    pos = np.full(nid.max() + 1, -1)
    pos[nid] = np.arange(len(nid))
    ex = nsets(inp)
    near = cKDTree(xyz[pos[ex[ex <= nid.max()]]]).query(xyz, distance_upper_bound=EXCL)[0] <= EXCL
    # 18×18 유연도: 스텝 j 에서 연결점 강체 집합의 변위 u = u0 + θ × (x − rp) 를 맞춰 RP 변위·회전을 얻는다
    C, sets = np.zeros((18, 18)), rb_sets(inp)
    for k, p in enumerate(POINTS):
        r = xyz[pos[sets[p]]] - rp[p]
        A = np.zeros((3 * len(r), 6))
        for i in range(3):
            A[i::3, i] = 1.0
        A[0::3, 4], A[0::3, 5] = r[:, 2], -r[:, 1]          # θ × r
        A[1::3, 3], A[1::3, 5] = -r[:, 2], r[:, 0]
        A[2::3, 3], A[2::3, 4] = r[:, 1], -r[:, 0]
        pinv = np.linalg.pinv(A)
        for j in range(18):
            q = pinv @ U[j][pos[sets[p]]].astype(float).ravel()
            C[3 * k:3 * k + 3, j] = q[:3]
            if p == 'STRUT':
                C[15:18, j] = q[3:]
    G = np.r_[[FORCE] * 15, [MOMENT] * 3][:, None] * C         # 단위하중 i × (단위하중 j 가 만든 i 방향 변위) [N·mm]
    asym = float(np.abs(G - G.T).max() / np.abs(G).max())
    Ssum = np.stack(S)                                         # (18, N, 6)
    lab = np.array(list(rp) + ['HUB'])
    cen = np.vstack([np.vstack(list(rp.values())), kin.HP_LH['WC']])

    def one(a):
        vm = mises(np.tensordot(a.astype(np.float32), Ssum, axes=1))
        ok = ~near & np.isfinite(vm)
        k = int(np.argmax(np.where(ok, vm, -1)))
        return dict(p999=float(np.percentile(vm[ok], 99.9)), max=float(vm[k]), at=[round(float(v), 1) for v in xyz[k]],
                    near=str(lab[np.argmin(np.linalg.norm(cen - xyz[k], axis=1))]), energy=float(0.5 * a @ G @ a))

    res = {name: one(L['a']) for name, L in loads.items()}
    res.update({c: one(np.eye(18)[j]) for j, c in enumerate(UNIT_CASES)})
    print('%s: nodes %d, excluded %d, flexibility asymmetry %.1e' % (job, len(nid), int(near.sum()), asym))
    return dict(job=job, nodes=int(len(nid)), flexibility_asymmetry=asym, flexibility=G.tolist(), cases=res)


def main():
    out, dirs = sys.argv[1], sys.argv[2:]
    pts = json.load(open(os.path.join(KO, 'points.json'), encoding='utf-8'))
    loads, rp = corner_loads(pts)
    print('reactions on the knuckle [N, N·m at the strut clamp RP], W = %.0f N' % W)
    for name, L in loads.items():
        f = lambda k: '(%7.0f %7.0f %7.0f)' % tuple(L[k])
        print('  %-14s strut F %s M (%6.0f %6.0f %6.0f)  LBJ %s  tie rod %s  caliper U %s L %s'
              % ((name, f('strut_force')) + tuple(v / 1e3 for v in L['strut_moment']) + (f('lbj_force'), f('tierod_force'), f('cal_u_force'), f('cal_l_force'))))
    R = [evaluate(d, loads, rp) for d in dirs]
    base = R[0]['cases']
    for r in R[1:]:
        for c, v in r['cases'].items():
            v.update(stress_ratio=v['p999'] / base[c]['p999'], stiffness_ratio=base[c]['energy'] / v['energy'])
    names = [r['job'] for r in R[1:]]
    print('\n%-14s %10s | %s' % ('case', 'base p99.9', ' | '.join('%-24s' % (n + ': stress / stiff') for n in names)))
    for c in list(loads) + UNIT_CASES:
        print('%-14s %10.2f | %s' % (c, base[c]['p999'], ' | '.join('%6.2f %-6s / %6.3f   ' % (r['cases'][c]['stress_ratio'], r['cases'][c]['near'], r['cases'][c]['stiffness_ratio']) for r in R[1:])))
    json.dump(dict(W=W, excluded_mm=EXCL, unit_force=FORCE, unit_moment=MOMENT,
                   loads={k: {q: (v.tolist() if q == 'a' else v) for q, v in L.items()} for k, L in loads.items()}, shapes=R),
              open(out, 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    main()

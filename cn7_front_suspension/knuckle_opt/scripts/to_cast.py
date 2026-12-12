# -*- coding: utf-8 -*-
"""주조성 제약 형상 최적화 (TO 가상환경 python) — 질량 최소화, 입력점 강성 ≥ 기준.

  min  V(x)/V0      s.t.  f_k · c_k(x)/c0_k − 1 ≤ 0   (k = 병진 15 케이스)
  x = 주조 매개변수(cast_param.CastParam): 기둥별 위·아래 높이, 윤곽 폭.
  c0 = 현재 너클(to/x0_h*.npy)을 같은 격자·같은 요소 집합으로 푼 컴플라이언스, f_k = 복셀 예측–CalculiX 보정계수(기본 1).
  FE 해석·MMA 는 위상최적화 저장소의 모듈을 그대로 가져다 쓴다(저장소는 고치지 않는다). void 요소는 풀이에서 뺀다.
  밀도 보간은 선형(penal 1)이다 — 중간 밀도는 경계 복셀의 체적 분율뿐이라 벌점이 필요 없다.

사용: python to_cast.py <out_dir> [--h 2.5] [--nw 3] [--tweb 7.5] [--factors factors.json] [--init run_dir] [--iters 200] [--move 0.03] [--penal 2] [--keep 0] [--gtol 0.005] [--fd]
산출: <out_dir>/xPhys_minmax.npy, sp2_result.json(to_eval.py·make_shape.py 가 읽는 꼴), cast_fields.npz, cast_x.npy, cast_log.json
"""
import argparse
import json
import os
import sys
import time

import numpy as np

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TO = os.path.join(KO, 'to')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import to_run  # noqa: E402,F401  (TO 소스 경로 추가 + STL 내부 판정 교체)
from problem import load_problem                                # noqa: E402
from topopt3d import _edof_3d, _lk_h8                           # noqa: E402
from topopt3d_hires import _KffUpdater, _active_elements        # noqa: E402
from solvers_3d import make_backend                             # noqa: E402
from mma import MMA                                             # noqa: E402
from cast_param import CastParam                                # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('--h', type=float, default=2.5)
ap.add_argument('--nw', type=int, default=3)
ap.add_argument('--tweb', type=float, default=7.5)
ap.add_argument('--factors', default=None)
ap.add_argument('--init', default=None)
ap.add_argument('--iters', type=int, default=200)
ap.add_argument('--move', type=float, default=0.03)
ap.add_argument('--penal', type=float, default=1.0)
ap.add_argument('--keep', type=float, default=0.0)        # 체결부(비설계)의 벽이 이 두께[mm]가 되도록 둘레의 현재 살을 남긴다 — 얇은 체결부 벽(보어 링 5 mm 등)이 홀로 드러나지 않게
ap.add_argument('--gtol', type=float, default=0.005)       # 이 값까지의 제약 위반은 가용으로 친다(최종 판정은 CalculiX, 보정계수에 여유를 둔다)
ap.add_argument('--fd', action='store_true')
a = ap.parse_args()
EMIN, RHO = 1e-9, 7.1e-9

res = load_problem(os.path.join(TO, 'problem.yaml')).resolve(h=a.h)
g = res.grid
nx, ny, nz = g.tuple
mask = np.asarray(res.mask).ravel()
x0 = np.load(os.path.join(TO, 'x0_h%g.npy' % g.h)).ravel()
edof = _edof_3d(nx, ny, nz).astype(np.int32)
F = np.asarray(res.F_norm, float)
ncase, names = F.shape[1], list(res.case_names)
loaded = np.abs(F).sum(1) > 0
forced = loaded[edof].any(1) & (mask == 1) & (x0 > 0.5)          # 하중 절점에 닿는 현재 살은 남긴다(떠 있는 하중 방지)
if a.keep > 0:
    from scipy import ndimage as ndi                            # noqa: E402
    from make_shape import nondesign_prims                      # noqa: E402
    E = np.arange(g.nele).reshape(nz, nx, ny).transpose(1, 2, 0)[:, ::-1, :]          # [ix, iy, iz] → 평탄 요소 번호
    ijk = np.stack(np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz), indexing='ij'), axis=-1).reshape(-1, 3)
    near = (nondesign_prims(np.asarray(g.origin) + (ijk + 0.5) * g.h, a.keep) > 0).reshape(nx, ny, nz) & (mask[E] == 1) & (x0[E] > 0.5)
    ndc = (mask[E] == 2).any(1)                                  # 체결부 기둥과 (평면에서) 이어진 곳만 — 틈 건너편의 얇은 조각은 남기지 않는다
    lab, _ = ndi.label(near.any(1) | ndc, structure=np.ones((3, 3)))
    near &= np.isin(lab, np.unique(lab[ndc]))[:, None, :]
    print('keep (nondesign walls to %g mm): %d design voxels' % (a.keep, int(near.sum())))
    forced[E[near]] = True
cp = CastParam(g, mask, x0, nw=a.nw, tweb=a.tweb, forced=forced)
cp.reach |= loaded[edof].any(1) & (mask != 0)                    # 하중 절점에 닿는 요소는 기둥 구간 밖이어도 풀이에 남긴다

# --- FE: 닿을 수 있는 요소만 푼다
mloc = np.where(cp.reach, mask, 0)
fixed = np.asarray(res.fixed, np.int64)
act = _active_elements(mloc, (nx, ny, nz), fixed, edof, g.ndof)
ea = edof[act]
free = np.intersect1d(np.setdiff1d(np.arange(g.ndof), fixed), ea.ravel())
lost = np.ones(g.ndof, bool)
lost[free] = False
lost[fixed] = False
assert not np.any(F[lost] != 0), '풀이에서 빠지는 DOF 에 하중이 있다'
KE = _lk_h8(res.units.nu)
KEf = KE.flatten()
upd = _KffUpdater(np.kron(ea, np.ones((24, 1), dtype=np.int32)).flatten(), np.kron(ea, np.ones((1, 24), dtype=np.int32)).flatten(), free, g.ndof)
solver = make_backend('cudss', B=None, cg_tol=1e-8, spd=True, grid=(nx, ny, nz), fixed=fixed, KE=KE)
Ffree = np.ascontiguousarray(F[free, :].T)
U = np.zeros((ncase, g.ndof))
print('grid %s h %g  active elements %d / %d  free dof %d  cases %d' % (g.tuple, g.h, act.sum(), g.nele, free.size, ncase))


def solve(rho):
    """케이스별 컴플라이언스 c (ncase,) 와 ∂c/∂rho (ncase, nele)"""
    ra = rho[act]
    Ee = EMIN + ra ** a.penal * (1.0 - EMIN)
    Kff = upd.update((KEf[:, None] * Ee[None, :]).flatten(order='F'))
    U[:, free] = solver.solve_many(Kff, Ffree, U[:, free])
    c, dc = np.empty(ncase), np.zeros((ncase, g.nele))
    for k in range(ncase):
        Ue = U[k][ea]
        ce = np.einsum('ij,jk,ik->i', Ue, KE, Ue)
        c[k] = (Ee * ce).sum()
        dc[k, act] = -a.penal * ra ** (a.penal - 1.0) * (1.0 - EMIN) * ce
    return c, dc


t0 = time.time()
c0j = json.load(open(os.path.join(TO, 'c0_h%g.json' % g.h), encoding='utf-8'))['c0']       # to_eval.py 와 같은 기준(전체 요소 집합)
c0 = np.array([c0j[n] for n in names]) / (res.f_ref ** 2 / (res.units.E * res.units.h))
c0r, _ = solve(np.where(mask == 2, 1.0, np.where(mask == 1, x0, 0.0)) * cp.reach)
print('baseline: original voxels outside reach %d,  c0(reduced set)/c0 = %.4f .. %.4f  (%.0f s)'
      % (int(((x0 > 0.5) & (mask != 0) & ~cp.reach).sum()), (c0r / c0).min(), (c0r / c0).max(), time.time() - t0))
fac = np.ones(ncase)
if a.factors:
    fj = json.load(open(a.factors, encoding='utf-8'))['f']
    fac = np.array([fj[n] for n in names])
    print('factors: ' + '  '.join('%s %.3f' % (n, v) for n, v in zip(names, fac)))
design = mask == 1
V0 = float(x0[design & cp.reach].sum())
dV = np.where(design, 1.0, 0.0)


def evaluate(x):
    rho = cp.forward(x)
    c, dc = solve(rho)
    gk = fac * c / c0 - 1.0
    dg = np.stack([fac[k] / c0[k] * cp.backward(dc[k]) for k in range(ncase)])
    return rho, float(rho[design].sum() / V0), cp.backward(dV) / V0, gk, dg


x = cp.x_init.copy()
if a.init:
    x = np.load(a.init if a.init.endswith('.npy') else os.path.join(a.init, 'cast_x.npy'))
    assert x.size == cp.nvar, '--init 의 변수 수가 다르다(격자·nw·tweb 가 같아야 한다)'

if a.fd:                                                          # 민감도 점검(유한 차분)
    rho, v, dv, gk, dg = evaluate(x)
    rng = np.random.default_rng(0)
    kk = int(np.argmax(np.abs(dg).sum(1)))
    for lab_, sl in (('gu', slice(0, cp.nc)), ('gl', slice(cp.nc, 2 * cp.nc)), ('w', slice(2 * cp.nc, cp.nvar))):
        inner = np.flatnonzero((x[sl] > 0.05) & (x[sl] < 0.95))             # 경계값에서는 중심 차분이 뜻이 없다
        cand = inner[np.argsort(-np.abs(dg[kk, sl][inner]))[:40]] + sl.start
        for i in rng.choice(cand, 4, replace=False):
            for d in (1e-2, 3e-3):
                xp, xm = x.copy(), x.copy()
                xp[i] += d
                xm[i] -= d
                _, vp, _, gp, _ = evaluate(xp)
                _, vm, _, gm, _ = evaluate(xm)
                print('%s[%d] d=%g  g(%s): fd %.4e  an %.4e   V: fd %.4e  an %.4e'
                      % (lab_, i, d, names[kk], (gp[kk] - gm[kk]) / (2 * d), dg[kk, i], (vp - vm) / (2 * d), dv[i]))
    solver.close()
    sys.exit()

os.makedirs(a.out, exist_ok=True)
mma = MMA(cp.nvar, ncase, np.zeros(cp.nvar), np.ones(cp.nvar), move=a.move)
log, best = [], None
for it in range(a.iters):
    t0 = time.time()
    rho, v, dv, gk, dg = evaluate(x)
    gmax = float(gk.max())
    if gmax <= a.gtol and (best is None or v < best[0] - 1e-4):
        best = (v, x.copy(), it)
    if it in (60, 120):
        mma.move *= 0.5                                           # 끝으로 갈수록 걸음을 줄여 제약 경계에서의 떨림을 줄인다
    xn = mma.update(x, v, dv, gk, dg)
    ch = float(np.abs(xn - x).max())
    log.append(dict(it=it, V=v, g=gk.tolist(), change=ch, t=time.time() - t0))
    print('it.%3d  V/V0 %.4f  gmax %+.4f (%s)  ch %.4f  %4.1fs' % (it + 1, v, gmax, names[int(gk.argmax())], ch, time.time() - t0), flush=True)
    if it % 10 == 9:
        np.save(os.path.join(a.out, 'cast_x_latest.npy'), x)
    if best is not None and it - best[2] > 30 and it > 130:       # 가용 최선값이 30회째 안 나아지면 끝낸다
        print('no improvement for 30 iterations — stop')
        break
    x = xn
solver.close()
if best is None:
    print('가용 설계를 찾지 못했다 — 마지막 설계를 낸다')
    best = (v, x, it)
v, x, itb = best
rho = cp.forward(x)
np.save(os.path.join(a.out, 'cast_x.npy'), x)
np.save(os.path.join(a.out, 'xPhys_minmax.npy'), rho.reshape(g.shape))
np.savez_compressed(os.path.join(a.out, 'cast_fields.npz'), **cp.fields(x))
Vtot = float(((mask == 2).sum() + rho[design].sum()) * g.h ** 3)
json.dump(dict(h=g.h, origin=list(g.origin), grid=list(g.tuple), drop_void=True, method='cast', nw=a.nw, tweb=a.tweb, keep=a.keep, penal=a.penal, volfrac=float(rho[design].mean()),
               V_over_V0=v, best_iter=itb, V_voxel=Vtot, mass_est_kg=Vtot * RHO * 1e3, factors=dict(zip(names, fac.tolist())), factors_file=a.factors,
               init=a.init, iters=len(log)), open(os.path.join(a.out, 'sp2_result.json'), 'w', encoding='utf-8'), indent=1)
json.dump(log, open(os.path.join(a.out, 'cast_log.json'), 'w', encoding='utf-8'))
print('best feasible: iter %d  V/V0 %.4f  voxel volume %.0f mm3 (%.3f kg)' % (itb + 1, v, Vtot, Vtot * RHO * 1e3))

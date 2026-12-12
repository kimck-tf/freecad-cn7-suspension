# -*- coding: utf-8 -*-
"""주조 형상 매개변수화 — 빼기 방향(Y, 허브 축) 기둥마다 재료를 한 구간으로만 둔다 (TO 가상환경 python, 모듈).

  복셀 격자를 Y 기둥 p = (ix, iz) 로 나눈다. 기둥의 재료는 [bot, top] 한 구간이다.
    top = cu + uu + ũ ,  bot = cl − ul − l̃          (단위: 복셀 칸, 기둥 아래 끝이 0;  uu = ul = umin 이 기본)
    - 모든 기둥은 중간면 c(p)(원본 너클의 살 가운데를 평활한 것) 둘레에 반두께 umin = (웹 두께/2)·sec θ 의 웹을 갖는다.
    - 비설계 살(과 forced = 반드시 남기는 설계 살)이 있는 기둥: [cl, cu] = 그 살의 범위, uu·ul = 웹이 그 밖으로 나가는 길이
      (체결부 살이 웹과 Y 로 어긋나 있어도 한 구간으로 이어진다 — 예: 허브 플랜지 판과 그 위의 웹)
    - 그 밖의 기둥: cl = cu = c(p), uu = ul = umin
    - 설계 공간이 Y 로 갈라진 곳에서 이웃과 웹이 겹치지 않는 기둥은 쓰지 않는다(뼈대에서 먼 쪽을 버린다) → 이웃 기둥끼리 살이 이어진다.
    - ũ, l̃ = 높이 변수 a·f 의 평면 방향 열림(침식 뒤 팽창, 구조 요소 nw 칸, 매끄러운 최소·최대 = 지수 ∓P 의 일반화 평균)
      → 평면 폭이 nw 칸에 못 미치는 리브는 사라진다. (팽창만 쓰면 큰 이웃에 가린 변수의 기울기가 0 이라 리브가 넓어지지 못한다.)
  평면 윤곽은 뼈대 K(비설계 살의 투영 + 원본 암의 중심선)에서 바깥으로 폭 W 만큼이다.
    f(q) = ramp(W̃(뿌리(q)) − D(q)) ,  D = K 까지의 측지 거리[칸], 뿌리 = K 에 닿는 첫 칸.  K 가 고리를 이루면 그 안쪽도 K 에 넣는다.
    → 윤곽은 섬유(뿌리가 같은 칸들)를 따라 단조라 K 로 수축된다: 새 구멍(창)이 생기지 않는다.
    폭의 하한: 암의 중심선(K 가 가는 곳) 옆은 암 폭이 nw 칸이 되게 0.5(nw−1)+0.5 칸, 체결부 덩어리(K 가 nw 칸 이상 굵은 곳) 옆은 0 —
    체결부 둘레에 1~2칸짜리 가는 테두리를 억지로 남기지 않는다.
  이 구조에서는 내부 공동·언더컷이 없고, 윤곽 안의 모든 기둥에 두께 2·umin 이상의 웹이 남는다.

  밀도: 복셀 j 의 밀도 = f(p) × ([j, j+1] 과 [bot, top] 이 겹치는 길이)  — 경계 복셀만 중간값(체적 분율).
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import csr_matrix
from skimage.graph import MCP_Geometric

A0 = 1.0                                                         # 일반화 평균에 넣기 전 높이에 더하는 값 [칸] (0 근처 특이성 방지)


def _shift(A, dx, dz):
    """out[x, z] = A[x + dx, z + dz] (밖은 0)"""
    out = np.zeros_like(A)
    nx, nz = A.shape
    xs, xe = max(0, -dx), min(nx, nx - dx)
    zs, ze = max(0, -dz), min(nz, nz - dz)
    out[xs:xe, zs:ze] = A[xs + dx:xe + dx, zs + dz:ze + dz]
    return out


class CastParam:
    def __init__(self, grid, mask, x0, nw=3, tweb=7.5, P=8.0, rw=4.0, forced=None, verbose=True):
        nx, ny, nz = grid.tuple
        h = grid.h
        self.grid, self.nw, self.tweb, self.P = grid, nw, tweb, P
        E = np.arange(grid.nele).reshape(nz, nx, ny).transpose(1, 2, 0)[:, ::-1, :]     # [ix, iy, iz] → 평탄 요소 번호
        M = np.asarray(mask).ravel()[E]
        X0 = np.asarray(x0).ravel()[E] > 0.5
        self.forced = np.zeros(grid.nele, bool) if forced is None else np.asarray(forced, bool)
        nd, nv = (M == 2) | self.forced[E], M != 0                  # 남기는 살도 기둥의 핵에 넣는다(구간이 하나로 유지된다)
        FP0 = X0.any(1)
        J = np.arange(ny)

        def runs(b):
            d = np.diff(np.concatenate([[0], b.astype(np.int8), [0]]))
            return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))

        # --- 중간면: 원본 살의 가운데 → 가장 가까운 값으로 넓힌 뒤 평활
        craw = np.zeros((nx, nz))
        for ix, iz in zip(*np.nonzero(FP0)):
            a, b = max(runs(X0[ix, :, iz]), key=lambda r: r[1] - r[0])
            craw[ix, iz] = 0.5 * (a + b)
        idx = ndi.distance_transform_edt(~FP0, return_distances=False, return_indices=True)
        cs = ndi.gaussian_filter(craw[idx[0], idx[1]], 2.0, mode='nearest')
        gx, gz = np.gradient(cs)
        sec = np.minimum(np.sqrt(1.0 + gx ** 2 + gz ** 2), 1.8)
        hw2 = 0.5 * (tweb / h) * sec                                # 웹 반두께 [칸] (Y 방향으로 잰 값)

        # --- 기둥별 구간
        cl, cu, lo, hi = (np.full((nx, nz), np.nan) for _ in range(4))
        uu, ul, ot, ob = np.zeros((nx, nz)), np.zeros((nx, nz)), np.full((nx, nz), np.nan), np.full((nx, nz), np.nan)
        ok = np.zeros((nx, nz), bool)
        for ix, iz in zip(*np.nonzero(nv.any(1))):
            col_nv, col_nd, col_x0 = nv[ix, :, iz], nd[ix, :, iz], X0[ix, :, iz]
            hw, c = hw2[ix, iz], cs[ix, iz]
            rr = [r for r in runs(col_nv) if r[1] - r[0] >= 2 * hw]
            web = None                                               # 웹 구간과 그것이 들어가는 설계 공간 구간(중간면에 가장 가까운 것)
            if rr:
                r = min(rr, key=lambda r: max(r[0] - c, c - r[1], 0.0))
                cw = float(np.clip(c, r[0] + hw, r[1] - hw))
                web = (cw - hw, cw + hw, r)
            if col_nd.any():
                jj = np.flatnonzero(col_nd)
                a, b, du, dl = jj[0], jj[-1] + 1, 0.0, 0.0
                rl = [r for r in runs(col_nv) if r[0] <= a < r[1]][0][0]
                rh = [r for r in runs(col_nv) if r[0] < b <= r[1]][0][1]
                if web:
                    du, dl, rl, rh = max(web[1] - b, 0.0), max(a - web[0], 0.0), min(rl, web[2][0]), max(rh, web[2][1])
            elif web:
                a = b = 0.5 * (web[0] + web[1])
                du, dl, (rl, rh) = hw, hw, web[2]
            else:
                continue
            cl[ix, iz], cu[ix, iz], lo[ix, iz], hi[ix, iz], uu[ix, iz], ul[ix, iz], ok[ix, iz] = a, b, rl, rh, du, dl, True
            r0 = [r for r in runs(col_x0) if r[0] <= b and r[1] >= a]      # 핵에 닿는 원본 살의 끝(초기값용)
            if r0:
                ot[ix, iz], ob[ix, iz] = max(r[1] for r in r0), min(r[0] for r in r0)

        nbad0 = int((FP0 & ~ok).sum())
        # --- 뼈대 K: 비설계 투영 + 각 비설계 섬에서 허브 링까지의 원본 암 중심선
        K = nd.any(1) & ok
        lab, n = ndi.label(K, structure=np.ones((3, 3)))
        root = 1 + int(np.argmax(np.bincount(lab.ravel())[1:]))
        inside = FP0 & ok
        cost = np.full((nx, nz), np.inf)
        cost[inside] = 1.0 / np.maximum(ndi.distance_transform_edt(inside)[inside], 0.5) ** 2
        cost[K] = 1e-3
        mcp = MCP_Geometric(cost, fully_connected=True)
        cum, _ = mcp.find_costs(list(zip(*np.nonzero(lab == root))))
        spine = np.zeros((nx, nz), bool)
        for i in range(1, n + 1):
            if i == root:
                continue
            cells = np.argwhere(lab == i)
            end = cells[np.argmin(cum[cells[:, 0], cells[:, 1]])]
            if not np.isfinite(cum[end[0], end[1]]):
                raise RuntimeError('비설계 섬 %d 이 원본 윤곽 안에서 허브 링에 이어지지 않는다' % i)
            for q in mcp.traceback(tuple(end)):
                spine[q] = True
        K |= spine
        K |= ndi.binary_fill_holes(K) & ok                           # K 가 고리를 이루는 곳(클램프 면판 + 볼트 보스 등)의 안쪽은 늘 윤곽에 넣는다 — 창이 되지 않게

        # --- K 까지의 측지 거리와 섬유(뿌리). 이웃과 꼭 남는 구간이 1칸도 안 겹치는 기둥은 뼈대에서 먼 쪽을 버린다
        ml, mu = cl - ul, cu + uu
        nok0 = int(ok.sum())
        while True:
            mcp = MCP_Geometric(np.where(ok, 1.0, np.inf), fully_connected=True)
            D, tb = mcp.find_costs(list(zip(*np.nonzero(K))))
            ok &= np.isfinite(D)
            drop = np.zeros_like(ok)
            for dx, dz in ((1, 0), (0, 1)):
                p, q = (slice(0, nx - dx), slice(0, nz - dz)), (slice(dx, nx), slice(dz, nz))
                with np.errstate(invalid='ignore'):
                    gap = ok[p] & ok[q] & (np.minimum(mu[p], mu[q]) - np.maximum(ml[p], ml[q]) < 1.0)
                    far = D[q] >= D[p]
                drop[q] |= gap & far & ~K[q]
                drop[p] |= gap & ~far & ~K[p]
            if not drop.any():
                break
            ok &= ~drop
        with np.errstate(invalid='ignore'):
            ngap = sum(int((ok[p] & ok[q] & (np.minimum(mu[p], mu[q]) - np.maximum(ml[p], ml[q]) < 1.0)).sum())
                       for p, q in (((slice(0, nx - 1), slice(None)), (slice(1, nx), slice(None))), ((slice(None), slice(0, nz - 1)), (slice(None), slice(1, nz)))))
        u0 = np.maximum(np.nan_to_num(ot - cu - uu), 0.0)               # 원본 높이(초기값)
        l0 = np.maximum(np.nan_to_num(cl - ul - ob), 0.0)
        off = np.asarray(mcp.offsets)
        order = np.argsort(D[ok & ~K], kind='stable')
        cells = np.argwhere(ok & ~K)[order]
        pred = cells - off[tb[cells[:, 0], cells[:, 1]]]
        if not np.all(D[pred[:, 0], pred[:, 1]] < D[cells[:, 0], cells[:, 1]]):
            pred = cells + off[tb[cells[:, 0], cells[:, 1]]]
            assert np.all(D[pred[:, 0], pred[:, 1]] < D[cells[:, 0], cells[:, 1]])
        rootc = -np.ones((nx, nz), int)                              # 고리 칸(K 에 닿는 첫 칸) 번호
        ring = []
        for (qx, qz), (px, pz) in zip(cells, pred):
            if K[px, pz]:
                rootc[qx, qz] = len(ring)
                ring.append((qx, qz))
            else:
                rootc[qx, qz] = rootc[px, pz]
        ring = np.asarray(ring)
        nr = len(ring)

        # 고리 변수 필터(원뿔, 반경 rw 칸): 뼈대를 가로지르는 쌍은 뺀다(암의 양쪽 폭을 따로 정하게)
        d = np.linalg.norm(ring[:, None, :] - ring[None, :, :], axis=2)
        ii, jj = np.nonzero(d < rw)
        cross = np.zeros(len(ii), bool)
        for t in (0.25, 0.5, 0.75):
            m = np.rint(ring[ii] + t * (ring[jj] - ring[ii])).astype(int)
            cross |= K[m[:, 0], m[:, 1]]
        ii, jj = ii[~cross], jj[~cross]
        A = csr_matrix((rw - d[ii, jj], (ii, jj)), shape=(nr, nr))
        self.A = csr_matrix(A.multiply(1.0 / A.sum(1)))

        # --- 기둥 목록과 배열
        cx, cz = np.nonzero(ok)
        self.cx, self.cz, self.nc, self.nr = cx, cz, len(cx), nr
        self.ok, self.K2, self.D2, self.FP0 = ok, K, np.where(ok, D, np.nan), FP0
        g = lambda a: a[cx, cz]
        self.cl, self.cu, self.lo, self.hi, self.uu, self.ul = g(cl), g(cu), g(lo), g(hi), g(uu), g(ul)
        self.isK, self.D, self.root = g(K), g(D), g(rootc)
        self.Hu = 1.2 * float(np.max(self.hi - self.cu - self.uu))      # 매끄러운 최대가 깎는 몫(최대 24 %)만큼 여유
        self.Hl = 1.2 * float(np.max(self.cl - self.lo - self.ul))
        rr = 0.5 * nw                                               # K 가 굵은 곳(체결부 덩어리): 지름 nw 칸 원판으로 연 것
        disc = np.array([[dx * dx + dz * dz <= rr * rr + 0.3 for dz in range(-nw, nw + 1)] for dx in range(-nw, nw + 1)])
        Kthick = ndi.binary_opening(K, structure=disc)
        near_thick = ndi.binary_dilation(Kthick, structure=np.ones((3, 3)))[ring[:, 0], ring[:, 1]]
        self.Wmin = np.where(near_thick, -0.5, 0.5 * (nw - 1) + 0.5)    # 고리 칸마다
        self.Wmax = float(np.nanmax(self.D)) + 0.5
        self.Ecol = E[cx, :, cz]                                     # (nc, ny) 평탄 요소 번호
        Mc = M[cx, :, cz]
        inreach = (J[None, :] >= self.lo[:, None]) & (J[None, :] < self.hi[:, None])
        core = (J[None, :] >= np.floor(self.cl)[:, None]) & (J[None, :] < np.ceil(self.cu)[:, None]) & (self.cu > self.cl)[:, None]
        self.var = (Mc == 1) & inreach & ~core                       # 높이·윤곽 변수가 정하는 설계 복셀
        static = np.zeros(grid.nele)                                 # 변수와 무관한 밀도
        mflat = np.asarray(mask).ravel()
        static[mflat == 2] = 1.0
        keep = (Mc == 1) & core
        static[self.Ecol[keep]] = (np.asarray(x0).ravel()[self.Ecol[keep]] > 0.5)
        self.static = static
        self.reach = np.zeros(grid.nele, bool)                       # 풀이에 남길 요소(비설계 + 닿을 수 있는 설계)
        self.reach[mflat == 2] = True
        self.reach[self.Ecol[(Mc == 1) & inreach]] = True
        self.J = J
        # 구조 요소(평면 nw 칸 원판)
        r = 0.5 * nw
        self.B = [(dx, dz) for dx in range(-nw, nw + 1) for dz in range(-nw, nw + 1) if dx * dx + dz * dz <= r * r + 0.3]
        okf = ok.astype(float)
        self.nB = sum(_shift(okf, dx, dz) for dx, dz in self.B)[cx, cz]
        self.shape2 = (nx, nz)

        # --- 초기값: 원본 너클에 가까운 형상 (높이는 원본 그대로, 폭은 원본 윤곽까지)
        gu0 = np.clip(u0[cx, cz] / self.Hu, 0.0, 1.0)
        gl0 = np.clip(l0[cx, cz] / self.Hl, 0.0, 1.0)
        W0 = np.full(nr, self.Wmin)
        sel = ~self.isK & FP0[cx, cz]
        np.maximum.at(W0, self.root[sel], self.D[sel] + 0.5)
        self.x_init = np.concatenate([gu0, gl0, np.clip((W0 - self.Wmin) / (self.Wmax - self.Wmin), 0.0, 1.0)])
        self.nvar = 2 * self.nc + nr
        if verbose:
            print('cast param: columns %d (K %d, ring %d)  vars %d  design voxels %d  Hu %.1f Hl %.1f Wmax %.1f [cells]  B %d cells  web %.1f mm  sec max %.2f'
                  % (self.nc, int(self.isK.sum()), nr, self.nvar, int(self.var.sum()), self.Hu, self.Hl, self.Wmax, len(self.B), tweb, float(sec[ok].max())))
            print('   ring cells next to thick K (no minimum rim) %d / %d' % (int(near_thick.sum()), nr))
            print('   columns dropped (no overlap with a neighbor) %d, of them in the original footprint %d;  neighbor pairs still not overlapping %d'
                  % (nok0 - int(ok.sum()), int((FP0 & ~ok).sum()) - nbad0, ngap))

    # ------------------------------------------------------------------ 순방향
    def _gm(self, v, s):
        """구조 요소 안 일반화 평균 (지수 s: −P 는 최소, +P 는 최대에 가깝다)"""
        v2 = np.zeros(self.shape2)
        v2[self.cx, self.cz] = v ** s
        S = sum(_shift(v2, dx, dz) for dx, dz in self.B)[self.cx, self.cz] / self.nB
        return S ** (1.0 / s), S

    def _gm_T(self, gbar, v, S, s):
        """∂/∂v ← ∂/∂(일반화 평균)"""
        t2 = np.zeros(self.shape2)
        t2[self.cx, self.cz] = gbar * S ** (1.0 / s - 1.0) / self.nB
        return sum(_shift(t2, -dx, -dz) for dx, dz in self.B)[self.cx, self.cz] * v ** (s - 1.0)

    def forward(self, x):
        nc, P = self.nc, self.P
        au, al = x[:nc] * self.Hu, x[nc:2 * nc] * self.Hl
        W = self.Wmin + x[2 * nc:] * (self.Wmax - self.Wmin)
        s = np.where(self.isK, 1.0, (self.A @ W)[np.maximum(self.root, 0)] - self.D + 0.5)
        f = np.clip(s, 0.0, 1.0)
        c = dict(au=au, al=al, s=s, f=f)
        for k, av in (('u', au), ('l', al)):                          # 열림 = 침식(최소) → 팽창(최대)
            v = av * f + A0
            e, Se = self._gm(v, -P)
            o, So = self._gm(e, P)
            c.update({'v' + k: v, 'e' + k: e, 'Se' + k: Se, 'So' + k: So, 't' + k: o - A0})
        top = self.cu + self.uu + c['tu']
        bot = self.cl - self.ul - c['tl']
        J = self.J[None, :]
        ov = np.clip(np.minimum(top[:, None], J + 1.0) - np.maximum(bot[:, None], J), 0.0, 1.0)
        rho = self.static.copy()
        rho[self.Ecol[self.var]] = (f[:, None] * ov)[self.var]
        rho[self.forced] = 1.0
        c.update(top=top, bot=bot, ov=ov)
        self._c = c
        return rho

    def backward(self, drho):
        """∂F/∂x ← ∂F/∂rho (평탄, nele). 직전 forward 의 상태를 쓴다."""
        c, nc, P = self._c, self.nc, self.P
        G = np.where(self.var, np.where(self.forced[self.Ecol], 0.0, drho[self.Ecol]), 0.0)
        J = self.J[None, :]
        top, bot, f = c['top'][:, None], c['bot'][:, None], c['f'][:, None]
        at_top = (J < top) & (top <= J + 1.0) & (top > np.maximum(bot, J))
        at_bot = (J <= bot) & (bot < J + 1.0) & (np.minimum(top, J + 1.0) > bot)
        dt = {'u': (G * f * at_top).sum(1), 'l': (G * f * at_bot).sum(1)}     # ∂/∂l̃ = −∂/∂bot
        df = (G * c['ov']).sum(1)
        da = {}
        for k, av in (('u', c['au']), ('l', c['al'])):
            dv = self._gm_T(self._gm_T(dt[k], c['e' + k], c['So' + k], P), c['v' + k], c['Se' + k], -P)
            da[k] = dv * c['f']
            df = df + dv * av
        df = df * ((c['s'] > 0.0) & (c['s'] < 1.0) & ~self.isK)
        dW = np.bincount(np.maximum(self.root, 0), weights=df, minlength=self.nr)
        return np.concatenate([da['u'] * self.Hu, da['l'] * self.Hl, (self.A.T @ dW) * (self.Wmax - self.Wmin)])

    def fields(self, x):
        """재구성·점검용 2차원 장(물리 좌표): 윤곽(0/1), 구간 [bot, top] 의 y 좌표, 핵 범위"""
        self.forward(x)
        c, g = self._c, self.grid
        nx, nz = self.shape2
        out = {}
        for k, v in (('top', np.minimum(c['top'], self.hi)), ('bot', np.maximum(c['bot'], self.lo)), ('cl', self.cl), ('cu', self.cu)):
            a = np.full((nx, nz), np.nan)
            a[self.cx, self.cz] = g.origin[1] + v * g.h
            out[k] = a
        fp = np.zeros((nx, nz), bool)
        fp[self.cx, self.cz] = c['f'] > 0.5
        out.update(fp=fp, K=self.K2, D=self.D2, ok=self.ok, origin=np.asarray(g.origin, float), h=g.h)
        return out

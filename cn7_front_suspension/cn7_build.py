# -*- coding: utf-8 -*-
"""
현대 아반떼(CN7) 전륜 서스펜션 + 조향계 3D 모델 생성 (FreeCAD 안에서 실행)

모든 형상은 설계 자세(직진)의 전역 좌표로 만든다. 강체마다 App::Part 하나를 두고,
조향 시에는 App::Part 의 Placement 만 바꾼다(cn7_steer.apply_pose).
RH 형상을 만든 뒤 XZ 평면 대칭으로 LH 를 얻는다.
"""
import math
import numpy as np
import FreeCAD as App
import Part
from FreeCAD import Vector as V
import cn7_kinematics as K
from cn7_kinematics import unit, EST, SPEC, EX, EY, Z

DOC_NAME = 'CN7_FrontSuspension'
H = K.HP_RH

COL = dict(
    subframe=(0.21, 0.22, 0.25), lca=(0.30, 0.31, 0.34), rubber=(0.06, 0.06, 0.06), steel=(0.66, 0.67, 0.70),
    knuckle=(0.47, 0.47, 0.49), hub=(0.62, 0.63, 0.66), disc=(0.74, 0.74, 0.76), caliper=(0.36, 0.37, 0.40),
    strut=(0.13, 0.13, 0.15), rod=(0.88, 0.89, 0.91), spring=(0.23, 0.25, 0.30), bump=(0.92, 0.80, 0.32),
    wheel=(0.80, 0.81, 0.84), tire=(0.09, 0.09, 0.10),
    rack=(0.96, 0.58, 0.10), tierod=(0.96, 0.58, 0.10), pinion=(0.86, 0.14, 0.12), shaft=(0.97, 0.76, 0.16),
    housing=(0.78, 0.80, 0.84), swheel=(0.14, 0.14, 0.16), marker=(0.90, 0.10, 0.10), motor=(0.30, 0.31, 0.34),
    stab=(0.22, 0.40, 0.62), link=(0.30, 0.50, 0.72),
)


# ---------------------------------------------------------------- 형상 도우미
def v(a):
    return V(float(a[0]), float(a[1]), float(a[2]))


def cyl(p1, p2, r):
    p1 = v(p1)
    d = v(p2) - p1
    return Part.makeCylinder(r, d.Length, p1, d)


def cyl_c(c, axis, r, h):
    axis = unit(axis)
    c = np.asarray(c, float)
    return cyl(c - axis * h / 2, c + axis * h / 2, r)


def ball(c, r):
    return Part.makeSphere(r, v(c))


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def frame(o, ex, ez):
    """원점 o, 로컬 z축 ez, 로컬 x축 ex(ez 에 직교화) 인 Placement"""
    ez = unit(ez)
    ex = np.asarray(ex, float)
    ex = unit(ex - (ex @ ez) * ez)
    ey = np.cross(ez, ex)
    return App.Placement(App.Matrix(ex[0], ey[0], ez[0], o[0], ex[1], ey[1], ez[1], o[1],
                                    ex[2], ey[2], ez[2], o[2], 0, 0, 0, 1))


def put(shape, pl=None):
    """변환(pl 과 형상 자체의 Placement)을 형상에 굽는다. 결과의 Placement 는 항등.
    Placement 를 남겨 두면 mirror 와 문서 객체의 Placement 가 어긋난다."""
    s = shape.copy()
    m = s.Placement.toMatrix()
    if pl is not None:
        m = pl.toMatrix().multiply(m)
    s.Placement = App.Placement()
    s.transformShape(m, True)
    return s


def mirror(shape):
    """XZ 평면 대칭(Y -> -Y)"""
    m = App.Matrix()
    m.A22 = -1.0
    s = put(shape)
    s.transformShape(m, True)
    return s


def fuse(shapes):
    s = shapes[0].fuse(list(shapes[1:])) if len(shapes) > 1 else shapes[0]
    try:
        return s.removeSplitter()
    except Exception:
        return s


def revolve(profile, pl=None):
    """(r, z) 다각형을 로컬 z축 둘레로 360도 회전"""
    pts = [V(r, 0, z) for r, z in profile]
    s = Part.Face(Part.makePolygon(pts + [pts[0]])).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    return put(s, pl) if pl else s


def ring(ro, ri, z0, z1, pl=None):
    return revolve([(ri, z0), (ro, z0), (ro, z1), (ri, z1)], pl)


def hexprism(c, axis, af, h):
    """중심 c 에서 axis 방향으로 높이 h 인 육각 기둥(맞변 거리 af)"""
    r = af / math.sqrt(3)
    pts = [V(r * math.cos(math.radians(60 * i)), r * math.sin(math.radians(60 * i)), 0) for i in range(6)]
    s = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, h))
    return put(s, frame(np.asarray(c, float), EX if abs(unit(axis) @ EX) < 0.9 else EY, axis))


def plate(pts2d, o, u, w, t, smooth=False):
    """평면(o; u, w) 위 2D 윤곽을 법선(u x w) 방향으로 두께 t (평면 대칭) 돌출"""
    u = unit(u)
    w = np.asarray(w, float)
    w = unit(w - (w @ u) * u)
    n = np.cross(u, w)
    P = [np.asarray(o, float) + a * u + b * w - n * t / 2 for a, b in pts2d]
    if smooth:
        bs = Part.BSplineCurve()
        bs.interpolate([v(p) for p in P], PeriodicFlag=True)
        f = Part.Face(Part.Wire(bs.toShape()))
    else:
        f = Part.Face(Part.makePolygon([v(p) for p in P] + [v(P[0])]))
    return f.extrude(v(n * t))


def link_plate(c1, r1, c2, r2, nrm, t):
    """두 원(c1,r1)-(c2,r2)의 외접선으로 둘러싼 판(법선 nrm 근사, 두께 t)"""
    c1 = np.asarray(c1, float)
    c2 = np.asarray(c2, float)
    d = np.linalg.norm(c2 - c1)
    e = (c2 - c1) / d
    nrm = np.asarray(nrm, float)
    n = unit(nrm - (nrm @ e) * e)
    p = np.cross(n, e)
    al = math.acos((r1 - r2) / d)

    def pt(c, r, ang):
        return c + r * (math.cos(ang) * e + math.sin(ang) * p) - n * t / 2

    a1, a2, b2, b1 = pt(c1, r1, al), pt(c2, r2, al), pt(c2, r2, -al), pt(c1, r1, -al)
    m2, m1 = pt(c2, r2, 0.0), pt(c1, r1, math.pi)
    edges = [Part.makeLine(v(a1), v(a2)), Part.Arc(v(a2), v(m2), v(b2)).toShape(),
             Part.makeLine(v(b2), v(b1)), Part.Arc(v(b1), v(m1), v(a1)).toShape()]
    return Part.Face(Part.Wire(edges)).extrude(v(n * t))


def pipe_path(points, ro, ri, bend_r):
    """꺾인 선(points)을 모서리 반경 bend_r 로 둥글린 경로에 원형(중공) 단면을 스윕"""
    pts = [np.asarray(p, float) for p in points]
    edges = []
    cur = pts[0]
    for i in range(1, len(pts) - 1):
        d1, d2 = unit(pts[i] - cur), unit(pts[i + 1] - pts[i])
        ang = math.acos(max(-1.0, min(1.0, d1 @ d2)))
        tl = bend_r * math.tan(ang / 2)
        a, b = pts[i] - d1 * tl, pts[i] + d2 * tl
        bis = unit(d2 - d1)
        mid = pts[i] + bis * (bend_r / math.cos(ang / 2) - bend_r)
        edges += [Part.makeLine(v(cur), v(a)), Part.Arc(v(a), v(mid), v(b)).toShape()]
        cur = b
    edges.append(Part.makeLine(v(cur), v(pts[-1])))
    d0 = unit(pts[1] - pts[0])
    prof = Part.Face(Part.Wire(Part.makeCircle(ro, v(pts[0]), v(d0))))
    if ri > 0:
        prof = prof.cut(Part.Face(Part.Wire(Part.makeCircle(ri, v(pts[0]), v(d0)))))
    return Part.Wire(edges).makePipe(prof)


def strut_pt(t):
    """스트럿(댐퍼) 축 위, 상부 마운트에서 아래로 t mm 인 점"""
    return H['TOP'] + H['DD'] * t


# 로컬 좌표계
PS = frame(H['TOP'], H['STRUT_EX'], H['STRUT_EZ'])          # 스트럿: x=후방, y=외측, z=축 상방 (z=-t)
PW = frame(H['WC'], Z, H['N'])                              # 휠: x=상방, y=후방, z=바깥
PF = frame(K.PIN_O, EY, K.PIN_A)                            # 피니언: x=랙 진행(+Y), y=랙->피니언, z=피니언 축
_u = unit(H['LCA_G'] - H['LCA_A'])
_w = H['LBJ'] - H['LCA_A']
_w = unit(_w - (_w @ _u) * _u)
LCA_N = np.cross(_u, _w)                                    # 로어암 판 법선(위)
PA_F = frame(H['LCA_A'], _u, LCA_N)                         # A 부시: x=축(후방), y=외측, z=법선
PG_F = frame(H['LCA_G'], _u, LCA_N)


# ---------------------------------------------------------------- 휠·타이어·허브·브레이크 (RH)
def make_tire():
    w_, ar, rim = SPEC['tire']
    ro = rim * 25.4 / 2 + w_ * ar / 100.0                   # 317.15
    side = [(216.0, 86.0), (222.0, 97.0), (236.0, 107.0), (255.0, 112.0), (270.0, 112.5), (286.0, 110.0),
            (300.0, 104.0), (310.0, 95.0), (315.0, 86.0), (ro, 76.0)]
    crown = []
    for gc in (38.0, 0.0, -38.0):                           # 세로 홈 3줄(외관용)
        crown += [(ro, gc + 4.5), (ro - 7, gc + 4.5), (ro - 7, gc - 4.5), (ro, gc - 4.5)]
    prof = side + crown + [(r, -z) for r, z in reversed(side)]
    return revolve(prof, PW)


def make_wheel():
    et = EST['wheel_et']
    barrel = revolve([(233.4, -100.9), (233.4, -88.9), (215.9, -88.9), (215.9, -58), (197, -40), (197, 35),
                      (215.9, 58), (215.9, 88.9), (233.4, 88.9), (233.4, 100.9), (224, 100.9), (207.5, 94),
                      (207.5, 60), (189, 37), (189, -42), (207.5, -60), (207.5, -94), (224, -100.9)])
    pad = Part.makeCylinder(80, 25, V(0, 0, et))
    parts = [barrel, pad]
    for i in range(5):
        a = math.radians(90 + 72 * i)
        e, p = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        o = np.array([0, 0, et + 21.0])
        parts.append(plate([(60, -24), (212, -15), (212, 15), (60, 24)], o, e, p, 24))
    w = fuse(parts)
    holes = [Part.makeCylinder(SPEC['center_bore'] / 2, 60, V(0, 0, et - 10))]
    for i in range(5):
        a = math.radians(54 + 72 * i)
        r = SPEC['pcd'] / 2
        holes.append(Part.makeCylinder(7.5, 60, V(r * math.cos(a), r * math.sin(a), et - 10)))
    w = w.cut(holes)
    return put(w, PW)


def make_hub_parts():
    et = EST['wheel_et']
    hub = revolve([(0, -32), (31, -32), (31, 34), (70, 34), (70, 46), (33.3, 46), (33.3, 58), (0, 58)])
    studs, nuts = [], []
    for i in range(5):
        a = math.radians(54 + 72 * i)
        r = SPEC['pcd'] / 2
        c = np.array([r * math.cos(a), r * math.sin(a), 0.0])
        studs.append(Part.makeCylinder(6, 42, v(c + np.array([0, 0, 40.0]))))
        nuts.append(hexprism(c + np.array([0, 0, et + 25.0]), Z, 19, 16))
    cap = Part.makeCylinder(30, 6, V(0, 0, et + 25))
    bearing = ring(37.3, 31.2, -30, 16)
    hub_all = Part.makeCompound([hub, bearing] + studs)
    return put(hub_all, PW), put(Part.makeCompound(nuts), PW), put(cap, PW)


def make_disc():
    hat = revolve([(33.6, 46), (33.6, 53), (78, 53), (78, 30), (72, 30), (72, 46)])
    r_out = ring(SPEC['front_disc_dia'] / 2, 78, 23, 30)
    r_in = ring(SPEC['front_disc_dia'] / 2, 88, 7, 14)
    vanes = []
    for i in range(30):
        b = Part.makeBox(46, 5, 9, V(92, -2.5, 14))
        b.rotate(V(0, 0, 0), V(0, 0, 1), 12 * i)
        vanes.append(b)
    return put(Part.makeCompound([hat, r_out, r_in] + vanes), PW)


# 캘리퍼 로컬: x=반경(전방·약간 위), y=접선, z=바깥
_rho = unit(np.array([-math.cos(math.radians(15)), 0.0, math.sin(math.radians(15))]))
PC = frame(H['WC'], _rho, H['N'])
CAL_LUG = [(96.0, 64.0, -26.0), (96.0, -64.0, -26.0)]      # 너클 러그 볼트 위치(캘리퍼 로컬)


def make_caliper():
    body = box(96, 164, -58, 58, -52, 46).cut([box(80, 146, -70, 70, -8, 38), box(90, 146, -22, 22, 37, 47)])
    piston = Part.makeCylinder(33, 20, V(118, 0, -70))
    carrier = box(88, 150, -75, 75, -20, -9).cut(box(100, 151, -50, 50, -21, -8))
    bridges = [box(143, 158, 60, 75, -20, 40), box(143, 158, -75, -60, -20, 40)]
    bolts = [Part.makeCylinder(7, 16, V(x, y, -36)) for x, y, _ in CAL_LUG]
    return put(fuse([body, piston, carrier] + bridges + bolts), PC)


# ---------------------------------------------------------------- 너클 (RH)
EAR_T = 490.0                                               # 스트럿 클램프 중심 스테이션


def make_knuckle():
    wc, n, lbj, kk, otr = H['WC'], H['N'], H['LBJ'], H['K'], H['OTR']
    housing = cyl(wc - n * 34, wc + n * 20, 50)
    ear = put(box(-17, 17, 31, 66, -EAR_T - 46, -EAR_T + 46), PS)
    ear_c = strut_pt(EAR_T) + H['STRUT_EY'] * 48.5
    upper = link_plate(wc - n * 14, 30, ear_c, 26, EX, 34)
    lower = link_plate(wc - n * 14, 30, lbj + kk * 46, 20, EX, 30)
    lboss = cyl(lbj + kk * 33, lbj + kk * 59, 21)
    sboss_c = otr + Z * 30
    sarm = link_plate(np.array([22.0, wc[1] - 16.0, 272.0]), 22, sboss_c, 18, Z, 20)
    sboss = cyl(otr + Z * 19, otr + Z * 41, 18)
    lugs = []
    for x, y, z in CAL_LUG:
        q = PC.multVec(V(x, y, z))
        c2 = np.array([q.x, q.y, q.z])
        lugs.append(link_plate(wc - n * 26, 40, c2, 13, n, 12))
    k = fuse([housing, ear, upper, lower, lboss, sarm, sboss] + lugs)
    return k.cut(cyl(wc - n * 40, wc + n * 30, 37.5))


def make_knuckle_studs():
    lbj, kk, otr = H['LBJ'], H['K'], H['OTR']
    s_l = fuse([ball(lbj, 13.0), cyl(lbj, lbj + kk * 68, 8)])
    s_l = Part.makeCompound([s_l, hexprism(lbj + kk * 59, kk, 22, 9)])
    s_t = fuse([ball(otr, 11.0), cyl(otr, otr + Z * 54, 6)])
    s_t = Part.makeCompound([s_t, hexprism(otr + Z * 41, Z, 19, 10)])
    return s_l, s_t


# ---------------------------------------------------------------- 스트럿 (RH, 스트럿 로컬 z = -t)
def make_strut():
    tube = Part.makeCylinder(25.5, 335, V(0, 0, -540))
    cap = Part.makeCylinder(19, 6, V(0, 0, -205))
    seat = revolve([(25.5, -255), (80, -255), (80, -241), (76, -241), (76, -250), (25.5, -250)])
    sleeve = ring(29.5, 25.5, -540, -440)
    fl = [box(17.5, 22.5, 0, 68, -538, -442), box(-22.5, -17.5, 0, 68, -538, -442)]
    tab = box(8, 46, -23, -17, -389, -345)
    body = fuse([tube, cap, seat, sleeve, tab] + fl)

    bolts = []
    for dz in (-26, 26):
        c = np.array([0.0, 46.0, -EAR_T + dz])
        bolts += [cyl(c - EX * 30, c + EX * 30, 6.5), hexprism(c + EX * 22.5, EX, 19, 9), hexprism(c - EX * 31.5, EX, 19, 9)]
    rod = fuse([Part.makeCylinder(11, 237, V(0, 0, -215)), hexprism(np.array([0, 0, 12.0]), Z, 19, 10)])
    useat = revolve([(13, -30), (70, -30), (70, -45), (66, -45), (66, -35), (13, -35)])
    bearing = ring(50, 30, -30, -20)
    bump = ring(27, 11.5, -98, -38)

    # 코일 스프링: 선경 13, 평균 지름 124, 유효 4.6권, 설치 길이 202
    turns, hgt, rm, rw = 4.6, 202.0, 62.0, 6.5
    pitch = hgt / turns
    helix = Part.makeHelix(pitch, hgt, rm)
    prof = Part.Wire(Part.makeCircle(rw, V(rm, 0, 0), V(0, 1, pitch / (2 * math.pi * rm))))
    spring = Part.Wire(helix).makePipeShell([prof], True, True)
    spring.translate(V(0, 0, -243.5))

    ls = put(ball(np.array([28.0, -44.0, -EST['stab_strut_t']]), 8.0), PS)
    s0 = H['SLINK_TOP']
    ey = H['STRUT_EY']
    lstud = fuse([ls, cyl(s0, s0 + ey * 40, 5)])
    lstud = Part.makeCompound([lstud, hexprism(s0 + ey * 27, ey, 17, 9)])
    return dict(body=put(body, PS), bolts=put(Part.makeCompound(bolts), PS), rod=put(rod, PS),
                useat=put(Part.makeCompound([useat, bearing]), PS), bump=put(bump, PS),
                spring=put(spring, PS), lstud=lstud)


def make_top_mount():
    rubber = revolve([(14, -14), (58, -14), (58, 2), (40, 8), (14, 8)])
    pl = ring(72, 24, 8, 12)
    studs = []
    for a in (90, 210, 330):
        studs.append(Part.makeCylinder(5, 30, V(56 * math.cos(math.radians(a)), 56 * math.sin(math.radians(a)), 12)))
    return put(rubber, PS), put(Part.makeCompound([pl] + studs), PS)


# ---------------------------------------------------------------- 로어암 (RH)
# 후방 다리 바깥 윤곽은 내륜 풀 록에서 타이어 안쪽 숄더와 20 mm 이상 떨어지도록 잡았다
LCA_OUTLINE = [(-30, 26), (-27, 150), (-22, 260), (-16, 335), (-8, 368), (21, 390), (50, 368), (56, 335),
               (60, 255), (72, 190), (126, 130), (216, 70), (292, 40), (345, 22), (352, -10), (318, -28),
               (270, -4), (200, 24), (132, 60), (78, 72), (38, 56), (30, 26)]


def make_lca():
    pa, pg, lbj, kk = H['LCA_A'], H['LCA_G'], H['LBJ'], H['K']
    arm = plate(LCA_OUTLINE, pa, _u, _w, 24, smooth=True)
    s = fuse([arm, cyl_c(pa, _u, 30, 56), cyl_c(pg, LCA_N, 40, 44), cyl_c(lbj, LCA_N, 30, 24),
              cyl(lbj - kk * 14, lbj + kk * 10, 26)])
    s = s.cut([cyl_c(pa, _u, 24, 60), cyl_c(pg, LCA_N, 31, 48), ball(lbj, 13.3), cyl(lbj, lbj + kk * 24, 13)])
    rub = Part.makeCompound([cyl_c(pa, _u, 24, 56).cut(cyl_c(pa, _u, 10, 60)),
                             cyl_c(pg, LCA_N, 31, 44).cut(cyl_c(pg, LCA_N, 12, 48))])
    inner = Part.makeCompound([cyl_c(pa, _u, 10, 62).cut(cyl_c(pa, _u, 7.5, 66)),
                               cyl_c(pg, LCA_N, 12, 50).cut(cyl_c(pg, LCA_N, 8, 54))])
    return s, rub, inner


# ---------------------------------------------------------------- 서브프레임 (고정)
def make_subframe():
    cross = box(95, 290, -355, 355, 146, 198)
    try:
        ve = [e for e in cross.Edges if abs(e.Length - 52) < 1e-6]
        cross = cross.makeFillet(28, ve)
    except Exception:
        pass
    half = [box(-150, 100, 296, 358, 150, 198),                                   # 전방 혼
            Part.makeCylinder(30, 86, V(-118, 327, 150)),                         # 전방 차체 마운트
            box(285, 320, 188, 242, 146, 198), Part.makeCylinder(28, 86, V(318, 215, 146)),  # 후방 차체 마운트
            put(box(32, 38, -32, 22, -34, 34), PA_F), put(box(-38, -32, -32, 22, -34, 34), PA_F),   # A 부시 브래킷
            put(box(-45, 45, -62, 48, 26, 34), PG_F), put(box(-45, 45, -62, 48, -34, -27), PG_F),   # G 부시 상·하판
            box(258, 292, 300, 356, 196, 226)]
    s = fuse([cross] + half + [mirror(x) for x in half])
    s = s.cut([Part.makeCylinder(34, 80, V(205, 0, 130)), Part.makeCylinder(24, 80, V(205, 150, 130)),
               Part.makeCylinder(24, 80, V(205, -150, 130))])
    pa, pg = H['LCA_A'], H['LCA_G']
    bolts_rh = [cyl(pa - _u * 46, pa + _u * 46, 7), hexprism(pa + _u * 38, _u, 21, 10), hexprism(pa - _u * 48, _u, 21, 10),
                cyl(pg - LCA_N * 40, pg + LCA_N * 44, 7.5), hexprism(pg + LCA_N * 34, LCA_N, 22, 11)]
    b = Part.makeCompound(bolts_rh)
    return s, Part.makeCompound([b, mirror(b)])


# ---------------------------------------------------------------- 조향 기어(랙-피니언)
RACK_HALF = EST['itr_y'] - 22.0                             # 랙 바 끝(이너 타이로드 소켓 시작)
HOUSING_HALF = RACK_HALF - K.S_MAX - 1.0                    # 하우징 끝 = 스트로크 스토퍼(풀 록에서 소켓과 1 mm)


def rack_axis(y):
    return np.array([EST['rack_x'], y, EST['rack_z']])


def _tooth_strip(ks, addendum, half_at_pitch, y_bottom):
    """피니언 로컬(x=랙 방향, y=랙->피니언)에서 랙 이 윤곽 다각형"""
    rp, m = K.R_PITCH, K.MODULE
    t20 = math.tan(math.radians(20))
    y_root, y_tip = -rp - 1.25 * m, -rp + addendum
    wr, wt = half_at_pitch + 1.25 * m * t20, half_at_pitch - addendum * t20
    pts = [(ks[0] * K.RACK_PITCH - wr - 1.0, y_bottom)]
    for k in ks:
        xc = k * K.RACK_PITCH
        pts += [(xc - wr, y_root), (xc - wt, y_tip), (xc + wt, y_tip), (xc + wr, y_root)]
    pts.append((ks[-1] * K.RACK_PITCH + wr + 1.0, y_bottom))
    return pts


def make_rack():
    rp, m, e = K.R_PITCH, K.MODULE, EST['rack_pitch_offset']
    bar = cyl(rack_axis(-RACK_HALF), rack_axis(RACK_HALF), 13)
    flat = put(box(-105, 105, -rp - 1.25 * m, 20, -30, 30), PF)
    pts = _tooth_strip(list(range(-16, 17)), m, K.RACK_PITCH / 4, -rp - 1.25 * m - 3.0)
    strip = Part.Face(Part.makePolygon([V(x, y, -20) for x, y in pts] + [V(pts[0][0], pts[0][1], -20)])).extrude(V(0, 0, 40))
    teeth = put(strip, PF).common(bar)
    socks = []
    for sgn in (1, -1):
        itr = K.HP['RH' if sgn > 0 else 'LH']['ITR']
        sk = cyl(rack_axis(sgn * RACK_HALF), rack_axis(sgn * (RACK_HALF + 34)), 19)
        socks.append(sk.cut([ball(itr, 12.3), cyl(itr, itr + EY * sgn * 14, 13.5)]))
    return fuse([bar.cut(flat), teeth] + socks)


def make_pinion():
    """랙 커터를 굴려(창성) 피니언 이홈을 깎는다 -> 랙과 정확히 공액인 치형"""
    rp, m, zt = K.R_PITCH, K.MODULE, EST['pinion_teeth']
    cut_pts = _tooth_strip([0], 1.25 * m, K.RACK_PITCH / 4 + 0.04, -rp - 1.25 * m)[1:-1]
    blank = Part.Face(Part.Wire(Part.makeCircle(rp + m)))
    one = blank
    for deg in range(-66, 67, 3):
        ph = math.radians(deg)
        c, s = math.cos(-ph), math.sin(-ph)
        pp = []
        for x, y in cut_pts:
            x += rp * ph                                    # 랙 이동
            pp.append(V(c * x - s * y, s * x + c * y, 0))   # 피니언 고정 좌표로(-ph 회전)
        one = one.cut(Part.Face(Part.makePolygon(pp + [pp[0]])))
    gap = blank.cut(one)                                    # 이홈 1개
    gaps = []
    for i in range(zt):
        g = gap.copy()
        g.rotate(V(0, 0, 0), V(0, 0, 1), 360.0 / zt * i)
        gaps.append(g)
    prof = blank.cut(gaps)
    gear = prof.extrude(V(0, 0, 24))
    gear.translate(V(0, 0, -12))
    shaft = [Part.makeCylinder(6, 10, V(0, 0, -22)), Part.makeCylinder(8, 96, V(0, 0, 12)),
             Part.makeCylinder(14, 8, V(0, 0, 100)),
             box(12.5, 17.5, -7, 7, 104, 133), box(-17.5, -12.5, -7, 7, 104, 133)]
    return put(gear, PF), put(fuse(shaft), PF)


def make_rack_housing():
    g, a = K.PIN_G, K.PIN_A
    tube = cyl(rack_axis(-HOUSING_HALF), rack_axis(HOUSING_HALF), 25)
    tower = cyl(K.PIN_O - a * 16, K.PIN_O + a * 62, 24)
    yoke = cyl(K.RACK_O, K.RACK_O - g * 30, 19)
    s = fuse([tube, tower, yoke])
    s = s.cut([cyl(rack_axis(-HOUSING_HALF - 1), rack_axis(HOUSING_HALF + 1), 15),
               cyl(K.PIN_O - a * 26, K.PIN_O + a * 63, 13.6)])
    mounts = []
    for y0 in (-150.0, 150.0):
        blk = box(128, 172, y0, y0 + 40, 198, 226).cut(cyl(rack_axis(y0 - 1), rack_axis(y0 + 41), 25))
        strap = cyl(rack_axis(y0 + 5), rack_axis(y0 + 35), 29).cut(cyl(rack_axis(y0 + 4), rack_axis(y0 + 36), 25.2))
        mounts += [blk, strap]
    return s, Part.makeCompound(mounts)


# ---------------------------------------------------------------- 타이로드 (RH)
def make_tierod():
    itr, otr = H['ITR'], H['OTR']
    t = unit(otr - itr)
    L = K.TIE_ROD_LEN
    s = fuse([ball(itr, 12.0), cyl(itr, itr + t * 250, 7.5), cyl(itr + t * 240, itr + t * (L - 14), 9.0),
              cyl(otr - Z * 12, otr + Z * 9, 18)])
    s = s.cut([ball(otr, 11.3), cyl(otr, otr + Z * 10, 11)])
    return Part.makeCompound([s, hexprism(itr + t * 228, t, 22, 12)])


# ---------------------------------------------------------------- 스태빌라이저 (RH)
STAB_PATH = [(235.0, 0.0, 232.0), (235.0, 395.0, 232.0), (150.0, 480.0, 280.0), (63.0, 556.0, 290.0)]


def make_stab():
    e = H['SLINK_BOT']
    ro = SPEC['stab_bar_od'] / 2
    bar = pipe_path(STAB_PATH, ro, ro - SPEC['stab_bar_t'], 40.0)
    eye = box(e[0] - 18, e[0] + 22, e[1] - 28, e[1] - 20, e[2] - 20, e[2] + 20)
    stud = fuse([ball(e, 8.0), cyl(e, e - EY * 38, 5)])
    stud = Part.makeCompound([stud, hexprism(e - EY * 37, EY, 17, 9)])
    return Part.makeCompound([bar, eye]), stud


def make_stab_link():
    e, s0, ey = H['SLINK_BOT'], H['SLINK_TOP'], H['STRUT_EY']
    lk = fuse([cyl(e, s0, 5), cyl_c(e, EY, 14, 20), cyl_c(s0, ey, 14, 20)])
    cone_b = Part.makeCone(5.5, 12.5, 12, v(e), v(-EY))        # 스터드 쪽으로 벌어지는 개구(꺾임 약 30도)
    cone_t = Part.makeCone(5.5, 12.5, 12, v(s0), v(ey))
    return lk.cut([ball(e, 8.3), cone_b, ball(s0, 8.3), cone_t])


def make_stab_clamps():
    out = []
    ax, az = EST['stab_axis']
    for y0 in (300.0, -300.0):
        c = np.array([ax, y0, az])
        ped = box(ax - 23, ax + 23, y0 - 20, y0 + 20, 198, 214).cut(cyl_c(c, EY, 21, 50))
        strap = cyl_c(c, EY, 24.5, 30).cut(cyl_c(c, EY, 21.2, 34))
        bush = cyl_c(c, EY, 21, 36).cut(cyl_c(c, EY, SPEC['stab_bar_od'] / 2 + 0.3, 40))
        out.append((Part.makeCompound([ped, strap]), bush))
    return (Part.makeCompound([out[0][0], out[1][0]]), Part.makeCompound([out[0][1], out[1][1]]))


# ---------------------------------------------------------------- 컬럼·중간축·스티어링 휠
def make_column():
    pc = frame(K.J1, EY, K.COL_UP)                          # x=우측(3시), y=12시, z=스티어링 휠 쪽
    Lc = EST['column_len']
    shaft = fuse([Part.makeCylinder(11, Lc - 22, V(0, 0, 22)), Part.makeCylinder(14, 8, V(0, 0, 20)),
                  box(12.5, 17.5, -7, 7, -8, 26), box(-17.5, -12.5, -7, 7, -8, 26)])
    rr = SPEC['steering_wheel_dia'] / 2 - 15
    rim = Part.makeTorus(rr, 15, V(0, 0, Lc), V(0, 0, 1))
    hub = Part.makeCylinder(42, 45, V(0, 0, Lc - 35))
    spokes = [box(38, rr - 5, -15, 15, Lc - 12, Lc + 2), box(-rr + 5, -38, -15, 15, Lc - 12, Lc + 2),
              box(-15, 15, -rr + 5, -38, Lc - 12, Lc + 2)]
    wheel = fuse([rim, hub] + spokes)
    marker = Part.makeCylinder(16.2, 26, V(-13, rr, Lc), V(1, 0, 0))
    housing = fuse([ring(24, 14, 70, 360), ring(52, 14, 90, 140),
                    Part.makeCylinder(36, 140, V(-20, -62, 115), V(1, 0, 0)), box(120, 150, -100, -24, 77, 153),
                    box(-60, 60, 22, 34, 200, 300)])
    return put(shaft, pc), put(wheel, pc), put(marker, pc), put(housing, pc)


def make_ishaft():
    pi_ = frame(K.J2, EY, K.ISH_UP)
    L = float(np.linalg.norm(K.J1 - K.J2))
    parts = [Part.makeCylinder(9, L - 44, V(0, 0, 22)), Part.makeCylinder(12, 130, V(0, 0, 200)),
             Part.makeSphere(11, V(0, 0, 0)), Part.makeSphere(11, V(0, 0, L)),
             Part.makeCylinder(14, 8, V(0, 0, 20)), Part.makeCylinder(14, 8, V(0, 0, L - 28)),
             box(-7, 7, 12.5, 17.5, -8, 26), box(-7, 7, -17.5, -12.5, -8, 26),
             box(-7, 7, 12.5, 17.5, L - 26, L + 8), box(-7, 7, -17.5, -12.5, L - 26, L + 8)]
    return put(fuse(parts), pi_)


# ---------------------------------------------------------------- 문서 조립
def build():
    if DOC_NAME in App.listDocuments():
        App.closeDocument(DOC_NAME)
    doc = App.newDocument(DOC_NAME)
    parts = {}

    def body(name, label):
        p = doc.addObject('App::Part', name)
        p.Label = label
        parts[name] = p
        return p

    def add(bname, name, shape, color, label, transp=0):
        o = doc.addObject('Part::Feature', name)
        assert o.Name == name, '이름 충돌: %s -> %s' % (name, o.Name)
        o.Shape = shape if shape.Placement.isIdentity() else put(shape)
        o.Label = label
        parts[bname].addObject(o)
        if App.GuiUp:
            mt = App.Material()                 # 반사광을 낮춘다(정면에서 본 평면이 하얗게 뜨는 것 방지)
            mt.DiffuseColor = tuple(color) + (1.0,)
            mt.AmbientColor = tuple(0.35 * c for c in color) + (1.0,)
            mt.SpecularColor = (0.06, 0.06, 0.06, 1.0)
            mt.EmissiveColor = (0.0, 0.0, 0.0, 1.0)
            mt.Shininess = 0.2
            mt.Transparency = transp / 100.0
            o.ViewObject.ShapeAppearance = (mt,)
            o.ViewObject.LineColor = (0.10, 0.10, 0.10)
            o.ViewObject.LineWidth = 1.0
        return o

    def both(btmpl, name, shape, color, label, transp=0):
        add(btmpl % 'RH', name + '_RH', shape, color, 'RH ' + label, transp)
        add(btmpl % 'LH', name + '_LH', mirror(shape), color, 'LH ' + label, transp)

    body('Fixed', '고정부 (서브프레임·기어 하우징·상부 마운트·컬럼 하우징)')
    for sd in ('RH', 'LH'):
        body('LCA_' + sd, sd + ' 로어암')
        body('Knuckle_' + sd, sd + ' 너클·스트럿·휠 (킹핀축 회전)')
        body('TieRod_' + sd, sd + ' 타이로드')
        body('StabBar_' + sd, sd + ' 스태빌라이저 바 (반쪽)')
        body('StabLink_' + sd, sd + ' 스태빌라이저 링크')
    body('Rack', '랙 바 (좌우 이동)')
    body('Pinion', '피니언')
    body('IShaft', '중간축 (유니버설 조인트)')
    body('Column', '스티어링 휠·컬럼 축')

    # 고정부
    sf, sf_bolts = make_subframe()
    add('Fixed', 'Subframe', sf, COL['subframe'], '서브프레임')
    add('Fixed', 'SubframeBolts', sf_bolts, COL['steel'], '로어암 체결 볼트')
    hs, hm = make_rack_housing()
    add('Fixed', 'RackHousing', hs, COL['housing'], '조향 기어 하우징', 60)
    add('Fixed', 'RackMounts', hm, COL['housing'], '기어 하우징 마운트')
    cl, bu = make_stab_clamps()
    add('Fixed', 'StabClamps', cl, COL['steel'], '스태빌라이저 클램프')
    add('Fixed', 'StabBushes', bu, COL['rubber'], '스태빌라이저 부시')
    rub, tp = make_top_mount()
    add('Fixed', 'TopMountRubber_RH', rub, COL['rubber'], 'RH 인슐레이터')
    add('Fixed', 'TopMountRubber_LH', mirror(rub), COL['rubber'], 'LH 인슐레이터')
    add('Fixed', 'TopMountPlate_RH', tp, COL['steel'], 'RH 상부 마운트 플레이트')
    add('Fixed', 'TopMountPlate_LH', mirror(tp), COL['steel'], 'LH 상부 마운트 플레이트')
    c_shaft, c_wheel, c_mark, c_house = make_column()
    add('Fixed', 'ColumnHousing', c_house, COL['motor'], 'MDPS 컬럼 하우징·모터')

    # 로어암
    arm, rb, inn = make_lca()
    both('LCA_%s', 'LowerArm', arm, COL['lca'], '로어암')
    both('LCA_%s', 'LowerArmBush', rb, COL['rubber'], '로어암 부시(A·G)')
    both('LCA_%s', 'LowerArmBushTube', inn, COL['steel'], '부시 내통')

    # 너클·스트럿·휠
    both('Knuckle_%s', 'KnuckleCasting', make_knuckle(), COL['knuckle'], '너클')
    s_l, s_t = make_knuckle_studs()
    both('Knuckle_%s', 'LowerBallStud', s_l, COL['steel'], '로어 볼조인트 스터드')
    both('Knuckle_%s', 'TieRodEndStud', s_t, COL['steel'], '타이로드 엔드 볼 스터드')
    hub, nuts, cap = make_hub_parts()
    both('Knuckle_%s', 'Hub', hub, COL['hub'], '허브·베어링')
    both('Knuckle_%s', 'BrakeDisc', make_disc(), COL['disc'], '브레이크 디스크')
    both('Knuckle_%s', 'Caliper', make_caliper(), COL['caliper'], '캘리퍼')
    st = make_strut()
    both('Knuckle_%s', 'StrutBody', st['body'], COL['strut'], '스트럿(댐퍼 튜브·스프링 시트)')
    both('Knuckle_%s', 'StrutBolts', st['bolts'], COL['steel'], '스트럿-너클 볼트')
    both('Knuckle_%s', 'PistonRod', st['rod'], COL['rod'], '피스톤 로드')
    both('Knuckle_%s', 'UpperSeat', st['useat'], COL['strut'], '스프링 어퍼 시트·베어링')
    both('Knuckle_%s', 'BumpStop', st['bump'], COL['bump'], '범퍼 러버')
    both('Knuckle_%s', 'Spring', st['spring'], COL['spring'], '코일 스프링')
    both('Knuckle_%s', 'LinkStudTop', st['lstud'], COL['steel'], '스태빌라이저 링크 상단 볼 스터드')
    both('Knuckle_%s', 'Wheel', make_wheel(), COL['wheel'], '휠 7.0Jx17')
    both('Knuckle_%s', 'WheelNuts', nuts, COL['steel'], '휠 너트')
    both('Knuckle_%s', 'CenterCap', cap, COL['strut'], '센터 캡')
    both('Knuckle_%s', 'Tire', make_tire(), COL['tire'], '타이어 225/45R17')

    # 조향계
    add('Rack', 'RackBar', make_rack(), COL['rack'], '랙 바')
    gear, pshaft = make_pinion()
    g = add('Pinion', 'PinionGear', gear, COL['pinion'], '피니언 기어')
    if App.GuiUp:
        g.ViewObject.DisplayMode = 'Shaded'     # 창성 치면의 잔 모서리선을 숨긴다
    add('Pinion', 'PinionShaft', pshaft, COL['pinion'], '피니언 축·요크')
    add('IShaft', 'IntermediateShaft', make_ishaft(), COL['shaft'], '중간축')
    add('Column', 'ColumnShaft', c_shaft, COL['shaft'], '컬럼 축')
    add('Column', 'SteeringWheel', c_wheel, COL['swheel'], '스티어링 휠')
    add('Column', 'SteeringWheelMarker', c_mark, COL['marker'], '12시 표시')
    both('TieRod_%s', 'TieRodAssy', make_tierod(), COL['tierod'], '타이로드')

    # 스태빌라이저
    bar, bstud = make_stab()
    both('StabBar_%s', 'StabBarTube', bar, COL['stab'], '스태빌라이저 바')
    both('StabBar_%s', 'LinkStudBottom', bstud, COL['steel'], '스태빌라이저 링크 하단 볼 스터드')
    both('StabLink_%s', 'StabLinkRod', make_stab_link(), COL['link'], '스태빌라이저 링크')

    ctrl = doc.addObject('App::DocumentObjectGroup', 'Steering_Control')
    ctrl.Label = '00 조향 제어 (SteeringWheelAngle)'
    ctrl.addProperty('App::PropertyFloat', 'SteeringWheelAngle', 'Steering', '스티어링 휠 각 [deg], 좌회전 +')
    ctrl.addProperty('App::PropertyFloat', 'RackTravel', 'Steering', '랙 변위 [mm], 우측 +')
    ctrl.addProperty('App::PropertyFloat', 'SteerAngle_LH', 'Steering', '좌륜 조향각 [deg]')
    ctrl.addProperty('App::PropertyFloat', 'SteerAngle_RH', 'Steering', '우륜 조향각 [deg]')
    doc.recompute()
    return doc

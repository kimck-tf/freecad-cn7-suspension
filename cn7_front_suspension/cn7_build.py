# -*- coding: utf-8 -*-
"""
현대 아반떼(CN7) 전륜 서스펜션 + 조향계 3D 모델 생성 — v2 (FreeCAD 안에서 실행)

v1 과 같은 하드포인트·강체 구성 위에 실물에 가까운 형상(곡면·필렛·구배·프레스 플랜지·주조 보스)을 만든다.
모든 형상은 설계 자세(직진)의 전역 좌표. 강체마다 App::Part 하나, 조향 시 Placement 만 바꾼다.
RH 형상을 만든 뒤 XZ 평면 대칭으로 LH 를 얻는다.

참고한 실물 사진: 너클 51716-AA000(4볼트 허브 베어링 유닛, 대형 더스트 실드), 크로스멤버 62405-AA100(둘레형 프레스 프레임),
휠 52910-AA300(17x7J 옵셋 49, 5-트윈 스포크), 스태빌라이저 54810-AA000.
"""
import math
import numpy as np
import FreeCAD as App
import Part
from FreeCAD import Vector as V
import cn7_kinematics as K
from cn7_kinematics import EST, SPEC
from cn7_geo import (EX, EY, EZ, unit, v, frame, put, mirror_y, fuse, fuse_safe, cyl, cyl_c, ball, box, rbox, fillet, chamfer,
                     hexprism, rrect, stadium, circle_wire, loft, sweep, path_wire, revolve_profile,
                     revolve_poly, ring, dome_ring, bellows, helix_spring, shell_tray)

DOC_NAME = 'CN7_FrontSuspension'
VERSION = 'v2'
H = K.HP_RH
Z = EZ

COL = dict(
    subframe=(0.20, 0.21, 0.24), lca=(0.27, 0.28, 0.31), rubber=(0.07, 0.07, 0.07), steel=(0.66, 0.67, 0.70),
    knuckle=(0.45, 0.45, 0.47), hub=(0.62, 0.63, 0.66), disc=(0.72, 0.72, 0.74), caliper=(0.38, 0.39, 0.42),
    shield=(0.16, 0.16, 0.17), strut=(0.13, 0.13, 0.15), rod=(0.88, 0.89, 0.91), spring=(0.22, 0.24, 0.29),
    bump=(0.92, 0.80, 0.32), wheel=(0.80, 0.81, 0.84), tire=(0.09, 0.09, 0.10),
    rack=(0.96, 0.58, 0.10), tierod=(0.96, 0.58, 0.10), pinion=(0.86, 0.14, 0.12), shaft=(0.97, 0.76, 0.16),
    housing=(0.78, 0.80, 0.84), boot=(0.12, 0.12, 0.13), swheel=(0.14, 0.14, 0.16), marker=(0.90, 0.10, 0.10),
    motor=(0.30, 0.31, 0.34), stab=(0.22, 0.40, 0.62), link=(0.30, 0.50, 0.72),
)

# ---------------------------------------------------------------- 좌표계
ET = 49.0                                                   # 52910-AA300 17x7J 옵셋 (awrswheels 표기)
N = H['N']
UP = unit(Z - (Z @ N) * N)                                  # 휠 평면 안의 위 방향
REAR = np.cross(N, UP)                                      # 휠 평면 안의 후방(≈+X)
WC = H['WC']
PW = frame(WC, UP, N)                                       # 휠: x=상방, y=후방, z=바깥
PS = frame(H['TOP'], H['STRUT_EX'], H['STRUT_EZ'])          # 스트럿: x=후방, y=외측, z=축 상방 (z = -t)
PF = frame(K.PIN_O, EY, K.PIN_A)                            # 피니언: x=랙 진행(+Y), y=랙->피니언, z=피니언 축
_u = unit(H['LCA_G'] - H['LCA_A'])
_w = H['LBJ'] - H['LCA_A']
_w = unit(_w - (_w @ _u) * _u)
LCA_N = np.cross(_u, _w)                                    # 로어암 판 법선(위)
PA_F = frame(H['LCA_A'], _u, LCA_N)
PG_F = frame(H['LCA_G'], _u, LCA_N)
_rho = unit(np.array([-math.cos(math.radians(15)), 0.0, math.sin(math.radians(15))]))
PC = frame(WC, _rho, N)                                     # 캘리퍼: x=반경(전방·약간 위), y=접선, z=바깥
CAL_LUG = [(96.0, 64.0, -28.0), (96.0, -64.0, -28.0)]      # 너클 캘리퍼 러그 중심(캘리퍼 로컬)
EAR_T = 490.0                                               # 스트럿 클램프 중심 스테이션


def W(w):
    return WC + N * w


def strut_pt(t):
    return H['TOP'] + H['DD'] * t


def sec(center, direction, w, h, r, xdir=None):
    """direction 에 수직인 평면의 라운드 사각형 단면(가로 w 가 xdir 방향)"""
    xd = xdir if xdir is not None else (REAR if abs(unit(direction) @ REAR) < 0.9 else UP)
    return rrect(w, h, r, frame(np.asarray(center, float), xd, direction))


def neck(c0, c1, s0, s1, mid=None, xdir=None):
    """c0->c1 방향으로 단면 s0=(w,h,r) 에서 s1 으로 변하는 로프트(목·암 형상)"""
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float)
    d = unit(c1 - c0)
    wires = [sec(c0, d, *s0, xdir=xdir)]
    if mid:
        wires.append(sec((c0 + c1) / 2, d, *mid, xdir=xdir))
    wires.append(sec(c1, d, *s1, xdir=xdir))
    return loft(wires)


# ---------------------------------------------------------------- 타이어 · 휠
def make_tire():
    w_, ar, rim = SPEC['tire']
    ro = rim * 25.4 / 2 + w_ * ar / 100.0                   # 317.15
    side = [(216.0, 87.0), (221.0, 97.5), (236.0, 107.5), (262.0, 112.5), (288.0, 110.0), (304.0, 102.0), (313.0, 92.0), (ro, 79.0)]
    crown = [(ro, 79.0)]
    for gc, gw in ((58.0, 9.0), (20.0, 10.0), (-20.0, 10.0), (-58.0, 9.0)):     # 세로 홈 4줄, 깊이 7.5
        crown += [(ro, gc + gw / 2), (ro - 7.5, gc + gw / 2 - 1.5), (ro - 7.5, gc - gw / 2 + 1.5), (ro, gc - gw / 2)]
    crown.append((ro, -79.0))
    segs = [('S', side), ('L', side[-1], crown[1])]
    for a, b in zip(crown[1:-1], crown[2:]):
        segs.append(('L', a, b))
    mirror_side = [(r, -z) for r, z in reversed(side)]
    segs.append(('S', mirror_side))
    segs.append(('L', mirror_side[-1], side[0]))
    tire = revolve_profile(segs)
    cuts = []                                                # 숄더 사이프 양쪽 48개
    for i in range(48):
        for sgn in (1, -1):
            b = Part.makeBox(5.0, 24.0, 7.0, V(ro - 6.5, -2.5, 66.0 if sgn > 0 else -90.0))
            b.rotate(V(0, 0, 0), V(0, 0, 1), i * 7.5 + (3.75 if sgn < 0 else 0))
            cuts.append(b)
    tire = tire.cut(cuts)
    return put(tire, PW)


def make_wheel():
    outer = [(-100.9, 224), (-99.8, 231.5), (-96.5, 233.4), (-92.0, 231.0), (-89.5, 224.0), (-88.9, 215.9), (-66.0, 217.2),
             (-60.0, 219.5), (-55.0, 214.0), (-48.0, 203.0), (-42.0, 197.5), (28.0, 197.5), (36.0, 203.0), (44.0, 212.0),
             (54.0, 217.5), (60.0, 219.5), (66.0, 217.2), (88.9, 215.9), (89.5, 224.0), (92.0, 231.0), (96.5, 233.4),
             (99.8, 231.5), (100.9, 224)]
    inner = [(100.9, 219), (97.5, 225), (92.5, 221), (89.5, 211), (66.0, 210.5), (58.0, 212.0), (48.0, 206.0), (38.0, 197.0),
             (30.0, 191.0), (-44.0, 191.0), (-50.0, 197.0), (-57.0, 207.0), (-62.0, 212.0), (-66.0, 210.5), (-89.5, 211),
             (-92.5, 221), (-97.5, 225), (-100.9, 219)]
    barrel = revolve_poly([(r, w) for w, r in outer + inner])
    pad = revolve_profile([('L', (0, ET), (84, ET)), ('L', (84, ET), (84, ET + 17)), ('A', (84, ET + 17), (82.8, ET + 20.5), (79, ET + 22)),
                           ('L', (79, ET + 22), (36, ET + 22)), ('L', (36, ET + 22), (36, ET + 16)), ('L', (36, ET + 16), (0, ET + 16)),
                           ('L', (0, ET + 16), (0, ET))])
    spokes = []
    for k in range(5):
        for s in (-1, 1):
            a = math.radians(90 + 72 * k + s * 11.0)
            ca, sa = math.cos(a), math.sin(a)
            pts = [(70.0, ET + 12.0), (140.0, ET + 26.0), (210.0, ET + 38.0)]
            d = np.array([140.0 * ca, 140.0 * sa, 26.0])    # 스포크 진행 방향(바깥으로 갈수록 바깥쪽으로 = 접시형)
            xd = np.array([-sa, ca, 0.0])                    # 접선 방향 = 단면 가로
            wires = [rrect(wid, th, 6.0, frame(np.array([r_ * ca, r_ * sa, w_]), xd, d))
                     for (r_, w_), (wid, th) in zip(pts, ((25.0, 22.0), (22.0, 18.0), (19.0, 15.0)))]
            spokes.append(loft(wires))
    w = fuse([barrel, pad] + spokes)
    holes = [Part.makeCylinder(SPEC['center_bore'] / 2, 60, V(0, 0, ET - 10))]
    for i in range(5):
        a = math.radians(54 + 72 * i)
        r = SPEC['pcd'] / 2
        c = V(r * math.cos(a), r * math.sin(a), 0)
        holes.append(Part.makeCylinder(7.5, 60, c + V(0, 0, ET - 10)))
        holes.append(Part.makeCylinder(13.5, 20, c + V(0, 0, ET + 13)))       # 너트 자리 카운터보어
    w = w.cut(holes)
    return put(w, PW)


def make_hub_parts():
    hub = revolve_profile([('L', (15, -34), (31, -34)), ('L', (31, -34), (31, 30)), ('L', (31, 30), (66, 30)),
                           ('A', (66, 30), (68.8, 31.2), (70, 34)), ('L', (70, 34), (70, 40)), ('A', (70, 40), (68.8, 42.8), (66, 44)),
                           ('L', (66, 44), (33.3, 44)), ('L', (33.3, 44), (33.3, 57)), ('A', (33.3, 57), (32.4, 59.1), (30.3, 60)),
                           ('L', (30.3, 60), (15, 60)), ('L', (15, 60), (15, -34))])
    bf = Part.makeCylinder(50, 10, V(0, 0, 16))               # 베어링 유닛: 4엽 플랜지 + 안쪽에서 체결하는 볼트
    lobes, bolts = [], []
    for i in range(4):
        a = math.radians(45 + 90 * i)
        c = V(49 * math.cos(a), 49 * math.sin(a), 0)
        lobes.append(Part.makeCylinder(14, 10, c + V(0, 0, 16)))
        bolts.append(fuse([Part.makeCylinder(6, 50, c + V(0, 0, -44)), hexprism(np.array([c.x, c.y, -44.0]), EZ, 17, 8)]))
    bf = fuse([bf] + lobes)
    bf = bf.cut([Part.makeCylinder(6.5, 12, V(49 * math.cos(math.radians(45 + 90 * i)), 49 * math.sin(math.radians(45 + 90 * i)), 15)) for i in range(4)]
                + [Part.makeCylinder(31.5, 12, V(0, 0, 15))])
    bearing = fuse([ring(42, 31.2, -32, 16), bf])
    studs, nuts = [], []
    for i in range(5):
        a = math.radians(54 + 72 * i)
        r = SPEC['pcd'] / 2
        c = np.array([r * math.cos(a), r * math.sin(a), 0.0])
        studs.append(Part.makeCylinder(6, 48, v(c + np.array([0, 0, 34.0]))))
        nuts.append(fuse([hexprism(c + np.array([0, 0, ET + 13.0]), EZ, 21, 17), Part.makeCylinder(12.5, 3, v(c + np.array([0, 0, ET + 13.0])))]))
    cap = Part.makeSphere(36, V(0, 0, ET + 2)).common(Part.makeCylinder(33, 30, V(0, 0, ET + 10)))
    hub_all = fuse([hub] + studs)
    return (put(hub_all, PW), put(bearing, PW), put(Part.makeCompound(bolts), PW), put(Part.makeCompound(nuts), PW), put(cap, PW))


def _circle_edges(shape, radius):
    return [e for e in shape.Edges if e.Curve.__class__.__name__ == 'Circle' and abs(e.Curve.Radius - radius) < 1e-6]


def make_disc():
    R = SPEC['front_disc_dia'] / 2
    w0 = ET - 46.4                                           # 안쪽 마찰면
    hat = revolve_profile([('L', (33.6, 42), (33.6, 49)), ('L', (33.6, 49), (80, 49)), ('A', (80, 49), (81.5, 48.4), (82, 47)),
                           ('L', (82, 47), (82, w0 + 16)), ('L', (82, w0 + 16), (76, w0 + 16)), ('L', (76, w0 + 16), (76, 42)), ('L', (76, 42), (33.6, 42))])
    plate_in = chamfer(ring(R, 88, w0, w0 + 7), 1.5, _circle_edges(ring(R, 88, w0, w0 + 7), R))
    plate_out = chamfer(ring(R, 76, w0 + 16, w0 + 23), 1.5, _circle_edges(ring(R, 76, w0 + 16, w0 + 23), R))
    vanes = []
    for i in range(36):
        b = Part.makeBox(46, 5, 9, V(91, -2.5, w0 + 7))
        b.rotate(V(0, 0, 0), V(0, 0, 1), 10 * i)
        vanes.append(b)
    disc = fuse([hat, plate_in, plate_out] + vanes, clean=False)
    holes = []
    for i in range(5):
        a = math.radians(54 + 72 * i)
        holes.append(Part.makeCylinder(7.2, 20, V(57.15 * math.cos(a), 57.15 * math.sin(a), 38)))
    for a in (math.radians(18), math.radians(198)):
        holes.append(Part.makeCylinder(3.5, 20, V(57.15 * math.cos(a), 57.15 * math.sin(a), 38)))
    disc = disc.cut(holes)
    return put(disc, PW)


def _wedge(ro, ri, z0, z1, ang_deg, center_deg=0.0):
    """부채꼴 고리(캘리퍼 로컬 xy 평면, x 축 기준 center_deg 둘레 ±ang/2)"""
    s = Part.makeCylinder(ro, z1 - z0, V(0, 0, z0), V(0, 0, 1), ang_deg).cut(Part.makeCylinder(ri, z1 - z0 + 2, V(0, 0, z0 - 1)))
    s.rotate(V(0, 0, 0), V(0, 0, 1), center_deg - ang_deg / 2)
    return s


def make_caliper():
    w0 = ET - 46.4
    bridge = _wedge(172, 146, -52, 44, 62)                     # 디스크 바깥을 감싸는 호 모양 브리지
    bridge = fillet(bridge, 6, [e for e in bridge.Edges if e.Length > 20])
    body = rbox(98, 172, -58, 58, -54, -8, 9, 'xyz')          # 안쪽 몸체(피스톤 하우징 받침)
    piston = Part.makeCylinder(34, 50, V(118, 0, -80))
    dome = Part.makeSphere(34, V(118, 0, -80)).common(box(60, 180, -40, 40, -120, -80))
    bleed = fuse([Part.makeCylinder(4, 16, V(146, 0, -70), V(1, 0, 0)), hexprism(np.array([156.0, 0, -70]), EX, 8, 6)])
    hose = Part.makeCylinder(7, 30, V(118, 34, -70), V(0, 1, 0))
    ears = [rbox(140, 168, 52, 72, -52, -8, 6, 'z'), rbox(140, 168, -72, -52, -52, -8, 6, 'z')]
    pins = [fuse([Part.makeCylinder(6, 70, V(154, y, -60)), hexprism(np.array([154.0, y, -60]), -EZ, 13, 8)]) for y in (62, -62)]
    fingers = [rbox(100, 146, 18, 54, 38, 46, 5, 'z'), rbox(100, 146, -54, -18, 38, 46, 5, 'z')]
    cal = fuse([bridge, body, piston, dome, bleed, hose] + ears + fingers + pins)
    cal = cal.cut(_wedge(150, 80, -8, 38, 80))                 # 디스크·패드 자리
    pads = fuse([_wedge(140, 95, w0 - 10, w0, 56), _wedge(140, 95, w0 + 23, w0 + 33, 56)])
    carrier = _wedge(152, 100, -22, -10, 72)
    carrier = fuse([carrier] + [Part.makeCylinder(12, 62, V(152 * math.cos(math.radians(a)), 152 * math.sin(math.radians(a)), -22)) for a in (33, -33)]
                   + [Part.makeCylinder(13, 12, V(x, y, -22)) for x, y, _ in CAL_LUG])
    carrier = carrier.cut([Part.makeCylinder(6.5, 70, V(152 * math.cos(math.radians(a)), 152 * math.sin(math.radians(a)), -24)) for a in (33, -33)])
    bolts = [fuse([Part.makeCylinder(6.5, 30, V(x, y, -40)), hexprism(np.array([x, y, -40.0]), EZ, 17, 8)]) for x, y, _ in CAL_LUG]
    return put(cal, PC), put(fuse([carrier] + bolts), PC), put(pads, PC)


# ---------------------------------------------------------------- 너클 (주조)
def make_knuckle():
    lbj, kk, otr = H['LBJ'], H['K'], H['OTR']
    housing = cyl(W(-36), W(16), 54)
    bosses = []
    for i in range(4):
        a = math.radians(45 + 90 * i)
        c = W(-36) + (UP * math.cos(a) + REAR * math.sin(a)) * 49
        bosses.append(cyl(c, c + N * 52, 12))
    ear_c = strut_pt(EAR_T) + H['STRUT_EY'] * 48.5           # 상부 목 -> 스트럿 클램프 귀
    ear = put(rbox(-18, 18, 31, 66, -EAR_T - 46, -EAR_T + 46, 15, 'x'), PS)
    upper = neck(W(-10) + UP * 40, ear_c, (70, 44, 20), (34, 62, 14), mid=(52, 40, 17), xdir=REAR)
    lboss = cyl(lbj + kk * 33, lbj + kk * 59, 22)              # 하부 목 -> 볼조인트 보스
    lower = neck(W(-10) - UP * 40, lbj + kk * 50, (62, 40, 18), (40, 36, 14), xdir=REAR)
    sboss = cyl(otr + Z * 19, otr + Z * 41, 18)                # 조향 암 -> 타이로드 엔드 보스
    sarm = neck(W(-14) + REAR * 36 - UP * 22, otr + Z * 30, (44, 28, 12), (30, 22, 10), xdir=Z)
    lugs = []                                                  # 캘리퍼 러그 + 웹
    for x, y, z in CAL_LUG:
        q = PC.multVec(V(x, y, z))
        c2 = np.array([q.x, q.y, q.z])
        lugs.append(cyl(c2 - N * 6, c2 + N * 6, 14))
        lugs.append(neck(W(-28) + unit(c2 - W(-28)) * 30, c2, (30, 16, 7), (26, 22, 10), xdir=N))
    abs_c = W(-30) - REAR * 40 - UP * 30                       # ABS 센서 보스
    abs_boss = fuse([cyl(abs_c, abs_c - N * 14, 8), hexprism(abs_c - N * 14, -N, 10, 5)])
    k = fuse([housing, ear, upper, lower, lboss, sboss, sarm, abs_boss] + bosses + lugs)
    cuts = [cyl(W(-40), W(20), 42)]
    for i in range(4):
        a = math.radians(45 + 90 * i)
        c = W(-40) + (UP * math.cos(a) + REAR * math.sin(a)) * 49
        cuts.append(cyl(c, c + N * 60, 6.5))
    for dz in (-26, 26):
        cuts.append(put(Part.makeCylinder(7, 60, V(-30, 46, -EAR_T + dz), V(1, 0, 0)), PS))
    cuts.append(Part.makeCone(9.5, 7.5, 26, v(lbj + kk * 33), v(kk)))              # 볼조인트 테이퍼 구멍
    cuts.append(Part.makeCone(8.5, 6.5, 22, v(otr + Z * 19), v(Z)))                # 타이로드 엔드 테이퍼 구멍
    k = k.cut(cuts)
    shield = fuse([ring(145, 58, -0.6, 0.6), ring(146.2, 145, -6, 0.6)])           # 더스트 실드(강판 1.2 mm)
    wedge = Part.makeCylinder(170, 30, V(0, 0, -15), V(0, 0, 1), 100)              # 캘리퍼 쪽 100도 절개
    wedge.rotate(V(0, 0, 0), V(0, 0, 1), 285 - 50)                                 # 로컬: x=상방, y=후방 -> 캘리퍼(전방 위 15도)는 285도 방향
    notch = Part.makeCylinder(170, 30, V(0, 0, -15), V(0, 0, 1), 70).cut(Part.makeCylinder(144, 32, V(0, 0, -16)))
    notch.rotate(V(0, 0, 0), V(0, 0, 1), 180 - 35)                                 # 바닥(-x) 쪽 립 제거
    shield = shield.cut([wedge, notch])
    return k, put(shield, PW)


def make_knuckle_studs():
    lbj, kk, otr = H['LBJ'], H['K'], H['OTR']
    s_l = fuse([ball(lbj, 13.0), Part.makeCone(9.5, 7.3, 24, v(lbj + kk * 10), v(kk)), cyl(lbj + kk * 33, lbj + kk * 68, 7.3)])
    s_l = Part.makeCompound([s_l, hexprism(lbj + kk * 59, kk, 22, 9)])
    s_t = fuse([ball(otr, 11.0), Part.makeCone(8.0, 6.4, 20, v(otr + Z * 9), v(Z)), cyl(otr + Z * 28, otr + Z * 54, 6.4)])
    s_t = Part.makeCompound([s_t, hexprism(otr + Z * 41, Z, 19, 10)])
    boot_l = revolve_profile([('L', (10.5, 11), (23, 11)), ('S', [(23, 11), (23.5, 16), (17.5, 24), (10.5, 27)]), ('L', (10.5, 27), (10.5, 11))],
                             frame(lbj, EX, kk))
    boot_t = revolve_profile([('L', (7.5, 14), (16.5, 14)), ('S', [(16.5, 14), (16.5, 18), (11.5, 23), (7.5, 25)]), ('L', (7.5, 25), (7.5, 14))],
                             frame(otr, EX, Z))
    return s_l, s_t, Part.makeCompound([boot_l, boot_t])


# ---------------------------------------------------------------- 스트럿
def make_strut():
    tube = fuse([Part.makeCylinder(25.5, 335, V(0, 0, -540)), Part.makeTorus(22.5, 3.2, V(0, 0, -205)), Part.makeCylinder(19, 6, V(0, 0, -205))])
    seat = revolve_profile([('L', (25.5, -262), (25.5, -248)), ('L', (25.5, -248), (34, -248)),
                            ('S', [(34, -248), (52, -251), (68, -248), (77, -241)]), ('A', (77, -241), (82.3, -237.5), (79.5, -232.5)),
                            ('L', (79.5, -232.5), (76.5, -235)), ('S', [(76.5, -235), (74, -244.5), (68, -251.5), (52, -254.5), (34, -251.5)]),
                            ('L', (34, -251.5), (29, -251.5)), ('L', (29, -251.5), (29, -262)), ('L', (29, -262), (25.5, -262))])
    sleeve = Part.makeCylinder(29.5, 100, V(0, 0, -540), V(0, 0, 1), 220).cut(Part.makeCylinder(25.5, 104, V(0, 0, -542)))
    sleeve.rotate(V(0, 0, 0), V(0, 0, 1), -110)              # 열린 쪽이 -y(안쪽)
    fl = []
    for x0, x1 in ((17.5, 22.5), (-22.5, -17.5)):
        b = box(x0, x1, 0, 68, -538, -442)
        fl.append(fillet(b, 14, [e for e in b.Edges if abs(e.Vertexes[0].Point.y - 68) < 1e-6 and abs(e.Vertexes[1].Point.y - 68) < 1e-6]))
    tab = box(8, 46, -23, -17, -389, -345)
    tab = fillet(tab, 10, [e for e in tab.Edges if abs(e.Vertexes[0].Point.x - 46) < 1e-6 and abs(e.Vertexes[1].Point.x - 46) < 1e-6])
    body = fuse([tube, seat, sleeve, tab] + fl)
    body = body.cut([Part.makeCylinder(7, 60, V(-30, 46, -EAR_T + dz), V(1, 0, 0)) for dz in (-26, 26)]
                    + [Part.makeCylinder(6, 20, V(28, -30, -EST['stab_strut_t']), V(0, 1, 0))])
    bolts = []
    for dz in (-26, 26):
        c = np.array([0.0, 46.0, -EAR_T + dz])
        bolts += [cyl(c - EX * 30, c + EX * 30, 6.5), hexprism(c + EX * 22.5, EX, 19, 9), hexprism(c - EX * 31.5, -EX, 19, 9)]
    rod = fuse([Part.makeCylinder(11, 237, V(0, 0, -215)), hexprism(np.array([0, 0, 12.0]), EZ, 19, 10)])
    useat = revolve_profile([('L', (13, -35), (62, -35)), ('S', [(62, -35), (68, -37), (70, -41), (70, -45)]), ('L', (70, -45), (66, -45)),
                             ('L', (66, -45), (66, -38)), ('L', (66, -38), (13, -30)), ('L', (13, -30), (13, -35))])
    useat = fuse([useat, ring(50, 30, -30, -20), ring(60, 40, -33.5, -30)])
    bump = ring(27, 11.5, -98, -38)
    pitch = (189.0 - 13.0 * 5.0) / (5.0 - 0.7) + 13.0
    spring, hgt = helix_spring(62.0, 6.5, pitch, 5.0, 0.7)
    spring.translate(V(0, 0, -243.5 - 6.5))
    cover = bellows(40, 31, 158, 8, 29, 16, frame(np.array([0, 0, -201.0]), EX, EZ))
    lstud = fuse([ball(np.array([28.0, -44.0, -EST['stab_strut_t']]), 8.0), Part.makeCylinder(5, 40, V(28, -44, -EST['stab_strut_t']), V(0, 1, 0))])
    lstud = Part.makeCompound([lstud, hexprism(np.array([28.0, -17.0, -EST['stab_strut_t']]), EY, 17, 9)])
    return dict(body=put(body, PS), bolts=put(Part.makeCompound(bolts), PS), rod=put(rod, PS), useat=put(useat, PS), bump=put(bump, PS),
                spring=put(spring, PS), cover=put(cover, PS), lstud=put(lstud, PS))


def make_top_mount():
    rubber = revolve_profile([('L', (14, -14), (56, -14)), ('S', [(56, -14), (60, -8), (56, 2), (42, 8)]), ('L', (42, 8), (14, 8)), ('L', (14, 8), (14, -14))])
    pl = fuse([ring(74, 24, 8, 12)] + [Part.makeCylinder(5, 30, V(56 * math.cos(math.radians(a)), 56 * math.sin(math.radians(a)), 12)) for a in (90, 210, 330)])
    pl = fillet(pl, 1.5, _circle_edges(pl, 74))
    cap = Part.makeSphere(26, V(0, 0, 6)).cut(Part.makeSphere(23.5, V(0, 0, 6))).common(Part.makeCylinder(26, 40, V(0, 0, 12)))
    return put(rubber, PS), put(pl, PS), put(cap, PS)


# ---------------------------------------------------------------- 로어암 (프레스 쉘)
LCA_OUTLINE = [(-30, 26), (-27, 150), (-22, 260), (-16, 335), (-8, 368), (21, 390), (50, 368), (56, 335),
               (60, 255), (72, 190), (126, 130), (216, 70), (292, 40), (345, 22), (352, -10), (318, -28),
               (270, -4), (200, 24), (132, 60), (78, 72), (38, 56), (30, 26)]


def make_lca():
    pa, pg, lbj, kk = H['LCA_A'], H['LCA_G'], H['LBJ'], H['K']
    tray = shell_tray(LCA_OUTLINE, pa + LCA_N * 6, _u, _w, 26, 4.0, flange_in=4.0)
    tray = fillet(tray, 3.5, [e for e in tray.Edges if e.Curve.__class__.__name__ == 'BSplineCurve' and abs((e.Vertexes[0].Point - v(pa)).dot(v(LCA_N)) - 6) < 0.5])
    tray = tray.cut([cyl(pa + _u * 150 + _w * 95 - LCA_N * 20, pa + _u * 150 + _w * 95 + LCA_N * 20, 9),
                     cyl(pa + _u * 240 + _w * 40 - LCA_N * 20, pa + _u * 240 + _w * 40 + LCA_N * 20, 7),
                     ball(lbj, 13.3), cyl(lbj, lbj + kk * 24, 13), cyl_c(pg, LCA_N, 31, 48)])
    # 조각마다 구멍을 먼저 뚫고 나서 합친다(스플라인 면 솔리드는 큰 불리언에서 자주 깨진다)
    sleeve = cyl_c(pa, _u, 30, 56).cut(cyl_c(pa, _u, 24, 60))
    collars = [dome_ring(31.5, 24, -28, -25, frame(pa, _w, _u)), dome_ring(31.5, 24, 25, 28, frame(pa, _w, _u))]  # 안쪽 레일(Y 356)과 2.5 mm 여유
    gring = cyl_c(pg, LCA_N, 40, 44).cut(cyl_c(pg, LCA_N, 31, 48))
    glips = [ring(46, 36, 19, 22, frame(pg, _u, LCA_N)), ring(46, 36, -22, -19, frame(pg, _u, LCA_N))]
    bj_house = fuse([cyl(lbj - kk * 12, lbj + kk * 10, 26), ball(lbj - kk * 12, 26).common(cyl(lbj - kk * 40, lbj - kk * 12, 27)),
                     cyl_c(lbj + LCA_N * 8, LCA_N, 30, 4)])
    bj_house = bj_house.cut([ball(lbj, 13.3), cyl(lbj, lbj + kk * 24, 13)])
    rivets = [ball(lbj + LCA_N * 10 + (_u * math.cos(math.radians(a)) + _w * math.sin(math.radians(a))) * 24, 4.5) for a in (90, 210, 330)]
    # 스플라인 면 트레이와의 불리언은 결과가 불안정해서 합치지 않고 컴파운드로 둔다(같은 색이라 외관 차이 없음)
    arm = Part.makeCompound([tray, sleeve, gring, bj_house] + collars + glips + rivets)
    rub = Part.makeCompound([cyl_c(pa, _u, 24, 56).cut(cyl_c(pa, _u, 10, 60)),
                             cyl_c(pg, LCA_N, 31, 44).cut([cyl_c(pg, LCA_N, 12, 48), cyl_c(pg + _u * 20, LCA_N, 7, 48), cyl_c(pg - _u * 20, LCA_N, 7, 48)])])
    inner = Part.makeCompound([cyl_c(pa, _u, 10, 62).cut(cyl_c(pa, _u, 7.5, 66)), cyl_c(pg, LCA_N, 12, 50).cut(cyl_c(pg, LCA_N, 8, 54))])
    return arm, rub, inner


# ---------------------------------------------------------------- 서브프레임 (둘레형 프레스 프레임)
RAIL_PTS = [(95.0, 330.0, 174.0), (-60.0, 328.0, 174.0), (-250.0, 310.0, 173.0), (-420.0, 272.0, 172.0)]
FRONT_X = -440.0


def _member_loft(center_fn, ys, dims):
    # ruled=True: 단면 사이를 직선 보간(스플라인 로프트는 단면 간격이 고르지 않으면 크게 부풀어 오른다)
    return loft([rrect(wx, hz, r, frame(np.array(center_fn(y_)), EX, EY)) for y_, (wx, hz, r) in zip(ys, dims)], ruled=True)


def make_subframe():
    pa, pg = H['LCA_A'], H['LCA_G']
    # 후방 크로스멤버: G 부시 포켓(X 265~345, Y 360~440) 앞에서 끝나도록 바깥쪽 단면을 앞으로 당기며 줄인다
    rear = _member_loft(lambda y: ((175.0 if abs(y) > 360 else 190.0), y, 166.0 if abs(y) > 360 else 173.0), [-372, -330, 0, 330, 372],
                        [(140, 46, 14), (200, 58, 16), (212, 62, 16), (200, 58, 16), (140, 46, 14)])
    rear_lip = Part.Face(rrect(240, 700, 60, frame(np.array([190.0, 0, 170.0]), EX, EZ))).extrude(V(0, 0, 3))
    front = _member_loft(lambda y: (FRONT_X, y, 172.0), [-272, 0, 272], [(70, 44, 12), (78, 48, 14), (70, 44, 12)])
    front_lip = Part.Face(rrect(100, 600, 40, frame(np.array([FRONT_X, 0, 170.0]), EX, EZ))).extrude(V(0, 0, 3))
    half = []
    path = path_wire(RAIL_PTS)                                # 사이드 레일(스윕) + 용접 립
    p0, p1 = np.array(RAIL_PTS[0]), np.array(RAIL_PTS[1])
    t0 = unit(p1 - p0)
    half.append(sweep(path, rrect(52, 50, 12, frame(p0, np.cross(t0, EZ), t0))))
    half.append(sweep(path, rrect(54, 3, 1.4, frame(p0 - EZ * 1.5, np.cross(t0, EZ), t0))))
    # 후방 귀 부재: 크로스멤버 뒤쪽 모서리에서 G 부시 포켓 바깥을 돌아 마운트(335, 480)로 (타이어 궤적은 X<=221)
    ear_path = path_wire([(262.0, 316.0, 170.0), (362.0, 330.0, 170.0), (387.0, 420.0, 170.0), (365.0, 490.0, 170.0)])
    q0, q1 = np.array([262.0, 316.0, 170.0]), np.array([362.0, 330.0, 170.0])
    tq = unit(q1 - q0)
    half.append(sweep(ear_path, rrect(50, 46, 14, frame(q0, np.cross(tq, EZ), tq))))
    for cx, cy in ((365.0, 482.0), (FRONT_X, 272.0)):         # 차체 마운트 슬리브(후·전)
        f_ = frame(np.array([cx, cy, 0.0]), EX, EZ)
        half.append(fuse([ring(37, 30, 130, 216, f_), dome_ring(46, 30, 206, 220, f_), ring(46, 30, 126, 134, f_)]))
    for x0, x1 in ((32, 38), (-38, -32)):                      # 로어암 A 부시 브래킷(귀, 위 모서리 라운드)
        e = box(x0, x1, -32, 22, -34, 34)
        e = fillet(e, 12, [ed for ed in e.Edges if abs(ed.Vertexes[0].Point.y - 22) < 1e-6 and abs(ed.Vertexes[1].Point.y - 22) < 1e-6])
        half.append(put(e, PA_F))
    half.append(rbox(258, 292, 300, 356, 196, 226, 8, 'z'))    # G 부시 마운트: 안쪽 라이저 + 상판(귀) + 하부 스테이
    half.append(put(rbox(-45, 15, -62, 48, 26, 34, 12, 'z'), PG_F))
    half.append(put(rbox(-45, 15, -62, 48, -34, -27, 12, 'z'), PG_F))
    half.append(rbox(106, 194, 150, 190, 196, 214, 6, 'z'))    # 조향 기어 마운트 받침(RH 쪽; LH 는 대칭 생성)
    roll = fuse([rbox(72, 100, -34, -28, 200, 262, 8, 'y'), rbox(72, 100, 28, 34, 200, 262, 8, 'y'), cyl([86, -40, 240], [86, 40, 240], 6),
                 hexprism(np.array([86.0, 40.0, 240.0]), EY, 17, 8), hexprism(np.array([86.0, -40.0, 240.0]), -EY, 17, 8)])
    sub = fuse([rear, rear_lip, front, front_lip, roll] + half + [mirror_y(h) for h in half])
    sub = sub.cut([Part.Face(rrect(110, 36, 18, frame(np.array([190.0, 0, 100.0]), EX, EZ))).extrude(V(0, 0, 150)),
                   Part.makeCylinder(16, 150, V(210, 230, 100)), Part.makeCylinder(16, 150, V(210, -230, 100)),
                   Part.makeCylinder(14, 150, V(FRONT_X, 120, 100)), Part.makeCylinder(14, 150, V(FRONT_X, -120, 100)),
                   Part.makeCylinder(10, 150, V(290, 90, 100)), Part.makeCylinder(10, 150, V(290, -90, 100))])
    rubbers, bolts = [], []
    for cx, cy in ((365.0, 482.0), (FRONT_X, 272.0)):
        for sgn in (1, -1):
            c = np.array([cx, sgn * cy, 0.0])
            rubbers.append(ring(29.8, 14, 134, 212, frame(c, EX, EZ)))
            bolts.append(fuse([ring(14, 10, 128, 218, frame(c, EX, EZ)), cyl(c + EZ * 110, c + EZ * 236, 7), hexprism(c + EZ * 218, EZ, 24, 12)]))
    for sgn in (1, -1):
        m = np.array([1, sgn, 1])
        a, g, uu, nn = pa * m, pg * m, _u * m, LCA_N * m                     # LH 는 축 방향도 대칭
        bolts += [cyl(a - uu * 46, a + uu * 46, 7), hexprism(a + uu * 38, uu, 21, 10), hexprism(a - uu * 38, -uu, 21, 10),
                  cyl(g - nn * 40, g + nn * 44, 7.5), hexprism(g + nn * 34, nn, 22, 11)]
    for y0 in (-150.0, 150.0):
        for x0 in (116.0, 184.0):
            bolts.append(fuse([cyl([x0, y0 + 20, 196], [x0, y0 + 20, 236], 6), hexprism(np.array([x0, y0 + 20, 226.0]), EZ, 17, 9)]))
    return sub, Part.makeCompound(rubbers), Part.makeCompound(bolts)


# ---------------------------------------------------------------- 조향 기어(랙-피니언)
RACK_HALF, HOUSING_HALF, BOOT_L0 = K.RACK_HALF, K.HOUSING_HALF, K.BOOT_L0


def rack_axis(y):
    return np.array([EST['rack_x'], y, EST['rack_z']])


def _tooth_strip(ks, addendum, half_at_pitch, y_bottom):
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
    rp, m = K.R_PITCH, K.MODULE
    bar = cyl(rack_axis(-RACK_HALF), rack_axis(RACK_HALF), 13)
    flat = put(box(-105, 105, -rp - 1.25 * m, 20, -30, 30), PF)
    pts = _tooth_strip(list(range(-16, 17)), m, K.RACK_PITCH / 4, -rp - 1.25 * m - 3.0)
    strip = Part.Face(Part.makePolygon([V(x, y, -20) for x, y in pts] + [V(pts[0][0], pts[0][1], -20)])).extrude(V(0, 0, 40))
    teeth = put(strip, PF).common(bar)
    socks = []
    for sgn in (1, -1):
        itr = K.HP['RH' if sgn > 0 else 'LH']['ITR']
        sk = revolve_profile([('L', (0, 0), (17, 0)), ('L', (17, 0), (17, 24)), ('A', (17, 24), (14.6, 30.6), (9, 33)), ('L', (9, 33), (0, 33)), ('L', (0, 33), (0, 0))],
                             frame(rack_axis(sgn * RACK_HALF), EX, EY * sgn))
        socks.append(sk.cut([ball(itr, 12.3), Part.makeCone(8.0, 13.5, 14, v(itr), v(EY * sgn))]))
    return fuse([bar.cut(flat), teeth] + socks)


def make_pinion():
    rp, m, zt = K.R_PITCH, K.MODULE, EST['pinion_teeth']
    cut_pts = _tooth_strip([0], 1.25 * m, K.RACK_PITCH / 4 + 0.04, -rp - 1.25 * m)[1:-1]
    blank = Part.Face(Part.Wire(Part.makeCircle(rp + m)))
    one = blank
    for deg in range(-66, 67, 3):
        ph = math.radians(deg)
        c, s = math.cos(-ph), math.sin(-ph)
        pp = []
        for x, y in cut_pts:
            x += rp * ph
            pp.append(V(c * x - s * y, s * x + c * y, 0))
        one = one.cut(Part.Face(Part.makePolygon(pp + [pp[0]])))
    gap = blank.cut(one)
    gaps = []
    for i in range(zt):
        g = gap.copy()
        g.rotate(V(0, 0, 0), V(0, 0, 1), 360.0 / zt * i)
        gaps.append(g)
    gear = blank.cut(gaps).extrude(V(0, 0, 24))
    gear.translate(V(0, 0, -12))
    yoke = fuse([Part.makeCylinder(14, 8, V(0, 0, 100)), rbox(12.5, 17.5, -7, 7, 104, 133, 4, 'x'), rbox(-17.5, -12.5, -7, 7, 104, 133, 4, 'x')])
    shaft = fuse([Part.makeCylinder(6, 10, V(0, 0, -22)), Part.makeCylinder(8, 96, V(0, 0, 12)), yoke])
    return put(gear, PF), put(shaft, PF)


def make_rack_housing():
    g, a = K.PIN_G, K.PIN_A
    tube = cyl(rack_axis(-HOUSING_HALF), rack_axis(HOUSING_HALF), 25)
    rib = Part.Face(rrect(12, 2 * HOUSING_HALF - 40, 5, frame(rack_axis(0) + EZ * 24, EX, EZ))).extrude(V(0, 0, 6))
    tower = fuse([cyl(K.PIN_O - a * 16, K.PIN_O + a * 56, 27), cyl(K.PIN_O + a * 56, K.PIN_O + a * 62, 31), cyl(K.PIN_O + a * 62, K.PIN_O + a * 70, 14)])
    rad = unit(np.cross(a, EY))
    tbolts = [cyl(K.PIN_O + a * 62 + (rad * math.cos(th) + EY * math.sin(th)) * 24, K.PIN_O + a * 67 + (rad * math.cos(th) + EY * math.sin(th)) * 24, 3.5)
              for th in (0.3, 2.4, 4.5)]
    yoke = fuse([cyl(K.RACK_O, K.RACK_O - g * 30, 19), hexprism(K.RACK_O - g * 30, -g, 26, 8)])
    stoppers = [ring(24, 14.0, 0, 10, frame(rack_axis(sgn * HOUSING_HALF), EX, EY * sgn)) for sgn in (1, -1)]
    s = fuse([tube, rib, tower, yoke] + tbolts)
    s = s.cut([cyl(rack_axis(-HOUSING_HALF - 1), rack_axis(HOUSING_HALF + 1), 15), cyl(K.PIN_O - a * 26, K.PIN_O + a * 63, 13.6),
               cyl(K.PIN_O + a * 60, K.PIN_O + a * 72, 9.5)])
    s = fuse([s] + stoppers, clean=False)
    mounts = []
    for y0 in (-150.0, 150.0):
        blk = rbox(106, 194, y0, y0 + 40, 205, 226, 6, 'z').cut(cyl(rack_axis(y0 - 1), rack_axis(y0 + 41), 25))
        strap = cyl(rack_axis(y0 + 5), rack_axis(y0 + 35), 29).cut(cyl(rack_axis(y0 + 4), rack_axis(y0 + 36), 25.2))
        mounts += [blk, strap]
    return s, Part.makeCompound(mounts)


def make_boot(length):
    """랙 부트: 하우징 끝(Y=HOUSING_HALF)에서 바깥으로 length. RH 기준, 전역 좌표"""
    return bellows(29, 21, length, 7, 27, 14.5, frame(rack_axis(HOUSING_HALF), EX, EY), thickness=1.6)


# ---------------------------------------------------------------- 타이로드 (RH)
def make_tierod():
    itr, otr = H['ITR'], H['OTR']
    t = unit(otr - itr)
    L = K.TIE_ROD_LEN
    rod = cyl(itr, itr + t * 250, 7.5)
    body = loft([circle_wire(9.0, frame(itr + t * 236, Z, t)), rrect(20, 22, 8, frame(itr + t * (L - 40) - Z * 2, Z, t)),
                 rrect(26, 22, 9, frame(itr + t * (L - 16) - Z * 2, Z, t))])
    sock = revolve_profile([('L', (0, -12), (19, -12)), ('L', (19, -12), (19, 2)), ('A', (19, 2), (17.6, 5.6), (14, 7)), ('L', (14, 7), (0, 7)), ('L', (0, 7), (0, -12))],
                           frame(otr, EX, Z))
    s = fuse([ball(itr, 12.0), rod, body, sock])
    s = s.cut([ball(otr, 11.3), Part.makeCone(7.0, 12.6, 8, v(otr), v(Z))])
    return Part.makeCompound([s, hexprism(itr + t * 228, t, 22, 12)])


# ---------------------------------------------------------------- 스태빌라이저 (RH)
STAB_PATH = [(235.0, 0.0, 232.0), (235.0, 395.0, 232.0), (150.0, 480.0, 280.0), (76.0, 546.0, 290.0)]


def make_stab():
    e = H['SLINK_BOT']
    ro = SPEC['stab_bar_od'] / 2
    pts = [np.asarray(p, float) for p in STAB_PATH]
    edges, cur = [], pts[0]
    for i in range(1, len(pts) - 1):
        d1, d2 = unit(pts[i] - cur), unit(pts[i + 1] - pts[i])
        ang = math.acos(max(-1.0, min(1.0, d1 @ d2)))
        tl = 40.0 * math.tan(ang / 2)
        a_, b_ = pts[i] - d1 * tl, pts[i] + d2 * tl
        bis = unit(d2 - d1)
        mid = pts[i] + bis * (40.0 / math.cos(ang / 2) - 40.0)
        edges += [Part.makeLine(v(cur), v(a_)), Part.Arc(v(a_), v(mid), v(b_)).toShape()]
        cur = b_
    edges.append(Part.makeLine(v(cur), v(pts[-1])))
    path = Part.Wire(edges)
    d0 = unit(pts[1] - pts[0])
    prof = Part.Face(Part.Wire(Part.makeCircle(ro, v(pts[0]), v(d0)))).cut(Part.Face(Part.Wire(Part.makeCircle(ro - SPEC['stab_bar_t'], v(pts[0]), v(d0)))))
    bar = path.makePipe(prof)
    eye = rbox(e[0] - 18, e[0] + 36, e[1] - 28, e[1] - 20, e[2] - 20, e[2] + 20, 9, 'y').cut(cyl(e - EY * 40, e, 6.5))
    stud = Part.makeCompound([fuse([ball(e, 8.0), cyl(e, e - EY * 38, 5)]), hexprism(e - EY * 37, -EY, 17, 9)])
    return Part.makeCompound([bar, eye]), stud


def make_stab_link():
    e, s0, ey = H['SLINK_BOT'], H['SLINK_TOP'], H['STRUT_EY']
    la = unit(s0 - e)
    lk = fuse([cyl(e + la * 10, s0 - la * 10, 6), ball(e, 14.5), ball(s0, 14.5), cyl_c(e, EY, 11, 22), cyl_c(s0, ey, 11, 22)])
    lk = lk.cut([ball(e, 8.3), Part.makeCone(5.5, 14.5, 16, v(e), v(-EY)), ball(s0, 8.3), Part.makeCone(5.5, 14.5, 16, v(s0), v(ey))])
    return lk


def make_stab_clamps():
    out, bushes = [], []
    ax, az = EST['stab_axis']
    for y0 in (300.0, -300.0):
        c = np.array([ax, y0, az])
        ped = rbox(ax - 24, ax + 24, y0 - 20, y0 + 20, 198, 214, 6, 'z').cut(cyl_c(c, EY, 21, 50))
        strap = fuse([cyl_c(c, EY, 24.5, 30).cut(cyl_c(c, EY, 21.2, 34)), rbox(ax - 40, ax + 40, y0 - 15, y0 + 15, 209, 213.4, 5, 'z')])
        strap = strap.cut([cyl([ax - 32, y0, 190], [ax - 32, y0, 230], 4), cyl([ax + 32, y0, 190], [ax + 32, y0, 230], 4)])
        out.append(fuse([ped, strap] + [hexprism(np.array([ax + sx * 32, y0, 214.0]), EZ, 13, 7) for sx in (-1, 1)]))
        bushes.append(cyl_c(c, EY, 21, 36).cut(cyl_c(c, EY, SPEC['stab_bar_od'] / 2 + 0.3, 40)))
    return Part.makeCompound(out), Part.makeCompound(bushes)


# ---------------------------------------------------------------- 컬럼·중간축·스티어링 휠
def make_column():
    pc = frame(K.J1, EY, K.COL_UP)                           # x=우측(3시), y=12시, z=스티어링 휠 쪽
    Lc = EST['column_len']
    yoke = fuse([Part.makeCylinder(14, 8, V(0, 0, 20)), rbox(12.5, 17.5, -7, 7, -8, 26, 4, 'x'), rbox(-17.5, -12.5, -7, 7, -8, 26, 4, 'x')])
    shaft = fuse([Part.makeCylinder(11, Lc - 22, V(0, 0, 22)), yoke])
    rr = SPEC['steering_wheel_dia'] / 2 - 16
    rim = sweep(Part.Wire(Part.makeCircle(rr, V(0, 0, Lc), V(0, 0, 1))), stadium(34, 30, frame(np.array([rr, 0, Lc]), EZ, EY)))
    hub = fuse([Part.makeCylinder(40, 40, V(0, 0, Lc - 36)), rbox(-62, 62, -46, 40, Lc - 6, Lc + 22, 11, 'xyz')])
    spokes = []
    for ang in (0, 180, 270):
        a = math.radians(ang)
        d = np.array([math.cos(a), math.sin(a), 0.0])
        spokes.append(loft([stadium(44, 20, frame(d * 40 + np.array([0, 0, Lc - 2]), np.cross(d, EZ), d)),
                            stadium(30, 16, frame(d * (rr - 6) + np.array([0, 0, Lc - 1]), np.cross(d, EZ), d))]))
    wheel = fuse([rim, hub] + spokes)
    marker = Part.makeCylinder(17.5, 26, V(-13, rr, Lc), V(1, 0, 0))
    housing = fuse([ring(24, 14, 70, 360), loft([rrect(84, 70, 24, frame(np.array([0, -4, 180.0]), EX, EZ)), rrect(110, 92, 30, frame(np.array([0, -8, 360.0]), EX, EZ))]),
                    rbox(-52, 52, -58, 48, 90, 142, 14, 'xyz'), fillet(Part.makeCylinder(36, 140, V(-20, -62, 115), V(1, 0, 0)), 6),
                    rbox(120, 150, -100, -24, 77, 153, 8, 'xyz'), rbox(-60, 60, 22, 34, 200, 300, 6, 'z')])
    housing = housing.cut(Part.makeCylinder(15, 320, V(0, 0, 60)))     # 축이 지나는 보어
    return put(shaft, pc), put(wheel, pc), put(marker, pc), put(housing, pc)


def make_ishaft():
    pi_ = frame(K.J2, EY, K.ISH_UP)
    L = float(np.linalg.norm(K.J1 - K.J2))
    parts = [Part.makeCylinder(9, L - 44, V(0, 0, 22)), fillet(Part.makeCylinder(12.5, 130, V(0, 0, 200)), 3),
             Part.makeSphere(11, V(0, 0, 0)), Part.makeSphere(11, V(0, 0, L)),
             Part.makeCylinder(14, 8, V(0, 0, 20)), Part.makeCylinder(14, 8, V(0, 0, L - 28)),
             rbox(-7, 7, 12.5, 17.5, -8, 26, 4, 'y'), rbox(-7, 7, -17.5, -12.5, -8, 26, 4, 'y'),
             rbox(-7, 7, 12.5, 17.5, L - 26, L + 8, 4, 'y'), rbox(-7, 7, -17.5, -12.5, L - 26, L + 8, 4, 'y')]
    return put(fuse(parts), pi_)


# ---------------------------------------------------------------- 문서 조립
def set_look(o, color, transp=0):
    if not App.GuiUp:
        return
    mt = App.Material()
    mt.DiffuseColor = tuple(color) + (1.0,)
    mt.AmbientColor = tuple(0.35 * c for c in color) + (1.0,)
    mt.SpecularColor = (0.10, 0.10, 0.10, 1.0)
    mt.EmissiveColor = (0.0, 0.0, 0.0, 1.0)
    mt.Shininess = 0.25
    mt.Transparency = transp / 100.0
    o.ViewObject.ShapeAppearance = (mt,)
    o.ViewObject.LineColor = (0.10, 0.10, 0.10)
    o.ViewObject.LineWidth = 1.0
    o.ViewObject.Deviation = 0.12                           # 곡면이 매끈하게 보이도록 세분화
    o.ViewObject.AngularDeflection = 10.0
    o.ViewObject.DisplayMode = 'Shaded'                     # 모서리선 없이 음영만(실물 느낌)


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
        set_look(o, color, transp)
        return o

    def both(btmpl, name, shape, color, label, transp=0):
        add(btmpl % 'RH', name + '_RH', shape, color, 'RH ' + label, transp)
        add(btmpl % 'LH', name + '_LH', mirror_y(shape), color, 'LH ' + label, transp)

    body('Fixed', '고정부 (서브프레임·기어 하우징·상부 마운트·컬럼 하우징)')
    for sd in ('RH', 'LH'):
        body('LCA_' + sd, sd + ' 로어암')
        body('Knuckle_' + sd, sd + ' 너클·스트럿·휠 (킹핀축 회전)')
        body('TieRod_' + sd, sd + ' 타이로드')
        body('StabBar_' + sd, sd + ' 스태빌라이저 바 (반쪽)')
        body('StabLink_' + sd, sd + ' 스태빌라이저 링크')
        body('Boot_' + sd, sd + ' 랙 부트 (길이 가변)')
    body('Rack', '랙 바 (좌우 이동)')
    body('Pinion', '피니언')
    body('IShaft', '중간축 (유니버설 조인트)')
    body('Column', '스티어링 휠·컬럼 축')

    sf, sf_rub, sf_bolts = make_subframe()
    add('Fixed', 'Subframe', sf, COL['subframe'], '서브프레임(둘레형 프레스 프레임)')
    add('Fixed', 'SubframeBushes', sf_rub, COL['rubber'], '차체 마운트 부시')
    add('Fixed', 'SubframeBolts', sf_bolts, COL['steel'], '마운트·로어암 체결 볼트')
    hs, hm = make_rack_housing()
    add('Fixed', 'RackHousing', hs, COL['housing'], '조향 기어 하우징', 55)
    add('Fixed', 'RackMounts', hm, COL['housing'], '기어 하우징 마운트')
    cl, bu = make_stab_clamps()
    add('Fixed', 'StabClamps', cl, COL['steel'], '스태빌라이저 클램프')
    add('Fixed', 'StabBushes', bu, COL['rubber'], '스태빌라이저 부시')
    rub, tp, cap = make_top_mount()
    for sd, fn in (('RH', lambda s: s), ('LH', mirror_y)):
        add('Fixed', 'TopMountRubber_' + sd, fn(rub), COL['rubber'], sd + ' 인슐레이터')
        add('Fixed', 'TopMountPlate_' + sd, fn(tp), COL['steel'], sd + ' 상부 마운트 플레이트')
        add('Fixed', 'TopMountCap_' + sd, fn(cap), COL['strut'], sd + ' 인슐레이터 캡')
    c_shaft, c_wheel, c_mark, c_house = make_column()
    add('Fixed', 'ColumnHousing', c_house, COL['motor'], 'MDPS 컬럼 하우징·모터')

    arm, rb, inn = make_lca()
    both('LCA_%s', 'LowerArm', arm, COL['lca'], '로어암(프레스 쉘)')
    both('LCA_%s', 'LowerArmBush', rb, COL['rubber'], '로어암 부시(A·G)')
    both('LCA_%s', 'LowerArmBushTube', inn, COL['steel'], '부시 내통')

    knuckle, shield = make_knuckle()
    both('Knuckle_%s', 'KnuckleCasting', knuckle, COL['knuckle'], '너클(주조)')
    both('Knuckle_%s', 'DustShield', shield, COL['shield'], '더스트 실드')
    s_l, s_t, boots = make_knuckle_studs()
    both('Knuckle_%s', 'LowerBallStud', s_l, COL['steel'], '로어 볼조인트 스터드')
    both('Knuckle_%s', 'TieRodEndStud', s_t, COL['steel'], '타이로드 엔드 볼 스터드')
    both('Knuckle_%s', 'BallJointBoots', boots, COL['rubber'], '볼조인트 부트')
    hub, bearing, hbolts, nuts, hcap = make_hub_parts()
    both('Knuckle_%s', 'Hub', hub, COL['hub'], '허브·스터드')
    both('Knuckle_%s', 'HubBearing', bearing, COL['steel'], '허브 베어링 유닛(4볼트 플랜지)')
    both('Knuckle_%s', 'HubBearingBolts', hbolts, COL['steel'], '베어링 볼트')
    both('Knuckle_%s', 'BrakeDisc', make_disc(), COL['disc'], '브레이크 디스크 Ø280 벤틸레이티드')
    cal, carrier, pads = make_caliper()
    both('Knuckle_%s', 'Caliper', cal, COL['caliper'], '캘리퍼(부동형)')
    both('Knuckle_%s', 'CaliperCarrier', carrier, COL['shield'], '캘리퍼 캐리어·가이드 핀')
    both('Knuckle_%s', 'BrakePads', pads, COL['rubber'], '브레이크 패드')
    st = make_strut()
    both('Knuckle_%s', 'StrutBody', st['body'], COL['strut'], '스트럿(튜브·스프링 시트·브래킷)')
    both('Knuckle_%s', 'StrutBolts', st['bolts'], COL['steel'], '스트럿-너클 볼트')
    both('Knuckle_%s', 'PistonRod', st['rod'], COL['rod'], '피스톤 로드')
    both('Knuckle_%s', 'UpperSeat', st['useat'], COL['strut'], '스프링 어퍼 시트·베어링')
    both('Knuckle_%s', 'BumpStop', st['bump'], COL['bump'], '범퍼 러버')
    both('Knuckle_%s', 'DustCover', st['cover'], COL['boot'], '더스트 커버(주름)')
    both('Knuckle_%s', 'Spring', st['spring'], COL['spring'], '코일 스프링')
    both('Knuckle_%s', 'LinkStudTop', st['lstud'], COL['steel'], '스태빌라이저 링크 상단 볼 스터드')
    both('Knuckle_%s', 'Wheel', make_wheel(), COL['wheel'], '휠 7.0Jx17 (5-트윈 스포크)')
    both('Knuckle_%s', 'WheelNuts', nuts, COL['steel'], '휠 너트')
    both('Knuckle_%s', 'CenterCap', hcap, COL['strut'], '센터 캡')
    both('Knuckle_%s', 'Tire', make_tire(), COL['tire'], '타이어 225/45R17')

    add('Rack', 'RackBar', make_rack(), COL['rack'], '랙 바')
    gear, pshaft = make_pinion()
    add('Pinion', 'PinionGear', gear, COL['pinion'], '피니언 기어')
    add('Pinion', 'PinionShaft', pshaft, COL['pinion'], '피니언 축·요크')
    add('IShaft', 'IntermediateShaft', make_ishaft(), COL['shaft'], '중간축')
    add('Column', 'ColumnShaft', c_shaft, COL['shaft'], '컬럼 축')
    add('Column', 'SteeringWheel', c_wheel, COL['swheel'], '스티어링 휠')
    add('Column', 'SteeringWheelMarker', c_mark, COL['marker'], '12시 표시')
    both('TieRod_%s', 'TieRodAssy', make_tierod(), COL['tierod'], '타이로드')
    both('Boot_%s', 'RackBoot', make_boot(BOOT_L0), COL['boot'], '랙 부트')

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
    ctrl.addProperty('App::PropertyString', 'ModelVersion', 'Steering', '모델 버전')
    ctrl.ModelVersion = VERSION
    doc.recompute()
    return doc

# -*- coding: utf-8 -*-
"""곡면 위주 형상을 만들기 위한 Part 도우미 (v2)

- 라운드 사각형·스타디움 단면의 로프트/스윕: 구배·라운드가 있는 주조·프레스 부재
- 호·B-스플라인이 섞인 회전 프로파일: 림·시트·마운트·부시
- 필렛/챔퍼는 try 로 감싸 실패 시 원형을 돌려준다(OCC 가 거부하는 경우가 있다)
"""
import math
import numpy as np
import FreeCAD as App
import Part
from FreeCAD import Vector as V

EX, EY, EZ = np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def v(a):
    return V(float(a[0]), float(a[1]), float(a[2]))


def frame(o, ex, ez):
    """원점 o, 로컬 z축 ez, 로컬 x축 ex(ez 에 직교화) 인 Placement"""
    ez = unit(ez)
    ex = np.asarray(ex, float)
    ex = unit(ex - (ex @ ez) * ez)
    ey = np.cross(ez, ex)
    return App.Placement(App.Matrix(ex[0], ey[0], ez[0], o[0], ex[1], ey[1], ez[1], o[1],
                                    ex[2], ey[2], ez[2], o[2], 0, 0, 0, 1))


def put(shape, pl=None):
    """변환을 형상에 굽는다(결과 Placement 항등)"""
    s = shape.copy()
    m = s.Placement.toMatrix()
    if pl is not None:
        m = pl.toMatrix().multiply(m)
    s.Placement = App.Placement()
    s.transformShape(m, True)
    return s


def mirror_y(shape):
    m = App.Matrix()
    m.A22 = -1.0
    s = put(shape)
    s.transformShape(m, True)
    return s


def fuse(shapes, clean=True):
    """합집합을 하나씩 순차로 수행한다(한 번에 여러 개를 합치면 OCC 가 깨진 결과를 낼 때가 있다).
    각 단계에서 removeSplitter 결과와 원결과 중 유효한 쪽을 고른다."""
    shapes = [s for s in shapes if s is not None]
    acc = shapes[0]
    for p in shapes[1:]:
        raw = acc.fuse(p)
        best = raw
        if clean:
            try:
                c = raw.removeSplitter()
                if c.isValid() and c.Volume > 0 and (not raw.isValid() or abs(c.Volume - raw.Volume) < 0.25 * raw.Volume + 1.0):
                    best = c
            except Exception:
                pass
        acc = best
    return acc


def fuse_safe(pieces):
    """조각을 하나씩 합치며 결과가 깨지면 그 조각은 따로 둔다 -> 솔리드 또는 컴파운드"""
    pieces = [p for p in pieces if p is not None]
    acc, rest = pieces[0], []
    for p in pieces[1:]:
        try:
            t = acc.fuse(p)
            if t.isValid() and t.Volume > 0.98 * acc.Volume:
                try:
                    c = t.removeSplitter()
                    t = c if _ok(t, c) else t
                except Exception:
                    pass
                acc = t
                continue
        except Exception:
            pass
        rest.append(p)
    return acc if not rest else Part.makeCompound([acc] + rest)


def cut(base, tools):
    tools = tools if isinstance(tools, (list, tuple)) else [tools]
    return base.cut(list(tools))


def cyl(p1, p2, r):
    p1 = v(p1)
    d = v(p2) - p1
    return Part.makeCylinder(r, d.Length, p1, d)


def cyl_c(c, axis, r, h):
    axis = unit(axis)
    c = np.asarray(c, float)
    return cyl(c - axis * h / 2, c + axis * h / 2, r)


def tube(p1, p2, ro, ri):
    return cyl(p1, p2, ro).cut(cyl(np.asarray(p1, float) - unit(np.asarray(p2, float) - p1), np.asarray(p2, float) + unit(np.asarray(p2, float) - p1), ri))


def ball(c, r):
    return Part.makeSphere(r, v(c))


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def rbox(x0, x1, y0, y1, z0, z1, r, axes='z'):
    """모서리를 둥글린 상자. axes: 둥글릴 모서리의 방향('z' 세로 모서리, 'xyz' 전부)"""
    b = box(x0, x1, y0, y1, z0, z1)
    return fillet(b, r, edges=[e for e in b.Edges if _edge_axis(e) in axes])


def _edge_axis(e):
    d = e.Vertexes[-1].Point - e.Vertexes[0].Point
    if d.Length < 1e-9:
        return ''
    d.normalize()
    return 'x' if abs(d.x) > 0.99 else 'y' if abs(d.y) > 0.99 else 'z' if abs(d.z) > 0.99 else ''


def _ok(before, after):
    """불리언·필렛 결과가 유효하고 부피가 크게 변하지 않았는지"""
    try:
        return after.isValid() and after.Volume > 0 and abs(after.Volume - before.Volume) < 0.25 * before.Volume + 1.0
    except Exception:
        return False


def fillet(shape, r, edges=None):
    """실패하거나 결과가 깨지면 원형을 돌려준다"""
    try:
        out = shape.makeFillet(r, list(edges) if edges is not None else shape.Edges)
        return out if _ok(shape, out) else shape
    except Exception:
        return shape


def chamfer(shape, d, edges=None):
    try:
        out = shape.makeChamfer(d, list(edges) if edges is not None else shape.Edges)
        return out if _ok(shape, out) else shape
    except Exception:
        return shape


def hexprism(c, axis, af, h, chamfered=True):
    """맞변 거리 af 의 육각 기둥(c 에서 axis 방향으로 h). 윗면 모서리 챔퍼로 너트 느낌"""
    r = af / math.sqrt(3)
    pts = [V(r * math.cos(math.radians(60 * i + 30)), r * math.sin(math.radians(60 * i + 30)), 0) for i in range(6)]
    s = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, h))
    if chamfered:
        top = [e for e in s.Edges if abs(e.Vertexes[0].Point.z - h) < 1e-6 and abs(e.Vertexes[1].Point.z - h) < 1e-6]
        s = chamfer(s, min(1.2, h * 0.15), top)
    ex = EX if abs(unit(axis) @ EX) < 0.9 else EY
    return put(s, frame(np.asarray(c, float), ex, axis))


# ---------------------------------------------------------------- 단면 와이어
def rrect(w, h, r, pl=None):
    """XY 평면, 원점 중심, 가로 w 세로 h 모서리 r 의 라운드 사각형 와이어(모서리 8개)"""
    r = max(0.01, min(r, w / 2 - 0.01, h / 2 - 0.01))
    hw, hh = w / 2, h / 2
    k = r * (1 - math.sqrt(0.5))
    E = []
    E.append(Part.makeLine(V(-hw + r, -hh, 0), V(hw - r, -hh, 0)))
    E.append(Part.Arc(V(hw - r, -hh, 0), V(hw - k, -hh + k, 0), V(hw, -hh + r, 0)).toShape())
    E.append(Part.makeLine(V(hw, -hh + r, 0), V(hw, hh - r, 0)))
    E.append(Part.Arc(V(hw, hh - r, 0), V(hw - k, hh - k, 0), V(hw - r, hh, 0)).toShape())
    E.append(Part.makeLine(V(hw - r, hh, 0), V(-hw + r, hh, 0)))
    E.append(Part.Arc(V(-hw + r, hh, 0), V(-hw + k, hh - k, 0), V(-hw, hh - r, 0)).toShape())
    E.append(Part.makeLine(V(-hw, hh - r, 0), V(-hw, -hh + r, 0)))
    E.append(Part.Arc(V(-hw, -hh + r, 0), V(-hw + k, -hh + k, 0), V(-hw + r, -hh, 0)).toShape())
    w_ = Part.Wire(E)
    return put(w_, pl) if pl else w_


def stadium(w, h, pl=None):
    """끝이 반원인 단면(라운드 사각형의 극한). 로프트 짝으로 rrect 와 모서리 수가 같다"""
    return rrect(w, h, min(w, h) / 2 - 0.02, pl)


def circle_wire(r, pl=None):
    w_ = Part.Wire(Part.makeCircle(r))
    return put(w_, pl) if pl else w_


def loft(wires, ruled=False):
    return Part.makeLoft(list(wires), True, ruled)


def sweep(path, profile, frenet=True):
    """path: Wire, profile: Wire(경로 시작점에 놓여 있어야 한다)"""
    return path.makePipeShell([profile], True, frenet)


def bspline(points, closed=False):
    bs = Part.BSplineCurve()
    bs.interpolate([v(p) for p in points], PeriodicFlag=closed)
    return bs.toShape()


def path_wire(points, closed=False):
    return Part.Wire(bspline(points, closed))


def section_frames(points, up=EZ):
    """경로점마다 (점, 접선) -> 단면 배치 Placement 리스트. 접선 = 이웃 점 차분"""
    P = [np.asarray(p, float) for p in points]
    out = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)])
        out.append(frame(p, np.cross(unit(t), up) if abs(unit(t) @ up) < 0.95 else EX, t))
    return out


# ---------------------------------------------------------------- 회전 프로파일
def profile_wire(segs):
    """(r, z) 평면 프로파일. segs: ('L', p1, p2) 직선 / ('A', p1, pm, p2) 3점 호 / ('S', [pts]) 스플라인.
    각 세그먼트는 앞 세그먼트 끝에서 이어져야 하고 전체가 닫혀야 한다."""
    E = []
    for s in segs:
        if s[0] == 'L':
            E.append(Part.makeLine(V(s[1][0], 0, s[1][1]), V(s[2][0], 0, s[2][1])))
        elif s[0] == 'A':
            E.append(Part.Arc(V(s[1][0], 0, s[1][1]), V(s[2][0], 0, s[2][1]), V(s[3][0], 0, s[3][1])).toShape())
        elif s[0] == 'S':
            E.append(bspline([(p[0], 0, p[1]) for p in s[1]]))
    return Part.Wire(E)


def revolve_profile(segs, pl=None, angle=360):
    s = Part.Face(profile_wire(segs)).revolve(V(0, 0, 0), V(0, 0, 1), angle)
    return put(s, pl) if pl else s


def revolve_poly(pts, pl=None):
    pts = [V(r, 0, z) for r, z in pts]
    s = Part.Face(Part.makePolygon(pts + [pts[0]])).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    return put(s, pl) if pl else s


def ring(ro, ri, z0, z1, pl=None):
    return revolve_poly([(ri, z0), (ro, z0), (ro, z1), (ri, z1)], pl)


def dome_ring(ro, ri, z0, z1, pl=None):
    """위가 둥근 고리. 높이가 반폭보다 작으면 납작한 호(3점 호)로 윗면을 만든다"""
    t = (ro - ri) / 2
    rc = (ro + ri) / 2
    zt = z1 - t
    if zt <= z0 + 1e-6:
        segs = [('L', (ri, z0), (ro, z0)), ('A', (ro, z0), (rc, z1), (ri, z0))]
    else:
        segs = [('L', (ri, z0), (ro, z0)), ('L', (ro, z0), (ro, zt)), ('A', (ro, zt), (rc, z1), (ri, zt)), ('L', (ri, zt), (ri, z0))]
    return revolve_profile(segs, pl)


def bellows(r_out, r_in, length, n, r_end_out, r_end_in, pl=None, thickness=1.5):
    """주름관(더스트 커버, 부트): z 0..length, 주름 n 개. 양끝 칼라 반지름 r_end_*"""
    pitch = (length - 16) / n
    pts_out = [(r_end_out, 0), (r_end_out, 8)]
    z = 8.0
    for i in range(n):
        pts_out += [(r_out, z + pitch * 0.25), (r_in, z + pitch * 0.75)]
        z += pitch
    pts_out += [(r_end_in, length - 8), (r_end_in, length)]
    inner = [(r - thickness, zz) for r, zz in reversed(pts_out)]
    poly = pts_out + inner
    pts = [V(r, 0, zz) for r, zz in poly]
    s = Part.Face(Part.makePolygon(pts + [pts[0]])).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    return put(s, pl) if pl else s


def helix_spring(r_mean, wire_r, pitch, turns, closed_turns=0.75, pl=None):
    """끝감김(closed_turns)에서 피치가 선경으로 줄어드는 코일 스프링. z 0 에서 시작, 축 = z"""
    pts = []
    n = int(turns * 36)
    total = turns
    z = wire_r
    for i in range(n + 1):
        t = total * i / n
        # 끝에서 피치를 선경(2*wire_r)으로 줄인다
        edge = min(t, total - t)
        f = 1.0 if edge >= closed_turns else edge / closed_turns
        dz = (2 * wire_r + (pitch - 2 * wire_r) * f) * (total / n)
        if i > 0:
            z += dz
        a = 2 * math.pi * t
        pts.append((r_mean * math.cos(a), r_mean * math.sin(a), z))
    path = path_wire(pts)
    p0 = np.array(pts[0])
    p1 = np.array(pts[1])
    prof = circle_wire(wire_r, frame(p0, EZ, p1 - p0))
    s = sweep(path, prof)
    return (put(s, pl) if pl else s), z + wire_r


def plate(pts2d, o, u, w, t, smooth=False):
    """평면(o; u, w) 위 2D 윤곽을 법선 방향으로 두께 t (평면 대칭) 돌출"""
    u = unit(u)
    w = np.asarray(w, float)
    w = unit(w - (w @ u) * u)
    n = np.cross(u, w)
    P = [np.asarray(o, float) + a * u + b * w - n * t / 2 for a, b in pts2d]
    if smooth:
        f = Part.Face(Part.Wire(bspline(P, closed=True)))
    else:
        f = Part.Face(Part.makePolygon([v(p) for p in P] + [v(P[0])]))
    return f.extrude(v(n * t))


def shell_tray(pts2d, o, u, w, height, skin, flange_in=4.0, smooth=True):
    """윤곽을 따라 아래로 플랜지가 꺾인 프레스 쉘(위 피부 skin, 플랜지 높이 height)"""
    u = unit(u)
    w = np.asarray(w, float)
    w = unit(w - (w @ u) * u)
    n = np.cross(u, w)
    P = [np.asarray(o, float) + a * u + b * w for a, b in pts2d]
    outer = Part.Face(Part.Wire(bspline(P, closed=True))) if smooth else Part.Face(Part.makePolygon([v(p) for p in P] + [v(P[0])]))
    solid = outer.extrude(v(-n * height))
    try:
        inner_f = outer.makeOffset2D(-flange_in)
        inner = Part.Face(inner_f.Wires[0]) if inner_f.Wires else None
        if inner is not None:
            hollow = inner.extrude(v(-n * (height + 1)))
            hollow.translate(v(-n * skin))
            solid = solid.cut(hollow)
    except Exception:
        pass
    return solid


def tessellate_smooth(shape, tol=0.4, ang=0.25, max_tris=None):
    """면별 분할 + 꼭짓점 법선. (points, normals, triangles) numpy 배열.
    Shape.tessellate(tol) 은 각 편차가 고정이라 곡면의 삼각형 수가 tol 로 거의 줄지 않는다. MeshPart 로 선형·각 편차(rad)를
    모두 주고, 법선은 면 안에서 인접 삼각형 법선을 면적 가중 평균한다(면 경계는 따로 두므로 모서리는 날카롭게 남는다).
    max_tris 를 넘으면 편차를 키워 다시 분할한다(큰 부품이 뷰어 용량을 독식하지 않도록)"""
    import MeshPart
    faces = shape.Faces
    for _ in range(5):
        meshes = []
        for f in faces:
            try:   # copy(copyMesh=False): 캐시된 분할을 버리고 요청 편차로 다시 분할
                meshes.append(MeshPart.meshFromShape(Shape=f.copy(True, False), LinearDeflection=tol, AngularDeflection=ang, Relative=False).Topology)
            except Exception:
                meshes.append(([], []))
        n = sum(len(t) for _, t in meshes)
        if not max_tris or n <= max_tris:
            break
        k = max(1.3, (n / max_tris) ** 0.5)
        tol *= k * k                                   # 세그먼트 수 ∝ 1/sqrt(선형 편차), ∝ 1/각 편차
        ang = min(ang * k, 1.0)
    P, N, T = [], [], []
    base = 0
    for pts, tris in meshes:
        if not tris:
            continue
        p = np.array([(q.x, q.y, q.z) for q in pts], dtype='<f8')
        t = np.array(tris, dtype='<i8')
        fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])     # 길이 = 2 x 면적 -> 면적 가중
        nn = np.zeros_like(p)
        for j in range(3):
            np.add.at(nn, t[:, j], fn)
        L = np.linalg.norm(nn, axis=1)
        L[L < 1e-12] = 1.0
        P.append(p)
        N.append(nn / L[:, None])
        T.append(t + base)
        base += len(p)
    if not P:
        return np.zeros((0, 3), '<f4'), np.zeros((0, 3), '<f4'), np.zeros((0, 3), '<u4')
    return np.concatenate(P).astype('<f4'), np.concatenate(N).astype('<f4'), np.concatenate(T).astype('<u4')

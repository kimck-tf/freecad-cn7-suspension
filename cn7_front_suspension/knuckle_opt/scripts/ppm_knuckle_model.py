# -*- coding: utf-8 -*-
"""너클 입력점강성 해석 모델 — PrePoMax 안에서 실행한다(pmx 전역 필요, numpy 없음).

형상(STEP) 또는 사면체 메시(.inp, make_tets.py 가 만든 것)가 이미 가져와져 있어야 한다. 체결부는 points.json 의 좌표로 찾는다(면 번호에 의존하지 않는다):
  STEP 은 CAD 면 성질로(기본), 'nodes' 를 주면 메시 절점 좌표로 — 가져온 메시(최적 형상)는 이 방식만 된다.
  build(points_json, hmax, hmin, work_dir, job_name)  -> dict(요약)
열린 창(MCP):  exec(open(이 파일).read()); info = build(...)  -> run_job
창 없는 실행:  PrePoMax.com -f knuckle.step -u MM_TON_S_C --script 이 파일 --scriptArgs "hmax hmin job [field] [nodes]" -g No -x Yes -w work_dir
"""
import json
import math
import os
import sys

FORCE = 1000.0                                   # N, 단위 하중
MAT = dict(E=169000.0, nu=0.275, rho=7.1e-9)     # 구상흑연주철 가정 (MPa, t/mm^3)
POINTS = ('STRUT', 'LBJ', 'TRE', 'CAL_U', 'CAL_L')


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def _norm(a):
    return math.sqrt(_dot(a, a))


def _line(p, a0, a1):
    """점 p 와 직선 a0-a1: (직선까지 거리, 구간 매개변수 t 0..1)"""
    d = _sub(a1, a0)
    L = _norm(d)
    u = [x / L for x in d]
    w = _sub(p, a0)
    t = _dot(w, u)
    return _norm([w[i] - t * u[i] for i in range(3)]), t / L


def find_faces(part, pts):
    """체결부 면 ID 를 형상 성질로 찾는다. 반환 {이름: [면 ID]}"""
    fd = part.get_face_data()
    ids = [int(i) for i in fd.ids]
    cen = [list(c) for c in fd.centroids]
    nrm = [list(n) for n in fd.normals]
    typ = list(fd.types)
    cyl = {}
    for e in part.get_geometry_metadata().get_entities('face'):
        r = e.get_property('radius')
        if r is not None:
            ax = list(e.get_property('axis'))
            cyl[int(e.id)] = (float(r), ax[:3], ax[3:])

    def cyl_faces(r, a0, a1, tol=0.6):
        out = []
        d = _sub(a1, a0)
        L = _norm(d)
        u = [x / L for x in d]
        for k, fid in enumerate(ids):
            if typ[k] != 'Cylinder' or fid not in cyl:
                continue
            rr, p0, ax = cyl[fid]
            if abs(rr - r) > 0.05 or abs(abs(_dot(ax, u)) - 1.0) > 1e-3:
                continue
            if _line(p0, a0, a1)[0] > tol:
                continue
            t = _line(cen[k], a0, a1)[1]
            if -0.6 <= t <= 1.6:
                out.append(fid)
        return out

    def cone_faces(a0, a1):
        return [fid for k, fid in enumerate(ids) if typ[k] == 'Cone' and _line(cen[k], a0, a1)[0] < 2.0
                and -0.2 <= _line(cen[k], a0, a1)[1] <= 1.2]

    f = {}
    hub = pts['hub']
    f['HUB_HOLES'] = sum([cyl_faces(b['r_hole'], b['c0'], b['c1']) for b in hub['bolts']], [])
    n = hub['axis']
    f['HUB_FACE'] = [fid for k, fid in enumerate(ids) if typ[k] == 'Plane' and abs(abs(_dot(nrm[k], n)) - 1.0) < 1e-3
                     and abs(_dot(_sub(cen[k], hub['c_out']), n)) < 0.05]
    f['STRUT'] = sum([cyl_faces(h['r'], h['a0'], h['a1']) for h in pts['strut']['holes']], [])
    f['LBJ'] = cone_faces(pts['lbj']['boss0'], pts['lbj']['boss1'])
    f['TRE'] = cone_faces(pts['tre']['boss0'], pts['tre']['boss1'])
    for name, lug in zip(('CAL_U', 'CAL_L'), pts['cal']['lugs']):
        f[name] = cyl_faces(lug['r'], lug['c0'], lug['c1'])
    expect = dict(HUB_HOLES=4, HUB_FACE=1, STRUT=2, LBJ=1, TRE=1)
    for k, v in f.items():
        if not v or (k in expect and len(v) < expect[k]):
            raise RuntimeError('체결부 면을 못 찾음: %s -> %s' % (k, v))
    return f


def find_nodes(mpart, pts, tout=0.1):
    """체결부 절점을 좌표로 찾는다(형상이 STL 이라 CAD 면 정보가 없을 때, 그리고 기준·최적 형상을 같은 규칙으로 잡을 때).
    find_faces 가 잡는 면과 같은 해석적 표면(구멍 벽·장착면·테이퍼·러그 원통) 위의 절점. 반환 {이름: [절점 ID]}
    2차 요소의 중간 절점은 현 위에 있어 원통 면에서 반지름 안쪽으로 최대 0.5 mm 벗어난다 → 안쪽 허용차 tin 을 따로 둔다
    (구멍은 안쪽이 빈 공간이라 0.8). ext 는 구멍이 기준 구간 밖으로 이어지는 길이.
    캘리퍼 러그는 옆 원통면(주조면이라 최적 형상에서는 면 처리돼 선택이 흔들린다) 대신 양쪽 끝 평면을 잡는다 —
    find_faces(옆 원통면)와 다른 정의이므로 두 방식의 러그 강성은 서로 비교하지 않는다."""
    ids = [int(i) for i in mpart.get_node_ids()]
    xyz = [[float(v) for v in c] for c in mpart.get_node_coordinates()]

    def on_cyl(a0, a1, r0, r1=None, ext=0.3, tin=0.8):
        r1 = r0 if r1 is None else r1
        d = _sub(a1, a0)
        L = _norm(d)
        u = [x / L for x in d]
        out = []
        for k, q in enumerate(xyz):
            w = _sub(q, a0)
            t = _dot(w, u)
            if t < -ext or t > L + ext:
                continue
            rad = _norm([w[i] - t * u[i] for i in range(3)])
            tt = min(max(t / L, 0.0), 1.0)
            if -tin <= rad - (r0 + (r1 - r0) * tt) <= tout:
                out.append(ids[k])
        return out

    f = {}
    hub = pts['hub']
    n = hub['axis']
    fix = sum([on_cyl(b['c0'], b['c1'], b['r_hole'], ext=5.0) for b in hub['bolts']], [])
    for k, q in enumerate(xyz):                                  # 바깥쪽 장착면(평면): 하우징 끝면 + 볼트 보스 끝면
        w = _sub(q, hub['c_out'])
        t = _dot(w, n)
        if abs(t) > tout:
            continue
        if _norm([w[i] - t * n[i] for i in range(3)]) <= hub['housing_r'] + tout                 or min(_line(q, b['c0'], b['c1'])[0] for b in hub['bolts']) <= hub['bolts'][0]['r_boss'] + tout:
            fix.append(ids[k])
    f['HUB_FIX'] = sorted(set(fix))
    f['STRUT'] = sum([on_cyl(h['a0'], h['a1'], h['r'], ext=4.0) for h in pts['strut']['holes']], [])
    for name in ('lbj', 'tre'):
        d = pts[name]
        f[name.upper()] = on_cyl(d['boss0'], d['boss1'], d['r0'], d['r1'])
    for name, lug in zip(('CAL_U', 'CAL_L'), pts['cal']['lugs']):   # 러그는 양쪽 끝면(가공면, 캐리어·볼트 자리)
        L = _norm(_sub(lug['c1'], lug['c0']))
        out = []
        for k, q in enumerate(xyz):
            rad, t = _line(q, lug['c0'], lug['c1'])
            if rad <= lug['r'] + tout and (abs(t * L) <= tout or abs(t * L - L) <= tout):
                out.append(ids[k])
        f[name] = out
    for k, v in f.items():
        if len(v) < 6:
            raise RuntimeError('체결부 절점을 못 찾음: %s -> %d개' % (k, len(v)))
    return f


def rp_coords(pts):
    return dict(STRUT=pts['strut']['rp'], LBJ=pts['lbj']['rp'], TRE=pts['tre']['rp'],
                CAL_U=pts['cal']['lugs'][0]['rp'], CAL_L=pts['cal']['lugs'][1]['rp'])


def build(points_json, hmax, hmin, work_dir, job_name='knuckle', ncpu=8, moments=True, field=True, by_nodes=False):
    pts = json.load(open(points_json, encoding='utf-8'))
    faces = None
    if list(pmx.model.geometry.parts.get_names()):               # 형상을 가져온 경우: 여기서 메싱한다
        gpart = pmx.model.geometry.parts.first()
        faces = None if by_nodes else find_faces(gpart, pts)
        geo = pmx.create.selection_by_ids('geometry', 'geometry', 'parts', [gpart.id])
        pmx.model.mesh.setup_items.add_meshing_parameters('MP-1', geo, max_size=float(hmax), min_size=float(hmin), second_order=True)
        failed = {n: why for n, why in pmx.model.mesh.generate(gpart.name).items() if why}
        if failed:
            raise RuntimeError('메시 실패: %s' % failed)
    elif not by_nodes:                                           # 메시(.inp)를 가져온 경우: CAD 면이 없다
        raise RuntimeError("가져온 메시에는 CAD 면이 없다 — 'nodes' 로 실행할 것")
    mpart = pmx.model.parts.first()

    nodes = find_nodes(mpart, pts) if by_nodes else None

    def gsel(name):                                              # 메시 부품의 면 번호 = CAD 면 번호
        if by_nodes:
            return pmx.create.selection_by_ids('femodel', 'nodes', 'nodes', nodes[name])
        return pmx.create.selection_by_ids('femodel', 'geometry', 'surfaces', {mpart.id: faces[name]})

    pmx.model.materials.add('GJS', [pmx.create.elastic(MAT['E'], MAT['nu']), pmx.create.density(MAT['rho'])])
    pmx.model.sections.add_solid('Section-1', 'GJS', pmx.create.selection_by_ids('femodel', 'parts', 'parts', [mpart.id]))

    if by_nodes:                                                 # 고정단 = 볼트 구멍 벽 + 장착면 (절점 집합)
        pmx.model.node_sets.add('HUB_FIX', gsel('HUB_FIX'))
    else:
        hub_ids = faces['HUB_HOLES'] + faces['HUB_FACE']
        pmx.model.node_sets.add('HUB_FIX', pmx.create.selection_by_ids('femodel', 'nodes', 'surfaces', {mpart.id: hub_ids}))
    hub = pmx.create.region('NodeSetName', 'HUB_FIX')
    rps = rp_coords(pts)
    for p in POINTS:
        pmx.model.reference_points.add('RP_' + p, [float(v) for v in rps[p]])
        pmx.model.constraints.add_rigid_body('RB_' + p, 'RP_' + p, gsel(p))

    cases = [(p, d) for p in POINTS for d in 'XYZ']
    if moments:
        cases += [('STRUT', 'R' + d) for d in 'XYZ']          # 참고용: 스트럿 클램프 모멘트 강성
    for p, d in cases:
        st = pmx.model.steps.add_static('%s_%s' % (p, d))
        for nm in list(st.loads.get_names()):                    # 앞 스텝에서 넘어온 하중은 지운다
            st.loads.remove(nm)
        if 'Fix_HUB' not in st.bcs.get_names():
            st.bcs.add_fixed('Fix_HUB', hub)
        rp = pmx.create.region('ReferencePointName', 'RP_' + p)
        if d.startswith('R'):
            st.loads.add_moment('M_%s_%s' % (p, d), rp, **{'m%d' % ('XYZ'.index(d[1]) + 1): FORCE * 1000.0})
        else:
            st.loads.add_concentrated_force('F_%s_%s' % (p, d), rp, **{'f%d' % ('XYZ'.index(d) + 1): FORCE})
        for nm in list(st.history_outputs.get_names()):
            st.history_outputs.remove(nm)
        if not field:                                            # 수렴 확인·반복 실행은 .frd 를 쓰지 않는다
            for nm in list(st.field_outputs.get_names()):
                st.field_outputs.remove(nm)
        st.history_outputs.add_nodal('H_%s_%s' % (p, d), rp, ['U'])
        st.history_outputs.add_nodal('HRF_%s_%s' % (p, d), hub, ['RF'], totals_type='Only')

    if not os.path.isdir(work_dir):
        os.makedirs(work_dir)
    pmx.jobs.add(job_name, work_directory=work_dir, number_of_cpus=int(ncpu))
    info = dict(faces=faces, n_set_nodes=({k: len(v) for k, v in nodes.items()} if by_nodes else None), nodes=mpart.node_count, elements=mpart.element_count, cases=['%s_%s' % c for c in cases],
                hmax=float(hmax), hmin=float(hmin), volume_cad=pts['base']['volume'], job=job_name, work_dir=work_dir)
    json.dump(info, open(os.path.join(work_dir, job_name + '_model.json'), 'w', encoding='utf-8'), indent=1)
    return info


if len(sys.argv) >= 4:                                                 # 창 없는 실행: --scriptArgs "hmax hmin job [field] [nodes]"
    # 경로에 공백이 있으면 --scriptArgs 가 쪼개므로 경로는 넘기지 않는다: 작업 폴더는 -w, points.json 은 그 위쪽에서 찾는다
    _wd = pmx.work_directory
    _d = _wd
    while not os.path.isfile(os.path.join(_d, 'points.json')):
        _up = os.path.dirname(_d)
        if _up == _d:
            raise RuntimeError('points.json 을 작업 폴더 위쪽에서 못 찾음: ' + _wd)
        _d = _up
    _info = build(os.path.join(_d, 'points.json'), float(sys.argv[1]), float(sys.argv[2]), _wd, sys.argv[3],
                  field=('field' in sys.argv[4:]), by_nodes=('nodes' in sys.argv[4:]))
    print('MODEL', json.dumps(_info))
    _job = pmx.jobs[_info['job']]
    _status = _job.run(timeout=3600)
    print('STATUS', _status)
    if _status != 'OK':
        print(_job.get_output()[-4000:])
        raise RuntimeError('해석 실패: %s' % _status)

# -*- coding: utf-8 -*-
"""
조립된 FreeCAD 문서의 실제 형상에서 검증값을 잰다(기구학 모듈의 숫자를 그대로 믿지 않는다).

- 볼조인트: 볼(구면)과 소켓(구면 홈)의 전역 중심 좌표 차이
- 링크 길이: 양끝 상대 부품의 구면 중심 사이 거리
- 조향각·캠버: 허브 플랜지 원통면의 축 방향
- 랙-피니언: 랙 이동량과 피니언 회전각의 비, 치면 공통 부피
- 간섭: 서로 다른 강체에 속한 모든 형상 쌍의 공통 부피 / 선택 쌍의 최소 거리
"""
import math
import itertools
import numpy as np
import FreeCAD as App
import Part
import cn7_kinematics as K
import cn7_steer

DOC_NAME = 'CN7_FrontSuspension'
JOINTS = [  # (이름, 볼 객체, 볼 반경, 소켓 객체, 소켓 반경)
    ('LBJ', 'LowerBallStud_%s', 13.0, 'LowerArm_%s', 13.3),
    ('OTR', 'TieRodEndStud_%s', 11.0, 'TieRodAssy_%s', 11.3),
    ('ITR', 'TieRodAssy_%s', 12.0, 'RackBar', 12.3),
    ('SLINK_TOP', 'LinkStudTop_%s', 8.0, 'StabLinkRod_%s', 8.3),
    ('SLINK_BOT', 'LinkStudBottom_%s', 8.0, 'StabLinkRod_%s', 8.3),
]


def gshape(o):
    """객체 형상을 전역 좌표로(부모 App::Part 의 Placement 반영)"""
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement()
    return s


def sphere_centers(o, radius):
    gp = o.getGlobalPlacement()
    out = []
    for f in o.Shape.Faces:
        s = f.Surface
        if isinstance(s, Part.Sphere) and abs(s.Radius - radius) < 1e-6:
            c = gp.multVec(s.Center)
            if not any((c - q).Length < 1e-6 for q in out):
                out.append(c)
    return out


def joint_errors(doc):
    res = {}
    for jn, bo, br, so, sr in JOINTS:
        for sd in ('RH', 'LH'):
            balls = sphere_centers(doc.getObject(bo % sd if '%' in bo else bo), br)
            socks = sphere_centers(doc.getObject(so % sd if '%' in so else so), sr)
            res['%s_%s' % (jn, sd)] = min((b - s).Length for b in balls for s in socks)
    return res


def hub_axis(doc, sd):
    o = doc.getObject('Hub_' + sd)
    for f in o.Shape.Faces:
        s = f.Surface
        if isinstance(s, Part.Cylinder) and abs(s.Radius - 70.0) < 1e-6:
            a = o.getGlobalPlacement().Rotation.multVec(s.Axis)
            n = np.array([a.x, a.y, a.z])
            return n if (n[1] > 0) == (sd == 'RH') else -n
    raise RuntimeError('허브 플랜지 원통면 없음')


def measure(doc, sw_deg):
    """한 자세의 형상 기반 측정값"""
    p = cn7_steer.apply_pose(doc, sw_deg)
    doc.recompute()
    out = {'sw_deg': sw_deg, 'solver_rack_s': p['rack_s']}
    rack, pin = doc.getObject('Rack'), doc.getObject('Pinion')
    out['rack_y'] = rack.Placement.Base.y
    ax = pin.Placement.Rotation.Axis
    sgn = 1.0 if (ax.x * K.PIN_A[0] + ax.y * K.PIN_A[1] + ax.z * K.PIN_A[2]) >= 0 else -1.0
    out['pinion_deg'] = math.degrees(pin.Placement.Rotation.Angle) * sgn
    out['joint_err'] = joint_errors(doc)
    for sd in ('RH', 'LH'):
        n = hub_axis(doc, sd)
        n0 = K.HP[sd]['N']
        out['steer_' + sd] = K.steer_angle(n, sd) - K.steer_angle(n0, sd)
        out['camber_' + sd] = K.camber_angle(n)
        itr = [c for c in sphere_centers(doc.getObject('RackBar'), 12.3) if (c.y > 0) == (sd == 'RH')][0]
        otr = sphere_centers(doc.getObject('TieRodEndStud_' + sd), 11.0)[0]
        out['tierod_len_' + sd] = (itr - otr).Length
        top = sphere_centers(doc.getObject('LinkStudTop_' + sd), 8.0)[0]
        bot = sphere_centers(doc.getObject('LinkStudBottom_' + sd), 8.0)[0]
        out['slink_len_' + sd] = (top - bot).Length
    g = gshape(doc.getObject('PinionGear'))
    r = gshape(doc.getObject('RackBar'))
    out['mesh_common_mm3'] = g.common(r).Volume
    out['mesh_min_gap'] = g.distToShape(r)[0]
    return out


def bodies(doc):
    return {o.Name: [c for c in o.Group if c.TypeId == 'Part::Feature'] for o in doc.Objects if o.TypeId == 'App::Part'}


def interference(doc, min_vol=0.1):
    """다른 강체에 속한 형상 쌍 가운데 경계 상자가 겹치는 쌍의 공통 부피"""
    B = bodies(doc)
    G = {o.Name: gshape(o) for objs in B.values() for o in objs if o.ViewObject is None or o.ViewObject.Visibility}   # headless 에서도 동작
    hits, checked = [], 0
    for a, b in itertools.combinations(sorted(B), 2):
        for oa in B[a]:
            for ob in B[b]:
                if oa.Name not in G or ob.Name not in G:
                    continue
                sa, sb = G[oa.Name], G[ob.Name]
                if not sa.BoundBox.intersect(sb.BoundBox):
                    continue
                checked += 1
                v = sa.common(sb).Volume
                if v > min_vol and sa.distToShape(sb)[0] < 1e-3:      # 공통 부피 + 거리 0 일 때만 간섭(불리언 잡음 배제)
                    hits.append((oa.Name, ob.Name, round(v, 3)))
    return hits, checked


def clearance(doc, pairs):
    out = {}
    for a, b in pairs:
        d = gshape(doc.getObject(a)).distToShape(gshape(doc.getObject(b)))[0]
        out['%s ~ %s' % (a, b)] = d
    return out


def wheel_pairs(sd):
    """조향 시 타이어·휠이 다가가는 차체 쪽 부품"""
    chassis = ['LowerArm_' + sd, 'TieRodAssy_' + sd, 'StabBarTube_' + sd, 'StabLinkRod_' + sd, 'Subframe', 'RackBar']
    return [(w + '_' + sd, c) for w in ('Tire', 'Wheel') for c in chassis]


RH_PAIRS = wheel_pairs('RH') + [
    ('KnuckleCasting_RH', 'LowerArm_RH'), ('BrakeDisc_RH', 'LowerArm_RH'), ('KnuckleCasting_RH', 'TieRodAssy_RH'),
    ('TieRodAssy_RH', 'StabBarTube_RH'), ('TieRodAssy_RH', 'LowerArm_RH'), ('TieRodAssy_RH', 'Subframe'),
    ('StabBarTube_RH', 'LowerArm_RH'), ('StabBarTube_RH', 'RackBar'), ('StabLinkRod_RH', 'StrutBody_RH'),
    ('UpperSeat_RH', 'TopMountRubber_RH'), ('PistonRod_RH', 'TopMountRubber_RH'), ('StrutBody_RH', 'Tire_RH'),
    ('RackBar', 'RackHousing'), ('RackBoot_RH', 'TieRodAssy_RH'), ('RackBoot_RH', 'RackBar'), ('RackBoot_RH', 'StabBarTube_RH'),
    ('DustCover_RH', 'Spring_RH'), ('DustShield_RH', 'LowerArm_RH'), ('CaliperCarrier_RH', 'LowerArm_RH'), ('Wheel_RH', 'Caliper_RH'),
    ('Wheel_RH', 'StrutBody_RH'), ('Tire_RH', 'StabLinkRod_RH'), ('LowerArm_RH', 'Subframe'), ('RackBoot_RH', 'Subframe')]


def run_all(doc, path=None, quick=False):
    """전 조향 범위 검증. 결과 dict 를 돌려주고 path 가 있으면 JSON 으로 저장한다. quick=True 면 자세 수를 줄인다."""
    import json
    S, lock = K.SPEC, K.SW_LOCK_DEG
    res = {'freecad': '.'.join(App.Version()[:3]), 'objects': len(doc.Objects),
           'solids': sum(len(o.Shape.Solids) for o in doc.Objects if o.TypeId == 'Part::Feature')}

    # 1) 닫힘·맞물림: 37개 자세
    worst = dict(joint_err=0.0, tierod_len_dev=0.0, slink_len_dev=0.0, mesh_common=0.0, mesh_gap_min=1e9,
                 rack_pinion_dev=0.0, steer_vs_solver=0.0)
    for sw in np.linspace(-lock, lock, 5 if quick else 37):
        m = measure(doc, float(sw))
        p = K.pose(float(sw))
        worst['joint_err'] = max(worst['joint_err'], max(m['joint_err'].values()))
        for sd in ('RH', 'LH'):
            worst['tierod_len_dev'] = max(worst['tierod_len_dev'], abs(m['tierod_len_' + sd] - K.TIE_ROD_LEN))
            worst['slink_len_dev'] = max(worst['slink_len_dev'], abs(m['slink_len_' + sd] - K.SLINK_LEN))
            worst['steer_vs_solver'] = max(worst['steer_vs_solver'], abs(m['steer_' + sd] - p['side'][sd]['steer_deg']))
        worst['mesh_common'] = max(worst['mesh_common'], m['mesh_common_mm3'])
        worst['mesh_gap_min'] = min(worst['mesh_gap_min'], m['mesh_min_gap'])
        worst['rack_pinion_dev'] = max(worst['rack_pinion_dev'], abs(m['rack_y'] - K.R_PITCH * math.radians(sw)))
    res['closure_37_poses'] = worst
    res['quick'] = quick

    # 2) 공개 제원 대비(형상에서 잰 값)
    m0 = measure(doc, 0.0)
    wc = {sd: gshape(doc.getObject('Tire_' + sd)).BoundBox.Center for sd in ('RH', 'LH')}   # 직진 자세의 휠 센터(회전체라 경계 상자 중심)
    track = sum(abs(wc[sd].y) + wc[sd].z * math.tan(math.radians(-m0['camber_' + sd])) for sd in ('RH', 'LH'))
    m360, mL = measure(doc, 360.0), measure(doc, lock)
    cn7_steer.apply_pose(doc, lock)                      # 풀 록 자세의 너클 Placement 에서 실제 회전축을 읽는다
    kax = doc.getObject('Knuckle_RH').Placement.Rotation.Axis
    kax = kax if kax.z > 0 else -kax
    turn = K.turning(mL['steer_LH'], mL['steer_RH'])
    res['spec_check'] = {
        'track_front_mm': [round(track, 3), S['track_front']],
        'camber_deg': [round(m0['camber_RH'], 4), S['camber_deg']],
        'toe_in_total_deg': [round(K.steer_angle(hub_axis_at(doc, 0.0, 'RH'), 'RH') - K.steer_angle(hub_axis_at(doc, 0.0, 'LH'), 'LH'), 4),
                             S['toe_in_total_deg']],
        'caster_deg': [round(math.degrees(math.atan2(kax.x, kax.z)), 4), S['caster_deg']],
        'kingpin_deg': [round(math.degrees(math.atan2(-kax.y, kax.z)), 4), S['kpi_deg']],
        'rack_stroke_mm': [round(2 * mL['rack_y'], 3), S['rack_stroke']],
        'inner_deg': [round(mL['steer_LH'], 3), S['inner_deg']],
        'outer_deg': [round(mL['steer_RH'], 3), S['outer_deg']],
        'turns_lock_to_lock': [round(2 * lock / 360.0, 3), S['turns_lock_to_lock']],
        'overall_ratio_360': [round(360.0 / ((m360['steer_LH'] + m360['steer_RH']) / 2), 3), S['overall_ratio_360']],
        'min_turning_radius_mm': [round(turn['r_curb'], 1), S['min_turning_radius']],
    }
    res['turning'] = {k: round(v, 2) for k, v in turn.items()}
    res['at_lock'] = {k: round(v, 4) for k, v in mL.items() if isinstance(v, float)}

    # 3) 간섭·간극: 9개 자세
    poses = [float(x) for x in np.linspace(-lock, lock, 3 if quick else 9)]
    inter, clr = {}, {}
    for sw in poses:
        cn7_steer.apply_pose(doc, sw)
        hits, n = interference(doc)
        inter['%.1f' % sw] = {'pairs_checked': n, 'hits': hits}
        for k_, v_ in clearance(doc, RH_PAIRS).items():
            if k_ not in clr or v_ < clr[k_][0]:
                clr[k_] = [round(v_, 2), round(sw, 1)]
    res['interference_9_poses'] = inter
    res['min_clearance_mm_and_sw_deg'] = clr

    # 4) 볼조인트 꺾임각 최대값
    sw_max = {}
    for sw in np.linspace(-lock, lock, 73):
        for sd in ('RH', 'LH'):
            for k_, v_ in K.pose(float(sw))['side'][sd]['swing'].items():
                sw_max[k_] = max(sw_max.get(k_, 0.0), v_)
    res['ball_joint_swing_max_deg'] = {k: round(v, 2) for k, v in sw_max.items()}
    res['universal_joint_angle_deg'] = {'upper': round(K.UJ_ANGLE_UPPER, 2), 'lower': round(K.UJ_ANGLE_LOWER, 2)}
    cn7_steer.apply_pose(doc, 0.0)
    if path:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
    return res


def hub_axis_at(doc, sw, sd):
    cn7_steer.apply_pose(doc, sw)
    return hub_axis(doc, sd)

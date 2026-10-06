# -*- coding: utf-8 -*-
"""
추정 하드포인트의 설계 근거 점검 (FreeCAD 번들 Python 으로 단독 실행: numpy + scipy)

1) 타이로드 엔드(OTR) 위치: 공개 제원(랙 스트로크 +-77 mm 에서 내륜 39.7 / 외륜 32.7 도)을 만족하는
   (x, y) 를 역산해 cn7_kinematics.EST['otr'] 에 고정한 값과 비교한다.
2) 범프 스티어·캠버 변화: 조향 0 에서 로어암을 돌려 휠을 상하로 움직일 때의 토·캠버 변화
   (맥퍼슨 일반 기구학: 댐퍼 축이 상부 마운트를 지나고 타이로드 길이 일정).
   FreeCAD 모델은 조향만 구동하므로 이 계산은 랙 내측 조인트 위치 선정의 타당성 확인용이다.
3) 프런트 뷰 순간 중심과 롤 센터 높이, 스크럽 반경, 캐스터 트레일.
"""
import json
import numpy as np
from math import radians, degrees, tan
from scipy.optimize import fsolve
import cn7_kinematics as K

H = K.HP_RH
S, E = K.SPEC, K.EST


def lock_angles(otr):
    """랙 끝에서 우륜 조향각 크기 (내륜, 외륜)"""
    L = np.linalg.norm(otr - H['ITR'])
    out = []
    for s in (-K.S_MAX, K.S_MAX):                    # 우륜: 랙 -77 = 우회전(내륜), +77 = 좌회전(외륜)
        th = K.solve_rotation(H['LBJ'], H['K'], otr, H['ITR'] + np.array([0, s, 0]), L)
        n = K.rodrigues(H['K'], th) @ H['N']
        out.append(abs(K.steer_angle(n, 'RH') - K.steer_angle(H['N'], 'RH')))
    return out


def solve_otr():
    z = H['OTR'][2]
    res = lambda v: np.array(lock_angles(np.array([v[0], v[1], z]))) - [S['inner_deg'], S['outer_deg']]
    return np.append(fsolve(res, H['OTR'][:2], xtol=1e-12), z)


def rotvec(v):
    a = np.linalg.norm(v)
    return np.eye(3) if a < 1e-14 else K.rodrigues(v / a, a)


def bump(alpha):
    """로어암을 alpha [rad] 돌렸을 때 우륜의 (휠 센터 상하 변위, 토인 변화, 캠버)"""
    ka = K.unit(H['LCA_G'] - H['LCA_A'])
    B = H['LCA_A'] + K.rodrigues(ka, alpha) @ (H['LBJ'] - H['LCA_A'])

    def res(v):
        R = rotvec(v)
        d = R @ H['DD']
        e1 = K.unit(np.cross(d, K.EX))
        e2 = np.cross(d, e1)
        w = H['TOP'] - (B + R @ (H['TOP'] - H['LBJ']))        # 댐퍼 축이 상부 마운트를 지나야 한다
        p = B + R @ (H['OTR'] - H['LBJ'])
        return [w @ e1, w @ e2, np.linalg.norm(p - H['ITR']) - K.TIE_ROD_LEN]

    R = rotvec(fsolve(res, np.zeros(3), xtol=1e-13))
    n = R @ H['N']
    wc = B + R @ (H['WC'] - H['LBJ'])
    toe_in = K.steer_angle(n, 'RH') - K.steer_angle(H['N'], 'RH')   # 우륜은 좌회전(+) 방향이 토인
    return wc[2] - H['WC'][2], toe_in, K.camber_angle(n)


def roll_center():
    """프런트 뷰(Y-Z): 로어암 선과 '상부 마운트를 지나 댐퍼 축에 수직인 선'의 교점 = 순간 중심"""
    my = tan(radians(E['damper_incl_deg']))                    # 수직선의 기울기 dZ/dY
    ml = (H['LBJ'][2] - H['LCA_A'][2]) / (H['LBJ'][1] - H['LCA_A'][1])
    y = (H['LCA_A'][2] - ml * H['LCA_A'][1] - H['TOP'][2] + my * H['TOP'][1]) / (my - ml)
    z = H['TOP'][2] + my * (y - H['TOP'][1])
    cp = H['CP']
    return dict(ic_y=y, ic_z=z, roll_center_height=cp[2] + (z - cp[2]) * (0 - cp[1]) / (y - cp[1]))


if __name__ == '__main__':
    out = {}
    otr = solve_otr()
    out['otr_solved'] = otr.round(3).tolist()
    out['otr_frozen'] = H['OTR'].tolist()
    out['lock_angles_frozen_inner_outer'] = [round(a, 3) for a in lock_angles(H['OTR'])]
    out['bump_curve_travel_toe_in_camber'] = [[round(x, 3) for x in bump(radians(a))] for a in (-8, -4, -2, 0, 2, 4, 8)]
    out['roll_center'] = {k: round(v, 1) for k, v in roll_center().items()}
    out['scrub_radius'] = S['track_front'] / 2 - H['KP_GROUND'][1]
    out['mechanical_trail'] = -H['KP_GROUND'][0]
    kp_wc = H['LBJ'] + H['K'] * (H['WC'][2] - H['LBJ'][2]) / H['K'][2]
    out['kingpin_offset_at_wheel_center'] = round(float(H['WC'][1] - kp_wc[1]), 2)
    out['lca_front_view_length'] = round(float(H['LBJ'][1] - H['LCA_A'][1]), 2)
    print(json.dumps(out, ensure_ascii=False, indent=1))

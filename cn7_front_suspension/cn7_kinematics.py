# -*- coding: utf-8 -*-
"""
현대 아반떼(CN7) 전륜 서스펜션·조향 기구학 (FreeCAD 비의존, numpy만 사용)

좌표계(차량 설계 좌표): X = 차량 후방(+), Y = 차량 우측(+), Z = 상방(+)
원점: 전륜 차축 중심선의 차량 중앙, 지면.  단위 mm / deg.
RH = 우측(Y>0), LH = 좌측(운전석, Y<0).  LH 하드포인트는 RH의 Y 대칭.

조향 입력: 스티어링 휠 각 sw_deg (운전자 기준 반시계 = 좌회전 = +).
가정: 스트럿 길이(스프링 하중) 일정 -> 너클·스트럿은 킹핀축(로어 볼조인트-스트럿 상부 마운트)
      둘레로만 회전하고 로어암은 정지한다. 랙-피니언 이후는 강체 링크.
"""
import numpy as np
from math import radians, degrees, tan, sin, cos, atan, atan2, acos, asin, hypot, pi

# ------------------------------------------------------------------ 공개 제원
SPEC = dict(
    wheelbase=2720.0,            # 축거 (현대 제원)
    track_front=1579.0,          # 전륜 윤거, 17인치 (현대 제원)
    tire=(225, 45, 17),          # 225/45R17 (정비 매뉴얼)
    rim_width_in=7.0,            # 7.0J x 17 (정비 매뉴얼)
    pcd=114.3, lug_count=5, center_bore=67.1,
    camber_deg=-0.5,             # 캠버(내수) -0.5 +-0.5
    caster_deg=4.55,             # 캐스터 4.55 +-0.5
    kpi_deg=14.5,                # 킹핀 경사각 14.5 +-0.5
    toe_in_total_deg=0.1,        # 토인 합계 0.1 +-0.2
    rack_stroke=154.0,           # 랙 스트로크 154 +-1
    inner_deg=39.7,              # 최대 조향각 내륜 39.7 (+0.5/-1.5)
    outer_deg=32.7,              # 최대 조향각 외륜 32.7
    turns_lock_to_lock=2.48,     # 록투록 회전수 (현대 북미 제원)
    overall_ratio_360=12.9,      # Overall ratio (360 degrees)
    min_turning_radius=5401.0,   # 17.72 ft
    steering_wheel_dia=370.0,    # 14.57 in
    stab_bar_od=22.2, stab_bar_t=3.6,
    front_disc_dia=280.0,        # 11.0 in ventilated
)

# ------------------------------------------------------------------ 추정 설계값(공개 자료 없음)
EST = dict(
    slr=300.0,                   # 타이어 정하중 반경
    scrub_radius=-10.0,          # 스크럽 반경(음수 = 킹핀축 접지점이 타이어 중심보다 바깥)
    caster_offset_wc=0.0,        # 휠 센터 높이에서 킹핀축의 전후 오프셋
    lbj_z=175.0,                 # 로어 볼조인트 높이
    top_z=900.0,                 # 스트럿 상부 마운트 높이
    damper_incl_deg=10.5,        # 댐퍼 축 정면 경사(킹핀 14.5도보다 세움 -> 타이어 간극)
    wheel_et=53.0,               # 휠 옵셋(15/16/17인치 윤거 차이와 정합하는 값)
    rack_x=150.0, rack_z=236.0,  # 랙 축 위치(차축 뒤, 서브프레임 위). 높이는 범프 시 약한 토아웃이 되도록 선정
    itr_y=352.0,                 # 랙 내측 볼조인트(이너 타이로드) 횡위치. 범프 스티어 곡률이 최소인 길이
    otr=(131.1, 720.5, 227.0),   # 타이로드 엔드 볼 중심: 내륜 39.7/외륜 32.7 역산(cn7_design_check.py)
    lca_a=(-20.0, 390.0, 192.0),  # 로어암 A 부시(전방)
    lca_g=(305.0, 400.0, 192.0),  # 로어암 G 부시(후방)
    pinion_y=-195.0, pinion_tilt_deg=40.0, pinion_teeth=10, rack_pitch_offset=8.5,
    sw_center=(1000.0, -365.0, 940.0), column_angle_deg=23.0, column_len=430.0, pinion_shaft_len=125.0,
    stab_axis=(235.0, 232.0),    # 스태빌라이저 바 중앙부 (X, Z)
    stab_end=(45.0, 580.0, 290.0),        # 링크 하단 볼 중심
    stab_strut_t=367.0, stab_strut_local=(28.0, -44.0),  # 링크 상단 볼: 스트럿 축 스테이션, (후방, 외측) 오프셋. 조향 시 바 비틀림이 최소인 위치
)

Z = np.array([0.0, 0.0, 1.0])
EX = np.array([1.0, 0.0, 0.0])
EY = np.array([0.0, 1.0, 0.0])


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def mirror(p):
    return np.asarray(p, float) * np.array([1.0, -1.0, 1.0])


def rodrigues(k, ang):
    k = unit(k)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + sin(ang) * K + (1 - cos(ang)) * (K @ K)


def T_rot(c, k, ang):
    """점 c 를 지나는 축 k 둘레 회전의 4x4 변환"""
    R = rodrigues(k, ang)
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = np.asarray(c) - R @ np.asarray(c)
    return T


def T_trans(d):
    T = np.eye(4)
    T[:3, 3] = d
    return T


def T_two_point(a0, b0, a1, b1):
    """선분 a0-b0 를 a1-b1 로 옮기는 최소 회전 변환(축 둘레 자전은 0)"""
    d0, d1 = unit(b0 - a0), unit(b1 - a1)
    ax = np.cross(d0, d1)
    sn = np.linalg.norm(ax)
    R = np.eye(3) if sn < 1e-12 else rodrigues(ax / sn, atan2(sn, d0 @ d1))
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = a1 - R @ a0
    return T


def apply(T, p):
    return T[:3, :3] @ np.asarray(p, float) + T[:3, 3]


def twist_about(a, e0, e1):
    """축 a 둘레로 e0 를 e1 쪽으로 돌린 각[rad] (두 벡터를 a 의 수직면에 투영해서 잰다)"""
    p0, p1 = e0 - (e0 @ a) * a, e1 - (e1 @ a) * a
    return atan2(np.cross(p0, p1) @ a, p0 @ p1)


def angle_between(a, b):
    return degrees(acos(max(-1.0, min(1.0, unit(a) @ unit(b)))))


def solve_rotation(c, k, p0, target, L, prefer=0.0):
    """축(c, k) 둘레로 점 p0 를 돌려 |p(th) - target| = L 이 되는 th [rad] (닫힌 해, prefer 에 가까운 근)"""
    k = unit(k)
    p = p0 - c
    r = target - c
    kp, kr = k @ p, k @ r
    a = r @ p - kr * kp
    b = r @ np.cross(k, p)
    cc = (p @ p + r @ r - L * L) / 2 - kr * kp
    rho = hypot(a, b)
    if abs(cc) > rho:
        raise ValueError('기구가 닫히지 않음(링크 길이 초과)')
    base, d = atan2(b, a), acos(cc / rho)
    cands = [(x + pi) % (2 * pi) - pi for x in (base + d, base - d)]
    return min(cands, key=lambda x: abs(x - prefer))


# ------------------------------------------------------------------ 하드포인트 (RH)
def _hardpoints():
    S, E = SPEC, EST
    cas, kpi, cam = radians(S['caster_deg']), radians(S['kpi_deg']), radians(-S['camber_deg'])
    toe = radians(S['toe_in_total_deg'] / 2)
    half = S['track_front'] / 2
    yg = half - E['scrub_radius']                       # 킹핀축 접지점 Y
    xg = E['caster_offset_wc'] - E['slr'] * tan(cas)    # 킹핀축 접지점 X (음수 = 타이어 접지 중심 앞)

    def kp(z):
        return np.array([xg + z * tan(cas), yg - z * tan(kpi), z])

    hp = {}
    hp['CP'] = np.array([0.0, half, 0.0])                                   # 타이어 접지 중심
    hp['WC'] = np.array([0.0, half - E['slr'] * tan(cam), E['slr']])        # 휠 센터
    hp['N'] = rodrigues(Z, toe) @ rodrigues(EX, cam) @ EY                   # 휠 회전축(바깥 방향)
    hp['KP_GROUND'] = kp(0.0)
    hp['LBJ'] = kp(E['lbj_z'])                                              # 로어 볼조인트
    hp['TOP'] = kp(E['top_z'])                                              # 스트럿 상부 마운트 중심
    hp['K'] = unit(hp['TOP'] - hp['LBJ'])                                   # 킹핀축(위 방향)
    hp['DD'] = unit(np.array([-tan(cas), tan(radians(E['damper_incl_deg'])), -1.0]))  # 댐퍼 축(아래 방향)
    hp['LCA_A'] = np.array(E['lca_a'])
    hp['LCA_G'] = np.array(E['lca_g'])
    hp['ITR'] = np.array([E['rack_x'], E['itr_y'], E['rack_z']])
    hp['OTR'] = np.array(E['otr'])
    # 스트럿 로컬 좌표(x=후방, y=외측, z=축 상방)
    ez = -hp['DD']
    ex = unit(EX - (EX @ ez) * ez)
    ey = np.cross(ez, ex)
    hp['STRUT_EX'], hp['STRUT_EY'], hp['STRUT_EZ'] = ex, ey, ez
    o = hp['TOP'] + hp['DD'] * E['stab_strut_t']
    hp['SLINK_TOP'] = o + ex * E['stab_strut_local'][0] + ey * E['stab_strut_local'][1]   # 스태빌라이저 링크 상단 볼
    hp['SLINK_BOT'] = np.array(E['stab_end'])                                            # 링크 하단 볼(바 끝)
    return hp


_DIRS = ('N', 'K', 'DD', 'STRUT_EX', 'STRUT_EY', 'STRUT_EZ')
HP_RH = _hardpoints()
HP_LH = {k: mirror(v) for k, v in HP_RH.items()}
HP = {'RH': HP_RH, 'LH': HP_LH}
TIE_ROD_LEN = float(np.linalg.norm(HP_RH['OTR'] - HP_RH['ITR']))
SLINK_LEN = float(np.linalg.norm(HP_RH['SLINK_TOP'] - HP_RH['SLINK_BOT']))
STAB_C = np.array([EST['stab_axis'][0], 0.0, EST['stab_axis'][1]])       # 스태빌라이저 바 회전축 위의 점(축 = Y)

# ------------------------------------------------------------------ 랙-피니언, 컬럼
C_FACTOR = SPEC['rack_stroke'] / SPEC['turns_lock_to_lock']              # 랙 이동량 mm/rev = 62.097
R_PITCH = C_FACTOR / (2 * pi)                                            # 피니언 피치 반경 9.883
MODULE = 2 * R_PITCH / EST['pinion_teeth']
RACK_PITCH = pi * MODULE
S_MAX = SPEC['rack_stroke'] / 2
SW_LOCK_DEG = SPEC['turns_lock_to_lock'] * 180.0                         # +-446.4

_b = radians(EST['pinion_tilt_deg'])
PIN_A = np.array([sin(_b), 0.0, cos(_b)])                                # 피니언 축(위·뒤, 운전자 쪽)
PIN_G = np.array([-cos(_b), 0.0, sin(_b)])                               # 랙 축 -> 피니언 축 방향
RACK_O = np.array([EST['rack_x'], EST['pinion_y'], EST['rack_z']])       # 맞물림 단면의 랙 축 점
PIN_O = RACK_O + PIN_G * (EST['rack_pitch_offset'] + R_PITCH)            # 피니언 중심(맞물림 단면)
J2 = PIN_O + PIN_A * EST['pinion_shaft_len']                             # 하부 유니버설 조인트
_c = radians(EST['column_angle_deg'])
COL_UP = np.array([cos(_c), 0.0, sin(_c)])                               # 컬럼 축(스티어링 휠 쪽)
SW_C = np.array(EST['sw_center'])
J1 = SW_C - COL_UP * EST['column_len']                                   # 상부 유니버설 조인트
ISH_UP = unit(J1 - J2)                                                   # 중간축 방향
UJ_ANGLE_UPPER = degrees(acos(ISH_UP @ COL_UP))
UJ_ANGLE_LOWER = degrees(acos(ISH_UP @ PIN_A))

BODIES = ['Rack', 'Pinion', 'IShaft', 'Column', 'Knuckle_RH', 'Knuckle_LH', 'TieRod_RH', 'TieRod_LH',
          'StabBar_RH', 'StabBar_LH', 'StabLink_RH', 'StabLink_LH', 'Boot_RH', 'Boot_LH']

# 랙 부트(주름관): 하우징 끝에 고정, 반대쪽은 이너 타이로드와 함께 움직인다 -> 길이가 랙 변위만큼 변한다
RACK_HALF = EST['itr_y'] - 22.0                                          # 랙 바 끝(이너 타이로드 소켓 시작)
HOUSING_HALF = RACK_HALF - S_MAX - 31.0                                  # 하우징 끝(풀 록에서 소켓과 스토퍼 사이 21 mm)
BOOT_L0 = RACK_HALF + 34.0 + 10.0 - HOUSING_HALF                         # 직진 자세의 부트 길이(작은 칼라는 소켓 바로 밖)


def T_boot(side, s):
    """부트의 비강체(축 방향 신축) 변환: 하우징 끝을 고정점으로 Y 방향 스케일"""
    sgn = 1.0 if side == 'RH' else -1.0
    L = BOOT_L0 + sgn * s
    e = np.array([EST['rack_x'], sgn * HOUSING_HALF, EST['rack_z']])
    T = np.eye(4)
    T[1, 1] = L / BOOT_L0
    T[:3, 3] = e - T[:3, :3] @ e
    return T, L


def steer_angle(n, side):
    """휠 회전축 n(바깥 방향)으로부터 조향각[deg] (좌회전 +)"""
    f = np.cross(Z, n) * (1.0 if side == 'RH' else -1.0)     # 휠 진행(전방) 방향
    return degrees(atan2(-f[1], -f[0]))


def camber_angle(n):
    return -degrees(asin(n[2]))


def pose(sw_deg):
    """스티어링 휠 각 -> 각 강체의 4x4 변환(설계 자세 기준, 전역 좌표)과 주요 결과"""
    phi = radians(sw_deg)
    s = R_PITCH * phi                                        # 랙 변위(+Y = 우측): 후방 조향이므로 좌회전
    if abs(s) > S_MAX + 1e-6:
        raise ValueError('랙 스트로크 초과: s=%.2f mm' % s)
    out = {'sw_deg': sw_deg, 'rack_s': s, 'T': {}, 'side': {}}
    T = out['T']
    T['Rack'] = T_trans([0, s, 0])
    T['Pinion'] = T_rot(PIN_O, PIN_A, phi)
    T['IShaft'] = T_rot(J2, ISH_UP, phi)                     # 유니버설 조인트 2개의 부등속성은 무시(1:1)
    T['Column'] = T_rot(J1, COL_UP, phi)
    for side in ('RH', 'LH'):
        hp = HP[side]
        itr = hp['ITR'] + np.array([0, s, 0])
        th = solve_rotation(hp['LBJ'], hp['K'], hp['OTR'], itr, TIE_ROD_LEN)
        Tk = T_rot(hp['LBJ'], hp['K'], th)
        otr = apply(Tk, hp['OTR'])
        n = Tk[:3, :3] @ hp['N']
        top = apply(Tk, hp['SLINK_TOP'])
        psi = solve_rotation(STAB_C, EY, hp['SLINK_BOT'], top, SLINK_LEN)
        Tb = T_rot(STAB_C, EY, psi)
        bot = apply(Tb, hp['SLINK_BOT'])
        T['Knuckle_' + side] = Tk
        T['TieRod_' + side] = T_two_point(hp['ITR'], hp['OTR'], itr, otr)
        T['StabBar_' + side] = Tb
        # 링크는 양끝이 볼조인트라 자기 축 둘레로 자유롭게 돈다 -> 상·하 스터드의 꺾임이 같아지도록 반씩 나눈다
        Ttp = T_two_point(hp['SLINK_BOT'], hp['SLINK_TOP'], bot, top)
        la = unit(hp['SLINK_TOP'] - hp['SLINK_BOT'])
        e_t1, e_b1 = Tk[:3, :3] @ hp['STRUT_EY'], Tb[:3, :3] @ EY
        spin = (twist_about(la, hp['STRUT_EY'], Ttp[:3, :3].T @ e_t1) + twist_about(la, EY, Ttp[:3, :3].T @ e_b1)) / 2
        Tl = Ttp @ T_rot(hp['SLINK_BOT'], la, spin)
        T['StabLink_' + side] = Tl
        T['Boot_' + side], boot_len = T_boot(side, s)
        Tt = T['TieRod_' + side]
        swing = dict(                                    # 볼조인트 꺾임각(스터드 축과 소켓 축 사이) [deg]
            otr=angle_between(Tk[:3, :3] @ Z, Tt[:3, :3] @ Z),
            itr=angle_between(otr - itr, EY * (1 if side == 'RH' else -1)),
            slink_top=angle_between(e_t1, Tl[:3, :3] @ hp['STRUT_EY']),
            slink_bot=angle_between(e_b1, Tl[:3, :3] @ EY))
        out['side'][side] = dict(
            theta_deg=degrees(th), steer_deg=steer_angle(n, side) - steer_angle(hp['N'], side),
            camber_deg=camber_angle(n), stab_deg=degrees(psi), itr=itr, otr=otr, n=n,
            wc=apply(Tk, hp['WC']), cp_dz=apply(Tk, hp['CP'])[2], slink_top=top, slink_bot=bot, swing=swing, boot_len=boot_len)
    return out


def summary(sw_deg):
    p = pose(sw_deg)
    L, R = p['side']['LH']['steer_deg'], p['side']['RH']['steer_deg']
    return dict(sw_deg=sw_deg, rack_s=p['rack_s'], steer_LH=L, steer_RH=R, mean=(L + R) / 2,
                camber_LH=p['side']['LH']['camber_deg'], camber_RH=p['side']['RH']['camber_deg'],
                cp_dz_LH=p['side']['LH']['cp_dz'], cp_dz_RH=p['side']['RH']['cp_dz'],
                stab_LH=p['side']['LH']['stab_deg'], stab_RH=p['side']['RH']['stab_deg'])


def turning(inner_deg, outer_deg):
    """최소 회전 반경 추정. 회전 중심: 후축 연장선 위, 내·외륜 cot 평균(애커만 오차를 양분)."""
    L, t = SPEC['wheelbase'], SPEC['track_front']
    ci, co = 1 / tan(radians(inner_deg)), 1 / tan(radians(outer_deg))
    rc = L * (ci + co) / 2                                   # 차량 중심선 ~ 회전 중심
    r_wheel = hypot(rc + t / 2, L)                           # 외측 전륜 타이어 중심 궤적
    ideal_inner = degrees(atan(1 / (co - t / L)))            # 외륜각 기준 100% 애커만 내륜각
    return dict(r_center=rc, r_outer_wheel=r_wheel, r_curb=r_wheel + SPEC['tire'][0] / 2,
                r_simple=L / sin(radians(outer_deg)),
                ackermann_pct=100 * (inner_deg - outer_deg) / (ideal_inner - outer_deg))


if __name__ == '__main__':
    np.set_printoptions(precision=3, suppress=True)
    print('C-factor %.3f mm/rev, r_pitch %.4f, module %.4f, rack pitch %.4f' % (C_FACTOR, R_PITCH, MODULE, RACK_PITCH))
    print('tie rod L %.3f, stab link L %.3f, UJ angles upper %.2f lower %.2f'
          % (TIE_ROD_LEN, SLINK_LEN, UJ_ANGLE_UPPER, UJ_ANGLE_LOWER))
    for key in ('CP', 'WC', 'N', 'KP_GROUND', 'LBJ', 'TOP', 'K', 'DD', 'ITR', 'OTR', 'SLINK_TOP', 'SLINK_BOT'):
        print('%-10s' % key, HP_RH[key])
    print('PIN_O', PIN_O, 'J2', J2, 'J1', J1, 'SW', SW_C)
    for sw in (0, 10, 90, 180, 360, SW_LOCK_DEG, -SW_LOCK_DEG):
        print({k: round(float(v), 3) for k, v in summary(sw).items()})
    full = summary(SW_LOCK_DEG)
    print({k: round(v, 2) for k, v in turning(full['steer_LH'], full['steer_RH']).items()})
    print('ratio@360 %.3f' % (360 / summary(360)['mean']), ' on-center %.3f' % (10 / summary(10)['mean']),
          ' at lock %.3f' % (SW_LOCK_DEG / full['mean']))

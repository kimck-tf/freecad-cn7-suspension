# -*- coding: utf-8 -*-
"""
HTML 보고서 생성 (FreeCAD 번들 Python 으로 단독 실행)

입력: shots/*.png|gif, verification.json, cn7_kinematics / cn7_design_check 계산값,
      cn7_export_mesh 가 쓴 meshes.json + meshes.bin (3D 뷰어)
출력: CN7_report.html (이미지·메시를 모두 내장한 단일 파일)

사용: python cn7_report.py <meshes 폴더>
"""
import base64
import io
import json
import math
import os
import sys
from datetime import date

import numpy as np
from PIL import Image

import cn7_kinematics as K
import cn7_design_check as D

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, 'shots')
OUT = os.path.join(HERE, 'CN7_report.html')


# ---------------------------------------------------------------- 자료
def b64_image(path, max_w=None):
    """PNG 과 JPEG(q84) 중 작은 쪽을 data URI 로"""
    im = Image.open(path).convert('RGB')
    if max_w and im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    out = []
    for fmt, mime, kw in (('PNG', 'image/png', dict(optimize=True)), ('JPEG', 'image/jpeg', dict(quality=84, optimize=True))):
        buf = io.BytesIO()
        im.save(buf, fmt, **kw)
        out.append((buf.tell(), mime, buf.getvalue()))
    _, mime, data = min(out, key=lambda x: x[0])
    return 'data:%s;base64,%s' % (mime, base64.b64encode(data).decode('ascii'))


def b64_gif_resized(path, width, step=1):
    im = Image.open(path)
    frames, durs = [], []
    for i in range(0, im.n_frames, step):
        im.seek(i)
        fr = im.convert('RGB')
        fr = fr.resize((width, round(fr.height * width / fr.width)), Image.LANCZOS)
        frames.append(fr.quantize(colors=96, method=Image.MEDIANCUT, dither=Image.NONE))
        durs.append(im.info.get('duration', 90) * step)
    buf = io.BytesIO()
    frames[0].save(buf, 'GIF', save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
    return 'data:image/gif;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def curves():
    sw = np.linspace(-K.SW_LOCK_DEG, K.SW_LOCK_DEG, 125)
    L, t = K.SPEC['wheelbase'], K.SPEC['track_front']
    rows = []
    for s in sw:
        p = K.summary(float(s))
        lh, rh = p['steer_LH'], p['steer_RH']
        outer = rh if s >= 0 else lh                      # 좌회전이면 우륜이 외륜
        ideal = None
        if abs(outer) > 1e-6:
            co = 1 / math.tan(math.radians(abs(outer)))
            ideal = math.degrees(math.atan(1 / (co - t / L))) * (1 if s >= 0 else -1)
        rows.append(dict(sw=float(s), lh=lh, rh=rh, mean=p['mean'], ideal_inner=ideal, cam_lh=p['camber_LH'],
                         cam_rh=p['camber_RH'], rack=p['rack_s'], stab_lh=p['stab_LH'], stab_rh=p['stab_RH'],
                         ratio=(s / p['mean']) if abs(p['mean']) > 1e-9 else None))
    return rows


def bump_rows():
    out = []
    for a in np.linspace(-8, 8, 17):
        tr, toe, cam = D.bump(math.radians(a))
        out.append(dict(travel=tr, toe=toe, camber=cam))
    return out


# ---------------------------------------------------------------- SVG 차트
CW, CH = 640, 360
PAD = dict(l=56, r=20, t=18, b=42)


def _scale(lo, hi, a, b):
    return lambda v: a + (v - lo) / (hi - lo) * (b - a)


def _ticks(lo, hi, step):
    v = math.ceil(lo / step) * step
    out = []
    while v <= hi + 1e-9:
        out.append(round(v, 6))
        v += step
    return out


def line_chart(cid, series, xlim, ylim, xstep, ystep, xlabel, ylabel, fmt_y='%.1f', fmt_x='%.0f', notes=()):
    """series: [{name, x, y, cls, dash}]  -> (svg, 테이블 데이터)"""
    sx, sy = _scale(xlim[0], xlim[1], PAD['l'], CW - PAD['r']), _scale(ylim[0], ylim[1], CH - PAD['b'], PAD['t'])
    g = ['<svg class="chart" viewBox="0 0 %d %d" role="img" data-chart="%s">' % (CW, CH, cid)]
    for v in _ticks(*ylim, ystep):
        y = sy(v)
        g.append('<line class="grid" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (PAD['l'], CW - PAD['r'], y, y))
        g.append('<text class="tick" x="%d" y="%.1f" text-anchor="end" dominant-baseline="middle">%s</text>' % (PAD['l'] - 8, y, fmt_y % v))
    for v in _ticks(*xlim, xstep):
        x = sx(v)
        g.append('<line class="grid" y1="%d" y2="%d" x1="%.1f" x2="%.1f"/>' % (PAD['t'], CH - PAD['b'], x, x))
        g.append('<text class="tick" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (x, CH - PAD['b'] + 18, fmt_x % v))
    if ylim[0] < 0 < ylim[1]:
        g.append('<line class="axis" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (PAD['l'], CW - PAD['r'], sy(0), sy(0)))
    if xlim[0] < 0 < xlim[1]:
        g.append('<line class="axis" y1="%d" y2="%d" x1="%.1f" x2="%.1f"/>' % (PAD['t'], CH - PAD['b'], sx(0), sx(0)))
    g.append('<text class="label" x="%.1f" y="%d" text-anchor="middle">%s</text>' % ((PAD['l'] + CW - PAD['r']) / 2, CH - 6, xlabel))
    g.append('<text class="label" transform="translate(14 %.1f) rotate(-90)" text-anchor="middle">%s</text>' % ((PAD['t'] + CH - PAD['b']) / 2, ylabel))
    for s in series:
        pts = ' '.join('%.1f,%.1f' % (sx(x), sy(y)) for x, y in zip(s['x'], s['y']) if y is not None)
        g.append('<polyline class="line %s" points="%s"%s/>' % (s['cls'], pts, ' stroke-dasharray="6 5"' if s.get('dash') else ''))
        xe, ye = [(x, y) for x, y in zip(s['x'], s['y']) if y is not None][-1]
        g.append('<text class="series-label" x="%.1f" y="%.1f" text-anchor="end">%s</text>' % (sx(xe) - 4, sy(ye) - 7, s['name']))
    for nx, ny, text in notes:
        g.append('<text class="note" x="%.1f" y="%.1f">%s</text>' % (sx(nx), sy(ny), text))
    g.append('<g class="hover" hidden><line class="cross" y1="%d" y2="%d"/>%s</g>' % (
        PAD['t'], CH - PAD['b'], ''.join('<circle class="dot %s" r="4"/>' % s['cls'] for s in series)))
    g.append('</svg>')
    data = dict(x=list(map(float, series[0]['x'])), xlabel=xlabel, fmt=fmt_y,
                series=[dict(name=s['name'], cls=s['cls'], y=[None if v is None else float(v) for v in s['y']]) for s in series],
                sx=[xlim[0], xlim[1], PAD['l'], CW - PAD['r']], sy=[ylim[0], ylim[1], CH - PAD['b'], PAD['t']])
    return '\n'.join(g), data


def bar_chart(items, unit='mm'):
    """items: [(label, value, pose)] 수평 막대"""
    n = len(items)
    rowh, top, left, right = 22, 10, 230, 60
    h = top * 2 + n * rowh
    vmax = max(v for _, v, _ in items) * 1.08
    sx = _scale(0, vmax, left, CW - right)
    g = ['<svg class="chart bars" viewBox="0 0 %d %d" role="img">' % (CW, h)]
    for v in _ticks(0, vmax, 10 if vmax <= 80 else 50):
        g.append('<line class="grid" x1="%.1f" x2="%.1f" y1="%d" y2="%d"/>' % (sx(v), sx(v), top, h - top))
        g.append('<text class="tick" x="%.1f" y="%d" text-anchor="middle">%g</text>' % (sx(v), h - 2, v))
    for i, (lab, v, pose) in enumerate(items):
        y = top + i * rowh
        g.append('<text class="tick" x="%d" y="%.1f" text-anchor="end" dominant-baseline="middle">%s</text>' % (left - 8, y + rowh / 2, lab))
        g.append('<rect class="bar" x="%d" y="%.1f" width="%.1f" height="%d" rx="2"/>' % (left, y + 4, max(0.0, sx(v) - left), rowh - 8))
        g.append('<text class="value" x="%.1f" y="%.1f" dominant-baseline="middle">%.1f %s</text>' % (sx(v) + 6, y + rowh / 2, v, unit))
    g.append('</svg>')
    return '\n'.join(g)


# ---------------------------------------------------------------- HTML 조각
def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def table(headers, rows, cls='', align_right_from=1):
    h = ''.join('<th>%s</th>' % esc(x) for x in headers)
    body = []
    for r in rows:
        cells = ''.join('<td%s>%s</td>' % (' class="num"' if i >= align_right_from else '', c if isinstance(c, str) and c.startswith('<') else esc(c))
                        for i, c in enumerate(r))
        body.append('<tr>%s</tr>' % cells)
    return '<div class="tablewrap"><table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (cls, h, ''.join(body))


def fig(src, caption, cls=''):
    return '<figure class="%s"><img src="%s" alt="%s" loading="lazy"><figcaption>%s</figcaption></figure>' % (cls, src, esc(caption), caption)


def build(mesh_dir):
    V = json.load(open(os.path.join(HERE, 'verification.json'), encoding='utf-8'))
    manifest = json.load(open(os.path.join(mesh_dir, 'meshes.json'), encoding='utf-8'))
    mesh_b64 = base64.b64encode(open(os.path.join(mesh_dir, 'meshes.bin'), 'rb').read()).decode('ascii')
    S, E, H = K.SPEC, K.EST, K.HP_RH
    cv = curves()
    br = bump_rows()
    rc = D.roll_center()
    spec = V['spec_check']
    lockp = K.pose(K.SW_LOCK_DEG)
    turn = V['turning']
    clr = V['min_clearance_mm_and_sw_deg']
    inter_pairs = sum(v['pairs_checked'] for v in V['interference_9_poses'].values())
    inter_hits = sum(len(v['hits']) for v in V['interference_9_poses'].values())

    # 이미지
    img = {}
    for name in ('overview_straight', 'overview_left_lock', 'overview_right_lock', 'corner_rh_detail', 'rack_pinion_mesh'):
        img[name] = b64_image(os.path.join(SHOTS, name + '.png'), max_w=1400)
    for name in ('top_three_poses', 'front_three_poses'):
        img[name] = b64_image(os.path.join(SHOTS, name + '.png'), max_w=2100)
    for name in ('rear_iso', 'side_lh', 'bottom', 'strut_top', 'knuckle_outer', 'lca_above', 'column', 'stab_link', 'corner_lock_outer'):
        img[name] = b64_image(os.path.join(SHOTS, 'detail_%s.png' % name), max_w=1000)
    for name in ('overview_straight', 'detail_knuckle_outer', 'detail_lca_above', 'detail_bottom', 'detail_strut_top'):
        img['v1_' + name] = b64_image(os.path.join(SHOTS, 'v1', name + '.png'), max_w=1000)
    gif_sweep = b64_gif_resized(os.path.join(SHOTS, 'steering_sweep.gif'), 800, step=2)
    gif_rack = b64_gif_resized(os.path.join(SHOTS, 'rack_pinion.gif'), 460, step=3)

    # 차트
    sw = [r['sw'] for r in cv]
    chartA, dataA = line_chart(
        'steer', [dict(name='좌륜 (LH)', x=sw, y=[r['lh'] for r in cv], cls='s1'),
                  dict(name='우륜 (RH)', x=sw, y=[r['rh'] for r in cv], cls='s2'),
                  dict(name='100% 애커만 내륜', x=sw, y=[r['ideal_inner'] for r in cv], cls='s3', dash=True)],
        (-450, 450), (-50, 50), 90, 10, '스티어링 휠 각 [°]  (좌회전 +)', '조향각 [°]')
    chartB, dataB = line_chart(
        'camber', [dict(name='좌륜 캠버', x=sw, y=[r['cam_lh'] for r in cv], cls='s1'),
                   dict(name='우륜 캠버', x=sw, y=[r['cam_rh'] for r in cv], cls='s2')],
        (-450, 450), (-2, 7), 90, 1, '스티어링 휠 각 [°]', '캠버 [°]  (음수 = 네거티브)')
    ratio_rows = [r for r in cv if r['ratio'] is not None and abs(r['sw']) >= 20]
    chartD, dataD = line_chart(
        'ratio', [dict(name='조향비', x=[r['sw'] for r in ratio_rows], y=[r['ratio'] for r in ratio_rows], cls='s1')],
        (-450, 450), (12, 14), 90, 0.5, '스티어링 휠 각 [°]', '조향비', fmt_y='%.1f')
    chartC1, dataC1 = line_chart(
        'bump_toe', [dict(name='토인 변화', x=[r['travel'] for r in br], y=[r['toe'] for r in br], cls='s1')],
        (-60, 60), (-0.3, 0.3), 20, 0.1, '휠 센터 상하 변위 [mm]  (범프 +)', '토인 변화 [°]  (토아웃 −)', fmt_y='%.2f')
    chartC2, dataC2 = line_chart(
        'bump_camber', [dict(name='캠버', x=[r['travel'] for r in br], y=[r['camber'] for r in br], cls='s2')],
        (-60, 60), (-1.5, 1.0), 20, 0.5, '휠 센터 상하 변위 [mm]  (범프 +)', '캠버 [°]')
    clr_items = sorted([(k.replace('_RH', '').replace(' ~ ', ' – '), v[0], v[1]) for k, v in clr.items()], key=lambda x: x[1])
    chart_clr = bar_chart(clr_items)

    # 표
    labels_ko = {'track_front_mm': '전륜 윤거 [mm]', 'camber_deg': '캠버 [°]', 'toe_in_total_deg': '토인 합계 [°]',
                 'caster_deg': '캐스터 [°]', 'kingpin_deg': '킹핀 경사각 [°]', 'rack_stroke_mm': '랙 스트로크 [mm]',
                 'inner_deg': '최대 조향각 내륜 [°]', 'outer_deg': '최대 조향각 외륜 [°]', 'turns_lock_to_lock': '록투록 회전수',
                 'overall_ratio_360': '조향비 (스티어링 휠 360°)', 'min_turning_radius_mm': '최소 회전 반경 [mm]'}
    notes = {'inner_deg': '허용 +0.5/−1.5', 'min_turning_radius_mm': 'cot 평균 회전 중심, 외측 타이어 바깥 모서리 기준',
             'overall_ratio_360': '평균 조향각 27.90°', 'track_front_mm': '17인치 휠 기준', 'camber_deg': '내수 사양'}
    spec_rows = []
    for k, (m, s) in spec.items():
        spec_rows.append((labels_ko[k], ('%.3f' % m).rstrip('0').rstrip('.') if isinstance(m, float) else m,
                          ('%.3f' % s).rstrip('0').rstrip('.') if isinstance(s, float) else s, notes.get(k, '')))
    spec_table = table(['항목', '모델(형상 측정)', '공개 제원', '비고'], spec_rows, align_right_from=1)

    def p3(v):
        return '(%.1f, %.1f, %.1f)' % tuple(v)
    kp_wc = H['LBJ'] + H['K'] * (H['WC'][2] - H['LBJ'][2]) / H['K'][2]
    hp_rows = [
        ('타이어 접지 중심 CP', p3(H['CP']), '제원', '윤거 1,579/2'),
        ('휠 센터 WC', p3(H['WC']), '제원+추정', '정하중 반경 300 추정, 캠버 −0.5°'),
        ('로어 볼조인트 LBJ', p3(H['LBJ']), '추정', '높이 175, 킹핀축 위'),
        ('스트럿 상부 마운트 TOP', p3(H['TOP']), '추정', '높이 900, 킹핀축 위'),
        ('킹핀축 접지점', p3(H['KP_GROUND']), '제원+추정', '스크럽 −10, 트레일 %.1f' % -H['KP_GROUND'][0]),
        ('로어암 A 부시', p3(H['LCA_A']), '추정', '전방, 축 = 차량 전후'),
        ('로어암 G 부시', p3(H['LCA_G']), '추정', '후방, 축 = 상하'),
        ('이너 타이로드 ITR', p3(H['ITR']), '추정', '범프 스티어로 Y·Z 선정'),
        ('타이로드 엔드 OTR', p3(H['OTR']), '역산', '내륜 39.7° / 외륜 32.7° 만족'),
        ('스태빌라이저 링크 상단', p3(H['SLINK_TOP']), '추정', '조향 시 바 비틀림 최소 위치'),
        ('스태빌라이저 링크 하단', p3(H['SLINK_BOT']), '추정', '바 끝'),
        ('피니언 중심 (맞물림 단면)', p3(K.PIN_O), '추정', '축 경사 40°, Y −195'),
        ('유니버설 조인트 하·상', p3(K.J2) + ' / ' + p3(K.J1), '추정', '꺾임각 %.1f° / %.1f°' % (K.UJ_ANGLE_LOWER, K.UJ_ANGLE_UPPER)),
        ('스티어링 휠 중심', p3(K.SW_C), '추정', '컬럼 경사 23°, 지름 370'),
    ]
    hp_table = table(['하드포인트 (RH)', 'X, Y, Z [mm]', '근거', '비고'], hp_rows, align_right_from=99)

    clr_rows = [(lab, '%.1f' % v, '%+.0f°' % pose) for lab, v, pose in clr_items]
    clr_table = table(['부품 쌍 (RH)', '최소 간극 [mm]', '발생 스티어링 휠 각'], clr_rows)

    cl = V['closure_37_poses']
    closure_rows = [
        ('볼조인트 볼–소켓 중심 차이 (5종 × 좌우)', '%.1e mm' % cl['joint_err'], '37개 자세'),
        ('타이로드 길이 편차', '%.1e mm' % cl['tierod_len_dev'], '랙 소켓 ↔ 너클 볼 거리 vs 설계 길이 %.3f' % K.TIE_ROD_LEN),
        ('스태빌라이저 링크 길이 편차', '%.1e mm' % cl['slink_len_dev'], '설계 길이 %.3f' % K.SLINK_LEN),
        ('랙 변위 − 피니언 피치 반경 × 회전각', '%.1e mm' % cl['rack_pinion_dev'], 'C-factor %.2f mm/rev' % K.C_FACTOR),
        ('랙–피니언 치면 공통 부피', '%.4f mm³' % cl['mesh_common'], '최소 간극 %.4f mm (백래시)' % cl['mesh_gap_min']),
        ('형상에서 잰 조향각 − 솔버 조향각', '%.1e °' % cl['steer_vs_solver'], '허브 플랜지 원통면 축에서 계산'),
        ('부품 간 간섭', '%d건' % inter_hits, '%d개 자세, 경계 상자가 겹치는 %d쌍의 공통 부피' % (len(V['interference_9_poses']), inter_pairs)),
    ]
    closure_table = table(['검사', '결과', '방법'], closure_rows, align_right_from=99)

    sw_tab = []
    for r in cv:
        if abs(r['sw'] % 89.28) < 1e-6 or abs(abs(r['sw']) - K.SW_LOCK_DEG) < 1e-6:
            sw_tab.append(('%+.1f' % r['sw'], '%+.1f' % r['rack'], '%+.2f' % r['lh'], '%+.2f' % r['rh'],
                           '%+.2f' % r['cam_lh'], '%+.2f' % r['cam_rh'], '%+.2f' % r['stab_lh'], '%+.2f' % r['stab_rh']))
    sw_table = table(['스티어링 휠 [°]', '랙 [mm]', '좌륜 [°]', '우륜 [°]', '좌 캠버 [°]', '우 캠버 [°]', '좌 바 회전 [°]', '우 바 회전 [°]'], sw_tab)
    bump_table = table(['휠 변위 [mm]', '토인 변화 [°]', '캠버 [°]'], [('%+.1f' % r['travel'], '%+.3f' % r['toe'], '%+.3f' % r['camber']) for r in br])

    body_label = {'Fixed': '고정부(서브프레임·기어 하우징·상부 마운트·컬럼 하우징)', 'LCA_RH': 'RH 로어암', 'LCA_LH': 'LH 로어암',
                  'Knuckle_RH': 'RH 너클·스트럿·휠', 'Knuckle_LH': 'LH 너클·스트럿·휠', 'TieRod_RH': 'RH 타이로드', 'TieRod_LH': 'LH 타이로드',
                  'StabBar_RH': 'RH 스태빌라이저 바(반쪽)', 'StabBar_LH': 'LH 스태빌라이저 바(반쪽)', 'StabLink_RH': 'RH 스태빌라이저 링크',
                  'StabLink_LH': 'LH 스태빌라이저 링크', 'Rack': '랙 바', 'Pinion': '피니언', 'IShaft': '중간축', 'Column': '스티어링 휠·컬럼 축'}
    motion = {'Fixed': '정지', 'LCA_RH': '정지(조향만 구동)', 'LCA_LH': '정지(조향만 구동)', 'Knuckle_RH': '킹핀축 회전', 'Knuckle_LH': '킹핀축 회전',
              'TieRod_RH': '양끝 볼조인트 추종', 'TieRod_LH': '양끝 볼조인트 추종', 'StabBar_RH': 'Y축 회전', 'StabBar_LH': 'Y축 회전',
              'StabLink_RH': '양끝 추종 + 자전 분배', 'StabLink_LH': '양끝 추종 + 자전 분배', 'Rack': 'Y 병진', 'Pinion': '피니언축 회전',
              'IShaft': '자기 축 회전(1:1)', 'Column': '컬럼축 회전'}
    parts_rows = []
    for b in manifest['bodies']:
        ps = [p for p in manifest['parts'] if p['body'] == b]
        parts_rows.append((body_label.get(b, b), motion.get(b, ''), len(ps), ', '.join(p['label'] for p in ps)))
    parts_table = table(['강체', '조향 시 운동', '형상 수', '구성 형상'], parts_rows, align_right_from=2)

    swing = V['ball_joint_swing_max_deg']
    uj = V['universal_joint_angle_deg']
    lockL, lockR = lockp['side']['LH'], lockp['side']['RH']

    html = TEMPLATE
    repl = {
        '__DATE__': date.today().isoformat(),
        '__IMG_OVERVIEW__': img['overview_straight'], '__IMG_LEFT__': img['overview_left_lock'], '__IMG_RIGHT__': img['overview_right_lock'],
        '__IMG_TOP3__': img['top_three_poses'], '__IMG_FRONT3__': img['front_three_poses'], '__IMG_CORNER__': img['corner_rh_detail'],
        '__IMG_RACK__': img['rack_pinion_mesh'], '__IMG_REAR__': img['rear_iso'], '__IMG_SIDE__': img['side_lh'], '__IMG_BOTTOM__': img['bottom'],
        '__IMG_STRUT__': img['strut_top'], '__IMG_KNUCKLE__': img['knuckle_outer'], '__IMG_LCA__': img['lca_above'], '__IMG_COLUMN__': img['column'],
        '__IMG_LINK__': img['stab_link'], '__IMG_CORNER_LOCK__': img['corner_lock_outer'],
        '__GIF_SWEEP__': gif_sweep, '__GIF_RACK__': gif_rack,
        '__V1_OVERVIEW__': img['v1_overview_straight'], '__V1_KNUCKLE__': img['v1_detail_knuckle_outer'], '__V1_LCA__': img['v1_detail_lca_above'],
        '__V1_BOTTOM__': img['v1_detail_bottom'], '__V1_STRUT__': img['v1_detail_strut_top'],
        '__BOOT_MIN__': '%.0f' % (K.BOOT_L0 - K.S_MAX), '__BOOT_MAX__': '%.0f' % (K.BOOT_L0 + K.S_MAX),
        '__CHART_STEER__': chartA, '__CHART_CAMBER__': chartB, '__CHART_RATIO__': chartD, '__CHART_BUMP_TOE__': chartC1,
        '__CHART_BUMP_CAMBER__': chartC2, '__CHART_CLEAR__': chart_clr,
        '__CHART_DATA__': json.dumps(dict(steer=dataA, camber=dataB, ratio=dataD, bump_toe=dataC1, bump_camber=dataC2), ensure_ascii=False),
        '__SPEC_TABLE__': spec_table, '__HP_TABLE__': hp_table, '__CLR_TABLE__': clr_table, '__CLOSURE_TABLE__': closure_table,
        '__SW_TABLE__': sw_table, '__BUMP_TABLE__': bump_table, '__PARTS_TABLE__': parts_table,
        '__MESH_JSON__': json.dumps(dict(parts=manifest['parts'], bodies=manifest['bodies'], kin=manifest['kin']), ensure_ascii=False),
        '__MESH_B64__': mesh_b64,
        '__N_PARTS__': str(len(manifest['parts'])), '__N_TRI__': format(sum(p['nt'] for p in manifest['parts']), ','),
        '__INNER__': '%.2f' % lockL['steer_deg'], '__OUTER__': '%.2f' % lockR['steer_deg'],
        '__RATIO360__': '%.2f' % spec['overall_ratio_360'][0], '__RCURB__': '%.2f' % (turn['r_curb'] / 1000),
        '__RWHEEL__': '%.2f' % (turn['r_outer_wheel'] / 1000), '__RSIMPLE__': '%.2f' % (turn['r_simple'] / 1000),
        '__ACK__': '%.0f' % turn['ackermann_pct'], '__INTER_PAIRS__': str(inter_pairs), '__INTER_HITS__': str(inter_hits),
        '__JOINT_ERR__': '%.1e' % cl['joint_err'], '__CAM_IN__': '%+.2f' % lockL['camber_deg'], '__CAM_OUT__': '%+.2f' % lockR['camber_deg'],
        '__JACK_IN__': '%+.1f' % lockL['cp_dz'], '__JACK_OUT__': '%+.1f' % lockR['cp_dz'],
        '__STAB_IN__': '%.2f' % lockL['stab_deg'], '__STAB_OUT__': '%.2f' % lockR['stab_deg'],
        '__SWING_OTR__': '%.1f' % swing['otr'], '__SWING_ITR__': '%.1f' % swing['itr'], '__SWING_LT__': '%.1f' % swing['slink_top'],
        '__SWING_LB__': '%.1f' % swing['slink_bot'], '__UJ_UP__': '%.1f' % uj['upper'], '__UJ_LO__': '%.1f' % uj['lower'],
        '__RC__': '%.0f' % rc['roll_center_height'], '__TRAIL__': '%.1f' % -H['KP_GROUND'][0], '__KPOFF__': '%.1f' % (H['WC'][1] - kp_wc[1]),
        '__CFACTOR__': '%.2f' % K.C_FACTOR, '__RPITCH__': '%.3f' % K.R_PITCH, '__MODULE__': '%.3f' % K.MODULE,
        '__TIEROD__': '%.1f' % K.TIE_ROD_LEN, '__SLINK__': '%.1f' % K.SLINK_LEN, '__RATIO_CENTER__': '%.2f' % (10 / K.summary(10)['mean']),
        '__RATIO_LOCK__': '%.2f' % (K.SW_LOCK_DEG / K.summary(K.SW_LOCK_DEG)['mean']),
        '__BUMP_TOE50__': '%+.2f' % D.bump(math.radians(8))[1], '__REB_TOE50__': '%+.2f' % D.bump(math.radians(-8))[1],
        '__CAMGAIN__': '%.2f' % ((D.bump(math.radians(8))[2] - D.bump(math.radians(-8))[2]) / (D.bump(math.radians(8))[0] - D.bump(math.radians(-8))[0]) * 50),
        '__FREECAD__': V['freecad'], '__N_OBJ__': str(V['objects']), '__N_SOLID__': str(V['solids']),
    }
    for k, v in repl.items():
        html = html.replace(k, v)
    missing = [k for k in ('__IMG_', '__CHART_', '__GIF_', '__MESH_', '__V1_', '__BOOT_') if k in html]
    assert not missing, missing
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(html)
    return OUT


TEMPLATE = open(os.path.join(HERE, 'cn7_report_template.html'), encoding='utf-8').read() if os.path.exists(os.path.join(HERE, 'cn7_report_template.html')) else ''

if __name__ == '__main__':
    out = build(sys.argv[1])
    print(out, '%.2f MB' % (os.path.getsize(out) / 1e6))

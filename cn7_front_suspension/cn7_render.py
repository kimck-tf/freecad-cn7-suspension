# -*- coding: utf-8 -*-
"""결과 이미지·애니메이션 생성 (FreeCAD GUI 안에서 실행)"""
import os
import FreeCAD as App
from PIL import Image, ImageDraw, ImageFont
import cn7_kinematics as K
import cn7_steer
import cn7_capture as C

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'shots')
FONT = r'C:\Windows\Fonts\malgunbd.ttf'
LOCK = K.SW_LOCK_DEG

VIEWS = {  # 이름: (바라보는 방향, 화면 중심, 세로 범위, 위 방향, 원근)
    'overview': ((0.72, 0.52, -0.46), (190, -90, 400), 1900, (0, 0, 1), True),
    'top': ((0, 0, -1), (250, 0, 0), 1800, (-1, 0, 0), False),
    'front': ((1, 0, 0), (0, 0, 500), 1500, (0, 0, 1), False),
    'rack': ((0.55, 0.25, -0.80), (150, -190, 255), 150, (0, 0, 1), False),
    'corner': ((-0.55, 0.75, -0.35), (40, 640, 420), 780, (0, 0, 1), True),
}


def doc():
    return App.getDocument(C.DOC_NAME)


def wheel_transparency(val):
    for n in ('Wheel', 'Tire', 'CenterCap', 'WheelNuts'):
        for s in ('RH', 'LH'):
            vo = doc().getObject('%s_%s' % (n, s)).ViewObject
            vo.Transparency = val


def shot(view, path, size):
    d, t, h, up, persp = VIEWS[view]
    C.set_camera(d, t, h, up, persp)
    return C.save(path, size)


def short(p):
    sw = p['sw_deg']
    turn = '직진' if abs(sw) < 0.5 else ('좌회전' if sw > 0 else '우회전')
    return '스티어링 휠 %+.0f° (%s)' % (sw, turn)


def caption(p):
    L, R = p['side']['LH'], p['side']['RH']
    return ('%s   랙 %+.1f mm   좌륜 %+.1f°   우륜 %+.1f°'
            % (short(p), p['rack_s'], L['steer_deg'], R['steer_deg']))


def label(img, text, size=26, pad=10):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size)
    d.rectangle([0, 0, img.width, size + 2 * pad], fill=(255, 255, 255))
    d.text((pad + 6, pad - 2), text, fill=(20, 20, 20), font=f)
    return img


def stills():
    """직진·좌 풀 록·우 풀 록의 전체도, 평면도 3분할, 랙-피니언 확대"""
    os.makedirs(OUT, exist_ok=True)
    tmp = os.path.join(OUT, '_tmp.png')
    poses = [('left_lock', LOCK), ('straight', 0.0), ('right_lock', -LOCK)]
    tops, fronts = [], []
    for name, sw in poses:
        p = cn7_steer.apply_pose(doc(), sw)
        wheel_transparency(0)
        img = Image.open(shot('overview', tmp, (1600, 1000))).convert('RGB')
        label(img, caption(p)).save(os.path.join(OUT, 'overview_%s.png' % name))
        wheel_transparency(75)
        t = Image.open(shot('top', tmp, (1000, 860))).convert('RGB')
        tops.append(label(t, '%s  좌륜 %+.1f°  우륜 %+.1f°' % (short(p), p['side']['LH']['steer_deg'], p['side']['RH']['steer_deg']), 22))
        f = Image.open(shot('front', tmp, (1000, 720))).convert('RGB')
        fronts.append(f)
        wheel_transparency(0)
    for nm, imgs in (('top_three_poses.png', tops), ('front_three_poses.png', fronts)):
        W = sum(i.width for i in imgs)
        sheet = Image.new('RGB', (W, imgs[0].height), 'white')
        x = 0
        for i in imgs:
            sheet.paste(i, (x, 0))
            x += i.width
        sheet.save(os.path.join(OUT, nm))
    # 랙-피니언: 0도와 +90도
    C.show_wheels(False)
    pair = []
    for sw in (0.0, 90.0):
        p = cn7_steer.apply_pose(doc(), sw)
        r = Image.open(shot('rack', tmp, (900, 620))).convert('RGB')
        pair.append(label(r, '스티어링 휠 %+.0f°  →  랙 %+.1f mm' % (sw, p['rack_s']), 22))
    sheet = Image.new('RGB', (1800, 620), 'white')
    sheet.paste(pair[0], (0, 0))
    sheet.paste(pair[1], (900, 0))
    sheet.save(os.path.join(OUT, 'rack_pinion_mesh.png'))
    # 코너 상세(우측, 휠 숨김): 직진과 내륜 풀 록
    pair = []
    for sw in (0.0, -LOCK):
        p = cn7_steer.apply_pose(doc(), sw)
        r = Image.open(shot('corner', tmp, (900, 760))).convert('RGB')
        pair.append(label(r, '우측 코너  ' + short(p), 22))
    sheet = Image.new('RGB', (1800, 760), 'white')
    sheet.paste(pair[0], (0, 0))
    sheet.paste(pair[1], (900, 0))
    sheet.save(os.path.join(OUT, 'corner_rh_detail.png'))
    C.show_wheels(True)
    cn7_steer.apply_pose(doc(), 0.0)
    os.remove(tmp)


def sweep_angles(n=12, hold=3):
    up = [LOCK * i / n for i in range(n + 1)]
    seq = up + [LOCK] * hold + up[::-1][1:] + [-a for a in up[1:]] + [-LOCK] * hold + [-a for a in up[::-1][1:-1]]
    return seq


def animation(path=None, n=12):
    """전체도 + 평면도(휠 반투명) 2분할 조향 애니메이션 GIF"""
    os.makedirs(OUT, exist_ok=True)
    path = path or os.path.join(OUT, 'steering_sweep.gif')
    tmp = os.path.join(OUT, '_tmp.png')
    frames = []
    for sw in sweep_angles(n):
        p = cn7_steer.apply_pose(doc(), sw)
        wheel_transparency(0)
        a = Image.open(shot('overview', tmp, (760, 540))).convert('RGB')
        wheel_transparency(75)
        b = Image.open(shot('top', tmp, (640, 540))).convert('RGB')
        fr = Image.new('RGB', (1400, 590), 'white')
        fr.paste(a, (0, 50))
        fr.paste(b, (760, 50))
        ImageDraw.Draw(fr).text((16, 10), caption(p), fill=(20, 20, 20), font=ImageFont.truetype(FONT, 24))
        frames.append(fr.quantize(colors=128, method=Image.MEDIANCUT, dither=Image.NONE))
    wheel_transparency(0)
    cn7_steer.apply_pose(doc(), 0.0)
    os.remove(tmp)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=90, loop=0, optimize=True)
    return path, len(frames)


def rack_animation(path=None):
    """랙-피니언 맞물림 확대 GIF (스티어링 휠 -180 ~ +180도)"""
    path = path or os.path.join(OUT, 'rack_pinion.gif')
    tmp = os.path.join(OUT, '_tmp.png')
    C.show_wheels(False)
    seq = list(range(0, 181, 12)) + list(range(168, -181, -12)) + list(range(-168, 0, 12))
    frames = []
    for sw in seq:
        p = cn7_steer.apply_pose(doc(), float(sw))
        a = Image.open(shot('rack', tmp, (760, 500))).convert('RGB')
        label(a, '스티어링 휠 %+4.0f°   랙 %+5.1f mm' % (sw, p['rack_s']), 22)
        frames.append(a.quantize(colors=128, method=Image.MEDIANCUT, dither=Image.NONE))
    C.show_wheels(True)
    cn7_steer.apply_pose(doc(), 0.0)
    os.remove(tmp)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=80, loop=0, optimize=True)
    return path, len(frames)


DETAIL_VIEWS = {  # 보고서용 추가 각도: 이름 -> (방향, 중심, 세로 범위, 위, 원근, 휠 표시, 조향각)
    'rear_iso': ((-0.70, -0.50, -0.50), (250, 0, 450), 1800, (0, 0, 1), True, True, 0.0),
    'side_lh': ((0, 1, 0), (420, 0, 500), 1250, (0, 0, 1), False, True, 0.0),
    'bottom': ((0.25, 0.1, 0.96), (150, 0, 200), 1500, (-1, 0, 0), False, True, 0.0),
    'strut_top': ((0.6, 0.55, -0.58), (40, 600, 800), 420, (0, 0, 1), True, False, 0.0),
    'knuckle_outer': ((0.3, -0.9, -0.3), (20, 760, 320), 520, (0, 0, 1), True, False, 0.0),
    'lca_above': ((-0.25, 0.30, -0.92), (150, 570, 190), 760, (0, 0, 1), True, False, 0.0),
    'column': ((-0.75, 0.45, -0.48), (560, -300, 600), 900, (0, 0, 1), True, True, 0.0),
    'stab_link': ((0.75, -0.55, -0.35), (120, 520, 330), 520, (0, 0, 1), True, False, 0.0),
    'corner_lock_outer': ((0.3, -0.9, -0.3), (20, 760, 320), 620, (0, 0, 1), True, False, -LOCK),
}


def details(size=(1200, 800)):
    """추가 각도 스크린샷 -> shots/detail_<이름>.png"""
    os.makedirs(OUT, exist_ok=True)
    out = []
    for name, (d, t, h, up, persp, wheels, sw) in DETAIL_VIEWS.items():
        p = cn7_steer.apply_pose(doc(), sw)
        C.show_wheels(wheels)
        C.set_camera(d, t, h, up, persp)
        path = os.path.join(OUT, 'detail_%s.png' % name)
        C.save(path, size)
        img = Image.open(path).convert('RGB')
        if abs(sw) > 0.5:
            label(img, short(p), 22)
        img.save(path)
        out.append(path)
    C.show_wheels(True)
    cn7_steer.apply_pose(doc(), 0.0)
    return out

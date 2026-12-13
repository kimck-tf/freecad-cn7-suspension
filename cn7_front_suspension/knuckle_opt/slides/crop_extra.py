# -*- coding: utf-8 -*-
"""crop_caps.py 뒤에 대화 중 한 줄 명령으로 만든 슬라이드 그림 5장을 같은 자르기 값으로 다시 만든다. 이 폴더에서 실행.
python crop_extra.py [출력 폴더=deck_img]"""
import os
import sys

from PIL import Image

KO = 'C:/_PYTHON/0_CK_Project/20. FreeCad_MCP/cn7_front_suspension/knuckle_opt/'
OUT = sys.argv[1] if len(sys.argv) > 1 else 'deck_img'


def save(im, name):
    im.save(os.path.join(OUT, name))
    print(name, im.size)


# 설계 공간 Y 단면 (2배, 계단 유지)
c = Image.open(KO + 'to/design_space_check.png').convert('RGB').crop((447, 50, 724, 333))
save(c.resize((c.width * 2, c.height * 2), Image.NEAREST), 'design_space_Y.png')
# SIMP 반복 중 두께 변화 패널
save(Image.open(KO + 'to/runs/h25w2_vf19/view.png').convert('RGB').crop((0, 40, 380, 372)), 'simp_thick_change.png')
# 주조성 제약 형상 두 방향
save(Image.open(KO + 'geom/pipe/cast_view_c8_g.png').convert('RGB').crop((0, 15, 742, 408)), 'cast_view_c8_g_2p.png')
# 첫 번째 결과 타이로드 Y 응력: 투명부를 흰 바탕으로 (그냥 RGB 로 바꾸면 검정)
im = Image.open(KO + 'fea/pipe/h25w2_vf19_stress.png').convert('RGBA')
bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
bg.alpha_composite(im)
save(bg.convert('RGB').crop((0, 440, 1683, 800)), 'stress_tre_y_simp_v2.png')
# PrePoMax 결과 창: 아래 콘솔(스크립트 경로가 찍힘)을 잘라낸다. 원본은 cap_window.ps1 로 다시 캡처해야 있다.
src = os.path.join('cap', 'ppm_window_results.png')
if os.path.exists(src):
    c = Image.open(src).convert('RGB').crop((4, 10, 2566, 1192))
    save(c.resize((1920, round(1182 * 1920 / 2562)), Image.LANCZOS), 'ppm_window_results_v2.png')
else:
    print('skip ppm_window_results_v2.png (no', src + ')')

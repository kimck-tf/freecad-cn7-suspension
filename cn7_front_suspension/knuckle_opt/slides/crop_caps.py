import os
from PIL import Image, ImageChops
C = 'cap'
KO = 'C:/_PYTHON/0_CK_Project/20. FreeCad_MCP/cn7_front_suspension/knuckle_opt'
os.makedirs('deck_img', exist_ok=True)
def content_bbox(im, bg, tol=12):
    diff = ImageChops.difference(im.convert('RGB'), Image.new('RGB', im.size, bg)).convert('L').point(lambda v: 255 if v > tol else 0)
    return diff.getbbox()
def save(im, name, maxw=2200):
    if im.width > maxw:
        im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    im.save('deck_img/' + name, optimize=True); print(name, im.size, os.path.getsize('deck_img/' + name) // 1024, 'KB')
# FreeCAD / PrePoMax 창 전체
for src, dst in (('fc_window_fcw1.png', 'fc_window_assembly.png'), ('fc_window_fcw2.png', 'fc_window_cast8.png'), ('fc_window_fcw3.png', 'fc_window_cast8_rear.png')):
    save(Image.open(os.path.join(C, src)).convert('RGB'), dst, 1920)
im = Image.open(os.path.join(C, 'ppm_window_results.png')).convert('RGB')
bb = content_bbox(im, (0, 0, 0), 30)
save(im.crop(bb), 'ppm_window_results.png', 1920)
# 조립 뷰
im = Image.open(os.path.join(C, 'fc_view_assembly_iso.png')).convert('RGB')
bg = im.getpixel((5, 5)); b = content_bbox(im, bg)
save(im.crop((b[0] - 40, b[1] - 40, b[2] + 40, b[3] + 40)), 'assembly_iso.png', 1600)
# PrePoMax FE 모델(하중점·고정)
im = Image.open(os.path.join(C, 'c8_g_ppm_femodel_Isometric.png')).convert('RGB')
save(im.crop((740, 340, 1740, 830)), 'ppm_femodel.png', 1600)
# 첫 번째 결과의 타이로드 Y 응력(기준/채택)
im = Image.open(os.path.join(KO, 'fea/pipe/h25w2_vf19_stress.png')).convert('RGB')
save(im.crop((0, 440, 1700, 800)), 'stress_tre_y_simp.png', 1700)

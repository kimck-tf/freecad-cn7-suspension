# -*- coding: utf-8 -*-
# 슬라이드용 PrePoMax 화면: 이미 계산된 결과(.frd)를 별도 PrePoMax 창에 다시 띄우고 뷰포트 그림을 저장한다.
# 실행: PrePoMax.exe -f <name>_mesh.inp -u MM_TON_S_C --script ppm_capture.py --scriptArgs "<name>" -w <wd> -x No --rpc Off
import os
import sys
import json
import traceback

KO = r'C:\_PYTHON\0_CK_Project\20. FreeCad_MCP\cn7_front_suspension\knuckle_opt'
OUT = os.path.join(KO, 'slides', 'cap')
NAME = sys.argv[1] if len(sys.argv) > 1 else 'c8_g'
LOG = os.path.join(OUT, NAME + '_ppm_capture.log')


def shot(tag, orient=None, mag=2):
    if orient:
        pmx.view.set_orientation(orient)
        pmx.view.zoom_to_fit()
    p = pmx.view.save_image(os.path.join(OUT, '%s_ppm_%s.png' % (NAME, tag)), False, mag)
    log.append('saved ' + str(p))


log = []
try:
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    src = open(os.path.join(KO, 'scripts', 'ppm_knuckle_model.py'), encoding='utf-8').read()
    exec(src)                                                   # build() 등 정의 (sys.argv 가 짧아 자동 실행 블록은 건너뛴다)
    wd = pmx.work_directory
    info = build(os.path.join(KO, 'points.json'), 4.0, 0.8, wd, NAME + '_demo', field=True, by_nodes=True)
    log.append('model ' + json.dumps({k: info[k] for k in ('nodes', 'elements', 'cases')}))
    pmx.view.current = 'femodel'
    for o in ('Isometric', 'IsometricNegative', 'Front', 'Left'):
        shot('femodel_' + o, o)
    pmx.results.open(os.path.join(KO, 'fea', 'pipe', NAME, NAME + '.frd'))
    pmx.view.current = 'results'
    r = pmx.results.current
    log.append('result steps ' + str(list(r.steps.get_ids())))

    def inc(sid):
        try:
            return r.steps[sid].increments.last().id
        except Exception:
            return 1

    pmx.view.set_result_field('STRESS', 'MISES')
    for sid, tag in ((8, 'TRE_Y'), (15, 'CAL_L_Z'), (2, 'STRUT_Y')):
        pmx.view.set_result_increment(sid, inc(sid))
        for o in ('Isometric', 'IsometricNegative'):
            shot('mises_%s_%s' % (tag, o), o)
    pmx.view.set_result_field('DISP', 'ALL')
    pmx.view.set_result_increment(8, inc(8))
    shot('disp_TRE_Y_Isometric', 'Isometric')
    pmx.view.set_result_field('STRESS', 'MISES')
    pmx.view.set_result_increment(8, inc(8))
    pmx.view.set_orientation('Isometric')
    pmx.view.zoom_to_fit()
    log.append('DONE')
except Exception:
    log.append(traceback.format_exc())
finally:
    open(LOG, 'w', encoding='utf-8').write('\n'.join(log))

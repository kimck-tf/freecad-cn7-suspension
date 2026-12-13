# -*- coding: utf-8 -*-
# 슬라이드용 PrePoMax 결과 화면: -f 로 연 .frd(응력 장 포함)에서 von Mises·변위 그림을 저장하고 마지막 화면을 남긴다.
import os
import sys
import traceback

OUT = r'C:\_PYTHON\0_CK_Project\20. FreeCad_MCP\cn7_front_suspension\knuckle_opt\slides\cap'
NAME = sys.argv[1] if len(sys.argv) > 1 else 'c8_g_s'
LOG = os.path.join(OUT, NAME + '_frd_capture.log')
log = []


def shot(tag, orient=None, mag=2):
    if orient:
        pmx.view.set_orientation(orient)
        pmx.view.zoom_to_fit()
    p = pmx.view.save_image(os.path.join(OUT, '%s_ppm_%s.png' % (NAME, tag)), False, mag)
    log.append('saved ' + str(p))


try:
    pmx.view.current = 'results'
    r = pmx.results.current
    log.append('results ' + str(list(pmx.results.get_names())) + ' steps ' + str(list(r.steps.get_ids())))

    def inc(sid):
        try:
            return r.steps[sid].increments.last().id
        except Exception:
            return 1

    pmx.view.set_result_field('STRESS', 'MISES')
    for sid, tag, lim in ((8, 'TRE_Y', 60.0), (15, 'CAL_L_Z', 80.0), (2, 'STRUT_Y', 25.0)):
        pmx.view.set_result_increment(sid, inc(sid))
        pmx.view.set_legend_range(0.0, lim)
        for o in ('Isometric', 'IsometricNegative', 'Front', 'Back'):
            shot('mises_%s_%s' % (tag, o), o)
    pmx.view.set_result_field('DISP', 'ALL')
    pmx.view.set_result_increment(8, inc(8))
    pmx.view.deformation_type = 'Automatic'
    for o in ('Isometric', 'IsometricNegative'):
        shot('disp_TRE_Y_' + o, o)
    pmx.view.set_result_field('STRESS', 'MISES')
    pmx.view.set_result_increment(8, inc(8))
    pmx.view.set_legend_range(0.0, 60.0)
    pmx.view.deformation_type = 'Automatic'
    pmx.view.set_orientation('IsometricNegative')
    pmx.view.zoom_to_fit()
    log.append('DONE')
except Exception:
    log.append(traceback.format_exc())
finally:
    open(LOG, 'w', encoding='utf-8').write('\n'.join(log))

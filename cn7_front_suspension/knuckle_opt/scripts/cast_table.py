# -*- coding: utf-8 -*-
"""비교 표(마크다운): 기준 쌍둥이와 최적 형상들의 질량·강성비·응력비·주조성 실측을 한 표로 (python 아무거나).

  자료: geom/pipe/<이름>_cad.json(질량), fea/pipe/<이름>/<이름>_stiffness.json(강성, /쌍둥이 base),
        fea/pipe/<이름>_stress_compare.json(von Mises 99.9 백분위, /쌍둥이 — 있으면), geom/pipe/<이름>_castcheck.json(실측 — 있으면)
사용: python cast_table.py <이름[=표시 이름]> [...]      예) python cast_table.py "h25w2_vf19=첫 번째" "c8_c=두 번째 8 mm"
"""
import json
import os
import sys

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(*p):
    p = os.path.join(KO, *p)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None


names = [a.split('=')[0] for a in sys.argv[1:]]
heads = ['기준(쌍둥이)'] + [a.split('=')[-1] for a in sys.argv[1:]]
kb = load('fea', 'pipe', 'base', 'base_stiffness.json')['cases']
mb = load('geom', 'pipe', 'base_cad.json')['mass_kg']
tr = [c for c in kb if not c.startswith('STRUT_R')]
rows = [['질량 [kg]', '%.3f' % mb], ['질량 변화', '—'], ['병진 최소 강성비', '1.000']]
rows += [['강성비 ' + c, '1.000'] for c in kb]
rows += [['응력비 최대(병진 15)', '1.00'], ['응력비 타이로드 X/Y/Z', '1.00'], ['응력비 스트럿 모멘트 RX/RY/RZ', '1.00']]
rows += [['덩어리 / 내부 공동', ''], ['관통 구멍 수(기능 구멍 포함)', ''], ['기능 구멍 외 관통 개구부 (그중 새로 생긴 것)', ''],
         ['Y 기둥 중 살 구간 2개 이상 (기준보다 구간이 많은 기둥)', ''], ['설계 영역 벽 두께 최소 / 1 % / 5 % [mm]', ''],
         ['8 mm 미만 표본 비율', ''], ['12 mm 미만 표본 비율', ''], ['따로 센 얇은 벽 표본: 늘릴 수 없는 벽 / 원본에서 물려받은 벽', '']]
NC = 8


def cast_cells(n):
    c = load('geom', 'pipe', n + '_castcheck.json')
    if c is None:
        return ['?'] * NC
    tp, dy, th = c['topology'], c['draw_y'], c['thickness']
    return ['%d / %d' % (tp['bodies'], tp['cavities']), '%d' % tp['through_holes'],
            '%d (%s)' % (tp['through_holes_not_functional'], '—' if 'new_openings' not in tp else '%d%s' % (tp['new_openings'], ', 20 mm³ 미만 %d' % tp['tiny_new_openings'] if tp['tiny_new_openings'] else '')),
            '%d (%s)' % (dy['multi_interval_columns'], dy.get('columns_with_more_intervals_than_base', '—')),
            '%.1f / %.1f / %.1f' % (th['min'], th['p1'], th['p5']), '%.2f %%' % (100 * th['frac_below_8']), '%.2f %%' % (100 * th['frac_below_12']),
            '%d / %d (%g mm 미만)' % (th['original_wall_below'], th['inherited_wall_below'], th['t_min_required'])]


for k, v in enumerate(cast_cells('base')):
    rows[-NC + k][1] = v
for n in names:
    m = load('geom', 'pipe', n + '_cad.json')['mass_kg']
    ko = load('fea', 'pipe', n, n + '_stiffness.json')['cases']
    r = {c: ko[c]['k'] / kb[c]['k'] for c in kb}
    cmin = min(tr, key=r.get)
    col = ['%.3f' % m, '%+.1f %%' % (100 * (m / mb - 1)), '%.3f (%s)' % (r[cmin], cmin)] + ['%.3f' % r[c] for c in kb]
    s = load('fea', 'pipe', n + '_stress_compare.json')
    if s:
        q = {c: s['opt'][c]['p999'] / s['base'][c]['p999'] for c in s['base']}
        cmax = max(tr, key=q.get)
        col += ['%.2f (%s)' % (q[cmax], cmax), ' / '.join('%.2f' % q['TRE_' + a] for a in 'XYZ'), ' / '.join('%.2f' % q['STRUT_R' + a] for a in 'XYZ')]
    else:
        col += ['?'] * 3
    col += cast_cells(n)
    for row, v in zip(rows, col):
        row.append(v)
print('| 항목 | ' + ' | '.join(heads) + ' |')
print('|---|' + '---|' * len(heads))
for row in rows:
    print('| ' + ' | '.join(row) + ' |')

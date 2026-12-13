# -*- coding: utf-8 -*-
"""작업 타임라인 PNG (timeline.json 만 읽는다). 두 최적화를 같은 시간 축척(지시 후 경과 시간)으로 그린다."""
import json
import os
from datetime import datetime

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, 'timeline.json'), encoding='utf-8'))
plt.rcParams.update({'font.family': 'Malgun Gothic', 'font.size': 18, 'axes.unicode_minus': False})
SURF, INK, MUTED, GRID, ACC, CALC = '#F5F5F0', '#13202F', '#4A5462', '#DADDD5', '#E8692E', '#9AA3AD'


def t(s, year='2026-'):
    s = s if s.startswith('2026') else year + s
    return datetime.strptime(s[:16], '%Y-%m-%d %H:%M')


LANES = [
    ('1차 · SIMP 위상최적화', 'opt1_SIMP', '2026-12-08 22:18', '2026-12-09 22:29',
     [(0.0, '지시 · 계획 문서', 0), (7.04, '5 mm 합격안', 0), (15.84, 'drop_void 추가', 0),
      (20.14, '2.5 mm 채택안 -31 %', 1), (24.18, '3 mm·응력 확인', 0)]),
    ('2차 · 주조성 제약', 'opt2_castable', '2026-12-11 01:10', '2026-12-11 08:01',
     [(0.0, '지시 → 높이장 방식 착수', 0), (5.93, 'c8_g 확정 -10 %', 1), (6.85, '최종 보고', 0)]),
]
fig, ax = plt.subplots(figsize=(16.64, 4.9), dpi=100, facecolor=SURF)
ax.set_facecolor(SURF)
for s in ('top', 'right', 'left'):
    ax.spines[s].set_visible(False)
ax.spines['bottom'].set_color('#B9BEB6')
ax.grid(axis='x', color=GRID, lw=1)
ax.set_axisbelow(True)
for li, (name, key, a, b, ms) in enumerate(LANES):
    S = d['sessions'][key]
    t0, t1 = t(a), t(b)
    y = 1.45 * (1 - li)  # 위가 1차
    h = lambda x: (x - t0).total_seconds() / 3600  # noqa: E731
    # AI 활성: 창 전체에서 20분 이상 공백을 뺀 구간
    gaps = sorted((t(g0), t(g1)) for g0, g1, _ in S['idle_gaps_ge_20min'])
    cur = t0
    segs = []
    for g0, g1 in gaps:
        if g1 <= t0 or g0 >= t1:
            continue
        if g0 > cur:
            segs.append((cur, g0))
        cur = max(cur, g1)
    if cur < t1:
        segs.append((cur, t1))
    ax.broken_barh([(h(s0), h(s1) - h(s0)) for s0, s1 in segs], (y + 0.02, 0.16), color=INK)
    jobs = [(t(j['start_kst']), t(j['end_kst'])) for j in S['background_jobs'] if j.get('end_kst')]
    jobs = [(max(j0, t0), min(j1, t1)) for j0, j1 in jobs if j1 > t0 and j0 < t1]
    ax.broken_barh([(h(j0), max(h(j1) - h(j0), 0.04)) for j0, j1 in jobs], (y - 0.2, 0.16), color=CALC)
    for p in S['human_prompts']:
        tp = t(p['kst'])
        if t0 <= tp <= t1:
            ax.scatter([h(tp)], [y + 0.3], marker='v', s=170, color=ACC, edgecolor=INK, linewidth=0.8, zorder=4)
    for x, lab, row in ms:
        top = y + 0.44 + 0.28 * row
        ax.plot([x, x], [y - 0.22, top], color=MUTED, lw=1, zorder=1)
        right = x > 23
        ax.text(x - 0.08 if right else x + 0.08, top, lab, fontsize=17, color=INK, va='center', ha='right' if right else 'left')
# 2차의 API 오류 공백 표시
ax.text(3.25, -0.42, 'API 오류로 1.7 h 멈춤', fontsize=16, color=MUTED, va='center')
ax.set_xlim(-0.2, 25.2)
ax.set_ylim(-0.62, 2.62)
ax.set_yticks([1.45, 0])
ax.set_yticklabels([LANES[0][0], LANES[1][0]], fontsize=19, color=INK, fontweight='bold')
ax.tick_params(axis='y', length=0)
ax.set_xticks(range(0, 26, 2))
ax.set_xlabel('작업 지시 후 경과 시간 [h]', color=MUTED)
ax.tick_params(axis='x', colors=MUTED)
h1 = ax.scatter([], [], marker='v', s=170, color=ACC, edgecolor=INK, linewidth=0.8, label='사람 입력')
h2 = ax.fill_between([], [], color=INK, label='AI 작업(대화·도구 실행)')
h3 = ax.fill_between([], [], color=CALC, label='장시간 계산(백그라운드)')
ax.legend(handles=[h1, h2, h3], loc='lower right', ncol=3, frameon=False, fontsize=17, bbox_to_anchor=(1.0, -0.03))
fig.subplots_adjust(left=0.185, right=0.99, top=0.99, bottom=0.15)
fig.savefig(os.path.join(HERE, 'deck_img', 'chart_timeline.png'), facecolor=SURF)
print('ok')

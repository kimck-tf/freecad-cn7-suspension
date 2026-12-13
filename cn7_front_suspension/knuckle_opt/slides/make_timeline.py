# -*- coding: utf-8 -*-
"""작업 타임라인 PNG (timeline.json 만 읽는다). 세 작업(1·2차 최적화, 12-14 에 더한 3차 매끈한 형상)을
AI 가 실제로 일한 시간 축으로 그린다: 20분 이상 멈춘 구간(사람 입력 대기·장시간 계산 대기)은 잘라 내고 이어 붙인다(12-14 사용자 요청).
이정표 x 는 지시 후 경과 시간 [h] 으로 적고, 그리는 쪽에서 활성 시간 축으로 옮긴다."""
import json
import os
from datetime import datetime, timedelta

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, 'timeline.json'), encoding='utf-8'))
plt.rcParams.update({'font.family': 'Malgun Gothic', 'font.size': 18, 'axes.unicode_minus': False})
SURF, INK, MUTED, GRID = '#F5F5F0', '#13202F', '#4A5462', '#DADDD5'


def t(s, year='2026-'):
    s = s if s.startswith('2026') else year + s
    return datetime.strptime(s[:16], '%Y-%m-%d %H:%M')


LANES = [
    ('1차 · SIMP 위상최적화', 'opt1_SIMP', '2026-12-08 22:18', '2026-12-09 22:29', '#257DE0',
     [(0.0, '지시 · 계획 문서', 0), (7.04, '5 mm 합격안', 0), (15.84, 'drop_void 추가', 0),
      (20.14, '2.5 mm 채택안 -31 %', 1), (24.18, '3 mm·응력 확인', 0)], '계산·입력 대기'),
    ('2차 · 주조성 제약', 'opt2_castable', '2026-12-11 01:10', '2026-12-11 08:01', '#E8692E',
     [(0.0, '지시 → 높이장 방식 착수', 0), (5.93, 'c8_g 확정 -10 %', 1), (6.85, '최종 보고', 0)], 'API 오류로 멈춘 시간'),
    ('3차 · 매끈한 형상', 'opt3_smooth', '2026-12-13 10:11', '2026-12-14 01:11', '#7B5BD6',
     [(0.0, '요청 → 조각 끼우기', 1), (11.61, '폐기 → 거리장', 0, 'r'), (14.23, '3차 지정 -8 %', 1), (15.01, '강성·문서 보고', 0)],
     '렌더 판정 대기 10.2 h 포함'),
]
GAP = 1.4  # 레인 간격(위가 1차)
fig, ax = plt.subplots(figsize=(16.64, 5.4), dpi=100, facecolor=SURF)
ax.set_facecolor(SURF)
for s in ('top', 'right', 'left'):
    ax.spines[s].set_visible(False)
ax.spines['bottom'].set_color('#B9BEB6')
ax.grid(axis='x', color=GRID, lw=1)
ax.set_axisbelow(True)
for li, (name, key, a, b, col, ms, why) in enumerate(LANES):
    S = d['sessions'][key]
    t0, t1 = t(a), t(b)
    y = GAP * (len(LANES) - 1 - li)  # 위가 1차
    gaps = sorted((t(g0), t(g1)) for g0, g1, _ in S['idle_gaps_ge_20min'])
    cur = t0
    segs = []  # AI 활성 구간 = 창에서 20분 이상 공백을 뺀 나머지
    for g0, g1 in gaps:
        if g1 <= t0 or g0 >= t1:
            continue
        if g0 > cur:
            segs.append((cur, g0))
        cur = max(cur, g1)
    if cur < t1:
        segs.append((cur, t1))

    def act(tt):  # 경과 시각 → 활성 누적 시간 [h]
        return sum(max(0.0, (min(tt, s1) - s0).total_seconds()) for s0, s1 in segs if tt > s0) / 3600

    total = act(t1)
    wall = (t1 - t0).total_seconds() / 3600
    ax.barh(y, total, height=0.26, left=0, color=col, zorder=2)
    cuts = sorted({round(act(s0), 4) for s0, _ in segs[1:]})
    ax.vlines(cuts, y - 0.14, y + 0.14, color=SURF, lw=2.2, zorder=3)
    ax.text(total + 0.1, y, f'{total:.1f} h', fontsize=24, fontweight='bold', color=INK, va='center')
    ax.text(cuts[0] if cuts else 0, y - 0.3, f'뺀 시간 {wall - total:.1f} h ({why}, {len(cuts)}곳)',
            fontsize=16, color=MUTED, va='center')
    for p in S['human_prompts']:
        tp = t(p['kst'])
        if t0 <= tp <= t1:
            ax.scatter([act(tp)], [y + 0.27], marker='v', s=150, color=INK, zorder=4)
    for x, lab, row, *al in ms:  # al = ('r',) 이면 선 왼쪽에 적는다
        xa = act(t0 + timedelta(hours=x))
        top = y + 0.44 + 0.28 * row
        ax.plot([xa, xa], [y - 0.14, top], color=MUTED, lw=1, zorder=1)
        ax.text(xa - 0.04 if al else xa + 0.04, top, lab, fontsize=17, color=INK, va='center', ha='right' if al else 'left')
    print(name, f'active {total:.2f} h, wall {wall:.2f} h, cuts {len(cuts)}')
ax.set_xlim(-0.1, 8.6)
ax.set_ylim(-0.5, GAP * (len(LANES) - 1) + 0.86)
ax.set_yticks([GAP * (len(LANES) - 1 - i) for i in range(len(LANES))])
ax.set_yticklabels([ln[0] for ln in LANES], fontsize=19, color=INK, fontweight='bold')
ax.tick_params(axis='y', length=0)
ax.set_xticks(range(0, 9))
ax.set_xlabel('AI가 실제로 일한 시간 [h]  —  20분 이상 멈춘 구간은 빼고 이어 붙임, 막대의 흰 틈이 뺀 자리', color=MUTED)
ax.tick_params(axis='x', colors=MUTED)
h1 = ax.scatter([], [], marker='v', s=150, color=INK, label='사람 입력')
ax.legend(handles=[h1], loc='lower right', frameon=False, fontsize=17)
fig.subplots_adjust(left=0.185, right=0.99, top=0.99, bottom=0.14)
fig.savefig(os.path.join(HERE, 'deck_img', 'chart_timeline.png'), facecolor=SURF)
print('ok')

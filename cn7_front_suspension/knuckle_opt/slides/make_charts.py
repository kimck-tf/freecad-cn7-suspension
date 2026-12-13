# -*- coding: utf-8 -*-
"""슬라이드용 차트 PNG (stats.json 만 읽는다). TO 가상환경 python."""
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'deck_img')
d = json.load(open(os.path.join(HERE, 'stats.json'), encoding='utf-8'))

plt.rcParams.update({'font.family': 'Malgun Gothic', 'font.size': 18, 'axes.unicode_minus': False,
                     'axes.edgecolor': '#B9BEB6', 'axes.labelcolor': '#4A5462', 'xtick.color': '#4A5462',
                     'ytick.color': '#13202F', 'axes.linewidth': 1.0})
SURF, INK, MUTED, GRID = '#F5F5F0', '#13202F', '#4A5462', '#DADDD5'
COL = {'h25w2_vf19': '#257DE0', 'c8_g': '#E8692E', 'c12_e': '#00A887'}
NAME = {'h25w2_vf19': '1차 SIMP (-31 %)', 'c8_g': '2차 주조 8 mm (-10 %)', 'c12_e': '2차 주조 12 mm (-5 %)'}
PT = {'STRUT': '스트럿', 'LBJ': '볼조인트', 'TRE': '타이로드', 'CAL_U': '캘리퍼 상', 'CAL_L': '캘리퍼 하'}


def label(case):
    p, ax = case.rsplit('_', 1)
    return '%s %s' % (PT[p], ax)


def style(ax):
    ax.set_facecolor(SURF)
    for s in ('top', 'right', 'left'):
        ax.spines[s].set_visible(False)
    ax.grid(axis='x', color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.tick_params(axis='y', length=0)


# 1) 강성비 · 응력비 도트 플롯 (병진 15 케이스)
st = d['stiffness_ratio']['table_4mm']
sr = d['stress_ratio_p999']['table']
rows_k = [r for r in st['rows'] if '_R' not in r[0]]
rows_s = {r[0]: r for r in sr['rows']}
cases = [r[0] for r in rows_k]
n = len(cases)
ypos = {c: n - 1 - i for i, c in enumerate(cases)}
fig, axes = plt.subplots(1, 2, figsize=(16.64, 6.18), dpi=100, sharey=True, facecolor=SURF)
off = {'h25w2_vf19': 0.22, 'c8_g': 0.0, 'c12_e': -0.22}
for ax, title, data, xlim in ((axes[0], '입력점 강성비  (형상 / 원본, 1.0 이상이면 합격)', {r[0]: r[1:] for r in rows_k}, (0.9, 1.7)),
                              (axes[1], '응력비  (von Mises 99.9 백분위, 형상 / 원본)', {c: rows_s[c][2:] for c in cases}, (0.6, 1.9))):
    style(ax)
    if ax is axes[0]:
        ax.axvspan(xlim[0], 1.0, color='#F3D9CC', zorder=0)
    ax.axvline(1.0, color=INK, lw=2, zorder=1)
    for j, key in enumerate(('h25w2_vf19', 'c8_g', 'c12_e')):
        xs = [data[c][j] for c in cases]
        ys = [ypos[c] + off[key] for c in cases]
        ax.scatter(xs, ys, s=110, color=COL[key], edgecolor=SURF, linewidth=2, zorder=3, label=NAME[key])
    ax.set_xlim(*xlim)
    ax.set_title(title, fontsize=20, color=INK, loc='left', pad=14)
    for k in range(1, 5):
        ax.axhline(3 * k - 0.5, color='#C9CDC6', lw=1, zorder=0)
axes[0].set_yticks(range(n))
axes[0].set_yticklabels([label(c) for c in reversed(cases)])
axes[0].text(0.95, (n - 1) / 2, '불합격 영역', color='#A8481A', fontsize=18, va='center', ha='center', rotation=90)
axes[1].text(1.84, ypos['TRE_X'] + 0.22, '1.82', color=INK, fontsize=18, va='center', ha='left')
axes[1].text(1.62, ypos['TRE_Y'] + 0.22, '1.59', color=INK, fontsize=18, va='center', ha='left')
axes[0].text(1.645, ypos['CAL_U_X'] + 0.22, '1.63', color=INK, fontsize=18, va='center', ha='left')
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc='lower center', ncol=3, frameon=False, fontsize=19, bbox_to_anchor=(0.55, -0.005), handletextpad=0.3, columnspacing=2.0)
fig.subplots_adjust(left=0.105, right=0.985, top=0.9, bottom=0.165, wspace=0.08)
fig.savefig(os.path.join(OUT, 'chart_ratios.png'), facecolor=SURF)
plt.close(fig)

# 2) 후보 이동 경로: 질량 vs 최소 병진 강성비
cd = d['candidates_4mm']
rows = cd['rows']
fig, ax = plt.subplots(figsize=(11.2, 7.4), dpi=100, facecolor=SURF)
style(ax)
ax.grid(axis='y', color=GRID, lw=1)
ax.spines['left'].set_visible(True)
ax.axhspan(0.78, 1.0, color='#F3D9CC', zorder=0)
ax.axhline(1.0, color=INK, lw=2, zorder=1)
groups = {'h25w2_vf19': [r for r in rows if not r[0].startswith('c')],
          'c8_g': [r for r in rows if r[0].startswith('c8')],
          'c12_e': [r for r in rows if r[0].startswith('c12')]}
CNAME = {'h25w2_vf19': '1차 SIMP 후보 %d개', 'c8_g': '2차 8 mm 후보 %d개', 'c12_e': '2차 12 mm 후보 %d개'}
for key, rs in groups.items():
    xs = [r[2] for r in rs]
    ys = [r[4] for r in rs]
    ax.scatter(xs[:-1], ys[:-1], s=110, color=COL[key], edgecolor=SURF, linewidth=2, zorder=3, label=CNAME[key] % len(rs))
    ax.scatter(xs[-1:], ys[-1:], s=420, marker='*', color=COL[key], edgecolor=INK, linewidth=1.2, zorder=4)
ax.scatter([4.709], [1.0], s=160, marker='D', color='#8B929B', edgecolor=INK, linewidth=1.2, zorder=4, label='원본(쌍둥이) 4.709 kg')
ax.scatter([], [], s=320, marker='*', color='#FBFBF8', edgecolor=INK, linewidth=1.2, label='채택 형상')
ax.annotate('채택 3.245 kg · 1.059', (3.245, 1.0585), xytext=(3.43, 1.075), fontsize=18, color=INK, va='center',
            arrowprops=dict(arrowstyle='-', color=MUTED, lw=1.2))
ax.annotate('채택 4.227 kg · 1.026', (4.227, 1.026), xytext=(3.76, 1.15), fontsize=18, color=INK,
            arrowprops=dict(arrowstyle='-', color=MUTED, lw=1.2))
ax.annotate('4.452 kg · 1.023', (4.452, 1.0225), xytext=(4.36, 0.86), fontsize=18, color=INK,
            arrowprops=dict(arrowstyle='-', color=MUTED, lw=1.2))
ax.text(3.33, 0.795, '강성 미달 → 보정계수 되먹임 후 재최적화', color='#A8481A', fontsize=18, va='bottom')
ax.set_xlim(3.1, 4.85)
ax.set_ylim(0.78, 1.34)
ax.set_xlabel('질량 [kg]  (← 가벼움)')
ax.set_ylabel('15개 입력점 중 최소 강성비')
ax.legend(loc='upper right', frameon=False, fontsize=17, handletextpad=0.3, borderaxespad=0.2)
fig.subplots_adjust(left=0.11, right=0.98, top=0.97, bottom=0.12)
fig.savefig(os.path.join(OUT, 'chart_candidates.png'), facecolor=SURF)
plt.close(fig)
print('ok')

# -*- coding: utf-8 -*-
"""결과 보고서 HTML(단일 파일, 그림 내장) 생성 — 수치는 결과 json 에서 읽는다 (python 아무거나).
사용: python make_report_html.py   → REPORT_knuckle_lightweight.html
"""
import base64
import json
import math
import os

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def J(p):
    return json.load(open(os.path.join(KO, p), encoding='utf-8'))


def img(p):
    return 'data:image/png;base64,' + base64.b64encode(open(os.path.join(KO, p), 'rb').read()).decode()


FIN, OLD = 'h25w2_vf19', 'w2_vf19'             # 채택 형상(2.5 mm 격자)과 이전 최종안(5 mm 격자)
tw, op, og = J('fea/pipe/base/base_stiffness.json')['cases'], J('fea/pipe/%s/%s_stiffness.json' % (FIN, FIN))['cases'], J('fea/base/base_h4n_stiffness.json')['cases']
old = J('fea/pipe/%s/%s_stiffness.json' % (OLD, OLD))['cases']
cad, cad_old = J('geom/pipe/%s_cad.json' % FIN), J('geom/pipe/%s_cad.json' % OLD)
cl = J('geom/pipe/%s_clearance.json' % FIN)['clearance']
_sp = 'fea/pipe/%s_stress_compare.json' % FIN   # 응력 비교와 3 mm 메시 재확인은 해석이 끝났을 때만 싣는다
st = J(_sp) if os.path.exists(os.path.join(KO, _sp)) else None
_h3 = 'fea/pipe/%s_h3/%s_h3_stiffness.json' % (FIN, FIN)
tw3, op3 = (J('fea/pipe/base_h3/base_h3_stiffness.json')['cases'], J(_h3)['cases']) if os.path.exists(os.path.join(KO, _h3)) else (None, None)
V0, RHO = 666336.9855, 7.1e-6
M0, M1, M_OLD = V0 * RHO, cad['mass_kg'], cad_old['mass_kg']
NAME = {'STRUT': '스트럿 클램프', 'LBJ': '하부 볼조인트', 'TRE': '타이로드 엔드', 'CAL_U': '캘리퍼 러그(상)', 'CAL_L': '캘리퍼 러그(하)'}
trans = [k for k in tw if '_R' not in k]
ratio = {k: op[k]['k'] / tw[k]['k'] for k in tw}
kmin = min(trans, key=lambda k: ratio[k])


def label(k):
    p, d = k.rsplit('_', 1)
    return '%s %s' % (NAME[p], d)


SB = {s['job'][:-2]: s['cases'] for s in J('fea/pipe/strength_baseline.json')['shapes']}   # 조합 하중 검증(strength_baseline.py)


def sb_note(n):
    """접지점 조합 하중에서의 응력비·강성비 요약 문장 (/쌍둥이)"""
    c = SB[n]
    rng = lambda ks, key: (min(c[k][key] for k in ks), max(c[k][key] for k in ks))
    cor, vb = ('CORNER_2G_IN', 'CORNER_2G_OUT'), ('BUMP_3.5G', 'BRAKE_1.5G')
    return ('타이어 접지점 하중으로 조합해 보면(단위 하중 해석 결과의 중첩, 새 해석 없음) 선회 2 g 에서 응력이 %+.0f~%+.0f %% 높고 강성비는 %.2f~%.2f 입니다. '
            '제동 없는 전후력(휠 센터)에서는 응력 %+.0f %%, 강성비 %.2f 입니다. 수직 충격과 제동에서는 응력비 %.2f~%.2f, 강성비 %.2f~%.2f 입니다. '
            '최적화 하중에 없던 스트럿 클램프 모멘트 경로가 물러진 결과이고, 다시 최적화하지 않고 한계로 남겼습니다(보고서 md 8절).'
            % (tuple(100 * (v - 1) for v in rng(cor, 'stress_ratio')) + rng(cor, 'stiffness_ratio')
               + (100 * (c['WC_FX']['stress_ratio'] - 1), c['WC_FX']['stiffness_ratio']) + rng(vb, 'stress_ratio') + rng(vb, 'stiffness_ratio')))


# ---- 비 막대 그림 (SVG): 강성비와 응력비에 같이 쓴다
W, LX, RX, RH, TOP = 680, 150, 640, 24, 26


def bars(keys, val, hot, xm, aria, lab):
    sx = lambda v: LX + (RX - LX) * v / xm
    H = TOP + RH * len(keys) + 28
    svg = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, aria)]
    for t in (0, 0.5, 1.0, 1.5, 2.0):
        svg.append('<line class="grid%s" x1="%.1f" y1="%d" x2="%.1f" y2="%d"/>' % (' ref' if t == 1.0 else '', sx(t), TOP - 6, sx(t), H - 24))
        svg.append('<text class="tick" x="%.1f" y="%d" text-anchor="middle">%.1f</text>' % (sx(t), H - 8, t))
    svg.append('<text class="reflab" x="%.1f" y="14" text-anchor="middle">현재 수준 1.0</text>' % sx(1.0))
    for i, k in enumerate(keys):
        y = TOP + RH * i
        v = val[k]
        svg.append('<text class="lab" x="%d" y="%d" text-anchor="end">%s</text>' % (LX - 8, y + 15, lab(k)))
        svg.append('<rect class="bar%s" x="%.1f" y="%d" width="%.1f" height="14" rx="2"><title>%s %.3f</title></rect>'
                   % (' min' if k in hot else '', sx(0), y + 4, sx(min(v, xm)) - sx(0), lab(k), v))
        svg.append('<text class="val" x="%.1f" y="%d">%.3f</text>' % (sx(min(v, xm)) + 6, y + 15, v))
    svg.append('</svg>')
    return '\n'.join(svg)


SVG = bars(trans, ratio, {kmin}, 2.2, '입력점 15개의 강성비 막대 그림. 모두 1.0 이상이다.', label)


def rows(items):
    return '\n'.join('<tr>' + ''.join('<%s%s>%s</%s>' % (('th scope="row"', '', c, 'th') if j == 0 else ('td', ' class="n"' if isinstance(c, (int, float)) or c[:1].isdigit() or c[:1] in '−-+' else '', c, 'td'))
                                      for j, c in enumerate(r)) + '</tr>' for r in items)


ratio_old = {k: old[k]['k'] / tw[k]['k'] for k in tw}
stiff = rows([[label(k), '%.4g' % tw[k]['k'], '%.4g' % op[k]['k'], '%.3f' % ratio[k], '%.3f' % (op[k]['k'] / og[k]['k']),
               ('%.3f' % (op3[k]['k'] / tw3[k]['k'])) if op3 else '%.3f' % ratio_old[k]] for k in trans])
COL6 = '3 mm 메시' if op3 else '이전 최종안'
g = lambda v: '15 이상' if v >= 15 else '%.2f' % v
clear = rows([[n, g(cl[k]['base']), g(cl[k]['opt'])] for k, n in (('TieRodAssy_LH', '타이로드'), ('BrakePads_LH', '브레이크 패드'), ('BrakeDisc_LH', '브레이크 디스크'),
                                                            ('Hub_LH', '허브'), ('LowerArm_LH', '로어암'))])
slabel = lambda c: label(c) if '_R' not in c else '스트럿 모멘트 ' + c.split('_')[1]
if st:
    sr = {c: st['opt'][c]['p999'] / st['base'][c]['p999'] for c in st['base']}
    so = J('fea/pipe/stress_compare.json')          # 이전 최종안(5 mm 격자), 기준 해석은 같다
    sro = {c: so['opt'][c]['p999'] / so['base'][c]['p999'] for c in so['base']}
    _tre = [100 * (sr[c] - 1) for c in trans if c.startswith('TRE')]
    _oth = [100 * (sr[c] - 1) for c in trans if not c.startswith('TRE')]
    _mo = [sr[c] for c in sr if '_R' in c]
    TRE_LO, TRE_HI, OTH_LO, OTH_HI = min(_tre), max(_tre), min(_oth), max(_oth)
    cmax = max(trans, key=lambda c: st['opt'][c]['p999'])
    STRESS = ('''<p>강성 해석과 같은 18개 단위 하중(힘 1000 N, 스트럿 모멘트 1 kN·m)에서 von Mises 응력을 기준 형상과 채택 형상끼리 비교했습니다. 메시는 4 mm 이고, 선형 해석이라 응력비는 하중 크기와 무관합니다.</p>
  <p>타이로드 엔드에 힘을 주는 세 케이스에서 응력이 %+.0f~%+.0f %% 올랐습니다. 나머지 병진 12개는 %+.0f~%+.0f %% 범위로 기준과 비슷하고, 스트럿 모멘트 세 케이스는 %.1f~%.1f배입니다. 절대값이 가장 큰 병진 케이스는 %s(%.1f MPa, 기준의 %.2f배)입니다.</p>
  <figure><div class="scroll">''' % (TRE_LO, TRE_HI, OTH_LO, OTH_HI, min(_mo), max(_mo), slabel(cmax), st['opt'][cmax]['p999'], sr[cmax])
              + bars(list(sr), sr, {c for c in sr if sr[c] > 1.2}, 2.5, '18개 하중 케이스의 응력비 막대 그림. 타이로드 엔드 세 케이스와 스트럿 모멘트 세 케이스가 1.2 를 넘는다.', slabel)
              + '''</div><figcaption>응력비 = 채택 형상 응력 ÷ 기준 형상 응력. 1.0 보다 크면 응력이 오른 것입니다. 주황 막대는 20 % 넘게 오른 케이스입니다.</figcaption></figure>
  <figure style="margin-top:12px"><div class="scroll"><img src="''' + img('fea/pipe/%s_stress.png' % FIN) + '''" alt="타이로드 엔드 X, Y, Z 세 케이스의 von Mises 응력 분포를 기준 형상과 채택 형상으로 나란히 그린 그림. 기준 형상은 굵은 암 하나에 응력이 고르게 퍼져 있고, 채택 형상은 암이 두 갈래로 갈라져 가지와 뿌리 쪽이 더 진하다."></div><figcaption>타이로드 엔드 세 케이스의 응력 분포를 두 방향에서 본 것입니다. 줄마다 기준과 채택 형상이 같은 색 눈금을 쓰고, 눈금 상한은 두 형상의 99.9 백분위 중 큰 값입니다. 회색은 통계에서 뺀 구속·하중 구역입니다. 기준 형상의 굵은 암 하나가 채택 형상에서는 가는 두 갈래로 바뀌었고, 응력은 그 가지와 뿌리에 모입니다.</figcaption></figure>
  <figure style="margin-top:12px"><div class="scroll"><img src="''' + img('fea/pipe/%s_stress2.png' % FIN) + '''" alt="하부 캘리퍼 러그 Z 케이스와 스트럿 모멘트 RY 케이스의 von Mises 응력 분포를 기준 형상과 채택 형상으로 나란히 그린 그림. 러그 케이스는 두 형상 모두 러그 암에 응력이 모이고, 모멘트 케이스는 채택 형상의 스트럿 클램프 아래가 훨씬 진하다."></div><figcaption>위: 병진 케이스 중 절대값이 가장 큰 하부 캘리퍼 러그 Z. 두 형상 모두 러그 암에 응력이 모이고 수준도 비슷합니다. 아래: 응력비가 가장 큰 스트럿 모멘트 RY(판정 제외 항목). 클램프 아래 살을 덜어 낸 자리에서 응력이 약 두 배입니다.</figcaption></figure>
  <h3>수치</h3>
  <div class="tablewrap"><table>
    <thead><tr><th>케이스</th><th class="n">기준 [MPa]</th><th class="n">채택 [MPa]</th><th class="n">응력비</th><th class="n">채택 최대 [MPa]</th><th class="n">이전 최종안 응력비</th></tr></thead>
    <tbody>
''' + rows([[slabel(c), '%.1f' % st['base'][c]['p999'], '%.1f' % st['opt'][c]['p999'], '%.2f' % sr[c], '%.1f' % st['opt'][c]['max'], '%.2f' % sro[c]] for c in sr]) + '''
    </tbody></table></div>
  <p class="note" style="margin-top:8px">기준과 채택 열은 99.9 백분위 값입니다. 구속과 하중이 걸리는 절점 둘레 4 mm 는 통계에서 뺐습니다. 절점 하나의 최대값은 메시와 면 처리에 민감해 판단에는 99.9 백분위를 썼고, 최대값은 참고로 적었습니다.</p>
  <p class="note">강성만 제약한 최적화라 응력은 결과로 따라 나온 값입니다. 실제 하중 조건으로 강도와 피로를 평가하지는 않았습니다.</p>''')
else:
    STRESS = ('<p>채택 형상의 응력 비교는 아직 계산하지 못했습니다. 해석이 PC 메모리 부족으로 중단됐습니다. '
              '이전 최종안(5 mm 격자)에서는 같은 단위 하중에서 타이로드 케이스 +47~57 %, 하부 캘리퍼 러그 Z +37 % 였습니다.</p>')


def _m(n):
    return '%.3f' % J('geom/pipe/%s_cad.json' % n)['mass_kg']


def _r(n):
    c = J('fea/pipe/%s/%s_stiffness.json' % (n, n))['cases']
    return '%.3f' % min(c[k]['k'] / tw[k]['k'] for k in trans)


cand = [('5 mm', '체적률 0.20', '3.294', '0.918', 'bad', '2개 미달'), ('5 mm', '체적률 0.20 + 살 붙임 0.15 mm', '3.382', '1.033', 'ok', '합격'),
        ('5 mm', '가중치 보정 1회, 체적률 0.20', '3.293', '1.102', 'ok', '합격'), ('5 mm', '가중치 보정 1회, 체적률 0.19', '3.207', '0.937', 'bad', '1개 미달'),
        ('5 mm', '가중치 보정 2회, 체적률 0.19', _m(OLD), _r(OLD), 'ok', '합격 (이전 최종안)'),
        ('2.5 mm', '체적률 0.23', _m('h25_vf23'), _r('h25_vf23'), 'ok', '합격, 여유 과다'),
        ('2.5 mm', '가중치 보정 1회, 체적률 0.19', _m('h25w1_vf19'), _r('h25w1_vf19'), 'ok', '합격, 여유 0.9 %'),
        ('2.5 mm', '가중치 보정 2회, 체적률 0.19', _m(FIN), _r(FIN), 'pick', '채택')]
cands = '\n'.join('<tr%s><th scope="row">%s</th><td>%s</td><td class="n">%s</td><td class="n">%s</td><td><span class="pill %s">%s</span></td></tr>'
                  % ((' class="picked"' if c[4] == 'pick' else '',) + c) for c in cand)
mom = ', '.join('%s %.2f' % (k.split('_')[1], ratio[k]) for k in tw if '_R' in k)
MESH3 = ('3 mm 로 다시 풀어도 최소값은 %.3f 입니다.' % min(op3[k]['k'] / tw3[k]['k'] for k in trans)) if op3 else \
    '채택 형상의 3 mm 메시 재확인은 PC 메모리 부족으로 해석이 중단돼 아직 없습니다(이전 최종안에서는 4 mm 와 3 mm 의 최소값이 같았습니다).'

# ---- 두 번째 최적화(주조성 제약): 8 mm 채택 형상과 12 mm 비교 형상. 수치는 cast_table.py 와 같은 파일에서 읽는다
C8, C12 = 'c8_g', 'c12_e'
SH = (FIN, C8, C12)
rc = {n: {k: J('fea/pipe/%s/%s_stiffness.json' % (n, n))['cases'][k]['k'] / tw[k]['k'] for k in tw} for n in SH}
b3 = J('fea/pipe/base_h3/base_h3_stiffness.json')['cases']
rc3 = {n: {k: J('fea/pipe/%s_h3/%s_h3_stiffness.json' % (n, n))['cases'][k]['k'] / b3[k]['k'] for k in tw} for n in (C8, C12)}
kc8 = J('fea/pipe/%s/%s_stiffness.json' % (C8, C8))['cases']
mc = {n: J('geom/pipe/%s_cad.json' % n)['mass_kg'] for n in ('base',) + SH}
cc = {n: J('geom/pipe/%s_castcheck.json' % n) for n in ('base',) + SH}
sc = {n: J('fea/pipe/%s_stress_compare.json' % n) for n in SH}
qs = {n: {c: sc[n]['opt'][c]['p999'] / sc[n]['base'][c]['p999'] for c in sc[n]['base']} for n in SH}
clc = {n: J('geom/pipe/%s_clearance.json' % n)['clearance'] for n in (C8, C12)}
pct = lambda v, d=1: ('%+.*f %%' % (d, v)).replace('-', '−')
dm2 = {n: 100 * (mc[n] / mc['base'] - 1) for n in SH}
kmn = {n: min(trans, key=rc[n].get) for n in SH}
tp, dy, th = ({n: cc[n][key] for n in cc} for key in ('topology', 'draw_y', 'thickness'))
moms = [k for k in tw if '_R' in k]
# ---- 세 번째 결과(매끈한 최종 형상, 거리장 방식 — HANDOFF 17절): 두 번째 8 mm 형상을 한 장의 매끈한 표면으로 다시 만든 것.
#      보여 주기 메시는 c8_g_sdf5, 해석은 같은 장에 가공 여유를 남겨 두 번째와 같은 경로로 깎은 솔리드 c8_g_sdf5_fe
C3, SD = 'c8_g_sdf5_fe', J('geom/pipe/c8_g_sdf5.json')
mc[C3] = J('geom/pipe/%s_cad.json' % C3)['mass_kg']
dm2[C3] = 100 * (mc[C3] / mc['base'] - 1)
rc[C3] = {k: J('fea/pipe/%s/%s_stiffness.json' % (C3, C3))['cases'][k]['k'] / tw[k]['k'] for k in tw}
kmn[C3] = min(trans, key=rc[C3].get)
gm3 = {n: math.exp(sum(math.log(rc[n][k]) for k in trans) / len(trans)) for n in (C8, C3)}
d3 = {k: 100 * (rc[C3][k] / rc[C8][k] - 1) for k in tw}
ok3 = sum(rc[C3][k] >= 1.0 for k in trans)
cc3, cl3 = J('geom/pipe/%s_castcheck.json' % C3), J('geom/pipe/c8_g_sdf5_clearance.json')


def cmp_row(name, base, f):
    return [name, base] + [f(n) for n in SH]


CMP = rows([
    cmp_row('질량 [kg]', '%.3f' % mc['base'], lambda n: '%.3f' % mc[n]),
    cmp_row('질량 변화', '—', lambda n: pct(dm2[n])),
    cmp_row('병진 최소 강성비', '1.000', lambda n: '%.3f (%s)' % (rc[n][kmn[n]], label(kmn[n]))),
    cmp_row('스트럿 모멘트 강성비 RX / RY / RZ (판정 제외)', '1.000', lambda n: ' / '.join('%.3f' % rc[n][k] for k in moms)),
    cmp_row('응력비, 병진 15개 범위', '1.00', lambda n: '%.2f~%.2f' % (min(qs[n][c] for c in trans), max(qs[n][c] for c in trans))),
    cmp_row('응력비, 타이로드 X / Y / Z', '1.00', lambda n: ' / '.join('%.2f' % qs[n]['TRE_' + a] for a in 'XYZ')),
    cmp_row('응력비, 스트럿 모멘트 RX / RY / RZ', '1.00', lambda n: ' / '.join('%.2f' % qs[n][k] for k in moms)),
    cmp_row('덩어리 / 내부 공동', '%d / %d' % (tp['base']['bodies'], tp['base']['cavities']), lambda n: '%d / %d' % (tp[n]['bodies'], tp[n]['cavities'])),
    cmp_row('관통 구멍 수 (기능 구멍 포함)', '%d' % tp['base']['through_holes'], lambda n: '%d' % tp[n]['through_holes']),
    cmp_row('기능 구멍 외 관통 개구부', '%d (원본)' % tp['base']['through_holes_not_functional'], lambda n: '%d' % tp[n]['new_openings']),
    cmp_row('기준보다 Y 구간이 많은 기둥', '—', lambda n: '%d' % dy[n]['columns_with_more_intervals_than_base']),
    cmp_row('판정 대상 벽 두께 최소 / 1 % / 5 % [mm]', '%.1f / %.1f / %.1f' % (th['base']['min'], th['base']['p1'], th['base']['p5']),
            lambda n: '%.1f / %.1f / %.1f' % (th[n]['min'], th[n]['p1'], th[n]['p5'])),
    cmp_row('8 mm 미만 표본', '%.2f %%' % (100 * th['base']['frac_below_8']), lambda n: '%.2f %%' % (100 * th[n]['frac_below_8'])),
    cmp_row('12 mm 미만 표본', '%.2f %%' % (100 * th['base']['frac_below_12']), lambda n: '%.2f %%' % (100 * th[n]['frac_below_12']))])
SUMMARY = rows([['기준 형상', '%.3f' % mc['base'], '—', '1.000', '%d (원본)' % tp['base']['through_holes_not_functional']]] +
               [[nm, '%.3f' % mc[n], pct(dm2[n]), '%.3f' % rc[n][kmn[n]], '%d' % tp[n]['new_openings']]
                for n, nm in ((FIN, '첫 번째 (SIMP 위상최적화)'), (C8, '두 번째, 최소 두께 8 mm'), (C12, '두 번째, 최소 두께 12 mm'))] +
               [['세 번째 (두 번째 8 mm 의 매끈한 형상)', '%.3f' % mc[C3], pct(dm2[C3]), '%.3f' % rc[C3][kmn[C3]], '%d' % cc3['topology']['new_openings']]])
STIFF2 = rows([[label(k), '%.4g' % tw[k]['k'], '%.3f' % rc[FIN][k], '%.4g' % kc8[k]['k'], '%.3f' % rc[C8][k], '%.3f' % rc3[C8][k], '%.3f' % rc[C12][k], '%.3f' % rc3[C12][k]] for k in trans])
STRESS2 = rows([[slabel(c), '%.1f' % sc[C8]['base'][c]['p999'], '%.2f' % qs[FIN][c], '%.1f' % sc[C8]['opt'][c]['p999'], '%.2f' % qs[C8][c],
                 '%.1f' % sc[C12]['opt'][c]['p999'], '%.2f' % qs[C12][c]] for c in qs[C8]])
CLEAR2 = rows([[nm, g(clc[C8][k]['base']), g(clc[C8][k]['opt']), g(clc[C12][k]['opt'])] for k, nm in (('TieRodAssy_LH', '타이로드'), ('BrakePads_LH', '브레이크 패드'), ('BrakeDisc_LH', '브레이크 디스크'),
                                                                                                ('Hub_LH', '허브'), ('LowerArm_LH', '로어암'))])
cand2 = [('c8_a', '8 mm, 1차', '공동 1, 관통 구멍 14, 두께 최소 2.2 mm', 'bad', '불합격'), ('c12_a', '12 mm, 1차', '관통 구멍 14', 'bad', '불합격'),
         ('c8_c', '8 mm, 2차 (체결부 둘레 원본 살 유지)', '새 개구부 0, 8 mm 미만 1.1 %', 'bad', '강성 3개 미달'),
         ('c12_b', '12 mm, 2차', '공동 0, 12 mm 미만 7.2 %', 'bad', '강성 5개 미달'),
         ('c8_d', '8 mm, 3차 (가는 살 제거)', '새 개구부 1, 리브 폭 7.0~8.0 mm', 'bad', '강성 미달, 새 개구부'),
         ('c8_e', '8 mm, 4차 (치수 겨냥 9.0 / 8.5 mm)', '새 개구부 0, 8 mm 미만 0.2 %', 'ok', '합격, 여유 과다'),
         ('c12_d', '12 mm, 3차 (치수 겨냥 13.0 / 12.5 mm)', '새 개구부 0, 12 mm 미만 0.01 %', 'ok', '합격, 여유 과다'),
         ('c8_f', '8 mm, 5차 (보정)', '새 개구부 0, 8 mm 미만 0.05 %', 'bad', '1개 0.3 % 미달'),
         (C8, '8 mm, 6차 (보정)', '새 개구부 0, 8 mm 미만 %.2f %%' % (100 * th[C8]['frac_below_8']), 'pick', '채택'),
         (C12, '12 mm, 4차 (보정)', '새 개구부 0, 12 mm 미만 %.2f %%' % (100 * th[C12]['frac_below_12']), 'pick', '비교용')]
CANDS2 = '\n'.join('<tr%s><th scope="row"><code>%s</code></th><td>%s</td><td class="n">%s</td><td class="n">%s</td><td>%s</td><td><span class="pill %s">%s</span></td></tr>'
                   % (' class="picked"' if c[3] == 'pick' else '', c[0], c[1], _m(c[0]), _r(c[0]), c[2], c[3], c[4]) for c in cand2)
SVG2 = bars(trans, rc[C8], {kmn[C8]}, 2.2, '8 mm 형상의 입력점 15개 강성비 막대 그림. 모두 1.0 이상이다.', label)
SVG2S = bars(list(qs[C8]), qs[C8], {c for c in qs[C8] if qs[C8][c] > 1.2}, 2.5, '8 mm 형상의 18개 하중 케이스 응력비 막대 그림. 병진 15개는 1.2 아래이고 스트럿 모멘트 세 케이스만 1.2 를 넘는다.', slabel)
_t8, _t12 = th[C8], th[C12]
SECOND = f'''
<div class="part" id="second">
  <div class="eyebrow">두 번째 최적화 · 2026-12-11</div>
  <h2>주조성 제약을 넣은 형상 최적화</h2>
  <p>첫 번째 결과는 암이 여러 갈래로 갈라지고 창이 뚫린 형상이라 주조하기 어렵습니다. 같은 목적과 강성 제약에 주조성 제약 네 가지를 더해 다시 풀었습니다.</p>
</div>

<section class="brief">
  <h3>두 번째 최적화 작업 조건</h3>
  <blockquote>
    <p>CN7_FrontSuspension.FCStd 의 "LH 너클(주조)"에 대해 두 번째 형상 최적화를 진행하자.</p>
    <p>[유지] 첫 번째 최적화 작업 조건 전부</p>
    <ul><li>목적: 질량 최소화</li><li>제약: 각 입력점의 입력점강성 ≥ 현재(원본) 수준</li><li>볼팅부·휠 체결부는 비설계 영역으로 보존</li><li>메싱·해석은 PrePoMax + CalculiX</li></ul>
    <p>[추가] 주조성 제약</p>
    <ol><li>단일 중실체: 하나로 이어진 중실(solid) 주조품이어야 하며 내부 공동은 금지한다.</li>
      <li>관통 개구부 금지: 원본의 기능 구멍(허브 보어, 볼트 구멍, 테이퍼 구멍, 클램프 슬릿) 외에 살을 관통하는 창을 새로 만들지 않는다. 암이 여러 갈래로 갈라지는 트러스형 형상은 불가 (첫 번째 결과의 타이로드 암 같은 형태).</li>
      <li>살빼기는 외곽 단면 축소와, 금형 빼기 방향으로 열린 비관통 포켓(리브·웹 구조)만 허용한다.</li>
      <li>최소 두께: 설계 영역의 모든 벽·리브·웹 두께 ≥ 8 mm. 비교용으로 12 mm 조건도 풀어 질량 차이를 확인한다.</li></ol>
    <p>[진행]</p>
    <ul><li>현 PC 의 SIMP 위상최적화가 1~4번 제약을 다룰 수 있는지 먼저 검토하고, 안 되면 대안(솔버 확장, 형상 최적화 등)을 제안한 뒤 진행한다.</li>
      <li>최종 형상에서 관통 개구부 유무와 최소 두께를 실측해 제약 충족을 확인하고, 첫 번째 최적화 결과와 질량·강성비·응력비를 같은 표로 비교한다.</li></ul>
  </blockquote>
  <p class="note">2026-12-10 입력 프롬프트 원문 그대로입니다.</p>
</section>

<section class="tiles" aria-label="두 번째 최적화 핵심 결과">
  <div class="tile lead"><div class="k">질량, 최소 두께 8 mm</div><div class="v">{mc[C8]:.3f} <small>kg</small></div><div class="s">기준 {mc['base']:.3f} kg 대비 <b>{pct(dm2[C8])}</b></div></div>
  <div class="tile"><div class="k">질량, 최소 두께 12 mm</div><div class="v">{mc[C12]:.3f} <small>kg</small></div><div class="s">{pct(dm2[C12])}, 8 mm 보다 {1000 * (mc[C12] - mc[C8]):.0f} g 무거움</div></div>
  <div class="tile"><div class="k">최소 강성비 (8 mm)</div><div class="v">{rc[C8][kmn[C8]]:.3f}</div><div class="s">{label(kmn[C8])}, 병진 15개 모두 1.0 이상</div></div>
  <div class="tile"><div class="k">새 관통 개구부 · 내부 공동</div><div class="v">{tp[C8]['new_openings']} <small>· {tp[C8]['cavities']}</small></div><div class="s">첫 번째 결과는 개구부 {tp[FIN]['new_openings']}개</div></div>
</section>

<section class="caution">
  <h3>먼저 알아둘 점</h3>
  <ol>
    <li><b>"모든 벽 ≥ 8 mm"를 완전히 채우지는 못했습니다.</b> 판정 대상 벽 표본의 {100 * _t8['frac_below_8']:.2f} % 가 8 mm 아래이고, 가장 얇은 곳은 스트럿 클램프 아래 리브 끝 두 군데로 {_t8['min']:.1f}~7.2 mm 입니다. 12 mm 조건은 {100 * _t12['frac_below_12']:.2f} % 가 12 mm 아래이고 최소 {_t12['min']:.1f} mm 입니다. 손으로 다듬어야 할 곳입니다.</li>
    <li><b>체결부 자체의 원본 벽은 판정에서 따로 셌습니다.</b> 보어 링 5 mm, 허브 볼트 보스 5.8 mm, 클램프 면판 5.5 mm 는 비설계 영역의 원본 치수라 그대로입니다.</li>
    <li><b>빼기 방향은 Y(허브 축) 하나로 정했습니다.</b> 구배, 필렛, 분할선, 코어 설계는 넣지 않았습니다. 원본 형상도 Y 방향으로는 언더컷이 있어 실제 금형 분할은 다를 수 있습니다.</li>
    <li><b>스트럿 모멘트 강성은 첫 번째와 같이 판정에서 뺐습니다.</b> 8 mm 형상에서 {', '.join('%s %.2f' % (k.split('_')[1], rc[C8][k]) for k in moms)} 입니다.</li>
    <li><b>선회와 전후 하중에서는 원본보다 나쁩니다.</b> {sb_note(C8)}</li>
    <li><b>강도와 피로는 검토하지 않았습니다.</b> 최적 형상의 메싱은 첫 번째와 같이 gmsh 입니다.</li>
  </ol>
</section>

<section>
  <h2>형상 (두 번째)</h2>
  <figure><div class="scroll"><img src="{img('geom/pipe/render_c8_g_c12_e.png')}" alt="너클 네 가지를 네 방향에서 본 음영 그림. 위에서부터 기준 형상, 첫 번째 결과, 두 번째 8 mm, 두 번째 12 mm. 첫 번째 결과는 타이로드 암과 캘리퍼 암이 갈라져 창이 뚫려 있고, 두 번째 형상들은 암이 한 덩어리이며 겉에 얕은 포켓만 있다."></div><figcaption>위에서부터 기준 형상 {mc['base']:.3f} kg, 첫 번째 결과 {mc[FIN]:.3f} kg, 두 번째 8 mm {mc[C8]:.3f} kg, 두 번째 12 mm {mc[C12]:.3f} kg. 두 번째 형상은 암이 갈라지지 않고 창이 없습니다.</figcaption></figure>
  <figure style="margin-top:12px"><div class="scroll"><img src="{img('geom/pipe/sections_c8_g.png')}" alt="8 mm 형상의 단면 다섯 개를 기준 형상의 윤곽선과 겹쳐 그린 그림. 타이로드 암은 I 형 단면, 스트럿 목은 H 형 단면이고, 포켓은 모두 Y 방향으로 열려 있다."></div><figcaption>8 mm 형상의 단면입니다. 회색이 최적 형상, 파란 선이 기준 형상이고 Y 가 금형 빼기 방향입니다. 타이로드 암은 I 형, 스트럿 목은 H 형 단면이 됐고 포켓은 ±Y 로 열려 있습니다.</figcaption></figure>
</section>

<section>
  <h2>SIMP 위상최적화로 풀 수 있는가</h2>
  <p>현 PC 의 SIMP 코드(밀도 + 필터 + Heaviside 투영)는 네 제약을 다루지 못합니다.</p>
  <div class="tablewrap"><table>
    <thead><tr><th>제약</th><th>현 SIMP 코드</th><th>첫 번째 결과에서 잰 값</th></tr></thead>
    <tbody>
      <tr><th scope="row">1. 단일 중실체</th><td>연결성과 공동을 제약하는 항이 없음</td><td>덩어리 {tp[FIN]['bodies']}, 공동 {tp[FIN]['cavities']} (보장은 아님)</td></tr>
      <tr><th scope="row">2. 관통 개구부 금지</th><td>트러스형이 나오는 것이 본래 성질</td><td>기능 구멍 외 개구부 {tp[FIN]['new_openings']}개</td></tr>
      <tr><th scope="row">3. 빼기 방향 포켓만</th><td>빼기 방향 개념이 없음</td><td>기준보다 Y 구간이 많은 기둥 {dy[FIN]['columns_with_more_intervals_than_base']:,}개</td></tr>
      <tr><th scope="row">4. 최소 두께</th><td>필터 반경은 하한을 보장하지 않음</td><td>8 mm 미만 표본 {100 * th[FIN]['frac_below_8']:.1f} %</td></tr>
    </tbody></table></div>
  <p style="margin-top:10px">그래서 <b>빼기 방향 Y 의 높이장으로 형상을 표현하는 주조 형상 최적화</b>를 새로 만들어 풀었습니다. Y 기둥마다 살이 한 구간뿐이라 제약 1과 3이 표현 자체로 성립하고, 윤곽을 이어진 뼈대에서 자라는 폭으로 표현해 제약 2가, 높이와 폭에 하한을 두어 제약 4가 성립합니다.</p>
  <p class="note">SIMP 에 주조 방향 투영을 더하는 솔버 확장도 검토했습니다. 언더컷은 막지만 관통 창과 갈라지는 암은 막지 못하고, 동결된 위상최적화 저장소의 정식화를 바꿔야 해서 채택하지 않았습니다. 저장소는 고치지 않았고 유한요소와 솔버 모듈만 불러 썼습니다.</p>
</section>

<section>
  <h2>첫 번째 결과와의 비교</h2>
  <p>강성비와 응력비는 기준 형상 대비 값이고 메시는 모두 4 mm 입니다. 주조성 항목은 세 형상과 기준 형상을 같은 스크립트로 쟀습니다.</p>
  <div class="tablewrap"><table>
    <thead><tr><th>항목</th><th class="n">기준</th><th class="n">첫 번째 (SIMP)</th><th class="n">두 번째 8 mm</th><th class="n">두 번째 12 mm</th></tr></thead>
    <tbody>
{CMP}
    </tbody></table></div>
  <p class="note" style="margin-top:8px">주조성 제약의 질량 비용은 8 mm 조건에서 {mc[C8] - mc[FIN]:.2f} kg 입니다. 기준 형상의 12 mm 미만 {100 * th['base']['frac_below_12']:.1f} % 는 원본 자체에 8~12 mm 벽이 많다는 뜻이고, 12 mm 조건에서 경량화 여지가 작은 이유입니다.</p>
  <p class="note">기준 형상의 관통 구멍이 하나 더 많은 것은 허브 볼트 4번 구멍과 보어 사이의 0.5 mm 벽 조각이 고리를 이루기 때문입니다. 두 번째 형상에서는 이 조각이 가는 살 제거로 없어졌습니다.</p>
</section>

<section>
  <h2>입력점 강성 (두 번째)</h2>
  <figure><div class="scroll">{SVG2}</div><figcaption>8 mm 형상의 강성비입니다. 주황 막대가 가장 여유가 적은 케이스입니다.</figcaption></figure>
  <h3>수치</h3>
  <div class="tablewrap"><table>
    <thead><tr><th>입력점, 방향</th><th class="n">기준 k [N/mm]</th><th class="n">첫 번째 강성비</th><th class="n">8 mm k [N/mm]</th><th class="n">8 mm 강성비</th><th class="n">8 mm, 3 mm 메시</th><th class="n">12 mm 강성비</th><th class="n">12 mm, 3 mm 메시</th></tr></thead>
    <tbody>
{STIFF2}
    </tbody></table></div>
  <p class="note" style="margin-top:8px">3 mm 메시로 다시 풀어도 병진 최소 강성비는 8 mm 형상 {min(rc3[C8][k] for k in trans):.3f}, 12 mm 형상 {min(rc3[C12][k] for k in trans):.3f} 로 4 mm 결과와 같습니다.</p>
</section>

<section>
  <h2>주조성 실측</h2>
  <p>최종 솔리드의 표면 메시에서 쟀습니다.</p>
  <ul>
    <li><b>위상</b>: 1 mm 복셀로 덩어리 수, 밀폐 공동 수, 관통 구멍 수를 셉니다. 기능 구멍 9개(보어, 허브 볼트 4, 스트럿 볼트 2, 테이퍼 2)를 메운 뒤에도 남는 관통 구멍이 기능 구멍 외 개구부입니다. 두 형상 모두 0개입니다.</li>
    <li><b>빼기 방향</b>: Y 기둥마다 살 구간 수를 세어 기준 형상과 기둥별로 비교합니다. 8 mm 형상에서 기준보다 구간이 많은 기둥은 {dy[C8]['columns']:,}개 중 {dy[C8]['columns_with_more_intervals_than_base']}개({100 * dy[C8]['columns_with_more_intervals_than_base'] / dy[C8]['columns']:.1f} %)이고, 가장 큰 조각이 23 mm² 입니다. 원본에도 있는 허브 플랜지 판 아래 오목부의 가장자리가 1~3 mm 옮겨진 띠입니다.</li>
    <li><b>두께</b>: 설계 영역 표면의 표본점에서 안쪽 법선으로 광선을 쏘아 마주 보는 면까지의 거리를 잽니다. 8 mm 형상의 판정 대상 벽은 1 백분위 {_t8['p1']:.1f} mm, 5 백분위 {_t8['p5']:.1f} mm 입니다.</li>
    <li><b>따로 센 벽</b>: 양쪽 면이 모두 원본 표면이거나 체결부, 가공면, 설계 공간 경계인 벽은 늘릴 수 없는 벽으로, 한쪽만 그런 면이고 기준 형상의 같은 자리 벽보다 얇지 않은 벽은 원본에서 물려받은 벽으로 따로 셌습니다. 8 mm 미만 표본이 각각 {_t8['original_wall_below']}개와 {_t8['inherited_wall_below']:,}개입니다(12 mm 형상은 12 mm 미만 {_t12['original_wall_below']:,}개와 {_t12['inherited_wall_below']:,}개).</li>
  </ul>
</section>

<section>
  <h2>거쳐 온 후보 (두 번째)</h2>
  <div class="tablewrap"><table>
    <thead><tr><th>실행</th><th>조건</th><th class="n">질량 [kg]</th><th class="n">최소 강성비</th><th>주조성 실측</th><th>판정</th></tr></thead>
    <tbody>
{CANDS2}
    </tbody></table></div>
  <p class="note" style="margin-top:8px">2.5 mm 복셀 해석은 살 붙임을 한 실제 형상보다 강성비를 낮게 봅니다(8 mm 조건 10~36 %, 12 mm 조건 3~25 %). 그 차이를 케이스별 보정계수로 되먹여 다시 최적화했습니다. 1차와 2차 후보의 실측은 당시의 옛 실측 스크립트 값입니다.</p>
</section>

<section>
  <h2>이웃 부품과의 틈 (두 번째)</h2>
  <p>조향 37자세에서 가장 가까운 거리입니다. 두 형상 모두 "원본 틈과 5 mm 중 작은 값"보다 0.5 mm 넘게 좁아진 이웃이 없습니다.</p>
  <div class="tablewrap"><table>
    <thead><tr><th>이웃 부품</th><th class="n">원본 [mm]</th><th class="n">8 mm [mm]</th><th class="n">12 mm [mm]</th></tr></thead>
    <tbody>
{CLEAR2}
    </tbody></table></div>
</section>

<section>
  <h2>응력 비교 (두 번째)</h2>
  <p>강성 해석과 같은 18개 단위 하중에서 von Mises 99.9 백분위를 기준 형상과 비교했습니다. 8 mm 형상은 병진 15개가 {min(qs[C8][c] for c in trans):.2f}~{max(qs[C8][c] for c in trans):.2f}배이고, 첫 번째 결과에서 {min(qs[FIN]['TRE_' + a] for a in 'XYZ'):.2f}~{max(qs[FIN]['TRE_' + a] for a in 'XYZ'):.2f}배였던 타이로드 세 케이스가 {min(qs[C8]['TRE_' + a] for a in 'XYZ'):.2f}~{max(qs[C8]['TRE_' + a] for a in 'XYZ'):.2f}배로 내려갔습니다. 스트럿 모멘트 세 케이스(판정 제외)는 {min(qs[C8][k] for k in moms):.1f}~{max(qs[C8][k] for k in moms):.1f}배로 첫 번째와 비슷합니다.</p>
  <figure><div class="scroll">{SVG2S}</div><figcaption>8 mm 형상의 응력비입니다. 주황 막대는 20 % 넘게 오른 케이스입니다.</figcaption></figure>
  <h3>수치</h3>
  <div class="tablewrap"><table>
    <thead><tr><th>케이스</th><th class="n">기준 [MPa]</th><th class="n">첫 번째 응력비</th><th class="n">8 mm [MPa]</th><th class="n">8 mm 응력비</th><th class="n">12 mm [MPa]</th><th class="n">12 mm 응력비</th></tr></thead>
    <tbody>
{STRESS2}
    </tbody></table></div>
  <p class="note" style="margin-top:8px">구속과 하중이 걸리는 절점 둘레 4 mm 는 통계에서 뺐습니다. 강성만 제약한 최적화라 응력은 따라 나온 값입니다.</p>
</section>

<section>
  <h2>방법 (두 번째)</h2>
  <ol>
    <li>X–Z 평면의 기둥(2.5 × 2.5 mm)마다 살을 Y 방향 한 구간으로 둡니다. 구간은 체결부 살과 중간면 웹을 반드시 품고, 변수는 그 위아래로 더 쌓는 높이입니다.</li>
    <li>윤곽은 뼈대(체결부의 투영과 원본 암의 중심선)에서 자라는 폭으로 정합니다. 뼈대가 고리를 이루는 스트럿 클램프 안쪽은 늘 채웁니다.</li>
    <li>최소 두께는 높이 변수의 열림 연산으로 리브 폭을, 웹 두께 하한으로 웹을 보장합니다. 2.5 mm 격자라 8 mm 조건은 리브 9.0 mm · 웹 8.5 mm, 12 mm 조건은 13.0 mm · 12.5 mm 를 겨냥했습니다.</li>
    <li>벽이 얇은 체결부는 그 둘레의 원본 살을 9 mm(12 mm 조건은 13 mm)까지 그대로 남깁니다.</li>
    <li>체적을 최소화하되 병진 15개 케이스의 컴플라이언스가 기준 이하가 되게 MMA 로 풉니다. 반복당 약 4초, 한 번에 130~240회입니다.</li>
    <li>재구성, 공구 절삭, gmsh 메시, PrePoMax 모델 구성, CalculiX 18스텝 해석은 첫 번째와 같습니다. 재구성 뒤에는 지름 약 7.5 mm(12 mm 조건은 11.5 mm)의 공이 들어가지 않는 가는 살을 지웁니다.</li>
  </ol>
</section>

<section>
  <h2>그 밖의 한계 (두 번째)</h2>
  <ul>
    <li>체결부 둘레에 원본 살을 남긴 것이 질량 절감을 줄입니다. 치수 겨냥을 한계보다 0.5~1.0 mm 위로 잡은 것도 마찬가지입니다.</li>
    <li>두께는 광선이 마주 보는 면에 닿는 거리로 정의했습니다. 비스듬한 모서리나 뿌리의 국부 두께는 이 정의로 가려지지 않을 수 있습니다.</li>
    <li>경사 기반 최적화의 한 해입니다. 보정을 한 번 더 했을 때 질량이 4.257 kg 에서 {mc[C8]:.3f} kg 으로 내려갔으므로 더 가벼운 해가 있을 수 있습니다.</li>
    <li>볼조인트와 타이로드 테이퍼 구멍은 원본 모델에서 끝이 막혀 있어 그 살을 원본대로 남겼습니다. 실제 부품에서 관통 구멍이라면 그 자리는 다시 봐야 합니다.</li>
    <li>조립 FCStd 는 헤드리스로 만들었고 GUI 에서 열어 확인하지는 않았습니다. LH 만 바꿨습니다.</li>
  </ul>
</section>

<section>
  <h2>산출물 (두 번째)</h2>
  <ul>
    <li><code>CN7_FrontSuspension_KnuckleOpt_v3_cast8.FCStd</code> 8 mm 형상을 넣은 조립 모델. 원본과 첫 번째 결과의 파일은 수정하지 않았습니다.</li>
    <li><code>geom/pipe/c8_g.step</code> 8 mm 형상 솔리드(채택), <code>geom/pipe/c12_e.step</code> 12 mm 형상 솔리드(비교용).</li>
    <li><code>geom/pipe/c8_g_castcheck.json</code>, <code>c12_e_castcheck.json</code> 주조성 실측 결과.</li>
    <li><code>fea/pipe/c8_g/</code>, <code>fea/pipe/c12_e/</code> CalculiX 입력과 결과. 3 mm 메시는 <code>_h3</code>, 응력 비교는 <code>fea/pipe/*_stress_compare.json</code>.</li>
    <li><code>scripts/cast_param.py</code>, <code>to_cast.py</code>, <code>check_cast.py</code>, <code>cast_table.py</code> 매개변수화, 최적화, 실측, 비교 표.</li>
    <li><code>REPORT_knuckle_lightweight.md</code> 7절, <code>HANDOFF.md</code> 12절 보고서 원문과 진행 기록.</li>
  </ul>
</section>
'''

# ---- 세 번째 결과 부분
STIFF3 = rows([[slabel(k), '%.3f' % rc[C8][k], '%.3f' % rc[C3][k], pct(d3[k])] for k in tw])
SVG3 = bars(trans, rc[C3], {kmn[C3]}, 2.2, '세 번째 결과의 입력점 15개 강성비 막대 그림. %d개가 1.0 이상이다.' % ok3, label)
_dt = [d3[k] for k in trans]
_dmo = [d3[k] for k in moms]
_lo3 = [k for k in trans if rc[C3][k] < 1.0]
THIRD = f'''
<div class="part" id="third">
  <div class="eyebrow">세 번째 결과 · 2026-12-14</div>
  <h2>매끈한 최종 형상 (거리장 방식)</h2>
  <p>두 번째 8 mm 형상은 최적화 격자(2.5 mm 기둥)의 계단과 체결부와 만나는 곳의 꺾임 때문에 표면이 울퉁불퉁합니다. 같은 최적화 결과를 한 장으로 이어진 매끈한 표면으로 다시 만들고, 같은 해석 경로로 강성을 다시 확인했습니다. 새로 최적화하지는 않았습니다.</p>
</div>

<section class="brief">
  <h3>세 번째 결과 작업 조건</h3>
  <blockquote>
    <p>최종 최적화 결과의 표면이 울퉁불퉁해서 매끈한 표면의 CAD 모델과 같은 최종형상을 보여줄 수 있다면 좋겠다라는 생각이 있어. 이 과정이 엔지니어링적으로 정확한 지오메트리가 아니더라도, 최적형상 결과를 매끈하게 보여줄 수 있다면 좋겠어. 정확한 지오메트리라면 최상의 솔루션이겠지만.</p>
    <p>좋아. 이 방법으로 진행하는걸로 하자. 이 결과를 세번째 결과로 하자. 다음 단계로 강성해석 진행하고 문서에도 추가 업데이트 해줘.볼트구멍 틈은 그대로 둬</p>
  </blockquote>
  <p class="note">2026-12-13 요청(발췌)과 12-14 외관 판정의 입력 원문입니다. 처음 시도한, 원본 CAD 에 매끈한 조각을 끼우는 방식은 이어진 곳이 이질적으로 보여 사용자 판정으로 버렸습니다.</p>
</section>

<section class="tiles" aria-label="세 번째 결과 핵심">
  <div class="tile lead"><div class="k">질량 (해석 솔리드)</div><div class="v">{mc[C3]:.3f} <small>kg</small></div><div class="s">기준 {mc['base']:.3f} kg 대비 <b>{pct(dm2[C3])}</b></div></div>
  <div class="tile"><div class="k">최소 강성비</div><div class="v">{rc[C3][kmn[C3]]:.3f}</div><div class="s">{label(kmn[C3])}, 병진 15개 중 {ok3}개가 1.0 이상</div></div>
  <div class="tile"><div class="k">두 번째 8 mm 대비 강성</div><div class="v">{pct(100 * (gm3[C3] / gm3[C8] - 1))}</div><div class="s">병진 15개 기하평균, 케이스별 {pct(min(_dt))}~{pct(max(_dt))}</div></div>
  <div class="tile"><div class="k">결과 형식</div><div class="v">메시</div><div class="s">삼각형 {SD['faces'] / 1e4:.0f}만 개, CAD 솔리드(B-rep) 아님</div></div>
</section>

<section class="caution">
  <h3>먼저 알아둘 점</h3>
  <ol>
    <li><b>병진 강성 {len(_lo3)}개가 원본 아래로 내려갔습니다.</b> {', '.join('%s %.3f' % (label(k), rc[C3][k]) for k in _lo3)} 로 1.0 에 {100 * (1 - max(rc[C3][k] for k in _lo3)):.0f}~{100 * (1 - min(rc[C3][k] for k in _lo3)):.0f} % 모자랍니다. 두 번째 8 mm 형상은 15개 모두 1.0 이상(최소 {rc[C8][kmn[C8]]:.3f})이었습니다. 평활이 가는 팔의 Y 방향 단면을 줄인 결과이고(아래 입력점 강성), 사용자 결정으로 보정하지 않고 한계로 남겼습니다.</li>
    <li><b>결과는 삼각형 메시이고 정확한 CAD 솔리드가 아닙니다.</b> 수밀한 한 덩어리입니다. 곡면 CAD 가 필요하면 상용 도구(Rhino QuadRemesh → SubD → NURBS, Altair Inspire PolyNURBS 등)를 한 단계 더 거쳐야 합니다.</li>
    <li><b>해석한 형상은 보여 주기 메시와 조금 다릅니다.</b> 두 번째 결과와 같은 경로로 비교하려고 같은 장에 가공 여유를 남겨 메시를 만들고, FreeCAD 에서 가공 공구로 깎아 보어, 볼트 구멍, 클램프 면, 테이퍼 구멍을 원본 면 그대로 되살렸습니다. 해석 솔리드는 {mc[C3]:.3f} kg, 보여 주기 메시는 {SD['mass_kg']:.3f} kg 입니다. 해석 솔리드에는 볼트 구멍과 보어 사이의 얇은 벽(0.3~0.5 mm, 아래 항목)이 남아 있고 가공면이 원본 그대로입니다. 가공면 바깥 모서리는 보여 주기 메시처럼 반경 1 mm 안팎으로 둥급니다.</li>
    <li><b>보여 주기 메시에는 허브 볼트 구멍 네 곳이 보어 쪽으로 트인 틈이 있습니다.</b> 원본 모델에서 볼트 구멍과 보어 사이 벽이 0.3~0.5 mm 라 0.75 mm 격자로 표현되지 않습니다. 요청대로 그대로 두었습니다. 해석 솔리드에는 원본 벽이 남아 있습니다.</li>
    <li><b>매끈하게 만들면서 질량이 늘었습니다.</b> 두 번째 8 mm 형상({mc[C8]:.3f} kg)보다 {1000 * (mc[C3] - mc[C8]):.0f} g 무겁습니다. 매개변수를 하나씩 더해 간 판들의 질량으로 나누면 기둥 끝 높이의 중앙값 거르기가 약 60 g, 체결부와 만나는 곳의 필렛과 평활이 약 25 g, 허용 공간 경계의 평활이 약 20 g 입니다. 두께 기준(offset 0.75 mm)은 두 번째와 같게 두었습니다.</li>
    <li><b>얇은 살이 한 군데 생겼습니다.</b> 하부 볼조인트 테이퍼 구멍 위 끝과 그 위 목 사이에 허용 공간이 4 mm 쯤 비어 있었는데, 허용 공간 거리장을 흐리면서 그 틈이 메워져 두께 {cc3['thickness']['min']:.1f}~2.3 mm 의 살이 됐습니다. 판정 대상 벽 표본의 {100 * cc3['thickness']['frac_below_8']:.2f} % 가 8 mm 아래이고(두 번째 {100 * th[C8]['frac_below_8']:.2f} %, 최소 {th[C8]['min']:.1f} mm), 1 백분위 두께는 {cc3['thickness']['p1']:.1f} mm 입니다. 새 관통 개구부와 내부 공동은 없습니다.</li>
    <li><b>이웃 부품과의 틈은 나빠지지 않았습니다.</b> 평활로 허용 공간 경계를 최대 2.6 mm 넘는 곳이 있지만(두 번째는 1.0 mm), 조향 37자세에서 이웃 23개 모두 원본보다 좁아지지 않았습니다(허용 0.5 mm). 응력과 조합 하중은 다시 계산하지 않았습니다. 스트럿 모멘트 강성(판정 제외)은 두 번째 8 mm 대비 {pct(min(_dmo))}~{pct(max(_dmo))} 입니다.</li>
  </ol>
</section>

<section>
  <h2>형상 (세 번째)</h2>
  <figure><div class="scroll"><img src="{img('shots_smooth/compare_sdf.png')}" alt="너클 세 개를 바깥쪽과 안쪽에서 렌더한 비교 그림. 왼쪽부터 원본 CAD, 두 번째 8 mm 최적화 결과, 세 번째 매끈한 형상. 두 번째 결과는 표면이 울퉁불퉁하고 체결부와 만나는 곳이 꺾여 있으며, 세 번째 형상은 같은 골격을 한 장으로 이어진 매끈한 표면으로 보여 준다."></div><figcaption>위는 바깥쪽, 아래는 안쪽에서 본 렌더(Blender)입니다. 왼쪽부터 원본 CAD {M0:.3f} kg, 두 번째 8 mm 결과 {mc[C8]:.3f} kg, 세 번째 결과(보여 주기 메시) {SD['mass_kg']:.3f} kg. 세 번째 결과는 골격은 두 번째와 같고, 표면이 한 장으로 이어지며 체결부와 만나는 곳이 둥급니다.</figcaption></figure>
</section>

<section>
  <h2>입력점 강성 (세 번째)</h2>
  <p>첫 번째, 두 번째와 같은 18개 단위 하중 해석입니다(메시 4 mm). 강성비는 기준 쌍둥이 대비 값이고, 오른쪽 열은 두 번째 8 mm 형상의 강성비에 대한 변화입니다.</p>
  <figure><div class="scroll">{SVG3}</div><figcaption>주황 막대가 가장 여유가 적은 케이스입니다. 축은 2.2 에서 끊었습니다.</figcaption></figure>
  <h3>수치</h3>
  <div class="tablewrap"><table>
    <thead><tr><th>케이스</th><th class="n">두 번째 8 mm 강성비</th><th class="n">세 번째 강성비</th><th class="n">두 번째 대비</th></tr></thead>
    <tbody>
{STIFF3}
    </tbody></table></div>
  <p class="note" style="margin-top:8px">스트럿 모멘트 세 줄은 첫 번째, 두 번째와 같이 판정에서 뺀 참고 항목입니다.</p>
  <h3>Y 방향 세 케이스가 내려간 까닭</h3>
  <p>가우스 평활은 가는 부재를 가늘게 하고 리브 끝(빼기 방향 Y 의 끝)을 둥글립니다. 체적 보존 등치값을 쓰므로 그만큼의 살은 굵은 접합부와 필렛으로 옮겨 갑니다. 단면을 재 보면 타이로드 암과 두 캘리퍼 러그 암의 바깥쪽(팔 길이의 65~80 % 지점)에서 Y 굽힘 단면 2차 모멘트가 두 번째 8 mm 형상보다 14~33 % 작습니다. 그 팔 끝에 Y 로 힘을 거는 세 케이스가 6~12 % 내려갔고, 살이 붙은 뿌리 쪽 덕분에 X, Z 강성은 타이로드 X(−0.6 %)를 빼고 2~9 % 올랐습니다. 러그 끝면(하중면)도 모서리가 둥글어져 넓이가 3~9 % 작습니다.</p>
  <p class="note">보정하려면 두께 기준(offset)을 올리거나 팔 끝의 평활을 줄여야 하고, 질량이 늘어납니다. 사용자가 판정한 외관 그대로 두고 한계로 기록했습니다.</p>
</section>

<section>
  <h2>방법 (세 번째)</h2>
  <ol>
    <li>두 번째 최적화의 설계 결과(2.5 mm 기둥의 0/1 장과 기둥 끝 높이)를 그대로 씁니다. 기둥 끝 높이는 3×3 중앙값으로 걸러, 최적화가 남긴 한 줄 건너 오르내리는 잔물결을 지웁니다.</li>
    <li>0/1 장을 방향마다 다른 가우스(빼기 방향에 수직으로 4 mm, 빼기 방향으로 3 mm)로 흐리고, 체적이 같아지는 등치값에서 거리꼴 장으로 바꿉니다. 기둥 격자의 계단이 없어집니다.</li>
    <li>체결부(원본 살)와의 합집합을 매끄러운 최대값(반경 4 mm)으로 합쳐, 만나는 오목한 곳에 필렛이 저절로 생기게 합니다.</li>
    <li>허용 공간(이웃 부품과의 틈)으로 자릅니다. 허용 공간 경계에 남은 1.5 mm 복셀 계단은 3 mm 가우스로 지웁니다.</li>
    <li>보여 주기 메시는 가공면을 장 안에서 빼고 장 전체를 0.75 mm 가우스로 흐려 모서리를 반경 1 mm 안팎으로 둥글린 뒤, 0.75 mm 격자에서 marching cubes 로 뽑습니다.</li>
    <li>해석 솔리드는 5번 대신 체결부 공구 둘레에 가공 여유 0.8 mm 를 남기고, 두 번째와 같은 경로(mmgs 재메싱 → FreeCAD 공구 절삭 → gmsh 사면체 → PrePoMax + CalculiX)로 풉니다.</li>
  </ol>
  <p class="note" style="margin-top:8px">거리장은 0.75 mm 격자 3,180만 점에서 구하고, 한 판을 만드는 데 약 3분 걸립니다. 매개변수는 다섯 판을 렌더로 비교하며 정했습니다(보고서 md 9절).</p>
</section>

<section>
  <h2>산출물 (세 번째)</h2>
  <ul>
    <li><code>geom/pipe/c8_g_sdf5.stl</code> 세 번째 결과(보여 주기 메시), <code>c8_g_sdf5.json</code> 매개변수와 질량.</li>
    <li><code>geom/pipe/c8_g_sdf5_fe.step</code> 해석 솔리드(가공면 복원), <code>fea/pipe/c8_g_sdf5_fe/</code> CalculiX 입력과 결과.</li>
    <li><code>geom/pipe/c8_g_sdf5_fe_castcheck.json</code>, <code>c8_g_sdf5_clearance.json</code> 주조성 실측과 이웃 부품과의 틈.</li>
    <li><code>shots_smooth/compare_sdf.png</code> 비교 렌더.</li>
    <li><code>scripts/make_smooth_sdf.py</code>, <code>tess_brep.py</code>, <code>render_blender.py</code> 거리장 메시, 원본의 고운 테셀레이션, 렌더.</li>
    <li><code>REPORT_knuckle_lightweight.md</code> 9절, <code>HANDOFF.md</code> 16~17절 보고서 원문과 진행 기록(16절은 버린 조각 끼우기 방식의 기록).</li>
  </ul>
</section>
'''


HTML = '''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CN7 너클 경량화 결과 보고서</title>
<meta name="claude:search" content="자동차 전륜 너클(주조) 부품을 위상최적화로 경량화한 결과와, 주조성 제약을 넣어 다시 최적화한 두 번째 결과, 그 형상을 매끈한 표면으로 다시 만든 세 번째 결과를 함께 담은 보고서. 질량 변화, 입력점 15개의 강성비 막대 그림과 표, 주조성 실측, 후보 형상 비교, 이웃 부품과의 틈, 응력 비교, 한계를 한 페이지로 읽는다. 밝은 테마와 어두운 테마를 지원하는 기술 보고서 형식이다.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+KR:wght@400;500;600&family=Gowun+Batang:wght@700&display=swap" rel="stylesheet">
<style>
:root {
  /* 배치: 한 단 기술 보고서. 요약 타일 → 그림 → 표 순서, 표와 그림만 가로 스크롤 */
  --paper: #f4f6f7; --card: #ffffff; --ink: #18222b; --muted: #5a6975; --line: #d5dce1;
  --accent: #0d5f73; --accent-soft: #d9ecef; --good: #1f7a4d; --bad: #b3372f; --warn: #9a6200; --warn-soft: #fbf1dc;
  --display: "Gowun Batang", "Noto Serif KR", serif;
  --body: "IBM Plex Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, Consolas, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { color-scheme: dark;
    --paper: #10171c; --card: #18222a; --ink: #e6ecef; --muted: #9aa9b3; --line: #2c3a44;
    --accent: #5fc1d4; --accent-soft: #173a43; --good: #5fcf96; --bad: #f08a80; --warn: #e8b85a; --warn-soft: #33290f; }
}
:root[data-theme="dark"] { color-scheme: dark;
  --paper: #10171c; --card: #18222a; --ink: #e6ecef; --muted: #9aa9b3; --line: #2c3a44;
  --accent: #5fc1d4; --accent-soft: #173a43; --good: #5fcf96; --bad: #f08a80; --warn: #e8b85a; --warn-soft: #33290f; }
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%%; }
body { margin: 0; background: var(--paper); color: var(--ink); font: 400 16px/1.7 var(--body); }
main { max-width: 860px; margin: 0 auto; padding: 28px 18px 64px; display: flex; flex-direction: column; gap: 34px; }
main > *, section > * { min-width: 0; }
header .eyebrow, .part .eyebrow { font: 500 12.5px/1.4 var(--mono); color: var(--accent); letter-spacing: .04em; }
h1 { font: 700 clamp(26px, 6vw, 38px)/1.25 var(--display); margin: 8px 0 10px; text-wrap: balance; }
header p { margin: 0; color: var(--muted); max-width: 62ch; }
h2 { font: 700 22px/1.35 var(--display); margin: 0 0 12px; padding-top: 14px; border-top: 2px solid var(--ink); text-wrap: balance; }
h3 { font: 600 16px/1.4 var(--body); margin: 20px 0 8px; }
p { margin: 0 0 10px; max-width: 66ch; }
section > p.note, figcaption { color: var(--muted); font-size: 14px; }
a { color: var(--accent); }
code { font: 400 .9em var(--mono); background: var(--accent-soft); padding: 1px 5px; border-radius: 3px; overflow-wrap: anywhere; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
.tile { background: var(--card); border: 1px solid var(--line); border-radius: 6px; padding: 14px 16px; }
.tile.lead { border-left: 5px solid var(--accent); }
.tile .k { font-size: 13px; color: var(--muted); }
.tile .v { font: 500 27px/1.2 var(--mono); font-variant-numeric: tabular-nums; margin: 4px 0 2px; }
.tile .v small { font-size: 15px; color: var(--muted); }
.tile .s { font-size: 13.5px; color: var(--muted); }
.tile .s b { color: var(--good); font-weight: 600; }
.brief { background: var(--card); border: 1px solid var(--line); border-left: 5px solid var(--ink); border-radius: 4px; padding: 14px 18px; }
.brief h3 { margin: 0 0 8px; }
.brief blockquote { margin: 0 0 8px; max-width: 66ch; }
.brief p.note { margin: 0; }
.caution { background: var(--warn-soft); border-left: 5px solid var(--warn); border-radius: 4px; padding: 14px 18px; }
.caution h3 { margin: 0 0 6px; color: var(--warn); }
.caution ol, section ol, section ul { margin: 0; padding-left: 20px; }
.caution li, section li { margin: 0 0 6px; max-width: 64ch; }
figure { margin: 0; background: var(--card); border: 1px solid var(--line); border-radius: 6px; padding: 12px; }
figure img { display: block; max-width: 100%%; height: auto; margin: 0 auto; border-radius: 3px; background: #fff; }
figcaption { margin-top: 8px; }
.scroll { overflow-x: auto; }
.scroll svg { min-width: 520px; width: 100%%; height: auto; display: block; }
.scroll img { min-width: 640px; }
svg .grid { stroke: var(--line); stroke-width: 1; } svg .grid.ref { stroke: var(--ink); stroke-dasharray: 4 3; }
svg text { font: 400 12px var(--body); fill: var(--ink); } svg .tick, svg .reflab { fill: var(--muted); font-size: 11px; }
svg .val { font: 500 12px var(--mono); paint-order: stroke; stroke: var(--card); stroke-width: 3px; } svg .bar { fill: var(--accent); opacity: .78; } svg .bar.min { fill: var(--warn); opacity: 1; }
table { border-collapse: collapse; width: 100%%; font-size: 14.5px; background: var(--card); }
th, td { padding: 8px 12px; border-bottom: 1px solid var(--line); text-align: left; white-space: nowrap; }
thead th { font-weight: 600; font-size: 13px; color: var(--muted); border-bottom: 2px solid var(--line); white-space: normal; vertical-align: bottom; }
tbody th { font-weight: 500; }
td.n { font-family: var(--mono); font-variant-numeric: tabular-nums; text-align: right; }
thead th.n { text-align: right; }
tr.picked th, tr.picked td { background: var(--accent-soft); font-weight: 600; }
.pill { display: inline-block; font-size: 12.5px; padding: 1px 9px; border-radius: 10px; border: 1px solid currentColor; }
.pill.ok { color: var(--good); } .pill.bad { color: var(--bad); } .pill.pick { color: var(--accent); font-weight: 600; }
.tablewrap { border: 1px solid var(--line); border-radius: 6px; overflow-x: auto; }
.part { border-top: 6px double var(--ink); padding-top: 22px; margin-top: 10px; }
.part h2 { border-top: 0; padding-top: 0; font-size: clamp(22px, 5vw, 30px); margin: 8px 0 10px; }
.part p { color: var(--muted); margin: 0; }
.brief blockquote p { margin: 0 0 4px; } .brief blockquote ul, .brief blockquote ol { margin: 0 0 8px; padding-left: 20px; }
footer { color: var(--muted); font-size: 13px; border-top: 1px solid var(--line); padding-top: 14px; }
</style>
</head>
<body>
<main>
<header>
  <div class="eyebrow">CN7 전륜 서스펜션 · LH 너클(주조) · 2026-12-09 · 12-11 두 번째 최적화 · 12-14 세 번째 결과 추가</div>
  <h1>너클 경량화 결과 보고서</h1>
  <p>입력점 강성을 현재 수준 이상으로 유지하고 볼팅부와 휠 체결부를 보존한 채, 위상최적화로 너클 질량을 줄인 결과입니다. 검증은 CalculiX 로 했습니다. 뒤쪽에 주조성 제약을 넣어 다시 푼 두 번째 최적화 결과와, 그 형상을 매끈한 표면으로 다시 만든 세 번째 결과를 붙였습니다.</p>
</header>

<section>
  <h2>세 결과 한눈에</h2>
  <div class="tablewrap"><table>
    <thead><tr><th>형상</th><th class="n">질량 [kg]</th><th class="n">기준 대비</th><th class="n">병진 최소 강성비</th><th class="n">기능 구멍 외 관통 개구부</th></tr></thead>
    <tbody>
%(summary)s
    </tbody></table></div>
  <p class="note" style="margin-top:8px">기준은 원본을 같은 재구성 경로로 만든 형상입니다. 첫 번째 결과가 가장 가볍지만 창이 뚫린 트러스형이라 주조하기 어렵고, 두 번째는 주조성 제약을 지킨 형상이며, 세 번째는 두 번째 8 mm 형상을 매끈한 표면으로 다시 만든 것입니다. <a href="#second">두 번째 최적화로 가기</a> · <a href="#third">세 번째 결과로 가기</a></p>
</section>

<section class="brief">
  <h3>첫 번째 최적화 작업 조건</h3>
  <blockquote>@CN7_FrontSuspension.FCStd 모델에서 "LH 너클(주조)" 부품의 형상을 최적화하자. 목표는 중량 최소화이고, 조건은 각 입력점에서의 입력점강성이 현재 수준에서 저하되지 않아야 해. 볼팅부 및 휠 체결부는 보존되어야 해. PrePoMax와 CalculiX를 이용하여 메싱 및 해석을 진행해. 최적형상은은 현 PC에서 구현한 SIM 위상최적화를 활용할 수 있을지 먼저 검토해.</blockquote>
  <p class="note">2026-12-08 입력 프롬프트 원문 그대로입니다. "SIM 위상최적화"는 이 PC 의 SIMP 위상최적화로 읽고 진행했습니다.</p>
</section>

<section class="tiles" aria-label="핵심 결과">
  <div class="tile lead"><div class="k">질량</div><div class="v">%(m1).3f <small>kg</small></div><div class="s">원본 %(m0).3f kg 대비 <b>%(dm).1f %%</b></div></div>
  <div class="tile"><div class="k">최소 강성비</div><div class="v">%(rmin).3f</div><div class="s">%(rminname)s, 15개 중 최소</div></div>
  <div class="tile"><div class="k">강성 유지</div><div class="v">15 <small>/ 15</small></div><div class="s">병진 강성 전부 1.0 이상</div></div>
  <div class="tile"><div class="k">이웃 부품 간섭</div><div class="v">0 <small>/ 23</small></div><div class="s">원본보다 틈이 좁아진 부품</div></div>
</section>

<section class="caution">
  <h3>먼저 알아둘 점</h3>
  <ol>
    <li><b>메싱 도구가 요청과 다릅니다.</b> 원본 너클의 기준 해석은 PrePoMax 로 메싱했지만, 최적 형상은 PrePoMax 메셔가 실패하거나 끝나지 않아 gmsh 로 사면체 메시를 만들었습니다. 모델 구성과 해석은 PrePoMax + CalculiX 입니다.</li>
    <li><b>스트럿 모멘트 강성이 낮아졌습니다</b> (%(mom)s). 계획에서 판정에 넣지 않기로 한 항목이고 최적화 하중에도 없었습니다.</li>
    <li><b>선회와 전후 하중에서는 원본보다 나쁩니다.</b> %(sbnote)s</li>
    <li><b>강도와 피로는 검토하지 않았습니다.</b> 강성만 제약했습니다. %(pending)s</li>
    <li><b>양산 형상은 아닙니다.</b> 가는 막대 다발은 없어졌고 표면도 매끄러워졌지만, 주조 구배, 분할선, 필렛은 반영하지 않았습니다. CAD 재설계의 출발점입니다.</li>
  </ol>
</section>

<section>
  <h2>형상</h2>
  <figure><img src="%(img1)s" alt="기준 너클, 이전 최종안, 채택 형상을 네 방향에서 본 음영 그림. 이전 최종안의 가는 막대 다발이 채택 형상에서는 속이 찬 암과 큰 개구부로 바뀌었다."><figcaption>위: 기준 형상 4.709 kg. 가운데: 이전 최종안(5 mm 격자) %(mold).3f kg. 아래: 채택 형상(2.5 mm 격자) %(m1).3f kg. 보어, 볼트 구멍, 클램프, 테이퍼 구멍은 원본 면 그대로입니다.</figcaption></figure>
  <figure style="margin-top:12px"><img src="%(img2)s" alt="최적 너클을 서스펜션 조립 모델에 넣고 바퀴를 숨긴 화면. 스트럿, 로어암, 타이로드, 캘리퍼와 조립돼 있다."><figcaption>조립 모델에 넣은 상태(바퀴 숨김).</figcaption></figure>
</section>

<section>
  <h2>입력점 강성</h2>
  <p>허브 베어링 체결부를 고정하고 각 입력점에 X, Y, Z 방향 1000 N 을 가해 k = F/u 를 구했습니다. 강성비는 같은 재구성 경로로 만든 기준 형상 대비 값이며, 1.0 이상이면 현재 수준을 유지한 것입니다.</p>
  <figure><div class="scroll">%(svg)s</div><figcaption>주황 막대가 가장 여유가 적은 케이스입니다. 축은 2.2 에서 끊었습니다.</figcaption></figure>
  <h3>수치</h3>
  <div class="tablewrap"><table>
    <thead><tr><th>입력점, 방향</th><th class="n">기준 k [N/mm]</th><th class="n">최적 k [N/mm]</th><th class="n">강성비</th><th class="n">원본 STEP 기준</th><th class="n">%(col6)s</th></tr></thead>
    <tbody>
%(stiff)s
    </tbody></table></div>
  <p class="note" style="margin-top:8px">메시 4 mm 결과입니다. %(mesh3)s 원본 STEP 을 직접 메싱한 해석 대비 값도 함께 적었습니다.</p>
</section>

<section>
  <h2>거쳐 온 후보</h2>
  <div class="tablewrap"><table>
    <thead><tr><th>격자</th><th>형상</th><th class="n">질량 [kg]</th><th class="n">최소 강성비</th><th>판정</th></tr></thead>
    <tbody>
%(cands)s
    </tbody></table></div>
  <p class="note" style="margin-top:8px">5 mm 격자에서는 복셀 해석이 가는 부재의 강성을 15~35 %% 높게 예측했습니다. 2.5 mm 격자에서 굵은 부재로 바꾼 뒤에는 15개 중 11개를 5~12 %% 낮게 예측했고, 그 차이를 가중치에 두 번 되먹인 채택 형상에서는 예측과 CalculiX 값이 2 %% 이내로 맞았습니다. 5 mm 격자의 살 붙임 후보 두 개와 복셀 판정에서 떨어진 후보는 표에서 뺐습니다.</p>
</section>

<section>
  <h2>이웃 부품과의 틈</h2>
  <p>이웃 부품 23개에 대해 조향 37자세에서 가장 가까운 거리를 원본 너클과 비교했습니다. 원본보다 좁아진 부품은 없습니다.</p>
  <div class="tablewrap"><table>
    <thead><tr><th>이웃 부품</th><th class="n">원본 [mm]</th><th class="n">최적 [mm]</th></tr></thead>
    <tbody>
%(clear)s
    </tbody></table></div>
  <p class="note" style="margin-top:8px">서브프레임, 스태빌라이저, 휠은 15 mm 이상입니다. 스터드, 부트, 캐리어처럼 너클에 조립되는 부품은 원본 모델에서 이미 너클과 겹쳐 있고, 최적 형상에서 더 깊어진 곳은 없습니다.</p>
</section>

<section>
  <h2>응력 비교</h2>
  %(stress)s
</section>

<section>
  <h2>방법</h2>
  <ol>
    <li>원본 너클을 PrePoMax 와 CalculiX 로 풀어 기준 강성과 메시 수렴을 확인.</li>
    <li>현재 표면 + 12 mm 에서 이웃 부품(틈 5 mm)과 공구 접근 공간을 뺀 설계 공간을 만들고, 체결부 둘레는 비설계로 지정.</li>
    <li>SIMP 위상최적화로 15개 케이스의 최대 컴플라이언스 비를 최소화. 처음에는 복셀 5 mm, 필터 반경 8 mm 로 풀었고, 채택 형상은 복셀 2.5 mm, 필터 반경 12.5 mm 로 다시 풀었습니다.</li>
    <li>복셀 결과를 솔리드로 재구성하고, 가공 공구에서 원본 너클을 뺀 형상으로 절삭해 체결부 면을 원본 그대로 복원.</li>
    <li>gmsh 사면체 메시를 PrePoMax 로 가져와 구속과 하중을 구성하고 CalculiX 로 18스텝 해석.</li>
    <li>기준 형상도 4~5번과 같은 경로로 만들어 비교.</li>
  </ol>
  <p class="note" style="margin-top:8px">재료는 구상흑연주철(E 169,000 MPa, ν 0.275, ρ 7.1 g/cm³)입니다. 2.5 mm 격자는 최적화 코드에 재료가 있을 수 없는 칸을 계산에서 빼는 선택 옵션을 추가해 풀었습니다. 격자 상자의 89 %% 가 그런 칸이라 풀어야 할 자유도가 약 8분의 1로 줄었고, 5 mm 격자에서 기존 풀이와 강성 차이는 0.0001 %% 미만이었습니다.</p>
</section>

<section>
  <h2>그 밖의 한계</h2>
  <ul>
    <li>같은 경로로 만든 기준 형상이 원본 STEP 직접 해석보다 0.7~7.9 %% 강하게 나옵니다. 원인은 밝히지 못했고, 더 엄격한 쪽을 판정 기준으로 썼습니다.</li>
    <li>합격 여유는 %(margin).1f %% 입니다. 이전 최종안(5 mm 격자, %(mold).3f kg, 여유 3.1 %%)보다 %(dmass).0f g 무겁습니다.</li>
    <li>LH 만 바꿨습니다. RH 는 원본 그대로입니다.</li>
    <li>필터 반경 12.5 mm 는 막대 굵기 약 8 mm, 벽 두께 약 5 mm 이상을 노리고 정한 값입니다. 두 번째 최적화 때 재 보니 기능 구멍 외 관통 개구부가 %(o1)d개, 벽 두께 8 mm 미만 표본이 %(t1).1f %% 였습니다.</li>
    <li>원본 모델에서 본 것: 볼조인트 테이퍼 구멍 위가 하부 목으로 막혀 스터드, 너트와 겹칩니다. 보어와 허브 볼트 구멍 사이 벽이 0.5 mm 입니다. 캘리퍼 러그에 구멍이 없습니다.</li>
  </ul>
</section>

<section>
  <h2>산출물</h2>
  <ul>
    <li><code>CN7_FrontSuspension_KnuckleOpt_v2.FCStd</code> 채택 형상을 넣은 조립 모델. 원본 파일은 수정하지 않았습니다.</li>
    <li><code>CN7_FrontSuspension_KnuckleOpt.FCStd</code> 이전 최종안(5 mm 격자)을 넣은 조립 모델.</li>
    <li><code>geom/pipe/h25w2_vf19.step</code> 채택 형상 솔리드. 이전 최종안은 <code>geom/pipe/w2_vf19.step</code>.</li>
    <li><code>fea/pipe/h25w2_vf19/</code> CalculiX 입력과 결과. 응력 출력 해석은 <code>fea/pipe/h25w2_vf19_s/</code>, 비교표는 <code>fea/pipe/h25w2_vf19_stress_compare.json</code>.</li>
    <li><code>REPORT_knuckle_lightweight.md</code>, <code>PLAN_knuckle_lightweight.md</code>, <code>HANDOFF.md</code> 보고서 원문, 계획과 진행 기록, 인수인계.</li>
  </ul>
</section>

%(second)s
%(third)s
<footer>수치는 해석 결과 파일에서 직접 읽어 넣었습니다. 강성비 = 최적 형상 강성 ÷ 기준 형상 강성.</footer>
</main>
</body>
</html>
''' % dict(second=SECOND, third=THIRD, summary=SUMMARY, o1=tp[FIN]['new_openings'], t1=100 * th[FIN]['frac_below_8'], m1=M1, m0=M0, dm=100 * (M1 / M0 - 1), rmin=ratio[kmin], rminname=label(kmin), mom=mom, svg=SVG, stiff=stiff, cands=cands, clear=clear, stress=STRESS,
           col6=COL6, mesh3=MESH3, sbnote=sb_note(FIN), mold=M_OLD, margin=100 * (ratio[kmin] - 1), dmass=1000 * (M1 - M_OLD),
           pending=(('같은 단위 하중에서 타이로드 케이스의 응력이 %+.0f~%+.0f %% 올랐고, 나머지 병진 케이스는 %+.0f~%+.0f %% 범위입니다.' % (TRE_LO, TRE_HI, OTH_LO, OTH_HI))
                    if st else '채택 형상의 응력 비교는 PC 메모리 부족으로 해석이 중단돼 아직 없습니다.'),
           img1=img('geom/pipe/render_%s.png' % FIN), img2=img('geom/pipe/fcstd_%s.png' % FIN))
out = os.path.join(KO, 'REPORT_knuckle_lightweight.html')
open(out, 'w', encoding='utf-8', newline='\n').write(HTML)
print(out, '%.0f KB' % (os.path.getsize(out) / 1024))

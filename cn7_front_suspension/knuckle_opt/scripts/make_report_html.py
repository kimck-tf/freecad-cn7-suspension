# -*- coding: utf-8 -*-
"""결과 보고서 HTML(단일 파일, 그림 내장) 생성 — 수치는 결과 json 에서 읽는다 (python 아무거나).
사용: python make_report_html.py   → REPORT_knuckle_lightweight.html
"""
import base64
import json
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

HTML = '''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CN7 너클 경량화 결과 보고서</title>
<meta name="claude:search" content="자동차 전륜 너클(주조) 부품을 위상최적화로 경량화한 결과 보고서. 질량 변화, 입력점 15개의 강성비 막대 그림과 표, 후보 형상 비교, 이웃 부품과의 틈, 응력 비교, 한계를 한 페이지로 읽는다. 밝은 테마와 어두운 테마를 지원하는 기술 보고서 형식이다.">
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
header .eyebrow { font: 500 12.5px/1.4 var(--mono); color: var(--accent); letter-spacing: .04em; }
h1 { font: 700 clamp(26px, 6vw, 38px)/1.25 var(--display); margin: 8px 0 10px; text-wrap: balance; }
header p { margin: 0; color: var(--muted); max-width: 62ch; }
h2 { font: 700 22px/1.35 var(--display); margin: 0 0 12px; padding-top: 14px; border-top: 2px solid var(--ink); text-wrap: balance; }
h3 { font: 600 16px/1.4 var(--body); margin: 20px 0 8px; }
p { margin: 0 0 10px; max-width: 66ch; }
section > p.note, figcaption { color: var(--muted); font-size: 14px; }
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
footer { color: var(--muted); font-size: 13px; border-top: 1px solid var(--line); padding-top: 14px; }
</style>
</head>
<body>
<main>
<header>
  <div class="eyebrow">CN7 전륜 서스펜션 · LH 너클(주조) · 2026-12-09</div>
  <h1>너클 경량화 결과 보고서</h1>
  <p>입력점 강성을 현재 수준 이상으로 유지하고 볼팅부와 휠 체결부를 보존한 채, 위상최적화로 너클 질량을 줄인 결과입니다. 검증은 CalculiX 로 했습니다.</p>
</header>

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
    <li>필터 반경 12.5 mm 는 막대 굵기 약 8 mm, 벽 두께 약 5 mm 이상을 노리고 정한 값입니다. 결과 형상의 최소 굵기를 따로 재지는 않았습니다.</li>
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

<footer>수치는 해석 결과 파일에서 직접 읽어 넣었습니다. 강성비 = 최적 형상 강성 ÷ 기준 형상 강성.</footer>
</main>
</body>
</html>
''' % dict(m1=M1, m0=M0, dm=100 * (M1 / M0 - 1), rmin=ratio[kmin], rminname=label(kmin), mom=mom, svg=SVG, stiff=stiff, cands=cands, clear=clear, stress=STRESS,
           col6=COL6, mesh3=MESH3, mold=M_OLD, margin=100 * (ratio[kmin] - 1), dmass=1000 * (M1 - M_OLD),
           pending=(('같은 단위 하중에서 타이로드 케이스의 응력이 %+.0f~%+.0f %% 올랐고, 나머지 병진 케이스는 %+.0f~%+.0f %% 범위입니다.' % (TRE_LO, TRE_HI, OTH_LO, OTH_HI))
                    if st else '채택 형상의 응력 비교는 PC 메모리 부족으로 해석이 중단돼 아직 없습니다.'),
           img1=img('geom/pipe/render_%s.png' % FIN), img2=img('geom/pipe/fcstd_%s.png' % FIN))
out = os.path.join(KO, 'REPORT_knuckle_lightweight.html')
open(out, 'w', encoding='utf-8', newline='\n').write(HTML)
print(out, '%.0f KB' % (os.path.getsize(out) / 1024))

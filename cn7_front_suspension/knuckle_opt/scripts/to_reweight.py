# -*- coding: utf-8 -*-
"""복셀 예측과 CalculiX 실측의 차이를 TO 가중치에 되먹인다 → to/<이름>/problem.yaml, cases.csv, factors.json (python 아무거나).

  케이스별 보정계수 f = max(1, 복셀 예측 k/k0 ÷ 실측 k/k0) × margin  (가는 부재에서 복셀이 낙관적이라 f > 1).
  가중치 w·f 로 최적화하면 판정은 "복셀 k/k0 ÷ f ≥ 1" 이 된다(to_eval 이 내는 복셀 k/k0 를 f 로 나눠 본다).
사용: python to_reweight.py <이름> <run_dir> <최적 강성.json> [margin=1.03] [기준 강성.json=fea/pipe/base/base_stiffness.json] [가중치 출처=''] [noclip]
  가중치 출처: 곱할 가중치를 읽을 to/ 아래 폴더(예 h25). 비우면 to/cases.csv.
  noclip: f 를 1 아래로도 내린다 — 복셀이 비관적인 케이스(굵은 부재·고운 격자)의 남는 여유를 걷어낸다.
"""
import csv
import json
import os
import sys

KO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TO = os.path.join(KO, 'to')
name, run, opt = sys.argv[1], sys.argv[2], sys.argv[3]
margin = float(sys.argv[4]) if len(sys.argv) > 4 else 1.03
base = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] else os.path.join(KO, 'fea', 'pipe', 'base', 'base_stiffness.json')
src = os.path.join(TO, sys.argv[6]) if len(sys.argv) > 6 else TO
lo = 0.0 if 'noclip' in sys.argv[7:] else 1.0

vox = json.load(open(os.path.join(run, 'eval01.json'), encoding='utf-8'))['k_ratio']
ko = json.load(open(opt, encoding='utf-8'))['cases']
kb = json.load(open(base, encoding='utf-8'))['cases']
f = {c: max(lo, vox[c] / (ko[c]['k'] / kb[c]['k'])) * margin for c in vox}

out = os.path.join(TO, name)
os.makedirs(out, exist_ok=True)
rows = list(csv.reader(open(os.path.join(src, 'cases.csv'), encoding='utf-8')))
iw, ic = rows[0].index('weight'), rows[0].index('case')
for r in rows[1:]:
    r[iw] = repr(float(r[iw]) * f[r[ic]])
with open(os.path.join(out, 'cases.csv'), 'w', newline='', encoding='utf-8') as fh:
    csv.writer(fh).writerows(rows)
y = open(os.path.join(TO, 'problem.yaml'), encoding='utf-8').read()
y = y.replace('design: design_space.stl', 'design: ../design_space.stl').replace('nondesign: [nondesign.stl]', 'nondesign: [../nondesign.stl]')
assert '../design_space.stl' in y and '../nondesign.stl' in y
open(os.path.join(out, 'problem.yaml'), 'w', encoding='utf-8', newline='\n').write(y)
json.dump(dict(source_run=run, measured=opt, baseline=base, margin=margin, f=f), open(os.path.join(out, 'factors.json'), 'w', encoding='utf-8'), indent=1)
print('  '.join('%s %.3f' % (c, v) for c, v in f.items()))

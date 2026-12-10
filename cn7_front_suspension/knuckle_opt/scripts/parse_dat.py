# -*- coding: utf-8 -*-
"""CalculiX .dat → 입력점강성.  python parse_dat.py <work_dir> <job>  →  <job>_stiffness.json

스텝 i 는 <job>_model.json 의 cases[i] 다. 병진 케이스 k = F/u_d [N/mm], 모멘트 케이스 k = M/θ_d [N·mm/rad].
반력 합이 하중과 맞는지도 확인한다(안 맞으면 예외).
"""
import json
import os
import re
import sys

FORCE = 1000.0
MOMENT = 1.0e6


def parse(work_dir, job):
    info = json.load(open(os.path.join(work_dir, job + '_model.json'), encoding='utf-8'))
    txt = open(os.path.join(work_dir, job + '.dat'), encoding='utf-8', errors='replace').read()
    steps = re.split(r'S T E P\s+\d+', txt)[1:]
    cases = info['cases']
    if len(steps) != len(cases):
        raise RuntimeError('스텝 수 불일치: .dat %d vs 모델 %d' % (len(steps), len(cases)))
    num = r'[-+]?\d\.\d+E[-+]\d+'
    out = {}
    for name, blk in zip(cases, steps):
        ref = re.search(r'displacements .*? for set RP_\w+_REF_\d+ .*?\n\s*\n\s*\d+\s+(%s)\s+(%s)\s+(%s)' % (num, num, num), blk)
        rot = re.search(r'displacements .*? for set RP_\w+_ROT_\d+ .*?\n\s*\n\s*\d+\s+(%s)\s+(%s)\s+(%s)' % (num, num, num), blk)
        rf = re.search(r'total force .*? for set HUB_FIX .*?\n\s*\n\s*(%s)\s+(%s)\s+(%s)' % (num, num, num), blk)
        if not (ref and rot and rf):
            raise RuntimeError('블록 파싱 실패: ' + name)
        u = [float(v) for v in ref.groups()]
        th = [float(v) for v in rot.groups()]
        r = [float(v) for v in rf.groups()]
        pt, d = name.rsplit('_', 1)
        if d.startswith('R'):
            i = 'XYZ'.index(d[1])
            k = MOMENT / th[i]
            if max(abs(v) for v in r) > 1e-3 * FORCE:
                raise RuntimeError('%s: 모멘트 케이스 반력 합이 0 이 아님 %s' % (name, r))
        else:
            i = 'XYZ'.index(d)
            k = FORCE / u[i]
            exp = [0.0, 0.0, 0.0]
            exp[i] = -FORCE
            if max(abs(a - b) for a, b in zip(r, exp)) > 1e-3 * FORCE:
                raise RuntimeError('%s: 반력 합 %s != %s' % (name, r, exp))
        out[name] = dict(k=k, u=u, theta=th, rf=r)
    res = dict(job=job, nodes=info['nodes'], elements=info['elements'], hmax=info['hmax'], hmin=info['hmin'], cases=out)
    json.dump(res, open(os.path.join(work_dir, job + '_stiffness.json'), 'w', encoding='utf-8'), indent=1)
    return res


if __name__ == '__main__':
    r = parse(sys.argv[1], sys.argv[2])
    print('%s  nodes %d  elements %d  (hmax %.1f)' % (r['job'], r['nodes'], r['elements'], r['hmax']))
    for n, c in r['cases'].items():
        unit = 'N·mm/rad' if n.rsplit('_', 1)[1].startswith('R') else 'N/mm'
        print('  %-10s k = %12.4e %s' % (n, c['k'], unit))

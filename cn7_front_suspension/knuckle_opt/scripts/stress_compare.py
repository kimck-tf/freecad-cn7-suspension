# -*- coding: utf-8 -*-
"""참고 지표: 15(+3) 하중 케이스의 von Mises 응력을 기준·최적 형상끼리 비교 (TO 가상환경 python).

  CalculiX .frd(절점 응력)에서 스텝마다 von Mises 를 구한다. 강체 구속·고정 절점 집합과 그 둘레 EXCL mm 는 뺀다
  (구속이 만드는 응력 집중은 형상 비교에 쓸 수 없다). 최대값은 메시·면 처리에 민감하므로 99.9 백분위를 함께 낸다.
사용: python stress_compare.py <base_dir> <base_job> <opt_dir> <opt_job> [out.json]
"""
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

EXCL = 4.0


def nsets(inp):
    """PrePoMax 가 쓴 .inp 에서 고정·강체 절점 집합의 절점 번호"""
    ids, on = [], False
    with open(inp, encoding='utf-8', errors='replace') as fh:
        for ln in fh:
            if ln.startswith('*'):
                low = ln.lower()
                on = low.startswith('*nset') and ('hub_fix' in low or '_rb_' in low)
                continue
            if on:
                ids += [int(t) for t in ln.replace(',', ' ').split()]
    return np.unique(ids)


def read_frd(path):
    """→ (절점 번호, 좌표), [스텝별 von Mises(절점 순서)]"""
    nid, xyz, steps = [], [], []
    mode, cur = None, None
    with open(path, encoding='latin-1') as fh:
        for ln in fh:
            key = ln[:6]
            if key == '    2C':
                mode = 'node'
            elif key == ' -4  S' or ln.startswith(' -4  STRESS'):
                mode, cur = 'stress', {}
            elif ln.startswith(' -4 '):
                mode = None
            elif ln.startswith(' -3'):
                if mode == 'stress':
                    steps.append(cur)
                mode = None
            elif ln.startswith(' -1'):
                if mode == 'node':
                    nid.append(int(ln[3:13]))
                    xyz.append((float(ln[13:25]), float(ln[25:37]), float(ln[37:49])))
                elif mode == 'stress':
                    s = [float(ln[13 + 12 * k:25 + 12 * k]) for k in range(6)]
                    cur[int(ln[3:13])] = np.sqrt(0.5 * ((s[0] - s[1]) ** 2 + (s[1] - s[2]) ** 2 + (s[2] - s[0]) ** 2)
                                                 + 3.0 * (s[3] ** 2 + s[4] ** 2 + s[5] ** 2))
    nid, xyz = np.array(nid), np.array(xyz)
    return nid, xyz, [np.array([st.get(i, np.nan) for i in nid]) for st in steps]


def summarize(d, job):
    nid, xyz, vms = read_frd(os.path.join(d, job + '.frd'))
    cases = json.load(open(os.path.join(d, job + '_model.json'), encoding='utf-8'))['cases']
    assert len(vms) == len(cases), (len(vms), len(cases))
    ex = nsets(os.path.join(d, job + '.inp'))
    pos = {n: k for k, n in enumerate(nid)}
    seed = xyz[[pos[i] for i in ex if i in pos]]
    near = cKDTree(seed).query(xyz, distance_upper_bound=EXCL)[0] <= EXCL
    out = {}
    for c, v in zip(cases, vms):
        ok = ~near & np.isfinite(v)
        k = int(np.argmax(np.where(ok, v, -1)))
        out[c] = dict(p999=float(np.percentile(v[ok], 99.9)), max=float(v[k]), at=[round(float(t), 1) for t in xyz[k]])
    print('%s: nodes %d, excluded %d (sets + %.0f mm)' % (job, len(nid), int(near.sum()), EXCL))
    return out


if __name__ == '__main__':
    a = summarize(sys.argv[1], sys.argv[2])
    b = summarize(sys.argv[3], sys.argv[4])
    print('%-9s %21s %21s %7s   %s' % ('case', 'base p99.9 / max [MPa]', 'opt p99.9 / max [MPa]', 'ratio', 'opt max at (x, y, z)'))
    for c in a:
        print('%-9s %10.2f %10.2f %10.2f %10.2f %7.2f   %s' % (c, a[c]['p999'], a[c]['max'], b[c]['p999'], b[c]['max'], b[c]['p999'] / a[c]['p999'], b[c]['at']))
    if len(sys.argv) > 5:
        json.dump(dict(excluded_mm=EXCL, base=a, opt=b), open(sys.argv[5], 'w', encoding='utf-8'), indent=1)

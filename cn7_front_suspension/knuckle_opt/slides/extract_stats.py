# -*- coding: utf-8 -*-
"""Read-only extraction of knuckle_opt results into stats.json (no files in the project are written)."""
import csv
import glob
import json
import os
import re
import sys

import numpy as np

ROOT = sys.argv[1]           # knuckle_opt folder
OUT = sys.argv[2]            # output stats.json
FP = os.path.join(ROOT, 'fea', 'pipe')
GP = os.path.join(ROOT, 'geom', 'pipe')
TO = os.path.join(ROOT, 'to')
RUNS = os.path.join(TO, 'runs')

TRANS = ['STRUT_X', 'STRUT_Y', 'STRUT_Z', 'LBJ_X', 'LBJ_Y', 'LBJ_Z', 'TRE_X', 'TRE_Y', 'TRE_Z',
         'CAL_U_X', 'CAL_U_Y', 'CAL_U_Z', 'CAL_L_X', 'CAL_L_Y', 'CAL_L_Z']
MOM = ['STRUT_RX', 'STRUT_RY', 'STRUT_RZ']
ALL = TRANS + MOM
SHAPES = ['h25w2_vf19', 'c8_g', 'c12_e']
RHO = 7.1e-9       # t/mm3
H = 2.5


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, '/')


def jl(p):
    return json.load(open(p, encoding='utf-8'))


def r6(x):
    return None if x is None else float('%.7g' % x)


def kfile(job, folder=None):
    folder = folder or os.path.join(FP, job)
    return os.path.join(folder, job + '_stiffness.json')


def kcases(p):
    return {c: v['k'] for c, v in jl(p)['cases'].items()}


stats = {'meta': {
    'root': ROOT.replace(os.sep, '/'),
    'note': 'All values read from existing result files (read-only). Paths in "source" fields are relative to root.',
    'load_cases': {'translational': TRANS, 'strut_moment': MOM,
                   'definition': '5 input points (STRUT clamp, LBJ lower ball joint, TRE tie-rod end, CAL_U/CAL_L caliper lugs upper/lower) x X/Y/Z 1000 N; STRUT_R* = 1 kN*m moments at strut clamp (reference only, excluded from pass/fail)'},
    'material': jl(os.path.join(ROOT, 'fea', 'baseline.json'))['material'],
}}

# ---------------------------------------------------------------- 1. stiffness
kb4 = kcases(kfile('base'))
kb3 = kcases(kfile('base_h3'))
kstep = kcases(os.path.join(ROOT, 'fea', 'base', 'base_h4n_stiffness.json'))
st = {'definition': 'k = F/u at the input reference point (<job>_stiffness.json cases[c].k, N/mm or N*mm/rad). '
                    'ratio = k_shape / k_twin where twin = fea/pipe/base (original knuckle passed through the same reconstruction chain), same hmax. '
                    'ratio_vs_original_step uses fea/base/base_h4n (original STEP, nodes mode, hmax 4).',
      'mesh_4mm': {'base_k': {c: r6(kb4[c]) for c in ALL}, 'k': {}, 'ratio': {}, 'ratio_vs_original_step': {}, 'min_translational': {}},
      'mesh_3mm': {'base_k': {c: r6(kb3[c]) for c in ALL}, 'ratio': {}, 'min_translational': {}},
      'sources': {'base_4mm': rel(kfile('base')), 'base_3mm': rel(kfile('base_h3')),
                  'original_step_4mm': 'fea/base/base_h4n_stiffness.json'}}
for s in SHAPES:
    k4 = kcases(kfile(s))
    st['sources'][s + '_4mm'] = rel(kfile(s))
    st['mesh_4mm']['k'][s] = {c: r6(k4[c]) for c in ALL}
    rr = {c: k4[c] / kb4[c] for c in ALL}
    st['mesh_4mm']['ratio'][s] = {c: r6(rr[c]) for c in ALL}
    st['mesh_4mm']['ratio_vs_original_step'][s] = {c: r6(k4[c] / kstep[c]) for c in ALL}
    m = min(TRANS, key=lambda c: rr[c])
    st['mesh_4mm']['min_translational'][s] = {'case': m, 'value': r6(rr[m])}
    p3 = kfile(s + '_h3')
    if os.path.exists(p3):
        k3 = kcases(p3)
        st['sources'][s + '_3mm'] = rel(p3)
        r3 = {c: k3[c] / kb3[c] for c in ALL}
        st['mesh_3mm']['ratio'][s] = {c: r6(r3[c]) for c in ALL}
        m3 = min(TRANS, key=lambda c: r3[c])
        st['mesh_3mm']['min_translational'][s] = {'case': m3, 'value': r6(r3[m3])}
    else:
        st['mesh_3mm']['ratio'][s] = 'not found'
# chart-friendly table
st['table_4mm'] = {'columns': ['case'] + SHAPES, 'rows': [[c] + [st['mesh_4mm']['ratio'][s][c] for s in SHAPES] for c in ALL]}
stats['stiffness_ratio'] = st

# ---------------------------------------------------------------- 2. mass
bl = jl(os.path.join(ROOT, 'fea', 'baseline.json'))
mass = {'original_cad': {'mass_kg': r6(bl['mass_kg']), 'volume_mm3': r6(bl['volume_mm3']), 'source': 'fea/baseline.json (mass_kg, volume_mm3)'}}
for s in ['base'] + SHAPES:
    p = os.path.join(GP, s + '_cad.json')
    d = jl(p)
    mass[s] = {'mass_kg': r6(d['mass_kg']), 'volume_mm3': r6(d['volume']), 'n_solids': d['n_solids'], 'valid': d['valid'],
               'faces': d['faces'], 'source': rel(p) + ' (mass_kg = volume * 7.1e-9 t/mm3 * 1000)'}
for s in SHAPES:
    mass[s]['change_vs_twin_pct'] = r6((mass[s]['mass_kg'] / mass['base']['mass_kg'] - 1) * 100)
    mass[s]['change_vs_original_cad_pct'] = r6((mass[s]['mass_kg'] / mass['original_cad']['mass_kg'] - 1) * 100)
mass['c12_e_minus_c8_g_kg'] = r6(mass['c12_e']['mass_kg'] - mass['c8_g']['mass_kg'])
mass['c8_g_minus_h25w2_vf19_kg'] = r6(mass['c8_g']['mass_kg'] - mass['h25w2_vf19']['mass_kg'])
mass['note'] = 'base = FE twin (geom/pipe/base_cad.json, the twin solid geom/pipe/base.step). geom/pipe/base_cad_cad.json (4.723 kg) is an earlier trial artifact, not used.'
stats['mass'] = mass

# ---------------------------------------------------------------- 3. stress
stress = {'definition': 'von Mises 99.9th percentile over nodes, excluding 4 mm around constraint/load node sets; ratio = opt p999 / twin p999; hmax 4; same 18 unit loads',
          'base_p999_MPa': {}, 'p999_MPa': {}, 'max_MPa': {}, 'ratio': {}, 'sources': {}}
bases = {}
for s in SHAPES:
    p = os.path.join(FP, s + '_stress_compare.json')
    d = jl(p)
    stress['sources'][s] = rel(p)
    bases[s] = {c: d['base'][c]['p999'] for c in ALL}
    stress['p999_MPa'][s] = {c: r6(d['opt'][c]['p999']) for c in ALL}
    stress['max_MPa'][s] = {c: r6(d['opt'][c]['max']) for c in ALL}
    stress['ratio'][s] = {c: r6(d['opt'][c]['p999'] / d['base'][c]['p999']) for c in ALL}
    stress['excluded_mm_' + s] = d['excluded_mm']
stress['base_p999_MPa'] = {c: r6(bases['c8_g'][c]) for c in ALL}
stress['base_identical_across_files'] = all(abs(bases[s][c] - bases['c8_g'][c]) < 1e-9 for s in SHAPES for c in ALL)
stress['translational_range'] = {s: [min(stress['ratio'][s][c] for c in TRANS), max(stress['ratio'][s][c] for c in TRANS)] for s in SHAPES}
stress['table'] = {'columns': ['case', 'base_p999'] + SHAPES, 'rows': [[c, stress['base_p999_MPa'][c]] + [stress['ratio'][s][c] for s in SHAPES] for c in ALL]}
stats['stress_ratio_p999'] = stress

# ---------------------------------------------------------------- 4. convergence histories
conv = {}
# 4a SIMP adopted run
run = os.path.join(RUNS, 'h25w2_vf19')
sp = jl(os.path.join(run, 'sp2_result.json'))
mm = sp['runs']['minmax']
c0j = jl(os.path.join(TO, 'c0_h2.5.json'))
c0 = np.array([c0j['c0'][c] for c in sp['cases']])
fac = jl(os.path.join(TO, 'h25w2', 'factors.json'))['f']
f = np.array([fac[c] for c in sp['cases']])
wrows = {}
for r in csv.DictReader(open(os.path.join(TO, 'h25w2', 'cases.csv'), encoding='utf-8')):
    wrows[r['case']] = float(r['weight'])
w = np.array([wrows[c] for c in sp['cases']])
E = 169000.0
S = E * sp['h'] / sp['f_ref'] ** 2              # solver-unit compliance = real compliance * S (to_cast.py line 108 convention)
rows = []
chk = []
for i, e in enumerate(mm['log']):
    ck = np.array(e['c'])
    creal = ck / S
    raw = c0 / creal                              # voxel (gray) stiffness ratio k/k0
    corr = raw / f                                # factor-corrected ratio (optimizer criterion; >= 1 means target met incl. margin)
    chk.append(abs((w * ck).max() - e['C']) / e['C'])
    g = e['g']
    rows.append([i + 1, r6(e['C']), r6(e['C'] / mm['log'][0]['C']), r6(e['z']), r6(e['vol']), r6(e['change']), r6(e['beta']), r6(e['t']),
                 r6(max(g[:15])), r6(g[15]), r6(raw.min()), sp['cases'][int(raw.argmin())], r6(corr.min()), sp['cases'][int(corr.argmin())]])
creal_last = np.array(mm['log'][-1]['c']) / S
conv['simp_h25w2_vf19'] = {
    'source': rel(os.path.join(run, 'sp2_result.json')) + ' (runs.minmax.log), weights to/h25w2/cases.csv, factors to/h25w2/factors.json, c0 to/c0_h2.5.json',
    'formulation': 'min z s.t. w_k c_k / c_ref - z <= 0 (15 translational cases), design volume fraction <= 0.19; MMA, SIMP p=3, Heaviside beta 1->16 (x2 every 30 it), rmin 5 cells = 12.5 mm, h 2.5 mm, drop_void',
    'columns': ['it', 'C_max_weighted_compliance_solver_units', 'C_rel_to_it1', 'z_mma_bound', 'vol_frac_design', 'change', 'beta', 't_iter_s',
                'g_case_max', 'g_vol', 'min_voxel_k_ratio_gray', 'min_voxel_case', 'min_corrected_k_ratio_gray', 'min_corrected_case'],
    'column_notes': {
        'C_max_weighted_compliance_solver_units': 'max_k w_k c_k (objective history reported by the solver; actual worst weighted compliance, not z)',
        'z_mma_bound': 'MMA auxiliary bound variable, normalised by c_ref = C at it 1',
        'g_case_max': 'max over 15 cases of (w_k c_k / c_ref - z); <= 0 feasible',
        'g_vol': 'volume constraint value at the start-of-iteration design; <= 0 feasible',
        'vol_frac_design': 'design-element mean of the projected density AFTER the update with that iteration\'s beta (drops temporarily when beta doubles every 30 it; target 0.19)',
        'min_voxel_k_ratio_gray': 'min_k c0_k / c_k on the gray (penalised, projected) 2.5 mm voxel design; c_k converted with S = E*h/f_ref^2',
        'min_corrected_k_ratio_gray': 'min_k c0_k / (f_k c_k) with feedback factors f_k (round 2, margin 1.03) -- the quantity min-max drives up',
    },
    'derived_scale_S': r6(S),
    'check_max_w_c_equals_C_max_rel_err': r6(max(chk)),
    'check_last_iter_c_vs_c_real_max_rel_diff': r6(max(abs(creal_last[k] / mm['c_real'][c] - 1) for k, c in enumerate(sp['cases']))),
    'n_iter': len(rows), 't_total_s': r6(mm['t_total']), 't_per_iter_s': r6(mm['t_per_iter']),
    'grid': sp['grid'], 'nele': sp['nele'], 'ndof_full': sp['ndof'], 'n_design': sp['n_design'], 'n_solid': sp['n_solid'], 'drop_void': sp['drop_void'],
    'final_01_eval': {k: (r6(v) if isinstance(v, float) else v) for k, v in jl(os.path.join(run, 'eval01.json')).items() if not isinstance(v, dict)},
    'final_01_eval_k_ratio_voxel': {c: r6(v) for c, v in jl(os.path.join(run, 'eval01.json'))['k_ratio'].items()},
    'final_01_eval_min_corrected_k_ratio': (lambda kr: {'case': min(kr, key=lambda c: kr[c] / fac[c]), 'value': r6(min(kr[c] / fac[c] for c in kr))})(
        jl(os.path.join(run, 'eval01.json'))['k_ratio']),
    'rows': rows,
}

# 4b cast runs
n2 = c0j['n_solid']                       # mask==2 voxels (non-design), same problem at h=2.5
for name in ['c8_g', 'c12_e']:
    run = os.path.join(RUNS, name)
    log = jl(os.path.join(run, 'cast_log.json'))
    sp = jl(os.path.join(run, 'sp2_result.json'))
    names = TRANS
    fac = np.array([sp['factors'][c] for c in names])
    vtot_best = sp['V_voxel'] / H ** 3
    V0 = (vtot_best - n2) / sp['V_over_V0']
    rows = []
    for e in log:
        g = np.array(e['g'])
        corr = 1.0 / (1.0 + g)
        raw = fac / (1.0 + g)
        vol = (n2 + e['V'] * V0) * H ** 3
        rows.append([e['it'] + 1, r6(e['V']), r6(vol * RHO * 1e3), r6(g.max()), names[int(g.argmax())], r6(corr.min()), r6(raw.min()), r6(e['change']), r6(e['t'])])
    lg = open(os.path.join(RUNS, name + '.log'), encoding='utf-8', errors='replace').read()
    m_act = re.search(r'active elements (\d+) / (\d+)\s+free dof (\d+)', lg)
    m_var = re.search(r'vars (\d+)\s+design voxels (\d+)', lg)
    ev = jl(os.path.join(run, 'eval01.json'))
    conv['cast_' + name] = {
        'source': rel(os.path.join(run, 'cast_log.json')) + ', ' + rel(os.path.join(run, 'sp2_result.json')) + ', to/runs/' + name + '.log',
        'formulation': 'min V/V0 s.t. f_k c_k/c0_k - 1 <= 0 (15 translational cases); MMA, penal 2, height-field (draw direction Y) parametrisation, h 2.5 mm',
        'params': {k: sp[k] for k in ['nw', 'tweb', 'keep', 'penal', 'init', 'factors_file']},
        'columns': ['it', 'V_over_V0_design', 'mass_voxel_est_kg', 'g_max', 'g_max_case', 'min_corrected_k_ratio', 'min_voxel_k_ratio', 'change', 't_iter_s'],
        'column_notes': {
            'V_over_V0_design': 'design-region voxel volume / original knuckle design-region voxel volume (cast_log V)',
            'mass_voxel_est_kg': '(n_nondesign + V*V0)*h^3*rho; V0 back-solved from sp2_result (V_voxel, V_over_V0), n_nondesign = 14064 (to/c0_h2.5.json n_solid). '
                                 'Voxel-model mass of the gray field, NOT the CAD mass (CAD adds the +offset reconstruction and kept walls: c8_g 4.227 kg, c12_e 4.452 kg)',
            'min_corrected_k_ratio': 'min_k 1/(1+g_k) = min_k c0_k/(f_k c_k); optimizer target >= 1 (gtol 0.005)',
            'min_voxel_k_ratio': 'min_k f_k/(1+g_k) = raw voxel k/k0 before feedback correction',
        },
        'V0_voxels_derived': r6(V0), 'best_iter_1based': sp['best_iter'] + 1, 'n_iter': len(rows),
        'best': {'V_over_V0': r6(sp['V_over_V0']), 'V_voxel_mm3': r6(sp['V_voxel']), 'mass_voxel_est_kg': r6(sp['mass_est_kg'])},
        't_total_s': r6(sum(e['t'] for e in log)), 't_per_iter_mean_s': r6(np.mean([e['t'] for e in log])),
        'active_elements': int(m_act.group(1)) if m_act else 'not found', 'nele_full': int(m_act.group(2)) if m_act else 'not found',
        'free_dof': int(m_act.group(3)) if m_act else 'not found',
        'n_design_variables': int(m_var.group(1)) if m_var else 'not found',
        'final_01_eval': {'z': r6(ev['z']), 'worst': ev['worst'], 'mass_est_kg': r6(ev['mass_est_kg']), 'V_ratio_to_baseline': r6(ev['V_ratio_to_baseline'])},
        'rows': rows,
    }
stats['convergence'] = conv

# ---------------------------------------------------------------- 5. automation counts
auto = {}
fe = []
for p in sorted(glob.glob(os.path.join(ROOT, 'fea', '**', '*_run.json'), recursive=True)):
    d = jl(p)
    job = os.path.basename(p)[:-9]
    folder = os.path.dirname(p)
    rec = {'job': job, 'folder': rel(folder), 'status': d.get('exitStatus'), 'job_status': [j.get('status') for j in d.get('jobs', [])],
           'duration_s': r6(d.get('durationSeconds')), 'start_time': d.get('startTime', '')[:19]}
    outp = os.path.join(folder, '_output_%s.txt' % job)
    if os.path.exists(outp):
        t = open(outp, encoding='utf-8', errors='replace').read()
        m = re.search(r'number of equations\s+(\d+)', t)
        rec['equations'] = int(m.group(1)) if m else None
        m = re.search(r'Total CalculiX Time:\s*([\d.]+)', t)
        rec['ccx_time_s'] = r6(float(m.group(1))) if m else None
        rec['ccx_steps'] = len(re.findall(r'^\s*STEP\s+\d+\s*$', t, re.M))
    kp = os.path.join(folder, job + '_stiffness.json')
    if os.path.exists(kp):
        kd = jl(kp)
        rec.update(nodes=kd.get('nodes'), elements=kd.get('elements'), hmax=kd.get('hmax'), n_cases=len(kd['cases']))
    fe.append(rec)
n_run_json = len(fe)
seen = {(r['folder'], r['job']) for r in fe}
for outp in sorted(glob.glob(os.path.join(ROOT, 'fea', '**', '_output_*.txt'), recursive=True)):
    folder = os.path.dirname(outp)
    job = os.path.basename(outp)[len('_output_'):-4]
    if (rel(folder), job) in seen:
        continue
    t = open(outp, encoding='utf-8', errors='replace').read()
    m = re.search(r'Total CalculiX Time:\s*([\d.]+)', t)
    if not m:
        continue                                   # PrePoMax meshing logs (Brep-1, SplitStep), not CalculiX
    rec = {'job': job, 'folder': rel(folder), 'status': 'no _run.json (CalculiX output only)', 'ccx_time_s': r6(float(m.group(1))),
           'ccx_steps': len(re.findall(r'^\s*STEP\s+\d+\s*$', t, re.M))}
    m = re.search(r'number of equations\s+(\d+)', t)
    rec['equations'] = int(m.group(1)) if m else None
    kp = os.path.join(folder, job + '_stiffness.json')
    if os.path.exists(kp):
        kd = jl(kp)
        rec.update(nodes=kd.get('nodes'), elements=kd.get('elements'), hmax=kd.get('hmax'), n_cases=len(kd['cases']))
    fe.append(rec)
pipe = [r for r in fe if r['folder'].startswith('fea/pipe/')]
ok = [r for r in fe if r.get('ccx_time_s')]
fam = {}
for r in ok:
    j = r['job']
    if not r['folder'].startswith('fea/pipe/'):
        k = 'original_STEP_baseline_and_trials (fea/base*)'
    elif j.endswith('_h3'):
        k = '3mm_mesh_checks (*_h3)'
    elif j.endswith('_s'):
        k = 'stress_field_runs (*_s)'
    elif j == 'base':
        k = 'twin_base_4mm'
    elif j.startswith('c'):
        k = 'second_opt_candidates_4mm (c8_*, c12_*)'
    else:
        k = 'first_opt_candidates_4mm (vf*, w*, h25*)'
    fam[k] = fam.get(k, 0) + 1
auto['fe_runs'] = {
    'n_run_json_total': n_run_json, 'n_run_json_fea_pipe': len([r for r in pipe if 'duration_s' in r]),
    'n_fea_pipe_folders': len([d for d in os.listdir(FP) if os.path.isdir(os.path.join(FP, d))]),
    'fea_pipe_folder_without_run_json': [d for d in sorted(os.listdir(FP)) if os.path.isdir(os.path.join(FP, d)) and not glob.glob(os.path.join(FP, d, '*_run.json'))],
    'n_completed_calculix_runs': len(ok),
    'completed_runs_by_family': fam,
    'n_prepomax_script_errors': len([r for r in fe if r.get('status') == 'ScriptError']),
    'prepomax_script_error_jobs': [r['folder'] + '/' + r['job'] for r in fe if r.get('status') == 'ScriptError'],
    'load_cases_per_run': sorted(set(r['ccx_steps'] for r in ok)),
    'total_ccx_steps_linear_solves': sum(r['ccx_steps'] for r in ok),
    'total_ccx_time_s': r6(sum(r['ccx_time_s'] for r in ok)),
    'total_prepomax_headless_duration_s': r6(sum(r.get('duration_s') or 0 for r in fe)),
    'note': 'Each CalculiX run = 18 static steps (15 translational + 3 strut moments), one factorisation per step (pardiso). '
            'fea/base/*, fea/base_mmg, fea/base_sdf, fea/base_stl are original-STEP baseline / chain-trial runs; fea/pipe/* are the reconstruction-chain runs.',
    'runs': fe,
}
mesh = {}
for job in ['base', 'base_h3', 'h25w2_vf19', 'h25w2_vf19_h3', 'c8_g', 'c8_g_h3', 'c12_e', 'c12_e_h3']:
    r = next(x for x in fe if x['job'] == job and x['folder'].startswith('fea/pipe/'))
    mesh[job] = {k: r.get(k) for k in ['hmax', 'nodes', 'elements', 'equations', 'ccx_time_s', 'duration_s']}
for job in ['base_h4n', 'base_h3']:
    r = next(x for x in fe if x['job'] == job and x['folder'] == 'fea/base')
    mesh['original_step_' + job] = {k: r.get(k) for k in ['hmax', 'nodes', 'elements', 'equations', 'ccx_time_s', 'duration_s']}
auto['mesh_sizes'] = {'definition': 'nodes/elements from <job>_stiffness.json (C3D10), equations = CalculiX "number of equations" (= free DOF after MPC/SPC), times from _output_<job>.txt and <job>_run.json',
                      'jobs': mesh}

simp = []
for d in sorted(glob.glob(os.path.join(RUNS, 'h*'))):
    if not os.path.isdir(d):
        continue
    name = os.path.basename(d)
    rec = {'run': name}
    spp = os.path.join(d, 'sp2_result.json')
    if os.path.exists(spp):
        sp = jl(spp)
        mm = sp['runs']['minmax']
        rec.update(h=sp['h'], grid=sp['grid'], nele=sp['nele'], ndof_full=sp['ndof'], drop_void=sp.get('drop_void'), volfrac=sp['volfrac'],
                   rmin_cells=sp['rmin'], iters=len(mm['history']), t_total_s=r6(mm.get('t_total')), t_per_iter_s=r6(mm.get('t_per_iter')),
                   backend=sp.get('backend'), problem=sp.get('problem_yaml'))
        evp = os.path.join(d, 'eval01.json')
        if os.path.exists(evp):
            ev = jl(evp)
            rec.update(eval01_z=r6(ev['z']), eval01_worst=ev['worst'], eval01_mass_est_kg=r6(ev['mass_est_kg']))
    else:
        lp = d + '.log'
        rec['status'] = 'incomplete (no sp2_result.json)'
        if os.path.exists(lp):
            rec['iters_logged'] = len(re.findall(r'^it\.', open(lp, encoding='utf-8', errors='replace').read(), re.M))
    simp.append(rec)
done = [r for r in simp if 'iters' in r]
auto['simp_runs'] = {'n_run_folders': len(simp), 'n_completed': len(done),
                     'n_h5': len([r for r in simp if r['run'].startswith('h5')]), 'n_h25': len([r for r in simp if r['run'].startswith('h25')]),
                     'total_iterations': sum(r['iters'] for r in done),
                     'total_gpu_time_s_logged': r6(sum(r['t_total_s'] for r in done if r.get('t_total_s'))),
                     'runs': simp,
                     'drop_void_note': 'Active DOF of the 2.5 mm SIMP solve is not logged in run.log/sp2_result.json; HANDOFF 11.1 / REPORT section 3 state 2.59M -> 0.34M DOF '
                                       '(5 mm: 0.35M -> 0.05M), analysis 72 s, GPU 4.2 GB. Cast runs log their own active set (see cast_runs).'}

cast = []
for d in sorted(glob.glob(os.path.join(RUNS, 'c*'))):
    if not os.path.isdir(d):
        continue
    name = os.path.basename(d)
    rec = {'run': name}
    lg = os.path.join(RUNS, name + '.log')
    txt = open(lg, encoding='utf-8', errors='replace').read() if os.path.exists(lg) else ''
    m = re.findall(r'active elements (\d+) / (\d+)\s+free dof (\d+)', txt)
    if m:
        rec.update(active_elements=int(m[-1][0]), free_dof=int(m[-1][2]))
    m = re.findall(r'vars (\d+)', txt)
    if m:
        rec['n_vars'] = int(m[-1])
    spp = os.path.join(d, 'sp2_result.json')
    clp = os.path.join(d, 'cast_log.json')
    if os.path.exists(clp):
        cl = jl(clp)
        rec.update(iters=len(cl), t_total_s=r6(sum(e['t'] for e in cl)), t_per_iter_mean_s=r6(np.mean([e['t'] for e in cl])))
    else:
        rec['iters_logged'] = len(re.findall(r'^it\.', txt, re.M))
        rec['status'] = 'incomplete (no cast_log.json)'
    if os.path.exists(spp):
        sp = jl(spp)
        rec.update(nw=sp['nw'], tweb=sp['tweb'], keep=sp.get('keep'), best_iter_1based=sp['best_iter'] + 1, V_over_V0=r6(sp['V_over_V0']),
                   mass_voxel_est_kg=r6(sp['mass_est_kg']), factors_file=sp.get('factors_file'), init=sp.get('init'))
    cast.append(rec)
cdone = [r for r in cast if 'iters' in r]
auto['cast_runs'] = {'n_run_folders': len(cast), 'n_with_cast_log': len(cdone),
                     'n_c8': len([r for r in cast if r['run'].startswith('c8')]), 'n_c12': len([r for r in cast if r['run'].startswith('c12')]),
                     'total_iterations_logged': sum(r['iters'] for r in cdone), 'total_gpu_time_s_logged': r6(sum(r['t_total_s'] for r in cdone)),
                     'runs': cast}

wf = []
for d in sorted(glob.glob(os.path.join(TO, '*'))):
    fp = os.path.join(d, 'factors.json')
    if os.path.isdir(d) and os.path.exists(fp):
        fj = jl(fp)
        wf.append({'dir': rel(d), 'source_run': fj.get('source_run'), 'measured': fj.get('measured'), 'margin': fj.get('margin'),
                   'f_min': r6(min(fj['f'].values())), 'f_max': r6(max(fj['f'].values()))})
auto['weight_feedback_rounds'] = {'n': len(wf), 'by_family': {
    '5mm_SIMP (w*)': len([x for x in wf if re.match(r'to/w\d', x['dir'])]),
    '2.5mm_SIMP (h25w*)': len([x for x in wf if x['dir'].startswith('to/h25w')]),
    'cast_8mm (c8w*)': len([x for x in wf if x['dir'].startswith('to/c8w')]),
    'cast_12mm (c12w*)': len([x for x in wf if x['dir'].startswith('to/c12w')])}, 'rounds': wf}

auto['other_counts'] = {
    'solid_reconstructions_cad_json': len(glob.glob(os.path.join(GP, '*_cad.json'))),
    'castability_checks_castcheck_json': len(glob.glob(os.path.join(GP, '*_castcheck.json'))),
    'clearance_checks_clearance_json': len(glob.glob(os.path.join(GP, '*_clearance.json'))),
    'gmsh_tet_meshes_fea_pipe_mesh_inp': len(glob.glob(os.path.join(FP, '*', '*_mesh.inp'))),
    'stress_compare_json': len(glob.glob(os.path.join(FP, '*stress_compare.json'))),
    'scripts_py': len(glob.glob(os.path.join(ROOT, 'scripts', '*.py'))),
    'scripts_sh': len(glob.glob(os.path.join(ROOT, 'scripts', '*.sh'))),
    'fcstd_assemblies': len(glob.glob(os.path.join(ROOT, '*.FCStd'))),
    'note': 'clearance check = 23 neighbour parts x 37 steering poses per shape (REPORT 4.4)',
}
auto['summary'] = {
    'calculix_runs_completed': auto['fe_runs']['n_completed_calculix_runs'],
    'calculix_static_steps_total': auto['fe_runs']['total_ccx_steps_linear_solves'],
    'calculix_time_h': r6(auto['fe_runs']['total_ccx_time_s'] / 3600),
    'prepomax_headless_sessions': auto['fe_runs']['n_run_json_total'],
    'simp_runs_completed': auto['simp_runs']['n_completed'], 'simp_runs_incomplete': auto['simp_runs']['n_run_folders'] - auto['simp_runs']['n_completed'],
    'simp_iterations': auto['simp_runs']['total_iterations'], 'simp_gpu_time_h': r6(auto['simp_runs']['total_gpu_time_s_logged'] / 3600),
    'cast_runs_logged': auto['cast_runs']['n_with_cast_log'], 'cast_runs_incomplete': auto['cast_runs']['n_run_folders'] - auto['cast_runs']['n_with_cast_log'],
    'cast_iterations': auto['cast_runs']['total_iterations_logged'], 'cast_gpu_time_h': r6(auto['cast_runs']['total_gpu_time_s_logged'] / 3600),
    'voxel_fe_iterations_total (each = 1 factorisation x 15 load cases)': auto['simp_runs']['total_iterations'] + auto['cast_runs']['total_iterations_logged'],
    'weight_feedback_rounds': auto['weight_feedback_rounds']['n'],
    'note': 'Incomplete runs (h5_vf10: 14 it, c12_c: 91 it) are not in the iteration/time totals.',
}
stats['automation'] = auto

# ---------------------------------------------------------------- 6. castability
cc = {'definition': 'scripts/check_cast.py on the final tessellated solid: 1 mm voxel topology (bodies, sealed cavities, through-holes b1, '
                    'through-openings left after filling 9 functional holes), Y-draw columns, ray-cast wall thickness on design-region surface samples (judged walls)',
      'shapes': {}}
for s in ['base'] + SHAPES:
    p = os.path.join(GP, s + '_castcheck.json')
    d = jl(p)
    t, tp, dy = d['thickness'], d['topology'], d['draw_y']
    cc['shapes'][s] = {
        'source': rel(p), 't_min_required_mm': t['t_min_required'],
        'bodies': tp['bodies'], 'cavities': tp['cavities'], 'through_holes_incl_functional': tp['through_holes'],
        'through_openings_beyond_functional': tp['through_holes_not_functional'], 'new_openings_vs_base': tp.get('new_openings', 'n/a (is base)'),
        'y_columns': dy['columns'], 'y_multi_interval_columns': dy['multi_interval_columns'],
        'y_columns_more_intervals_than_base': dy.get('columns_with_more_intervals_than_base', 'n/a (is base)'),
        'thickness_samples_judged': t['samples_wall'], 'thickness_min_mm': r6(t['min']), 'thickness_p0_1_mm': r6(t['p0_1']), 'thickness_p1_mm': r6(t['p1']),
        'thickness_p5_mm': r6(t['p5']), 'thickness_median_mm': r6(t['median']),
        'frac_below_8mm_pct': r6(t['frac_below_8'] * 100), 'frac_below_12mm_pct': r6(t['frac_below_12'] * 100),
        'separately_counted_below_tmin': {'non_extendable_walls': t['original_wall_below'], 'inherited_from_original': t['inherited_wall_below']},
    }
stats['castability'] = cc

# ---------------------------------------------------------------- candidate history (all 4 mm pipe runs)
cand = []
for r in sorted(pipe, key=lambda x: x.get('start_time', '')):
    j = r['job']
    if j.endswith('_h3') or j.endswith('_s') or j == 'base' or 'n_cases' not in r:
        continue
    k = kcases(kfile(j))
    rr = {c: k[c] / kb4[c] for c in TRANS}
    m = min(rr, key=rr.get)
    cp = os.path.join(GP, j + '_cad.json')
    cand.append([j, r.get('start_time'), r6(jl(cp)['mass_kg']) if os.path.exists(cp) else None, m, r6(rr[m]), r6(k['STRUT_RX'] / kb4['STRUT_RX']),
                 r6(k['STRUT_RY'] / kb4['STRUT_RY']), r6(k['STRUT_RZ'] / kb4['STRUT_RZ'])])
stats['candidates_4mm'] = {'columns': ['shape', 'fe_start_time', 'mass_kg_cad', 'min_case', 'min_translational_ratio', 'ratio_STRUT_RX', 'ratio_STRUT_RY', 'ratio_STRUT_RZ'],
                           'order': 'chronological by CalculiX run start (fea/pipe/<shape>/<shape>_run.json startTime)',
                           'source': 'fea/pipe/<shape>/<shape>_stiffness.json vs fea/pipe/base; mass geom/pipe/<shape>_cad.json', 'rows': cand}

# ---------------------------------------------------------------- verification against report tables
rep = open(os.path.join(ROOT, 'REPORT2_knuckle_castable.md'), encoding='utf-8').read()
mis = []
nchk = 0
for c in ALL:
    m = re.search(r'\| 강성비 %s(?: \(판정 제외\))? \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \|' % c, rep)
    if not m:
        mis.append('stiffness row %s not found in REPORT2' % c)
        continue
    for s, v in zip(SHAPES, m.groups()[1:]):
        nchk += 1
        mine = st['mesh_4mm']['ratio'][s][c]
        if abs(round(mine, 3) - float(v)) > 0.0005 + 1e-9:
            mis.append('stiffness %s %s: report %s, computed %.4f' % (s, c, v, mine))
for c in ALL:
    m = re.search(r'\| %s(?: \(1 kN·m\))? \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \|' % c, rep)
    if not m:
        mis.append('stress row %s not found in REPORT2' % c)
        continue
    b, r1, p8, r8, p12, r12 = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5), m.group(6)
    for s, v in (('h25w2_vf19', r1), ('c8_g', r8), ('c12_e', r12)):
        nchk += 1
        if abs(round(stress['ratio'][s][c], 2) - float(v)) > 0.005 + 1e-9:
            mis.append('stress ratio %s %s: report %s, computed %.4f' % (s, c, v, stress['ratio'][s][c]))
    nchk += 1
    if abs(round(stress['base_p999_MPa'][c], 1) - float(b)) > 0.05 + 1e-9:
        mis.append('stress base %s: report %s, computed %.3f' % (c, b, stress['base_p999_MPa'][c]))
rep1 = open(os.path.join(ROOT, 'REPORT_knuckle_lightweight.md'), encoding='utf-8').read()
pt = {'스트럿 클램프': 'STRUT', '하부 볼조인트': 'LBJ', '타이로드 엔드': 'TRE', '캘리퍼 러그(상)': 'CAL_U', '캘리퍼 러그(하)': 'CAL_L'}
for kname, code in pt.items():
    for ax in 'XYZ':
        m = re.search(r'\| %s \| %s \| [\de.+]+ \| [\de.+]+ \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \|' % (re.escape(kname), ax), rep1)
        c = code + '_' + ax
        if not m:
            mis.append('REPORT 4.1 row %s not found' % c)
            continue
        for lab, v, mine in (('4mm', m.group(1), st['mesh_4mm']['ratio']['h25w2_vf19'][c]),
                             ('vs_STEP', m.group(2), st['mesh_4mm']['ratio_vs_original_step']['h25w2_vf19'][c]),
                             ('3mm', m.group(3), st['mesh_3mm']['ratio']['h25w2_vf19'][c])):
            nchk += 1
            if abs(round(mine, 3) - float(v)) > 0.0005 + 1e-9:
                mis.append('h25w2_vf19 %s %s: report %s, computed %.4f' % (lab, c, v, mine))
m8 = re.search(r'\| 8 mm k \[N/mm\] \| 8 mm 강성비 \| 8 mm \(/원본 STEP\)', rep)
for kname, code in pt.items():
    for ax in 'XYZ':
        m = re.search(r'\| %s \| %s \| [\de.+]+ \| [\d.]+ \| [\de.+]+ \| [\d.]+ \| ([\d.]+) \|' % (re.escape(kname), ax), rep)
        c = code + '_' + ax
        if m:
            nchk += 1
            mine = st['mesh_4mm']['ratio_vs_original_step']['c8_g'][c]
            if abs(round(mine, 3) - float(m.group(1))) > 0.0005 + 1e-9:
                mis.append('c8_g vs_STEP %s: report %s, computed %.4f' % (c, m.group(1), mine))
# REPORT2 4.1 table values (typed from the report) vs computed
exp = {  # shape: (mass, through_holes, beyond_functional, min, p1, p5, below8 %, below12 %, multi_cols, more_than_base, sep_nonext, sep_inherited)
    'base': (4.709, 10, 1, 2.2, 10.0, 11.8, 0.17, 12.39, 1961, None, 0, 0),
    'h25w2_vf19': (3.245, 21, 11, 2.2, 6.0, 7.4, 8.26, 56.67, 4852, 3480, 39, 19),
    'c8_g': (4.227, 9, 0, 6.7, 8.8, 9.3, 0.01, 25.79, 2015, 245, 7, 1138),
    'c12_e': (4.452, 9, 0, 10.7, 12.6, 13.2, 0.00, 0.05, 1908, 142, 2413, 1460)}
for s, e in exp.items():
    c_ = cc['shapes'][s]
    got = (mass[s]['mass_kg'], c_['through_holes_incl_functional'], c_['through_openings_beyond_functional'], c_['thickness_min_mm'], c_['thickness_p1_mm'],
           c_['thickness_p5_mm'], c_['frac_below_8mm_pct'], c_['frac_below_12mm_pct'], c_['y_multi_interval_columns'],
           None if isinstance(c_['y_columns_more_intervals_than_base'], str) else c_['y_columns_more_intervals_than_base'],
           c_['separately_counted_below_tmin']['non_extendable_walls'], c_['separately_counted_below_tmin']['inherited_from_original'])
    dec = (3, 0, 0, 1, 1, 1, 2, 2, 0, 0, 0, 0)
    for i, (a_, b_, d_) in enumerate(zip(e, got, dec)):
        if a_ is None:
            continue
        nchk += 1
        if abs(round(b_, d_) - a_) > 0.5 * 10 ** -d_ + 1e-9:
            mis.append('castability/mass %s field %d: report %s, computed %s' % (s, i, a_, b_))
for s, c, v in (('c8_g', 'CAL_L_X', 1.397), ('c12_e', 'CAL_U_X', 1.126)):
    nchk += 1
    if abs(round(st['mesh_3mm']['ratio'][s][c], 3) - v) > 0.0005 + 1e-9:
        mis.append('3mm %s %s: report %s, computed %.4f' % (s, c, v, st['mesh_3mm']['ratio'][s][c]))
for s, lo, hi in (('c8_g', 0.76, 1.14), ('c12_e', 0.79, 1.10), ('h25w2_vf19', 0.87, 1.82)):
    nchk += 2
    a_, b_ = stress['translational_range'][s]
    if abs(round(a_, 2) - lo) > 0.005 + 1e-9 or abs(round(b_, 2) - hi) > 0.005 + 1e-9:
        mis.append('stress translational range %s: report %.2f~%.2f, computed %.4f~%.4f' % (s, lo, hi, a_, b_))
h25 = [r for r in auto['simp_runs']['runs'] if r['run'].startswith('h25')]
cl = [r for r in auto['cast_runs']['runs'] if 'iters' in r]
notes = [
    'REPORT sec.3 says 2.5 mm SIMP ~20 s/iteration (160 it, 50 min); logged t_per_iter %s s, t_total %s s for %s.' % (
        ', '.join('%.1f' % r['t_per_iter_s'] for r in h25), ', '.join('%.0f' % r['t_total_s'] for r in h25), ', '.join(r['run'] for r in h25)),
    'REPORT2 sec.3.3 says cast ~4.3 s/iteration, 130-240 iterations (10-18 min); logged %.2f-%.2f s/it, %d-%d iterations, %.0f-%.0f s per run.' % (
        min(r['t_per_iter_mean_s'] for r in cl), max(r['t_per_iter_mean_s'] for r in cl), min(r['iters'] for r in cl), max(r['iters'] for r in cl),
        min(r['t_total_s'] for r in cl), max(r['t_total_s'] for r in cl)),
    'HANDOFF 12.4 table lists h25w2_vf19 through-holes b1 = 20; castcheck json and REPORT2 4.1 give %d.' % cc['shapes']['h25w2_vf19']['through_holes_incl_functional'],
    'drop_void active DOF for the 2.5 mm SIMP (0.34M) is documented (REPORT sec.3, HANDOFF 11.1) but not logged; cast runs log %d-%d free DOF.' % (
        min(r['free_dof'] for r in cl), max(r['free_dof'] for r in cl)),
]
stats['verification'] = {'n_values_checked_against_reports': nchk, 'mismatches': mis, 'doc_vs_log_notes': notes,
                         'reported_minimums': {'h25w2_vf19': '1.059 LBJ_Z', 'c8_g': '1.026 STRUT_Y', 'c12_e': '1.023 LBJ_X'},
                         'computed_minimums_4mm': {s: '%.3f %s' % (st['mesh_4mm']['min_translational'][s]['value'], st['mesh_4mm']['min_translational'][s]['case']) for s in SHAPES},
                         'computed_minimums_3mm': {s: ('%.3f %s' % (v['value'], v['case'])) for s, v in st['mesh_3mm']['min_translational'].items()}}

json.dump(stats, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('written', OUT)
print(json.dumps(stats['verification'], ensure_ascii=False, indent=1))

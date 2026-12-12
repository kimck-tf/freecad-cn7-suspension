# -*- coding: utf-8 -*-
"""HTML 보고서의 3D 뷰어용 데이터 내보내기 (FreeCAD 안에서 실행) — v2

강체(App::Part)별로 자식 형상을 면 단위로 삼각형화하고 해석 법선을 붙여 하나의 바이너리(meshes.bin)와
매니페스트(meshes.json: 부품 목록·색·오프셋 + JS 기구학 상수)로 쓴다.
- 좌표: 부품별 경계 상자로 int16 양자화(해상도 < 0.05 mm) -> 6 B/정점
- 법선: int8 x3 (정규화 속성) -> 3 B/정점. 면 안에서는 매끈하고 면 사이 모서리는 날카롭게 보인다
- 인덱스: 정점 65535 개 이하면 uint16
좌표는 설계 자세의 전역 mm 좌표."""
import json
import os
import numpy as np
import FreeCAD as App
import cn7_kinematics as K
from cn7_geo import tessellate_smooth

DOC_NAME = 'CN7_FrontSuspension'


def _vec(a):
    return [float(x) for x in np.asarray(a).ravel()]


def kinematic_constants():
    hp = {sd: {k: _vec(v) for k, v in K.HP[sd].items()} for sd in ('RH', 'LH')}
    return dict(HP=hp, TIE_ROD_LEN=K.TIE_ROD_LEN, SLINK_LEN=K.SLINK_LEN, STAB_C=_vec(K.STAB_C), R_PITCH=K.R_PITCH,
                PIN_O=_vec(K.PIN_O), PIN_A=_vec(K.PIN_A), J2=_vec(K.J2), ISH_UP=_vec(K.ISH_UP), J1=_vec(K.J1),
                COL_UP=_vec(K.COL_UP), SW_LOCK_DEG=K.SW_LOCK_DEG, S_MAX=K.S_MAX, C_FACTOR=K.C_FACTOR,
                RACK_X=K.EST['rack_x'], RACK_Z=K.EST['rack_z'], HOUSING_HALF=K.HOUSING_HALF, BOOT_L0=K.BOOT_L0)


def _pad4(b):
    return b + b'\0' * ((4 - len(b) % 4) % 4)


def export(out_dir, tol=0.4, ang=0.25, max_tris=60000):
    doc = App.getDocument(DOC_NAME)
    os.makedirs(out_dir, exist_ok=True)
    parts, blobs, offset = [], [], 0
    for body in [o for o in doc.Objects if o.TypeId == 'App::Part']:
        for o in body.Group:
            if o.TypeId != 'Part::Feature':
                continue
            P, Nn, T = tessellate_smooth(o.Shape, tol, ang, max_tris)
            if len(T) == 0:
                continue
            lo, hi = P.min(axis=0), P.max(axis=0)
            span = np.where(hi - lo < 1e-6, 1.0, hi - lo)
            Q = np.round((P - lo) / span * 65535.0 - 32768.0).astype('<i2')
            Ni = np.clip(np.round(Nn * 127.0), -127, 127).astype('i1')
            idx_type = 'u16' if len(P) <= 65535 else 'u32'
            I = T.astype('<u2' if idx_type == 'u16' else '<u4')
            vo = o.ViewObject
            col = vo.ShapeAppearance[0].DiffuseColor[:3] if App.GuiUp else (0.6, 0.6, 0.6)
            rec = dict(body=body.Name, name=o.Name, label=o.Label, color=[round(c, 3) for c in col],
                       transparency=int(vo.Transparency) if App.GuiUp else 0, nv=int(len(P)), nt=int(len(T)),
                       lo=[float(x) for x in lo], hi=[float(x) for x in lo + span], idx_type=idx_type)
            for key, arr in (('pos_offset', Q), ('nrm_offset', Ni), ('idx_offset', I)):
                b = _pad4(arr.tobytes())
                rec[key] = offset
                blobs.append(b)
                offset += len(b)
            parts.append(rec)
    with open(os.path.join(out_dir, 'meshes.bin'), 'wb') as f:
        for b in blobs:
            f.write(b)
    manifest = dict(parts=parts, bodies=[o.Name for o in doc.Objects if o.TypeId == 'App::Part'], kin=kinematic_constants(), bytes=offset)
    with open(os.path.join(out_dir, 'meshes.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False)
    return dict(parts=len(parts), vertices=sum(p['nv'] for p in parts), triangles=sum(p['nt'] for p in parts), bytes=offset)

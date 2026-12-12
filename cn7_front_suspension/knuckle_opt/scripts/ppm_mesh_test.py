# -*- coding: utf-8 -*-
"""PrePoMax 가 가져온 형상(STEP)을 자기 메셔(Netgen)로 2차 사면체 메싱만 해 보고 시간·절점·요소 수를 적는다 — 형상 품질 검사 11번.
창 없는 실행:  PrePoMax.com -f <형상.step> -u MM_TON_S_C --script 이 파일 --scriptArgs "hmax hmin" -g No -x Yes -w <작업 폴더> --report <json>
(가져오기 시간은 --report 의 전체 시간 − 여기 적는 메싱 시간)
"""
import json
import sys
import time

t0 = time.time()
gpart = pmx.model.geometry.parts.first()
geo = pmx.create.selection_by_ids('geometry', 'geometry', 'parts', [gpart.id])
pmx.model.mesh.setup_items.add_meshing_parameters('MP-1', geo, max_size=float(sys.argv[1]), min_size=float(sys.argv[2]), second_order=True)
failed = {n: why for n, why in pmx.model.mesh.generate(gpart.name).items() if why}
info = dict(hmax=float(sys.argv[1]), hmin=float(sys.argv[2]), mesh_seconds=time.time() - t0, failed=failed)
if not failed:
    mp = pmx.model.parts.first()
    info.update(nodes=mp.node_count, elements=mp.element_count)
print('MESHTEST', json.dumps(info))

# HANDOFF — CN7 LH 너클(주조) 경량화 (작성 2026-12-09 00:56, 최종 갱신 12-11 — **두 번째 최적화(주조성 제약) 완료, 12절이 최신**. 첫 번째 최적화는 S0~S8 완료, 11절)

이 문서 하나로 작업을 이어갈 수 있게 쓴다. 상세 계획·초기 기록은 `PLAN_knuckle_lightweight.md`(특히 10절).
폴더 기준: `C:\_PYTHON\0_CK_Project\20. FreeCad_MCP\cn7_front_suspension\knuckle_opt\`

## 1. 요청 (사용자 원문 요지, 변경 없음)

입력 프롬프트 원문은 "첫 번째 최적화 작업 조건"으로 `PLAN_knuckle_lightweight.md` 0절과 보고서 머리에 적어 두었다(12-11 사용자 요청).

`CN7_FrontSuspension.FCStd` 의 **"LH 너클(주조)"**(`KnuckleCasting_LH`) 형상 최적화.
- 목표: 중량 최소화
- 조건: 각 입력점의 입력점강성이 현재 수준에서 저하되지 않을 것
- 볼팅부·휠 체결부 보존
- PrePoMax + CalculiX 로 메싱·해석
- 현 PC 에 구현된 SIMP 위상최적화(TO) 활용 가능성 먼저 검토 → **가능, 사용 중**
- 계획을 문서로 먼저 저장 → 완료(`PLAN_knuckle_lightweight.md`)

사용자의 이후 메시지는 "진행상황 점검해봐"(보고 완료), "compact 전에 handoff 문서 저장해"(이 문서) 뿐이다.
기본 결정 D1~D8(계획 문서)에 대한 사용자 변경 요청은 없었다.

## 2. 지켜야 할 것

- 한국어 응답, 파일 UTF-8, 최소 코드·수술적 변경.
- 원본 `CN7_FrontSuspension.FCStd` 덮어쓰지 않는다(최적 너클은 별도 FCStd).
- TO 저장소 `C:\_PYTHON\0_CK_Project\16. Topology Optimization` 는 **코어 동결 — 수정 금지**, 그 `.venv` 에 패키지 설치 금지.
  (실행만: `.venv\Scripts\python.exe`. 시스템 python 에는 numpy 가 없다.)
- 사용자 GUI PrePoMax(**PID 41676**)는 건드리지 않는다. 헤드리스로 직접 띄운 PrePoMax 만 종료한다.
- `_brain`(`C:\_PYTHON\_brain`)은 읽기 전용. 커밋·푸시는 사용자가 요청할 때만.
- Bash 에서 긴 `sleep` 은 차단된다 → `until <조건>; do sleep 15; done` 또는 `run_in_background`.
- Bash heredoc 안 파이썬에 `'\'` 같은 역슬래시 문자열을 쓰면 깨진다 → `os.sep`, `os.path.basename` 또는 Write/Edit 도구 사용.

## 3. 현재 상태 한눈에

| 단계 | 내용 | 상태 |
|---|---|---|
| S0 | 계획 문서 | 완료 |
| S1 | 기준 강성(원본 STEP, PrePoMax Netgen + CalculiX), 메시 수렴 h6/h4/h3 | 완료 `fea/baseline.json` |
| S2 | 설계 공간(이웃 부품·조향 37자세 간섭 제외) | 완료 `to/design_space.*` |
| S3 | TO 문제 정의(가중 min-max, 18 하중 케이스) | 완료 `to/problem.yaml`, `to/knuckle_to.yaml`, `to/cases.csv` |
| S4 | TO 실행(h=5) | 완료 — 가중치 되먹임 2회(w1, w2)로 vf 0.19 에서 합격. 더 고운 격자(h 3~4) TO 는 하지 않음(백엔드 미시험, 선택 사항) |
| S5 | 형상 재구성 → 솔리드 → 사면체 메시 | **사슬 완성**(`scripts/pipe.sh`), 기준 쌍둥이로 검증함 |
| S6 | CalculiX 검증(강성비 ≥ 1.000) | **완료 — 최종 `w2_vf19` 3.203 kg(−32.0 %), 최소 1.031(hmax 4·3 동일), 간섭 없음.** 차선 `w1_vf20` 3.293 kg(최소 1.102) |
| S7 | 별도 FCStd, 간섭 확인, 보고서 | **완료** — `CN7_FrontSuspension_KnuckleOpt.FCStd`, `REPORT_knuckle_lightweight.md`, 계획 문서 10절 |
| S8 | 2.5 mm 격자 재최적화(사용자 요청 "권장한 첫번째 방법") | **채택 형상 `h25w2_vf19` 3.245 kg(−31.4 %), 최소 1.059(hmax 4), 간섭 없음, `CN7_FrontSuspension_KnuckleOpt_v2.FCStd`.** hmax 3 에서도 최소 1.059, 응력 비교 완료(11.4절) |

## 4. 핵심 결과 (지금까지)

재료: 구상흑연주철 E 169,000 MPa, ν 0.275, ρ 7.1e-9 t/mm³. 원본 너클 체적 666,337 mm³ ≈ 4.73 kg.

### 4.1 TO (복셀 h=5, 0.5 임계 0/1 재해석, `to_eval.py`)

| 실행 | 복셀 체적 / 기준 복셀 | z = max(c/c₀) | 지배 케이스 | 최소 k/k₀ |
|---|---|---|---|---|
| `to/runs/h5_vf30` | 0.878 | 0.6238 | LBJ_Z | 1.603 |
| `to/runs/h5_vf20` | 0.700 | 0.8754 | LBJ_Z | 1.142 |
| `to/runs/h5_vf14` | 0.594 | **1.3813 (불합격)** | LBJ_Y | 0.724 |
| `to/runs/h5_vf10` | 중단함(vf14 가 이미 불합격이라 불필요, 폴더는 불완전) | | | |

z ≤ 1 이면 15개 병진 강성 전부 유지. **복셀 기준 경계는 vf 0.14~0.20 사이**(체적비 0.59~0.70).
다음 TO 후보는 vf 0.17~0.18. 단, 실제 판정은 재구성 형상의 CalculiX 결과(4.3절)로 한다.
형태: 암이 외피 쪽으로 넓어지며 속이 비는 얇은 벽/트러스. 1칸(5 mm) 부재가 있어 최종은 더 고운 격자(h 3~4) 필요.

### 4.2 재구성 사슬 검증 — 기준 "쌍둥이"

원본 너클을 최적 형상과 **같은 사슬**(음함수 → MC → mmgs → FreeCAD 솔리드 + 공구 절삭 → gmsh → PrePoMax/CalculiX)로 통과시킨 것.
- 쌍둥이 솔리드: `geom/pipe/base.step/.brep`, 유효, V 663,200 mm³(원본 대비 −0.47 %), 4.709 kg, 면 18,825.
- 원본 STEP(h4, nodes 모드, `fea/base/base_h4n_*`) 대비 쌍둥이(`fea/pipe/base/base_*`) 강성비:
  STRUT 1.014/1.019/1.017, LBJ 1.011/1.026/1.017, TRE 1.008/1.008/1.009,
  CAL_U 1.045/1.022/1.037, CAL_L 1.067/1.079/1.059, STRUT 모멘트 1.011/1.007/1.007.
- 즉 **쌍둥이가 원본보다 0.7~7.9 % 더 강하게 나온다**(체적은 약간 작은데도). 원인은 미규명 —
  메시가 다르고(쌍둥이 277k 절점, 면 처리된 표면이라 훨씬 잘다) 절점 집합 크기가 다르다
  (HUB_FIX 17,320 vs 4,527 절점 등). 캘리퍼 러그 차이가 가장 크다.
- **판정 기준은 쌍둥이로 한다**(같은 사슬끼리 비교 + 쌍둥이 값이 원본 값보다 전부 크므로 더 엄격한 쪽).
  최종 보고에는 원본 STEP 기준 비도 함께 적는다.

### 4.3 최적 형상 검증 (vf20) — 재구성 수정 후 **거의 합격**(15개 중 13개), 01:21 결과

`geom/pipe/vf20.step/.brep`: 유효, **V 463,970 mm³ = 쌍둥이의 0.700배, 3.294 kg**(쌍둥이 4.709 kg, **−30 %**), 면 40,241.
CalculiX(`fea/pipe/vf20/vf20_stiffness.json`, 338k 절점, h 4) 강성비:

| 케이스 | /쌍둥이 | /원본 STEP | 복셀 예측 |
|---|---|---|---|
| STRUT X/Y/Z | 1.242 / 1.166 / 1.170 | 1.259 / 1.188 / 1.190 | 1.15 |
| LBJ X/Y/Z | 1.153 / 1.112 / 1.182 | 1.166 / 1.141 / 1.202 | 1.14~1.16 |
| TRE X/Y/Z | 1.001 / **0.978** / 1.110 | 1.009 / 0.986 / 1.120 | 1.16~1.18 |
| CAL_U X/Y/Z | 1.984 / 1.076 / 1.142 | 2.072 / 1.099 / 1.183 | 2.13 / 1.23 / 1.22 |
| CAL_L X/Y/Z | 1.472 / 1.312 / **0.918** | 1.570 / 1.416 / 0.972 | 1.91 / 1.24 / 1.25 |
| STRUT 모멘트 RX/RY/RZ (참고, 판정 제외) | 0.963 / 0.597 / 0.731 | 0.974 / 0.601 / 0.736 | (TO 에 없음) |

- 미달: **TRE_Y 0.978, CAL_L_Z 0.918**(TRE_X 1.001 은 턱걸이). 복셀(h=5) 예측이 가는 부재(타이로드 암·러그 암)에서 15~35 % 낙관적이다.
- 보정 두 가지를 **둘 다 실행 중**(01:22 시작):
  - (A) 살 붙임 0.6 mm — **완료(01:35), 전부 합격·여유 과다**: `geom/pipe/vf20_o06.step`, V 515,875 = 쌍둥이의 0.778배, **3.663 kg(−22 %)**.
    강성비(/쌍둥이): STRUT 1.422/1.353/1.351, LBJ 1.292/1.207/1.273, TRE 1.313/1.294/1.500, CAL_U 2.965/1.590/1.696,
    CAL_L 2.244/1.808/1.384, 모멘트(참고) 1.131/0.719/0.866. 최소 1.207(LBJ_Y) → 0.6 mm 는 너무 많다.
    가는 부재는 살 붙임에 매우 민감(CAL_L_Z 0.918 → 1.384). 선형 보간으로 offset 약 0.1~0.15 mm 면 턱걸이 합격 예상.
    **살 붙임 탐색 결과(02:01)** — 전부 h 4, /쌍둥이, 병진 15개 중 최소:

    | 형상 | 질량 | 체적비 | 최소 강성비 | 판정 |
    |---|---|---|---|---|
    | `vf20` (offset 0) | 3.294 kg | 0.700 | 0.918 CAL_L_Z | 2개 미달 |
    | **`vf20_o015`** (offset 0.15) | **3.382 kg (−28.2 %)** | 0.718 | **1.033 CAL_L_Z** | **전부 합격 — 현재 최선** |
    | `vf20_o06` (offset 0.6) | 3.663 kg | 0.778 | 1.207 LBJ_Y | 전부 합격, 여유 과다 |
    | `vf14_o08` (vf14 + 0.8) | 3.257 kg | 0.692 | 0.811 LBJ_X | 불합격(같은 질량의 vf20 보다 나쁨 → vf14 위상은 버린다) |

    `vf20_o015` 상세: STRUT 1.288/1.211/1.215, LBJ 1.187/1.135/1.204, TRE 1.090/1.079/1.220, CAL_U 2.218/1.187/1.260,
    CAL_L 1.676/1.438/1.033, 모멘트(참고) 1.005/0.626/0.764. 파일 `geom/pipe/vf20_o015.step/.brep`, `fea/pipe/vf20_o015/`.
    **메시 의존성 확인 실행 중(02:03 시작)**: 쌍둥이와 `vf20_o015` 를 hmax 3 으로 다시 풂 → `fea/pipe/base_h3/`, `fea/pipe/vf20_o015_h3/`
    (기존 .brep 에 `make_tets.py … 3 1` + `run_fea.sh … nodes`), 로그 `fea/pipe/h3_check.log`.
  - (B) 가중치 보정 TO(w1): `scripts/to_reweight.py w1 to/runs/h5_vf20 fea/pipe/vf20/vf20_stiffness.json 1.03` → `to/w1/`.
    보정계수 f = max(1, 복셀 예측 ÷ 실측) × 1.03: TRE 1.196/1.229/1.097, CAL_U 1.104/1.181/1.102, CAL_L 1.338/1.030/1.406, LBJ_Y 1.062, 나머지 1.03.
    TO 와 재구성은 끝났고 **CalculiX 검증만 남았다(메모리 부족으로 중단, 7절)**.
    **메시 의존성 확인(hmax 3)도 같은 이유로 중단** — `vf20_o015` 의 합격 여유가 3 % 뿐이라 이 확인이 끝나야 합격을 확정할 수 있다.
- 스트럿 모멘트 강성 3개는 계획 문서 4절·D2 에 따라 **참고값(판정 제외)**. 그러나 RY 0.60, RZ 0.73 으로 크게 떨어진다 —
  최종 보고에 명시하고, 사용자가 D2 대안(모멘트 포함)을 택하면 `make_to_problem.py` 에 모멘트 케이스(S1/S2 짝힘)를 추가해 S3 부터 다시.

**여기까지 오며 고친 재구성 문제(다시 겪지 않게)**
1. 첫 시도는 러그 강성 1 % 미만·타이로드 암 40 % 로 붕괴 — `make_shape.py` 가 부호거리장을 σ = 0.6 h(3 mm) 로 가우스 평활해
   1칸(5 mm) 막대가 사라졌다. → 0/1 장을 σ = 0.35 h 로 흐리고 **체적이 복셀 체적과 같아지는 등치값**으로 면을 잡게 바꿈
   (로그 `smoothing: sigma 1.75 mm, level 0.492, volume 476750 -> 476774`). `offset` 은 |offset| ≲ 1.75 mm 에서만 뜻이 있다(양수 = 살 붙임).
2. 등치면이 격자점을 지나 넓이 0 삼각형이 생기면 mmgs 가 거부한다 → MC 직전에 |F| < 0.02 hs 인 값을 밀어냄.
3. `pipe.sh` 가 앞 단계 실패를 무시하고 옛 파일로 이어가 같은 결과를 다시 냈었다 → `set -eo pipefail` + 시작할 때 옛 산출물 삭제.
4. 근본 대책(남음): TO 가 5 mm 1칸 부재를 만들지 않게 최소 부재 크기를 키운다(rmin ↑ 또는 h 3~4). 주조 최소 살두께로도 필요.

## 5. 확정된 방법 (중요한 결정과 이유)

1. **입력점강성**: 허브 체결부 고정(볼트 구멍 4개 벽 + 바깥쪽 장착면) 후 입력점
   STRUT/LBJ/TRE/CAL_U/CAL_L × X/Y/Z 에 1000 N → k = F/u. "k ≥ 기준" ⇔ "c ≤ c₀".
   TO 는 가중 min-max(w = 1/c₀), z = max(c/c₀) ≤ 1.
2. **메싱 경로 — 사용자 요구에서 벗어난 부분(보고 필요)**
   - 원본 너클(S1 기준): PrePoMax(Netgen) 로 메싱 — 요구대로.
   - 쌍둥이·최적 형상: **사면체 메시는 FreeCAD 번들 gmsh 4.15.0**(`C:\Program Files\FreeCAD 1.1\bin\gmsh.exe`)로 만들고,
     PrePoMax 는 메시(.inp) 를 가져와 모델 구성·경계조건·CalculiX 실행을 한다.
   - 이유(모두 실제로 시도해 실패): PrePoMax 의 STL 메싱은 Netgen 4종 입력 실패,
     Gmsh 는 "Wrong topology of boundary mesh for parametrization";
     면 3.9만~5.9만 개 STEP 은 PrePoMax 가 20분 넘게(CPU 1,530 s) 끝내지 못해 종료시킴.
3. **형상 재구성**: 0/1 복셀 → 미세격자 부호거리장(가우스 평활) → marching cubes 1 mm → mmgs 재메싱
   → FreeCAD `makeShapeFromMesh` 솔리드 → **(공구 − 원본 너클)** 로 절삭.
   공구에서 원본 너클을 빼므로 원본 살은 절대 깎이지 않고, 공구 범위 안의 면(구멍 벽·장착면·클램프 면)은
   원본 CAD 면 그대로가 된다 → 볼팅부·휠 체결부 보존. 주조 가공 여유 `STOCK = 0.8 mm`(공구 둘레 0.3 mm 까지).
4. **절점 집합(nodes 모드)**: 가져온 메시에는 CAD 면이 없어 좌표로 고른다(`find_nodes`).
   캘리퍼 러그는 옆 원통면 대신 **양쪽 끝 평면**을 잡는다(주조면은 면 처리돼 선택이 흔들려서).
   → faces 모드(`find_faces`, 옆 원통면)와 러그 강성을 서로 비교하면 안 된다. 원본 STEP 도 nodes 모드로 다시 풀어 둠(`base_h4n`).
5. **pysdf 함정**: `robust=False` 는 과판정 → `to_run.py` 래퍼(robust=True + 캐시). 거리 계산은 큰 삼각형에서 수 mm 틀림
   → `trimesh.remesh.subdivide_to_size(…, 2.0)` 후 SDF.
6. 하중 절점이 설계 복셀에만 붙으면 0/1 후 허공에 뜬다 → 부착 선택자를 비설계 안쪽으로 줄여 둠, `to_eval` 에 가드.

## 6. 스크립트 (`scripts/`)

| 파일 | 역할 |
|---|---|
| `make_design_space.py` | 설계 공간·비설계 영역 생성 |
| `make_to_problem.py [h=5]` | TO 문제(yaml/csv) 생성 |
| `to_run.py` | TO 저장소를 고치지 않고 내부 판정만 교체하는 래퍼 |
| `to_baseline.py [h] [backend]` | 현재 너클 c₀ → `to/c0_h5.json`, 가중치 기록 |
| `to_eval.py <run_dir>` | 0/1 재해석 → `eval01.json`, `x01.npy` |
| `to_view.py <run_dir>` | `view.png`(두께 변화) |
| `make_shape.py base <out.stl>` / `<run_dir> <offset> <out.stl>` | 음함수 형상 STL(가공 여유 포함) |
| `remesh_mmgs.py <in> <out> hmax hmin hausd ar [-nr]` | mmgs 재메싱. 사슬 설정 `4.5 2.5 0.4 40 -nr`(약 3만 면) |
| `make_tools.py` → `tools.json` | 가공 공구 20개 |
| `make_cad.py` (freecadcmd, 환경변수 `KN_KO` `KN_STL` `KN_OUT`) | 솔리드화 + 절삭 → `.step/.brep/_tess.stl/_cad.json` |
| `make_tets.py <brep|step|stl> <out.inp> [hmax] [hmin]` | gmsh 2차 사면체(C3D10) |
| `ppm_knuckle_model.py` | PrePoMax 모델 구성(형상이면 메싱, 메시면 그대로) |
| `run_fea.sh <파일> <hmax> <hmin> <work_dir> <job> [field] [nodes]` | PrePoMax 헤드리스 + CalculiX |
| `parse_dat.py` | 강성 추출 → `<job>_stiffness.json` |
| **`pipe.sh <이름> <hmax> <make_shape 인자…>`** | **형상→해석 전체 사슬** |
| `check_clearance.py <shape.stl> [out.json]` | 이웃 부품과의 틈(조향 37자세), 원본 너클과 비교 |
| `stress_compare.py <base_dir> <job> <opt_dir> <job> [out.json]` | 필드 출력(.frd)으로 케이스별 von Mises 비교(참고 지표) |
| `to_reweight.py <이름> <run_dir> <강성.json> [margin]` | 복셀 예측–실측 차이를 가중치에 되먹인 문제 `to/<이름>/` 생성 |
| `render_stl.py <a.stl> … <out.png>` | STL 4방향 음영 렌더 |

사슬 실행 예:
```bash
bash scripts/pipe.sh base 4 base                     # 기준 쌍둥이 (약 9분)
bash scripts/pipe.sh vf20 4 to/runs/h5_vf20 0.0      # 최적 형상, offset 0.0 mm
```
산출물: `geom/pipe/<이름>_raw.stl`, `_mmg.stl`, `<이름>.step/.brep`, `fea/pipe/<이름>/<이름>_mesh.inp`, `<이름>_stiffness.json`.
(메시 파일은 `_mesh.inp` — CalculiX 작업 파일 `<이름>.inp` 와 이름이 겹치지 않게.)

강성비 비교:
```python
import json
a = json.load(open('fea/pipe/base/base_stiffness.json', encoding='utf-8'))['cases']
b = json.load(open('fea/pipe/vf20/vf20_stiffness.json', encoding='utf-8'))['cases']
print('  '.join('%s %.3f' % (k, b[k]['k'] / a[k]['k']) for k in a))
```

TO 실행(약 40분/회, RTX 3070 cuDSS, h=5):
```bash
PY="/c/_PYTHON/0_CK_Project/16. Topology Optimization/.venv/Scripts/python.exe"; TOR="/c/_PYTHON/0_CK_Project/16. Topology Optimization"
"$PY" -u scripts/to_run.py "$TOR/scripts/run_sp2_bracket.py" --config to/knuckle_to.yaml --preset KNUCKLE --dir to \
  --objective minmax --heaviside --volfrac 0.14 --out to/runs/h5_vf14 > to/runs/h5_vf14.log 2>&1
"$PY" scripts/to_eval.py to/runs/h5_vf14 && "$PY" scripts/to_view.py to/runs/h5_vf14
```

## 7. 백그라운드 작업

- 02:2x 메모리 부족으로 2건 강제 중단(hmax 3 해석 14 GB 와 다른 해석을 겹쳐 돌린 탓) → 02:27 사용자 요청("다시 재개해")으로 재개 → **03:01 전부 완료**(`b8dzd7n7m`).
- **규칙: CalculiX 해석은 한 번에 하나만.** hmax 3 은 14 GB. 중단되면 `ccx`·헤드리스 PrePoMax 가 고아로 남으니 확인해 정리(사용자 GUI PrePoMax PID 41676 은 건드리지 않는다).
- 03:12~04:30 `bnc6ntpk1`(w1 가중치 vf 0.19 → 0.18) 완료. 결과는 아래 "체적률 탐색".
- **실행 중(04:38 시작, 약 55분)**: `to_reweight.py w2 to/runs/h5_w1_vf19 fea/pipe/w1_vf19/w1_vf19_stiffness.json 1.02` 로 보정계수를 다시 내고
  TO(`--dir to/w2 --volfrac 0.19 --out to/runs/h5_w2_vf19`) → `to_eval`·`to_view` → `pipe.sh w2_vf19 4 to/runs/h5_w2_vf19 0.0`. 로그 `fea/pipe/w2_scan.log`.

### 체적률 탐색 (04:35 집계, 보정 가중치 w1, /쌍둥이, hmax 4)

| 형상 | 질량 | 복셀 z | 최소 강성비(CalculiX) | 판정 |
|---|---|---|---|---|
| `w1_vf20` | 3.293 kg (−30.1 %) | 0.909 | 1.102 (LBJ_X) | **합격 — 현재 최선** |
| `w1_vf19` | 3.207 kg (−31.9 %) | 0.961 | 0.937 (CAL_L_Y), 나머지 14개 ≥ 1.014 | 1개 미달 |
| `w1_vf18` | (3.31 kg raw) | 1.028 | — | 복셀 판정부터 불합격(STRUT·LBJ 0.97~0.99). mmgs 결과가 수밀이 아니어서 gmsh 도 실패 — 더 안 본다 |

- `w1_vf19` 상세: STRUT 1.119/1.067/1.055, LBJ 1.025/1.052/1.075, TRE 1.166/1.130/1.103, CAL_U 1.784/1.165/1.109, CAL_L 1.014/**0.937**/1.089, 모멘트(참고) 0.848/0.518/0.628.
  CAL_L_Y 는 w1 보정계수가 1.03 뿐이었는데 위상이 바뀌며 복셀 예측(1.09)보다 14 % 낮게 나왔다 → 보정계수는 위상에 따라 달라진다(반복 필요).
- **w2 결과(05:20) — `w2_vf19`: 3.203 kg(쌍둥이의 0.680배, −32.0 %), 15개 전부 합격, 최소 1.031(TRE_Y) → 현재 최선·최종 후보.**
  STRUT 1.119/1.069/1.063, LBJ 1.035/1.053/1.080, TRE 1.061/1.031/1.083, CAL_U 2.081/1.190/1.240, CAL_L 1.998/1.347/1.048,
  모멘트(참고) 0.846/0.513/0.627. 원본 STEP 기준으로도 최소 1.039. 파일 `geom/pipe/w2_vf19.step/.brep`, `fea/pipe/w2_vf19/`, 보정계수 `to/w2/factors.json`.
- 이웃 간섭(`geom/pipe/w2_vf19_clearance.json`): 원본보다 좁아진 이웃 없음. 타이로드 6.03 mm, 패드 7.17, 디스크 10.07, 로어암 14.82.
- 렌더 `geom/pipe/render_w2_vf19.png`: 암이 트러스/격자 꼴이고 5 mm 복셀 계단이 울퉁불퉁하게 남아 있다 — **개념 형상**이며 주조용 CAD 로는 다시 다듬어야 한다(최종 보고에 명시).
- **hmax 3 재확인 완료(05:31)**: 쌍둥이도 hmax 3 으로 푼 것과 비교해 최소 1.031(TRE_Y) 그대로, 15개 모두 hmax 4 값과 0.010 이내 → **`w2_vf19` 를 최종 형상으로 확정.**
- **별도 FCStd 완료(05:45)**: `knuckle_opt/CN7_FrontSuspension_KnuckleOpt.FCStd`(16.0 MB). 원본 FCStd 를 복사해 `KnuckleCasting_LH` 의 Shape 만 `w2_vf19.brep` 로 바꾸고,
  원본 형상은 `KnuckleCasting_LH_Original`(숨김)로 같은 `Knuckle_LH` 안에 남겼다. RH 는 원본 그대로(D8). 원본 FCStd 는 건드리지 않았다(수정 시각 10-07 그대로).
  헤드리스 저장은 `GuiDocument.xml`(색상 등)을 버린다 → 원본 zip 에서 옮겨 넣은 뒤 GUI 에서 열어 색상·조립 상태 확인하고 GUI 로 다시 저장했다. 화면 `geom/pipe/fcstd_w2_vf19.png`.
- **응력 참고 비교 완료(05:50)**: `fea/pipe/stress_compare.json`(구속 절점 둘레 4 mm 제외, von Mises 99.9 백분위). 최적/쌍둥이 비는 병진 케이스 0.76~1.57
  (TRE +47~57 %, CAL_L_Z +37 %), 모멘트 케이스 1.5~2.4배. 원자료 `fea/pipe/base_s/`, `fea/pipe/w2_vf19_s/` 의 .frd 는 각 1.4 GB(지워도 20분이면 다시 만든다).
- **결과 보고서 `REPORT_knuckle_lightweight.md` 작성, 계획 문서 10절에 S4~S7 기록(05:55). 계획의 S0~S7 전부 완료.**
- 경계는 체적률 0.19 부근(−32 %)으로 본다. vf 0.18 은 복셀 판정부터 불합격이라 더 내려가지 않는다.

### 이웃 부품 간섭 확인 (04:50, `w1_vf20`)

`scripts/check_clearance.py geom/pipe/w1_vf20_tess.stl geom/pipe/w1_vf20_clearance.json` (TO venv python) — 이웃 23개 × 조향 37자세에서
너클 표면 점의 최소 틈을 원본 너클과 나란히 낸다. **원본보다 좁아진 이웃 없음**(허용 0.5 mm). 움직이는 이웃: 로어암 14.95 mm(원본 13.99),
타이로드 6.18(5.96), 브레이크 디스크 10.68(원본 15 이상), 패드 8.75(9.17). 음수로 나오는 것(스터드·부트·캐리어·스트럿 몸통 등)은
너클에 조립돼 맞닿는 부품으로 **원본 모델에 이미 있는 겹침**이다(최적 형상이 더 깊어진 곳 없음). 최종 형상이 바뀌면 다시 실행.

### 재개 후 결과 (03:10 집계, /쌍둥이)

| 형상 | 질량 | 최소 강성비 | 비고 |
|---|---|---|---|
| **`w1_vf20`** (보정 가중치 TO, 살 붙임 없음) | **3.293 kg (−30.1 %)** | **1.102 (LBJ_X)** | **전부 합격 — 현재 최선.** 예측(1.10)과 일치 |
| `vf20_o015` hmax 4 | 3.382 kg (−28.2 %) | 1.033 (CAL_L_Z) | 합격 |
| `vf20_o015` hmax 3 (쌍둥이도 hmax 3) | 〃 | 1.032 (CAL_L_Z) | **메시 수렴 확인** — 15개 모두 h4 와 0.016 이내 |

- `w1_vf20` 상세: STRUT 1.204/1.126/1.123, LBJ 1.102/1.115/1.138, TRE 1.221/1.237/1.198, CAL_U 2.032/1.165/1.229, CAL_L 1.318/1.245/1.117,
  모멘트(참고) 0.911/0.557/0.702. 파일 `geom/pipe/w1_vf20.step/.brep`, `fea/pipe/w1_vf20/`.
- 쌍둥이 h3/h4 강성비 0.997~1.003 → hmax 4 로 충분.
- 가중치 되먹임이 통했다(같은 질량에서 최소 0.918 → 1.102). 여유 10 % 를 체적률로 바꾸는 중(vf 0.19, 0.18).
  복셀 기준 기울기로는 vf 0.01 당 최소 강성비 약 −0.07 → vf 0.19 에서 약 1.03, 0.18 은 미달 가능성.

## 8. 다음 할 일

계획의 S0~S7 은 끝났다. 실행 중인 백그라운드 작업 없음. **이후 진행분(S8)과 최신 할 일은 11절을 본다.** 아래는 S7 시점의 목록이다.

1. 스트럿 모멘트 강성(현재 0.51~0.85)을 판정에 넣을지(D2 대안) — 넣으면 `make_to_problem.py` 에 모멘트 케이스(S1/S2 짝힘) 추가 후 S3 부터 다시.
2. 합격 여유를 더 원하면 차선 `w1_vf20`(3.293 kg, 최소 1.102)로 교체 — FCStd 의 Shape 만 `geom/pipe/w1_vf20.brep` 로 바꾸면 된다.
3. 더 고운 격자(3~4 mm) 최적화(백엔드 gmg/pyamg 시험 필요), 주조 구배·필렛을 넣은 CAD 재설계, 강도·피로 검토.
4. RH 에 거울상 적용(D8 대안), 커밋(전부 미커밋, 사용자 요청 시).
5. `_brain` 의 `projects/cn7-front-suspension/cn7-knuckle-lightweighting` 은 02:30 기준(진행 중·3.382 kg)으로 적혀 있다 — 다음 `/brain` 때 최종 결과(3.203 kg)로 갱신.

## 9. 최종 보고에 꼭 넣을 것

- 메싱 경로 이탈(5절 2항): 최적 형상의 사면체 메시는 gmsh, PrePoMax 는 모델 구성·해석.
- 쌍둥이가 원본보다 0.7~7.9 % 강하게 나오는 것과 그 원인 미규명(4.2절).
- 한계: 주조 구배·최소 살두께·피로/강도는 미반영(강성 조건만), 면 처리된 주조면(STEP 은 평면 조각 수만 개).
- 원본 모델에서 발견한 것: 볼조인트 테이퍼 구멍 위가 하부 목으로 막혀 있고 스터드 나사부·너트가 목과 겹침;
  보어–허브 볼트 구멍 사이 벽 0.5 mm; 캘리퍼 러그에 구멍 없음; 러그 웹·조향 암·상부 목이 보스/러그/귀 면보다 두꺼움.
- 기본 결정 D1~D8 과, 바꾸면 어느 단계부터 다시 하는지.

## 10. 남겨 둔 것 / 정리 대상

- `geom/pipe/base_cad.*`, `base_fe.stl`, `base_tess.stl`, `base_cad_tess.stl`, `vf30_*`, `geom/knuckle_base_sdf*`,
  `fea/pipe_base/`, `fea/base_mmg/`, `fea/test_gmsh/` — 사슬 확정 전 시험 산출물(삭제해도 됨, 아직 안 지움).
- `PLAN_knuckle_lightweight.md` 10절에는 S1~S3 만 기록돼 있다. S4 이후는 이 문서가 최신.

## 11. S8 — 2.5 mm 격자 재최적화 (2026-12-09 오후, 이 절이 최신)

사용자가 5 mm 결과의 거친 표면·가는 막대를 지적했고, "솔버를 고쳐 더 고운 격자로 다시 최적화"하는 방법을 승인했다.

### 11.1 TO 저장소 수정 (`C:\_PYTHON\0_CK_Project\16. Topology Optimization`, 브랜치 `feat/drop-void-dofs` — 커밋 1f64ee7, `master` 병합 1846ca8, 원격 푸시는 안 함)

- `사전연구_클로드채팅/topopt3d_hires.py`: `optimize3d_hires(..., drop_void=False)` — void(mask==0) 요소와 거기에만 딸린 DOF 를 풀이에서 뺀다. 구속에 면으로 이어진 덩어리만 남긴다(`_active_elements`). 필터는 non-void 블록만 저장(`_build_filter_active`, Hs 는 전체 스텐실 합 유지 → 값 동치).
- `사전연구_클로드채팅/analysis.py`: `analyze_static(..., drop_void=False)`. `scripts/run_sp2_bracket.py`: `--drop-void`. `tests/test_drop_void.py` 신규 5개.
- 검증: `pytest tests` 840 통과, `pytest tests_gpu` 25 통과, 너클 5 mm 문제에서 기존 풀이와 강성 최대 상대차 7.5e-7.
- 제약: gmg·`lambda_min`·`check_reactions` 와 같이 쓰면 ValueError. 동결 대상(수학 정식화)은 손대지 않았다. 그 `.venv` 에 패키지 설치 금지.
- 효과: 너클은 격자 상자의 11 % 만 non-void. 5 mm 35만 → 5만 DOF(해석 130 s → 28 s), 2.5 mm 259만 → 34만 DOF(해석 72 s, GPU 4.2 GB, 최적화 반복당 약 20 s).

### 11.2 너클 쪽 변경

- `to_baseline.py [h] [backend] [이름] [drop]` — 이름을 주면 `to/<이름>/` 에 문제 정의 기록. 떠 있는 하중 절점에 닿는 설계 요소를 채움(2.5 mm 에서 LBJ 2절점, 복셀 3개 47 mm³).
- `to_eval.py` — 결과의 `drop_void` 를 따라감. `make_shape.py` 5번째 인자 `sigma_h`(기본 0.35). `pipe.sh <이름> <hmax> <run_dir> <offset> [sigma_h]`.
- `to_reweight.py <이름> <run_dir> <최적 강성.json> [margin] [기준 강성.json] [가중치 출처] [noclip]` — 2.5 mm 는 복셀이 대부분 비관적이라 하한 1 을 푼다(noclip).
- 실행: `to_run.py "$TOR/scripts/run_sp2_bracket.py" --config to/knuckle_to.yaml --preset KNUCKLE --dir to/<h25|h25w1|h25w2> --objective minmax --heaviside --h 2.5 --rmin 5.0 --volfrac 0.19 --drop-void --out to/runs/<이름>` → `to_eval.py <run> cudss` → `bash scripts/pipe.sh <이름> 4 to/runs/<run> 0.0 0.8`.

### 11.3 결과 (CalculiX hmax 4, /쌍둥이)

| 형상 | 질량 [kg] | 병진 최소 | 모멘트 RX/RY/RZ |
|---|---|---|---|
| 이전 최종 `w2_vf19` (5 mm) | 3.203 | 1.031 (TRE_Y) | 0.85/0.51/0.63 |
| `h25_vf23` (1/c₀ 가중치) | 3.602 | 1.300 (CAL_L_Z) | 1.21/0.77/0.94 |
| `h25w1_vf19` (보정 1회, margin 1.04) | 3.243 | 1.009 (LBJ_X) | 0.91/0.50/0.69 |
| **`h25w2_vf19`** (보정 2회, margin 1.03) | **3.245** | **1.059 (LBJ_Z)** | 0.91/0.51/0.69 |

- 채택 형상: 체적 457,072 mm³, 솔리드 유효·단일, 원본 STEP 기준 최소 1.076, 복셀 예측과 CalculiX 차이 1.5 % 이내.
- 틈: `geom/pipe/h25w2_vf19_clearance.json` — 원본보다 좁아진 이웃 없음(타이로드 6.29, 패드 7.35, 디스크 9.43, 로어암 14.91).
- 조립 모델: `CN7_FrontSuspension_KnuckleOpt_v2.FCStd`(이전 `…KnuckleOpt.FCStd` 는 w2_vf19 그대로 둠). 그림 `geom/pipe/render_h25w2_vf19.png`, `geom/pipe/fcstd_h25w2_vf19.png`.
- 보고서: `REPORT_knuckle_lightweight.md`·`.html` 을 채택 형상 기준으로 갱신(HTML 은 `scripts/make_report_html.py` — 3 mm·응력 결과 파일이 생기면 자동으로 실린다).

### 11.4 hmax 3 재확인·응력 비교 (완료, 12-09 저녁)

첫 시도는 3 mm 해석 도중 PC 메모리 부족으로 하네스가 종료했다. 사용자 요청으로 다시 돌렸다(가벼운 응력 해석 먼저, 한 번에 하나).

- hmax 3(`fea/pipe/h25w2_vf19_h3/`, 630 s): 병진 최소 1.059(LBJ_Z)로 hmax 4 와 같다. 15개 중 차이가 가장 큰 것은 CAL_L_X 1.289 → 1.310. 모멘트 0.911/0.509/0.693.
- 응력(`fea/pipe/h25w2_vf19_s/`, `fea/pipe/h25w2_vf19_stress_compare.json`, von Mises 99.9 백분위, /쌍둥이): 타이로드 X/Y/Z 1.82/1.59/1.42, 나머지 병진 0.87~1.12, 모멘트 RX/RY/RZ 1.42/2.16/1.85.
- 보고서 응력 절 확장(12-11, 사용자 요청 "응력 비교해석도 보고서에 포함시켜"): 응력비 막대 그림, 분포 그림 두 장(`fea/pipe/h25w2_vf19_stress.png`·`_stress2.png`), 표에 채택 최대값·이전 최종안 응력비 열 추가. 분포 그림은 `scripts/render_stress.py <base_dir> <base_job> <opt_dir> <opt_job> <out.png> <케이스,..> [elev,azim ..]`(TO venv python, `scripts/` 에서 실행, `.frd` 에서 뽑은 값은 `<job>_vm.npz` 로 남겨 재사용). `stress_compare.py` 는 가져다 쓸 수 있게 main 가드를 넣었다.
- `stress_compare.py` 는 numpy 가 필요하다 — TO venv python 으로 실행(시스템 python 에는 없음).
- 보고서 MD·HTML 과 아티팩트에 반영함.

### 11.5 사용자 결정 대기

TO 저장소 `master` 의 원격 푸시, 스트럿 모멘트 강성을 판정에 넣을지(여전히 RY 0.51), 체적률 0.185 추가 절감(약 40 g 추정), RH 거울상, 주조용 CAD 재설계, 너클 프로젝트 커밋, `/brain` 갱신.

## 12. 두 번째 최적화 — 주조성 제약 (2026-12-11 시작, 이 절이 최신)

### 12.1 요청 (원문: `../두번째 최적화 프롬프트.txt`)

첫 번째 조건(질량 최소화, 입력점강성 ≥ 원본, 볼팅부·휠 체결부 비설계, PrePoMax + CalculiX)은 전부 유지하고 주조성 제약을 더한다.
1. 단일 중실체, 내부 공동 금지
2. 관통 개구부 금지(원본 기능 구멍 외의 창 금지, 암이 갈라지는 트러스형 불가)
3. 살빼기는 외곽 단면 축소와 금형 빼기 방향으로 열린 비관통 포켓(리브·웹)만
4. 설계 영역의 모든 벽·리브·웹 ≥ 8 mm. 비교용으로 12 mm 도 풀어 질량 차이 확인
- 진행: SIMP 가 1~4 를 다룰 수 있는지 먼저 검토 → 안 되면 대안 제안 후 진행. 최종 형상에서 관통 개구부·최소 두께를 **실측**하고 첫 번째 결과와 질량·강성비·응력비를 한 표로 비교.
- 사용자 추가 지시(12-11): **handoff 문서를 중간중간 저장하면서 진행**.

### 12.2 검토 결론과 채택한 방법

- 기존 SIMP 코드(자유 밀도 + 필터 + Heaviside η 0.5)는 1~4 를 다루지 못한다: 공동·창 제어 없음, 빼기 방향 미구현(저장소 로드맵에만), 필터 반경은 두께를 보장하지 않음.
- 대안으로 **주조 형상 최적화(빼기 방향 높이장 매개변수화)** 를 너클 쪽 스크립트로 구현했다. TO 저장소는 고치지 않고 FE 해석·MMA 모듈만 import 한다.
- 빼기 방향 = **Y(허브 축)**. 원본 복셀을 축별 기둥으로 나눠 센 결과 여러 구간 기둥이 Y 11 %(전부 기능 구멍 자리), X 45 %, Z 58 %.
- 매개변수(`scripts/cast_param.py`): Y 기둥마다 재료는 한 구간 [bot, top].
  - 중간면 c = 원본 살의 가운데를 평활한 것(고정). 웹 반두께 = (tweb/2)·sec θ 가 하한.
  - 높이 변수는 평면 방향 **열림**(침식 → 팽창, 구조 요소 nw 칸)을 거친다 → 폭 nw 칸 미만 리브는 사라진다. 팽창만 쓰면 가려진 변수의 기울기가 0 이라 실패(바꿈).
  - 윤곽 = 뼈대 K(비설계 투영 + 원본 암 중심선)에서 측지 거리 D ≤ 폭 W(뿌리별 변수). 섬유를 따라 단조 → 창이 생길 수 없다.
  - (12-11 보완) 체결부 살이 있는 기둥도 중간면 웹을 품고, 이웃과 겹치지 않는 기둥은 버린다 → 이웃 기둥의 살이 이어진다. `--keep T` 로 얇은 체결부 벽 둘레의 원본 살을 남긴다(12.5절).
- 정식화(`scripts/to_cast.py`): min V/V0, s.t. f_k·c_k/c0_k − 1 ≤ 0 (병진 15개, MMA). c0 는 `to/c0_h2.5.json`(to_eval 과 같은 기준), f_k 는 복셀–CalculiX 보정계수.
  - 밀도 보간 지수 `--penal 2`: h=5 시험에서 0/1 재해석과 가장 잘 맞았다(1 은 38 % 낙관, 3 은 무겁게 수렴).
  - 2.5 mm 격자에서 반복당 약 4.5 s(활성 요소 8.6만, 자유도 29.6만).
- 격자가 2.5 mm 라 평면 폭은 3칸 = 7.5 mm, 5칸 = 12.5 mm 로만 나온다 → **8 mm 조건: nw 3·tweb 7.5 + 재구성 offset +0.25 mm, 12 mm 조건: nw 5·tweb 12.5 + offset −0.25 mm** 로 맞출 계획(실측으로 확인).

### 12.3 새 스크립트·변경

| 파일 | 역할 |
|---|---|
| `scripts/cast_param.py` | 주조 매개변수화(기둥 구조, 뼈대, 순방향·역전파). 민감도는 h=5 유한 차분과 1 % 안쪽 일치 |
| `scripts/to_cast.py <out_dir> --h 2.5 --nw 3 --tweb 7.5 --penal 2 [--factors f.json] [--init run] [--iters N] [--fd]` | 최적화. 산출 `xPhys_minmax.npy`·`sp2_result.json`(to_eval·make_shape 호환), `cast_fields.npz`, `cast_x.npy` |
| `scripts/cast_view.py <run_dir>` | 윤곽·두께 지도 `cast_view.png` |
| `scripts/check_cast.py <tess.stl> <out.json> [t_min]` | 실측: 위상(덩어리·공동·관통 구멍 수), Y 기둥 구간 수, 광선 두께. 기준은 `geom/pipe/base_castcheck.npz` |
| `scripts/cast_pipe.sh <이름> <offset> <t_min>` | to_eval → 그림 → pipe.sh(재구성·CalculiX) → check_cast → 강성비 |
| `scripts/make_shape.py` (수정) | run_dir 에 `cast_fields.npz` 가 있으면 구간 끝을 연속값으로 사용. main 가드 추가 |

### 12.4 실측 방법과 기준값 (`check_cast.py`, 1 mm 복셀)

- 위상: 관통 구멍 수 b1, 그리고 **기능 구멍(보어·허브 볼트 4·스트럿 볼트 2·테이퍼 2)을 메운 뒤 남는 관통 개구부 수**. 남는 것의 위치는 닫기(반경 2~11 mm)로 찾아 기준과 대조한다.
- 빼기 방향: Y 기둥마다 살 구간 수(기준보다 많은 기둥 수), Y 투영 윤곽의 구멍.
- 두께: 설계 영역 표면점에서 안쪽 법선 광선이 마주 보는 면(법선 내적 < −0.5)에 닿는 거리. 양쪽 면이 모두 늘릴 수 없는 면(원본 표면 그대로 / 설계 공간 경계 / 체결부·가공면)이면 따로 센다.
- 두께 표본의 분류(12-11 추가): ① 양쪽 면이 모두 늘릴 수 없는 면 → "늘릴 수 없는 벽", ② 한쪽 면만 그런 면이고 기준 형상의 같은 자리 벽(3 mm 이상)보다
  얇지 않음 → "원본에서 물려받은 벽"(예: 허브 볼트 구멍 둘레 보스 벽은 원본이 5.8 mm 인데 살이 덧붙어 7.5 mm 로 재짐), ③ 나머지 = 판정 대상. ①②는 표본 수만 따로 적는다.
- 막힌 테이퍼 구멍 끝의 살(원본 12.5 mm)이 5~7 mm 로 줄어드는 것을 막으려고 `nondesign_prims(P, tmin)` 이 테이퍼 보스를 막힌 끝(boss1) 너머로 tmin 만큼 늘린다(12-11, `c12_d`·`c8_f` 부터 최적화에 반영; `c8_e` 는 재구성에만 반영).
- 이 CAD 모델의 사정: 볼조인트·타이로드 테이퍼 구멍은 기준 형상에서 막힌 구멍(끝에 살 12.5 / 4 mm), 허브 볼트 3번 구멍은 ABS 보스가 4 mm 걸쳐 있다(기준도 같다).

| 형상 | 관통 구멍 b1 | 기능 구멍 외 개구부 (새로 생긴 것) | 공동 | 구간 2개 이상 Y 기둥 (기준보다 많은 기둥) | 두께 최소 / 1 % | 8 mm 미만 |
|---|---|---|---|---|---|---|
| 기준 쌍둥이 `base` | 10 | 1 (원본, 캘리퍼 암 쪽 (−28, −749, 331)) | 0 | 1961 | 2.2 / 10.0 mm | 0.17 % (볼트 구멍–보어 사이 등 원본 형상) |
| 첫 번째 결과 `h25w2_vf19` | 20 | 11 (11) | 0 | 4852 (3480) | 2.2 / 6.0 mm | 8.3 % |
| 8 mm 3차 `c8_c`(가는 살 제거 뒤 `c8_c_g2`) | 9 | 0 (0) | 0 | 1918 (157, 조각 ≤ 15 mm²) | 2.8 / 8.0 mm | 0.83 % |

### 12.5 진행 상태 (12-11 07:10 갱신 — 이 절의 이전 갱신 시각 표기는 어림값이라 지웠다)

- [x] 검토·방법 구현·민감도 검증
- [x] 1차(`c8_a`, `c12_a`): 주조성 실측 불합격 → 원인 두 가지를 고침(아래). 보정계수 `to/c8w1`, `to/c12w1`.
  1. 얇은 체결부 벽이 홀로 드러남 → `to_cast.py --keep T`(벽이 T 보다 얇은 체결부를 **벽 두께 방향으로만** 부풀려 그 안의 원본 살을 남김). 8 mm 조건 T = 9.0, 12 mm 조건 T = 13.0.
  2. 이웃 기둥의 살이 Y 로 어긋나 끊김 → `cast_param.py`: 체결부 살이 있는 기둥도 웹을 품음 + 이웃과 안 겹치는 기둥은 버림.
- [x] 2차(`c8_c` keep 8.5, `c12_b` keep 12.5):
  - `c8_c`: 4.154 kg, 최소 강성비 0.975(LBJ_X), **관통 개구부 0·공동 0**, 8 mm 미만 1.1 %. 보정계수 `to/c8w2/factors.json`.
  - `c12_b`: 4.600 kg, 최소 0.945(STRUT_X), 12 mm 미만 7.2 %. 보정계수 `to/c12w2/factors.json`. → **12 mm 조건은 경량화 여지가 거의 없어 보인다**(원본 자체에 8~12 mm 벽이 많다).
  - 남은 얇은 곳의 원인과 고침: (a) 가공 자리 옆 테두리·돌기 → `make_shape.py` 가 가공 뒤 형상에서 지름 약 (T−1.5) mm 공이 못 들어가는 가는 설계 살을 지움,
    (b) 체결부 덩어리 둘레에 억지로 남던 1.5칸 테두리 → `cast_param.py` 고리 칸별 폭 하한(체결부 덩어리 옆은 0, 암 중심선 옆만 nw 칸 보장).
  - **변수 구조가 또 바뀌어 c8_c·c12_b 는 --init 로 못 쓴다.**
- [x] 3차(`c8_d`: keep 9.0, 테두리 하한 0, 가는 살 제거): 4.083 kg, 최소 강성비 0.984(STRUT_Y, 나머지 ≥ 1.005), 공동 0.
  - **새 개구부 1개**: 스트럿 클램프의 두 면판과 두 볼트 보스가 이루는 고리(뼈대 K 자체가 고리) 안쪽 웹이 비워짐 → `cast_param.py`: `K |= fill_holes(K) & ok` 로 고침.
  - 8 mm 미만 1.4 % — 거의 전부 **평면 방향 폭(리브·암)이 7.0~8.0 mm** 인 곳(웹의 Y 두께는 ≥ 8.0). 격자 3칸 7.5 mm + offset 0.25×2 = 8.0 을 정확히 겨냥해서 재구성 오차만큼 미달한 것.
    → **치수 겨냥을 올린다: 8 mm 조건 = nw 3 + offset 0.75 (평면 9.0), tweb 7.0 (웹 8.5). 12 mm 조건 = nw 5 + offset 0.25 (평면 13.0), tweb 12.0 (웹 12.5).**
  - 보정계수 `to/c8w3/factors.json`(offset 0.25 기준이라 0.75 에서는 강성이 남을 것 → 한 번 더 되먹임 예상).
- [x] 4차 `c8_e`(nw 3·tweb 7.0·keep 9.0·offset 0.75, 고리 안쪽 채움): **4.405 kg, 최소 강성비 1.103(STRUT_X) — 강성이 10 % 남음**. 주조성: 덩어리 1, 공동 0,
  새 개구부 0(기능 구멍 외 개구부 0), 판정 대상 벽 1 % 8.74 mm, 8 mm 미만 0.23 %. 보정계수 `to/c8w4/factors.json`(목표 1.02).
- [x] 12 mm 3차 `c12_d`(nw 5·tweb 12.0·keep 13.0) 최적화 끝: 복셀 4.450 kg. 첫 검증은 **재메싱 불량으로 gmsh 실패**(로그 `fea/pipe/c12_d_pipe_fail.log`).
  원인: 가는 살 제거가 12 mm 조건(공 지름 11.5)에서 체결부 보스 둘레 원본 살과 가공면 밑을 깎아, 가공 여유 층이 홀로 뜬 얇은 조각이 생김.
  고침(`make_shape.py`, 12-11): ① 굵기를 **가공 구멍·가공면을 메운 형상**에서 잰다, ② 계단 없이 거리장으로 잘라 낸다, ③ 비설계부는 `max(·, fND)` 로 그대로 둔다.
  여유는 1.5 → 0.75 mm(`c8_e` 재구성 시험 `c8_e_m`: 8 mm 미만 0.23 % → 0.09 %, 옛 방식 기준).
- [x] 8 mm 5차 `c8_f`(보정계수 `to/c8w4`) 최적화 끝: 복셀 3.862 kg.
- [x] `c12_d` 검증(재구성 고친 뒤): **4.565 kg, 최소 강성비 1.049(LBJ_X)**, 새 개구부 0(+ 20 mm³ 미만 흠 1: 스트럿 볼트 구멍 입구의 0.5 mm 원본 살 조각), 공동 0,
  판정 대상 벽 1 % 12.7 mm, 12 mm 미만 0.01 %. 보정계수 `to/c12w3/factors.json`.
- [x] `c8_f` 검증: **4.257 kg(−9.6 %), 최소 강성비 0.997(TRE_X) — 0.3 % 미달**, 새 개구부 0, 공동 0, 판정 대상 벽 1 % 8.84 mm, 8 mm 미만 0.05 %(최소 5.7 mm).
  보정계수 `to/c8w5/factors.json`.
- [x] `check_cast.py`: 기능 구멍 메우기를 끝에서 2.5 mm 넘기고, 막는 데 20 mm³ 미만인 흠은 새 개구부에서 빼 따로 센다(`tiny_new_openings`). 기준(`base_castcheck.json`) 다시 만듦.
- [x] **최종 형상 확정(12-11 06:50쯤)**
  - **8 mm 조건 `c8_g`: 4.227 kg(쌍둥이 대비 −10.2 %), 병진 최소 강성비 1.026(STRUT_Y)**, 덩어리 1·공동 0·새 개구부 0, 판정 대상 벽 1 % 8.77 mm, 8 mm 미만 0.01 %(최소 6.7 mm).
    (`to_cast.py to/runs/c8_g --h 2.5 --nw 3 --tweb 7.0 --penal 2 --keep 9.0 --factors to/c8w5/factors.json --init to/runs/c8_f`, 재구성 offset 0.75)
  - **12 mm 조건 `c12_e`: 4.452 kg(−5.4 %), 병진 최소 1.023(LBJ_X)**, 덩어리 1·공동 0·새 개구부 0, 판정 대상 벽 1 % 12.64 mm, 12 mm 미만 0.05 %(최소 10.7 mm).
    (`to_cast.py to/runs/c12_e --h 2.5 --nw 5 --tweb 12.0 --penal 2 --keep 13.0 --factors to/c12w3/factors.json --init to/runs/c12_d`, 재구성 offset 0.25)
  - 이웃 틈: 두 형상 모두 원본보다 좁아진 이웃 없음(`geom/pipe/c8_g_clearance.json`, `c12_e_clearance.json`).
- [x] 3 mm 메시 재확인(`fea/pipe/c8_g_h3/`, `fea/pipe/c12_e_h3/`, 기준 `fea/pipe/base_h3/`): `c8_g` 병진 최소 1.026(STRUT_Y), `c12_e` 1.023(LBJ_X) — 4 mm 판정과 같다.
- [x] 조립 FCStd: `CN7_FrontSuspension_KnuckleOpt_v3_cast8.FCStd`(v2 를 복사해 `KnuckleCasting_LH` 의 Shape 만 `geom/pipe/c8_g.brep` 로 바꿈, 헤드리스 저장이라
  `GuiDocument.xml` 은 v2 것을 옮겨 넣음 — **GUI 에서 열어 보지는 않았다**). 원본 FCStd·v2 는 그대로.
- [x] 응력 비교(/쌍둥이, 99.9 백분위): `c8_g` 병진 0.76~1.14(타이로드 1.10/1.14/1.06), 모멘트 1.41/1.77/2.18 · `c12_e` 병진 0.79~1.10, 모멘트 1.27/1.55/1.54.
- [x] 보고서 `REPORT2_knuckle_castable.md` 작성(그림 `geom/pipe/render_c8_g_c12_e.png`, `geom/pipe/sections_c8_g.png`, 3 mm 메시 재확인 포함).
- [x] 보고서 갱신(12-11, 사용자 요청 "보고서도 업데이트 해줘"): `REPORT_knuckle_lightweight.md` 머리에 두 번째 작업 조건과 요약 표를 넣고 7절(두 번째 최적화, `REPORT2_knuckle_castable.md` 와 같은 내용)을 붙임. `scripts/make_report_html.py` 에 두 번째 최적화 블록(`SECOND`, 수치는 `c8_g`·`c12_e` 결과 json 에서 읽음)을 넣어 `REPORT_knuckle_lightweight.html` 재생성, 같은 HTML 을 아티팩트 "CN7 너클 경량화 결과 보고서"에 다시 게시함. `REPORT2` 를 고치면 7절도 같이 고칠 것.
- [x] 문서 정리(12-11, 사용자 요청 "claude.md readme.md 등 문서파일 필요한 업데이트"): 저장소 루트(`20. FreeCad_MCP/`)에 `CLAUDE.md`·`README.md` 새로 만듦(전에는 없었다). TO 저장소 문서(`CLAUDE.md`·`README.md`·`_claude_docs/ARCHITECTURE.md`·`SOLVER_SCALING_3D.md` §9-5·`TROUBLESHOOTING.md`)에 `drop_void` 와 주조성 제약 검토 결과를 넣음 — 둘 다 미커밋.
- 후속 판단(12-11): SIMP 코어를 주조성 제약용으로 확장할 필요는 지금 없다(이유는 TO 저장소 `_claude_docs/ARCHITECTURE.md` 고도화 로드맵 6, `_brain` 의 `castable-shape-optimization-heightfield-vs-simp`). 여러 부품 반복 사용·다방향 금형이 필요해지면 높이장 모듈을 TO 저장소의 선택 모듈로 옮기는 것을 검토.
- 사용자 결정 대기: 최종 형상(첫 번째 `h25w2_vf19` / 두 번째 8 mm `c8_g`) 선택, `REPORT2` 단독본 유지 여부.
- [x] **12절 작업 전부 완료.** 비교 표는 `python scripts/cast_table.py "h25w2_vf19=첫 번째(SIMP)" "c8_g=두 번째 8 mm" "c12_e=두 번째 12 mm"` 로 다시 만든다.
- [x] 커밋·병합(12-12, 사용자 요청 "main으로 merge 해" — 이 저장소의 기본 브랜치는 `master`): 두 번째 최적화(`knuckle_opt/`)와 루트 `CLAUDE.md`·`README.md` 를
  `feat/knuckle-lightweight` 에 커밋하고 `master` 로 fast-forward 병합. 이어서 10-07 모델 v2 변경분(`cn7_geo.py` 도입, `cn7_build.py` 등,
  FCStd·shots·단일 파일 HTML 보고서)을 사용자 승인을 받아 `master` 에 별도 커밋. TO 저장소 문서·`_brain` 은 미커밋.

새 스크립트 추가분: `scripts/cast_geom.sh <이름> <run_dir> <offset> <t_min> [out 이름]`(재구성+실측만), `scripts/cast_table.py`(비교 표).
주의: GPU 는 8 GB 라 to_cast·to_eval 은 한 번에 하나만(하나가 5 GB). CalculiX 도 한 번에 하나. 사용자 GUI PrePoMax(PID 41676)·FreeCAD 는 건드리지 않는다.
진단용 임시 스크립트(스크래치패드): `diag_topo.py`, `diag_slice.py`, `diag_zoom.py`(점 둘레 단면), `diag_thin.py`(얇은 표본 위치), `diag_holes.py`, `dbg3.py`(이웃 겹침).

## 13. 고도화 방안·양산 곡면화 조사 (2026-12-12, 제안만 — 실행한 실험 없음)

- 사용자 요청: 너클 최적화를 파악하고 문헌·논문·오픈 저장소를 조사해 고도화 방안을 제안, 최적화 형상을 양산 수준 매끄러운 곡면 CAD(또는 메시)로 만드는 방법 포함.
- 보고서 `reports/너클 최적화 고도화와 양산 곡면화.md`, 근거 노트 5편 `research_notes/너클 최적화 고도화와 양산 곡면화/`(실무·하중, 주조 제약 TO, TO→CAD 재구성, CAD 친화 최적화, 형상최적화·검증 도구). 커밋 aae8715(브랜치 research).
- 요지: ① 절감률(−10 %/−31 %)은 공개 사례 범위 안, 격차는 정식화(스트럿 모멘트·응력·미스유즈·휠단 캠버/SAT 강성) ② 2차 높이장 형상은 FreeCAD `Part.BSplineSurface.approximate`(정규격자 높이장) + 구배 벽 + OCC 필렛으로 NURBS B-rep 직행(경로 B1), 중기엔 최적화 변수를 B-spline 제어점으로(S1) ③ 1차 유기형은 고품질 메시(A1) 기본, NURBS 는 상용(Rhino/Inspire) 기준선 — 공개 SubD→STEP 도구 없음.
- 단기 PoC 후보(사용자 결정 대기): P0 형상 품질 검사 스크립트, P1 `c8_g` B1 재현(PrePoMax 메싱 성공·강성 ±2 %), P2 구배·필렛 스윕, P3 단위하중 응력 텐서 중첩으로 상대 강도 기준선, P4 pyLife FKM-linear, P5 CalculiX C3D10 좌표 감도 시험편. 상세 기준은 보고서 4장.

## 14. P0 형상 품질 검사 · P1 c8_g NURBS B-rep 재현 (2026-12-12 오후~밤 — 이 절이 최신)

사용자 지시 "P0과 P1 진행해봐"(13절 후보). 브랜치 research 에 커밋(2026-12-12).

### 14.1 P0 — 형상 품질 검사 (완료)
- `scripts/geom_quality.py`(freecadcmd, 환경변수 GQ_IN/GQ_OUT/GQ_TESS/GQ_FIELDS): 유효·수밀, 면 수·종류, 체적(B-rep·테셀레이션 둘 다),
  면 사이 연속성(공유 모서리 3점 법선각: G1 < 0.5°, 날카로움 > 10°; 주조면/가공면 = tools.json 공구 0.5 mm 안), 주조면 구배(Y 기준
  |구배| < 0.5/1/2/3° 면적비, cast_fields 를 주면 분할면 (top+bot)/2 기준 부호), 비평면 주조면 곡률 반경, STEP 왕복.
- `scripts/geom_dist.py`(TO venv): 표면 STL 두 개의 대칭 거리(점–삼각형 정확 거리, 후보는 1 mm 이하로 쪼갠 삼각형 중심 KD-트리 k=40).
  자기 자신 rms 0.001 mm, 0.37 mm 법선 오프셋 시험 중앙값 0.3700 으로 검증. 5번째 인자(예 0.5)를 주면 가공면 근처 점을 뺀다.
- `scripts/geom_check.sh <이름> [기준 이름] [cast_fields]` → `geom/pipe/<이름>_quality.json`·`_qtess.stl`(·`_dist_<기준>.json`·`_distcast_<기준>.json`).
- 기준선(모두 유효·솔리드 1·STEP 왕복 체적차 < 1e-7):

| 형상 | 면 수 | 질량 kg | 주조-주조 모서리 | 그중 G1 | 날카로움(>10°) | 구배 < 1° 면적 | 부호 구배 < 0° | STEP MB |
|---|---|---|---|---|---|---|---|---|
| base(쌍둥이) | 18,825 | 4.709 | 25,474 | 3,947 | 4,964 (13.8 m) | 13.2 % | – | 22.0 |
| h25w2_vf19 | 28,452 | 3.245 | 37,642 | 1,998 | 13,298 (35.7 m) | 7.3 % | – | 32.5 |
| c8_g | 26,527 | 4.227 | 34,689 | 2,384 | 11,634 (31.3 m) | 10.5 % | 11.7 % | 30.7 |
| c12_e | 24,045 | 4.452 | 30,838 | 1,865 | 9,655 (26.3 m) | 10.0 % | 10.9 % | 28.0 |

  패싯 형상이라 비평면 주조면 0(곡률 반경 표본 없음), 면 수 기준(≤ 2,500)·G1 은 예상대로 불합격.
- 주의: B-spline 면이 많은 형상은 FreeCAD `Shape.Volume` 이 수 % 틀린다(실측 +1.4~+33 %) → geom_quality 는 닫힌 테셀레이션 체적을 함께 적고
  닫혔으면 질량을 그것으로 쓴다. 열린 테셀레이션의 부호 체적은 원점에서 멀어(y ≈ −750) 크게 틀린다.

### 14.2 P1 — c8_g 높이장 → NURBS B-rep (`scripts/make_brep_hf.py`) — 불합격, 경로 B3 로 대체 후 판정
- 시도 1 (단차 > τ 6 mm 로 영역 분할, 영역별 [기둥 − top 위 − bot 아래] 합집합): 같은 B-spline 윗면을 공유하는 영역 몸통끼리 합치면 불리언이 깨짐
  (합 459 cm³ → 90 cm³).
- 시도 2 (top·bot 성분을 따로, 반공간 몸통 합집합 ∩ 윤곽 기둥): ① FITPACK 평활 스플라인(s > 0) 계수가 ±2만 mm 로 튀어 절단 실패 → 보간(s = 0)
  ② 성분 밖을 가장 가까운 값으로 채우면 경계에서 70 mm 불연속 → 조화 연장 ③ 단차를 돌아서 이어진 성분 안의 단차(높이 오차 최대 28 mm) →
  최소 절단(max-flow)으로 반복 분할(top 22·bot 16 면) ④ 그래도 겹친 기둥 합집합이 0.1 mm 급 모서리·구멍 8개짜리 면을 만들고 한 면이 삼각화 실패.
  이 판은 scratchpad 에만 보관(make_brep_hf_components.py).
- 시도 3: top·bot 을 각각 하나의 B-spline 면(1.25 mm 격자로 2배 올린 높이장을 σ 1.5 mm 평활, 매듭 간격 1.875 mm 최소제곱 →
  164×164 극점, 맞춤 오차 p99 0.16 mm)으로 — 단차는 σ 폭 경사. 높이장 몸통 H = 윤곽 기둥 − top 위 − bot 아래: **면 4장·유효·620 cm³**,
  STEP 6.2 MB(`geom/pipe/c8_g_b1_hf.step/.brep`, 테셀레이션 `_hf.stl`). 두께(세로) 최소 7.7 mm.
- **OCC 불리언 벽**: H ∪ (원본 ∩ 유지 영역 keep 9) 이 빈 결과·엉뚱한 체적. 유지 6조각 중 허브·스트럿 클램프 2조각에서 실패, 해석적 유지
  프리미티브(원기둥·상자)와도 실패, 퍼지 0.01/0.05·극점 242²→164² 로도 안 됨. H 의 윤곽 벽–윗면 교선이 극점 ~1만 개 B-spline.
  box 벽 대조 시험은 20 GB 메모리로 중단. → 보고서 계획대로 B3(메시)로 물러남. **H(NURBS B-rep 자체)는 산출물로 남김.**
- B3 첫 시도(폐기): 테셀레이션끼리 manifold3d 로 (H ∪ (K∩P)) − (T−K) → 질량 4.165 kg 이지만 원본 면이 겹치는 곳에 비다양체 모서리,
  두께 8 mm 미만 5 %·최소 0.05 mm(c8_g 는 0.014 %·6.7 mm), mmgs 거부. OCC 로 mmgs 몸통 − (공구 − 원본) 도 Null shape
  (유지 살에 가공 여유가 없어 원본 면과 겹침).
- B3 (최종): `make_shape.py` 에 `KN_FT_MESH=<stl>` 옵션 — 설계 살 fT 만 H 의 부호거리로, 유지 살·허용 공간·가는 살 제거·가공 여유는
  c8_g 와 동일. offset 0 이면 4.081 kg(−3.5 %, H 의 경사가 단차 벽 위 모서리를 깎음) → **offset 0.35 mm 로 질량 맞춤**:
  `KN_FT_MESH=$KO/geom/pipe/c8_g_b1_hf.stl bash scripts/cast_geom.sh c8_g to/runs/c8_g 0.35 8 c8_g_b3` →
  `make_tets.py geom/pipe/c8_g_b3.brep fea/pipe/c8_g_b3/c8_g_b3_mesh.inp 4 1.0`(gmsh 37 s, 절점 35만) → `run_fea.sh … c8_g_b3 "" nodes`(9.5 분).
- 폐기한 B3 첫 시도: 테셀레이션끼리 manifold3d 로 (H ∪ (원본∩유지)) − (공구 − 원본) → 원본 면이 겹치는 곳에 비다양체 모서리·0.05 mm 살,
  mmgs 거부. 메시 거리 측정(시도 3 H 기반 대 c8_g): 주조면 RMS 0.70·p99 1.96 — c8_g 자체 mmgs 대 원 등치면은 RMS 0.13.
- PrePoMax #11 시험 `scripts/ppm_mesh_test.py`(가져온 STEP 을 Netgen 2차 사면체로만 메싱): H 의 STEP(면 4장) 가져오기·분할 7 s, 그러나
  **Netgen 표면 메싱이 1800 s 시간 제한 초과**(164² 극점 B-spline 면에서 "retry Surface 1" 반복). 로그 `fea/pipe/c8_g_b1_ppm/mesh_test.log`.

### 14.3 P1 판정 (보고서 4.1절 기준)

| 기준 | 결과 | 판정 |
|---|---|---|
| 유효 단일 솔리드 | H(NURBS 4면) 유효 · 최종 가공 형상의 NURBS B-rep 은 OCC 불리언 실패 · B3 유효·솔리드 1 | B1 ✗ / B3 ✓ |
| 위상(몸체 1·공동 0·새 구멍 0) | B3: 1·0·0, 관통 9(c8_g 9) | ✓ |
| 면 ≤ 2,500 | H 4 · B3 28,957(패싯) | B3 ✗ |
| c8_g 대칭 거리 RMS ≤ 0.3·p99 ≤ 1.0 | B3 전체 0.48·1.62, 주조면 0.59·1.75 mm | ✗ |
| 질량 4.227 ± 1 % | B3 4.232 kg(+0.11 %, offset 0.35 보정) | ✓ |
| PrePoMax 가져오기 + Netgen ≤ 10 분 | H: 가져오기 7 s, Netgen 30 분 초과 · B3 는 gmsh 37 s | ✗ |
| 병진 강성 c8_g ± 2 %·최소 ≥ 1.000 | B3/c8_g −5.6 ~ +21.1 %, 최소비 0.971(STRUT_Y; c8_g 1.026) | ✗ |
| 간섭 | 원본보다 좁아진 이웃 없음 | ✓ |
| 두께 < 8 mm | 0.32 %(c8_g 0.014 %), 최소 6.56 mm | △ |

- 강성 차이의 원인(1 mm 격자에서 두 형상의 살을 가장 가까운 하중점 영역별로 비교): 같은 질량에서 캘리퍼 러그 영역 +1.4·+1.5 cm³, 허브 −2.0·스트럿
  −1.6 cm³ → CAL_* +5~21 %, STRUT_Y/Z −5 %. 2D 높이장 평활(σ 1.5 mm, 단차 최대 55 mm)이 단차 벽을 경사로 바꿔 굵은 기둥 쪽 살을 깎고,
  균일 offset 보정은 가는 러그에 상대적으로 더 붙는다 — 분포를 못 맞춘다.
- P0 지표: B3 는 다시 복셀(1 mm)·mmgs(4.5 mm)를 거쳐 c8_g 와 같은 패싯 형상(날카로운 주조 모서리 12,460 vs 11,634, 부호 구배 < 0° 13.6 %
  vs 11.7 %) — 곡면 품질 이득 없음. H 자체는 면 4장, 비평면 주조면 곡률 반경 p1 2.8·p50 18 mm, **부호 구배 < 0° 1.3 %·−1° 넘는 역구배
  0.14 %(c8_g 11.7 %·6.0 %)** — 높이장 표현의 이점(윤곽 벽은 Y 평행 압출이라 구배 0°, 24 %).
- 산출물: `geom/pipe/c8_g_b1_hf.{brep,step,stl,json}`·`_keep.brep`·`_hf_quality.json`, `geom/pipe/c8_g_b3.{brep,step}`·`_raw/_mmg/_tess.stl`·
  `_cad/_castcheck/_clearance/_quality/_dist_c8_g/_distcast_c8_g.json`, `fea/pipe/c8_g_b3/`(강성 `c8_g_b3_stiffness.json`).
- 스크립트 변경: 신규 `geom_quality.py`·`geom_dist.py`·`geom_check.sh`·`make_brep_hf.py`·`ppm_mesh_test.py`, `make_shape.py` 에 `KN_FT_MESH`
  (기본 동작 불변). `geom_quality.py` 는 B-spline 면 `Area` 가 음수로 나오는 경우를 abs 로 처리.
- 다음 후보: ① 높이장 평활을 단차에서 끊기(포크 세션 제안: 중간면 기준 상대 높이로 영역 분할) — 그러면 OCC 불리언 문제가 다시 나오므로
  패치를 작게(극점 수 ↓) ② 평활을 TO 단계로 옮겨(to_cast 의 높이장에 필터) c8_g 자체를 높이장 몸통으로 평가·재최적화 — "재현" 대신
  "높이장 NURBS 를 설계 변수로" ③ Netgen 대신 gmsh(OCC 커널)로 H 의 STEP 을 직접 메싱해 #11 재시험.

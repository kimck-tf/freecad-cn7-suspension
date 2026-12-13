# CLAUDE.md

FreeCAD 1.1 + freecad-mcp 로 차량 섀시 기구(서스펜션·조향·브레이크)를 스크립트로 모델링하고, 그 위에서 부품 경량화를
하는 작업 폴더다. 사람용 개요는 `README.md`.

## 범위

- git 이 추적하는 것은 루트 문서(`CLAUDE.md`·`README.md`)와 **`cn7_front_suspension/`** 뿐이다(현대 아반떼 CN7 전륜 맥퍼슨 +
  랙-피니언 조향 모델과 LH 너클 경량화 `knuckle_opt/`). 기본 브랜치는 `master`, 원격은 `origin` = GitHub `kimck-tf/freecad-cn7-suspension`(공개 저장소 — 올리는 것은 모두 공개된다).
- 모델은 v2(`cn7_build.VERSION`, 실물형 곡면·필렛·랙 부트)이고 너클 경량화도 v2 에서 출발했다. v1 결과는 `CN7_report_v1.html`·`shots/v1/`
  와 커밋 fe9511c 에 있다.
- 추적하지 않는 형제 폴더: `cn7_rear_suspension/`(후륜 멀티링크) · `brake_module/`(디스크 브레이크) · `cn7_damper_bracket_poc/` ·
  `freecad-mcp/`(상위 프로젝트 neka-nat/freecad-mcp 클론, 자체 .git — `.gitignore`) · `cn7_front_suspension/refs/`(내려받은 제3자
  자료 — `.gitignore`). 커밋에 섞지 않는다(`git add .`·`git add -A` 금지, 파일을 지정해 add).

## 환경

| 용도 | 실행 파일 |
|---|---|
| FreeCAD GUI·MCP | `.mcp.json` → `uvx freecad-mcp==0.1.25 --freecadcmd "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe"` |
| 헤드리스 FreeCAD | `C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe` · 사면체 메시는 번들 `gmsh.exe` |
| 모델 쪽 단독 스크립트 | FreeCAD 번들 Python(numpy·scipy 포함) |
| `knuckle_opt` 의 numpy·cupy 스크립트 | `C:\_PYTHON\0_CK_Project\16. Topology Optimization\.venv\Scripts\python.exe` — 시스템 python 에는 numpy 가 없다 |
| 해석 | PrePoMax(모델 구성, 헤드리스) + CalculiX |

## 좌표·단위 (`cn7_kinematics.py`)

차량 설계 좌표 X = 후방 +, Y = 우측 +, Z = 상방 +, 원점은 전륜 차축 중심선의 차량 중앙 지면. mm·deg. RH = Y > 0,
LH(운전석) = Y < 0, LH 하드포인트는 RH 의 Y 대칭. 조향 입력은 스티어링 휠 각(좌회전 +). 하드포인트는 공개 제원에서 역산·추정한
값이고 현대 설계 데이터가 아니다.

## 지켜야 할 것

- **원본 `cn7_front_suspension/CN7_FrontSuspension.FCStd` 를 덮어쓰지 않는다.** 경량화 결과는 `knuckle_opt/` 의 별도 FCStd
  (`…KnuckleOpt.FCStd` 5 mm 안 · `…_v2.FCStd` 첫 번째 채택안 · `…_v3_cast8.FCStd` 주조성 제약 8 mm 안).
- `cn7_build.build()` 는 `CN7_FrontSuspension` 이라는 열린 문서를 **저장하지 않고 닫은 뒤** 새로 만든다 — 사용자 GUI 에 그 문서가
  열려 있으면 먼저 확인한다.
- **위상최적화 저장소(`16. Topology Optimization`)는 코어 정식화 동결.** 모듈 import 로만 쓴다. 솔버 쪽 가산적 옵션
  (예: `drop_void`)은 사용자 승인을 받고 그 저장소 규칙(전체 회귀 green)대로 넣는다. 그 `.venv` 에 패키지를 설치하지 않는다.
- **사용자가 띄운 GUI(FreeCAD, PrePoMax)는 건드리지 않는다.** 헤드리스로 직접 띄운 프로세스만 종료한다(PID 로 구분).
- 자원: GPU 8 GB — `to_run`·`to_cast`·`to_eval`(각 약 5 GB)은 한 번에 하나. RAM 32 GB — CalculiX 도 한 번에 하나
  (hmax 3 해석은 약 14 GB).
- Bash: 긴 `sleep` 은 차단된다 → `run_in_background` 또는 `until <조건>; do sleep 10; done`. heredoc 안 파이썬에 역슬래시
  문자열을 쓰면 깨진다 → `os.sep` 이나 Write/Edit 도구.
- 긴 작업은 단계마다 해당 폴더의 `HANDOFF.md` 를 갱신한다.

## 참조 트리거

- CN7 전륜 모델(형상·기구학·조향·검증·렌더·보고서)을 고치거나 다시 만들 때 → `README.md` §CN7 전륜 모델 먼저 읽기
- 너클 경량화를 이어서 하거나 결과를 설명할 때 → `cn7_front_suspension/knuckle_opt/HANDOFF.md` 먼저 읽기
  (첫 번째 최적화 11절, 두 번째(주조성 제약) 12절, 스크립트 표 6절·12.3절, 품질 검사·강도 기준선 14~15절,
  매끈한 최종 형상: 16절 기둥 교체 B-rep 은 실패 기록, **17절 거리장 방식 = 세 번째 결과**(17.6절 강성·틈·주조성))
- 너클 경량화의 결과·한계를 인용할 때 → `cn7_front_suspension/knuckle_opt/REPORT_knuckle_lightweight.md`
  (1~6절 첫 번째, 7절 두 번째, 8절 선회·전후 조합 하중의 한계, 9절 세 번째(매끈한 형상). HTML 은 `scripts/make_report_html.py` 로 다시 만든다)
- 첫 번째 최적화의 계획·결정 D1~D8·초기 기록 → `cn7_front_suspension/knuckle_opt/PLAN_knuckle_lightweight.md`
- 위상최적화 솔버 옵션·제약을 쓸 때 → `16. Topology Optimization/CLAUDE.md`

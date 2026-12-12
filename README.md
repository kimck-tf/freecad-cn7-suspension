# FreeCAD MCP — 차량 섀시 기구 모델

FreeCAD 1.1 을 [freecad-mcp](https://github.com/neka-nat/freecad-mcp) 로 Claude Code 에 연결해, 공개 제원만으로 차량 섀시 기구를
스크립트로 모델링하고 검증한다. 이 저장소가 추적하는 것은 **현대 아반떼(CN7) 전륜 서스펜션·조향 모델**과 그 **LH 너클 경량화**다.

하드포인트는 공개 제원(윤거, 얼라인먼트, 랙 스트로크, 최대 조향각, 록투록 회전수)에서 역산·추정한 값이다. 현대 설계 데이터가 아니다.

## 폴더

| 경로 | 내용 | git |
|---|---|---|
| `cn7_front_suspension/` | CN7 전륜 맥퍼슨 스트럿 + 랙-피니언 조향 모델 | 추적 |
| `cn7_front_suspension/knuckle_opt/` | LH 너클(주조) 경량화 — 위상최적화·주조성 형상 최적화 + PrePoMax·CalculiX 검증 | 추적 |
| `cn7_front_suspension/refs/` | 내려받은 제3자 참고 자료 | 제외 |
| `cn7_rear_suspension/`, `brake_module/`, `cn7_damper_bracket_poc/` | 후륜 멀티링크, 디스크 브레이크, 댐퍼 브래킷 시험 | 추적 안 함 |
| `freecad-mcp/` | 상위 프로젝트 클론(자체 .git) | 제외 |

## 준비

- FreeCAD 1.1(`C:\Program Files\FreeCAD 1.1`). MCP 서버는 `.mcp.json` 이 `uvx freecad-mcp==0.1.25` 로 띄운다.
- 너클 경량화 쪽: 위상최적화 저장소(`C:\_PYTHON\0_CK_Project\16. Topology Optimization`)의 `.venv` Python(numpy·cupy, RTX 3070 8 GB),
  PrePoMax, CalculiX.

## CN7 전륜 모델 (`cn7_front_suspension/`)

스티어링 휠 각 하나로 컬럼 → 중간축 → 피니언 → 랙 → 타이로드 → 너클·휠이 움직인다. 강체마다 `App::Part` 하나이고, 조향하면
Placement 만 바뀐다. RH 형상을 만든 뒤 XZ 평면 대칭으로 LH 를 얻는다.

| 파일 | 역할 | 실행 |
|---|---|---|
| `cn7_kinematics.py` | 공개 제원·추정 하드포인트·닫힌 해 조향 기구학(`pose(sw_deg)`) | FreeCAD 비의존(numpy) |
| `cn7_geo.py` | 곡면 형상 도우미(로프트·스윕·회전 프로파일, 실패 시 원형을 돌려주는 필렛) | FreeCAD 안 |
| `cn7_build.py` | 형상 생성 v2(`build()` → 문서). 곡면·필렛·구배·프레스 플랜지·주조 보스, 피니언은 창성 치형 | FreeCAD 안 |
| `cn7_steer.py` | 자세 적용(`apply_pose(doc, sw_deg)`)과 조향 슬라이더 패널(`show_panel()`) | FreeCAD 안 |
| `CN7_Steering_Demo.FCMacro` | FCStd 를 열고 조향 패널을 띄우는 데모 매크로 | FreeCAD 메뉴 매크로 |
| `cn7_verify.py` | 실제 형상에서 검증(`run_all(doc, path)` → `verification.json`): 볼조인트 닫힘, 링크 길이, 조향각·캠버, 조향비, 간섭, 최소 틈 | FreeCAD 안 |
| `cn7_design_check.py` | 타이로드 엔드 위치 역산, 범프 스티어·캠버 변화, 롤 센터·스크럽 반경 점검 | 번들 Python |
| `cn7_render.py`, `cn7_capture.py` | `shots/` 이미지·애니메이션 | FreeCAD GUI 안 |
| `cn7_export_mesh.py`, `cn7_report.py`, `cn7_report_template.html` | 3D 뷰어용 메시 내보내기와 단일 파일 HTML 보고서(`CN7_report_*.html`) | FreeCAD 안 / 번들 Python |
| `explainer_build/make_standalone.py` | 설명용 HTML 조각에 `shots/` 이미지를 넣어 단일 파일(`CN7_explainer.html`)로 | 아무 Python |

FreeCAD Python 콘솔(또는 MCP `execute_code`)에서:

```python
import os, sys
HERE = r"C:\_PYTHON\0_CK_Project\20. FreeCad_MCP\cn7_front_suspension"
sys.path.insert(0, HERE)
import cn7_build, cn7_steer, cn7_verify
doc = cn7_build.build()                  # 형상 생성 — 같은 이름의 열린 문서를 닫고 새로 만든다
cn7_steer.apply_pose(doc, 180.0)         # 스티어링 휠 180° 좌회전 자세
cn7_verify.run_all(doc, os.path.join(HERE, "verification.json"))   # 전 조향 범위 검증, 끝나면 직진 자세로 돌아간다
```

- `build()` 는 `CN7_FrontSuspension` 이라는 **열린 문서를 저장하지 않고 닫는다.** GUI 에서 그 문서를 고치던 중이면 먼저 저장한다.
- `CN7_FrontSuspension.FCStd` 가 기준 모델이다. 덮어쓰지 말고 고친 결과는 다른 이름으로 저장한다.

## LH 너클 경량화 (`cn7_front_suspension/knuckle_opt/`)

목적은 질량 최소, 조건은 입력점 15개(스트럿 클램프·하부 볼조인트·타이로드·캘리퍼 러그 상/하 × X/Y/Z)의 강성 ≥ 원본, 그리고
볼팅부와 휠 체결부 보존이다. 결과는 같은 재구성 경로로 만든 원본 "쌍둥이"(4.709 kg) 대비 값이다.

| 결과 | 방법 | 질량 | 병진 최소 강성비 | 비고 |
|---|---|---|---|---|
| 첫 번째 (`…KnuckleOpt_v2.FCStd`) | SIMP 위상최적화, 2.5 mm 격자 | 3.245 kg (−31 %) | 1.059 | 트러스형, 관통 창 11개 — 주조 어려움 |
| 두 번째 8 mm (`…KnuckleOpt_v3_cast8.FCStd`) | 빼기 방향 높이장 주조 형상 최적화 | 4.227 kg (−10 %) | 1.026 | 공동 0, 새 관통 창 0, 최소 두께 8 mm(표본 0.01 % 미달) |
| 두 번째 12 mm (`geom/pipe/c12_e.step`) | 같은 방법, 최소 두께 12 mm | 4.452 kg (−5 %) | 1.023 | 비교용 |

사슬: 형상(음함수) → 재메싱(mmgs) → FreeCAD 솔리드 + 공구 절삭(체결부 면 복원) → gmsh 2차 사면체 → PrePoMax 모델 구성 →
CalculiX 18스텝. 한 번에 돌리는 셸 스크립트는 `scripts/pipe.sh`(위상최적화 결과)와 `scripts/cast_pipe.sh`(주조 형상)다.

| 문서 | 내용 |
|---|---|
| `REPORT_knuckle_lightweight.md` / `.html` | 결과 보고서 — 1~6절 첫 번째, 7절 두 번째(주조성 제약). HTML 은 `python scripts/make_report_html.py` |
| `REPORT2_knuckle_castable.md` | 두 번째 최적화 단독본(7절과 같은 내용) |
| `HANDOFF.md` | 진행 기록·스크립트 표·재현 명령(11절 첫 번째, 12절 두 번째) |
| `PLAN_knuckle_lightweight.md` | 첫 번째 최적화 계획과 결정 |

한계: 구배·필렛·분할선 미반영, 강도·피로 미검토, 스트럿 모멘트 강성(판정 제외)은 0.5~0.9 로 낮아짐, 최적 형상의 메싱은
PrePoMax 대신 gmsh. 상세는 보고서의 한계 절.

# 너클 경량화 발표 슬라이드 — 원본

팀 공유용 발표 자료(2026-12-12 32장 6부 → 12-14 39장 7부: 조합 하중 1장과 3차 결과(매끈한 형상) 1부 6장 추가)의 원본과 그림·차트를 만든 스크립트.
발표본은 claude.ai Slides 아티팩트다: https://claude.ai/artifact/7aF62ZfQ1G1cTRt3sWr36j
(slug `353b0ebe-3354-4a9b-9e48-e933b305ed4c`, 만들 때는 소유자만 보기). **아티팩트는 12-12 판(32장) 그대로다** — 12-14 갱신은 아래 단일 파일과 `deck/` 원본에만 있다.

**파일 하나로 된 발표본: `CN7_knuckle_lightweighting_slides.html`** (약 8.6 MB — 3차 Blender 렌더 7장이 절반). 그림·글꼴이 모두 들어 있어 인터넷 없이
브라우저로 열린다. → / Space 다음, ← 이전, F 전체 화면, N 발표자 노트, P 인쇄(PDF 39쪽), H 도움말. 주소 끝 `#5` 로 5번째 장을 바로 연다.

## 구성

| 경로 | 내용 |
|---|---|
| `CN7_knuckle_lightweighting_slides.html` · `build_single_html.py` | 파일 하나로 된 발표본과 그것을 만드는 스크립트 |
| `deck/project/` | 아티팩트에 올라가는 파일 그대로: `deck.json`(장 순서·절), `deck.css`, `slides/<id>.html`(장마다 `<section>` + 발표자 노트 `<aside>`) |
| `deck_img/` | 슬라이드에 실린 그림 21장(차트 5, 프로그램 화면 잘라낸 것 5, 그 밖의 자른 그림 4, 3차 Blender 렌더 `smooth_*` 7) |
| `cap/shape_*.png` | 다섯 형상(기준·1차·8 mm·12 mm·3차) 렌더, 두 방향. 3차는 해석 솔리드 테셀레이션(`c8_g_sdf5_fe_tess.stl`) |
| `stats.json` · `stats.md` | 결과 파일에서 읽은 수치(보고서 표와 241값 대조) |
| `timeline.json` · `timeline.md` · `raw_*.json` | 대화 기록에서 뽑은 작업 이력·작업량 지표(1·2차 두 세션 + 12-14 에 더한 3차 구간 `raw_w3core.json`) |

슬라이드 HTML 은 그림을 업로드 주소 `/_blob/<id>` 로 가리킨다. id ↔ 로컬 파일 대응은 `preview.py` 의 `LOCAL` 에 있다
(30개. `sections_c8_g.png` 는 `../geom/pipe/` 의 것을 그대로 쓴다). 12-14 에 더한 11개는 아티팩트에 아직 올리지 않아
업로드 id 대신 `md5('local:<경로>')` 를 키로 쓴다. `chart_timeline.png` 은 12-14 에 3차 레인을 더하고 가로축을 AI 활성 시간(20분 이상 멈춘 구간을 빼고 이어 붙임)으로 바꿔 그림이 바뀌었다(키는 옛 업로드 id 그대로, 아티팩트의 것은 옛 그림).

## 다시 만들기

파이썬은 위상최적화 저장소 가상환경(`…\16. Topology Optimization\.venv\Scripts\python.exe`, 아래 `PY`)을 쓰고 **이 폴더에서** 실행한다.

1. 수치: `PY extract_stats.py .. stats.json` (결과 파일은 읽기만)
2. 작업 이력: `PY -I extract.py . <label>=<세션.jsonl>@<시작 UTC>@<끝 UTC> …` 로 `raw_<label>.json` 8개를 만든 뒤
   `PY build_timeline.py`. 각 label 의 세션 파일·구간은 `raw_<label>.json` 의 `file` · `first_event_utc` · `cutoff_utc` 에 있다.
   3차(12-14 추가)는 `w3core=<fce9ee97…jsonl>@2026-12-13T01:11:03.000Z@2026-12-13T20:39:28.000Z` 로 9번째 raw 를 만든다.
3. 차트: `PY make_charts.py`(stats.json → `chart_ratios`·`chart_candidates`, 결과 JSON → `chart_smooth`·`chart_combo`), `PY make_timeline.py`(timeline.json → `chart_timeline`)
4. 형상 렌더: `PY render_shapes.py` (`../geom/pipe/*_tess.stl` → `cap/shape_*.png`. 3차는 기존 네 형상의 자르기 상자를 그대로 써서 기존 그림이 바뀌지 않는다).
   3차 Blender 렌더: `PY crop_smooth.py` (`../shots_smooth/r_*.png` → `deck_img/smooth_*.png`)
5. 프로그램 화면 — 사용자가 띄운 FreeCAD·PrePoMax 는 건드리지 않고 따로 띄워 찍는다:
   - FreeCAD: `freecad.exe --user-cfg <user.cfg 사본> fc_window.py` → 상태마다 `cap/<state>.ready` 가 생기면
     `powershell -File cap_window.ps1 -ProcId <pid> -Out cap\fc_window_<state>.png -Screen` 로 찍고 `cap/<state>.go` 를 만든다.
     `fc_capture.py` 는 3D 뷰만 저장(`fc_view_assembly_iso.png`).
   - PrePoMax: `PrePoMax.exe -f ..\fea\pipe\c8_g_s\c8_g_s.frd -u MM_TON_S_C --script ppm_capture_frd.py --scriptArgs "c8_g_s" -w <작업 폴더> -x No --rpc Off --onPrompt Accept`
     뒤 남은 창을 `cap_window.ps1` 로 `cap\ppm_window_results.png` 에 찍는다. FE 모델 그림은 `ppm_capture.py`(메시 .inp 로 연다).
   - 끝나면 띄운 프로세스만 PID 로 닫는다.
6. 자르기: `PY crop_caps.py`(창 화면·조립 뷰·FE 모델) → `PY crop_extra.py`(나머지 5장. 같은 값으로 다시 만들어 기존 그림과 화소 단위로 같음을 확인함)
7. 확인: `PY preview.py <id> …` → `preview/<id>.png` (헤드리스 Chrome 1920×1080). 128 px 여백 밖으로 나간 요소를 적는다.
8. 파일 하나로 굽기: `PY build_single_html.py <글꼴 폴더>`. 글꼴은 google/fonts 저장소에서 받는다(OFL):
   `ofl/ibmplexsanskr/IBMPlexSansKR-{Regular,SemiBold,Bold}.ttf`, `ofl/jetbrainsmono/JetBrainsMono[wght].ttf`(→ `JetBrainsMono-wght.ttf`).
   슬라이드에 쓰인 글자만 남겨 넣고, 그림은 한 번씩만 무손실 WebP(작을 때)로 넣는다.

## 다시 올리기

그림을 바꾸면 아티팩트에 새로 올려 받은 `/_blob/<id>` 로 슬라이드 HTML 을 고치고 `preview.py` 의 `LOCAL` 에도 넣는다.
파일은 `project/deck.json` · `project/deck.css` · `project/slides/<id>.html` 경로로 올린다(patch).

## 여기 두지 않은 것

- 프로그램 창 원본 캡처(`cap/fc_window_fcw*.png` · `ppm_window_results.png` 등): 콘솔에 사용자 폴더 경로가 찍혀 있어 두지 않았다. 5단계로 다시 찍는다.
- FreeCAD 설정 사본(`fc_user.cfg`), 미리보기 PNG, 대화 기록 발췌(`docs_*.jsonl`), 대화 기록을 훑던 보조 스크립트.

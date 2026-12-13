"""Assemble timeline.json / timeline.md from raw_*.json produced by extract.py (run in this folder)."""
import json, datetime

J = lambda n: json.load(open(f"raw_{n}.json", encoding="utf-8"))
R = {n: J(n) for n in ["opt1", "opt2", "opt2full", "w1core", "w1wrap", "w1draft", "w2core", "w2post", "w3core"]}
# w3core(12-14 추가) = fce9ee97…jsonl 의 3차(매끈한 형상) 구간: 요청 12-13 10:11:03 ~ "그대로 한계로 기록하고 커밋해"(12-14 05:39:28) 직전

def prompts(r, full_ids=()):
    out = []
    for i, h in enumerate(r["human_prompts"]):
        t = h["text"].strip()
        d = {"kst": h["kst"], "source": h["promptSource"], "chars": len(t), "text_300": t[:300]}
        if i in full_ids:
            d["text_full"] = t
        out.append(d)
    return out

def eng_table(r):
    return {k: v for k, v in r["eng_launch"].items() if v["incl_wrappers_commands"] or v["direct_commands"]}

def session_summary(r):
    keep = ["first_event_kst", "last_event_kst", "cutoff_utc", "wall_clock_hours", "active_hours_gap_lt_20min",
            "active_incl_background_union_hours", "turn_duration_sum_hours", "assistant_api_responses_unique_msg_id",
            "assistant_text_blocks", "tool_calls_total", "tool_counts", "tool_errors", "models",
            "background_jobs_launched", "background_jobs_with_completion", "background_jobs_status",
            "background_jobs_sum_hours", "background_jobs_union_hours", "idle_gaps_ge_20min"]
    s = {k: r[k] for k in keep}
    s["human_prompts_count"] = len(r["human_prompts"])
    s["slash_commands"] = [{"kst": x["kst"], "command": x["command"], "args": x["args"]} for x in r["slash_commands"]]
    s["compactions"] = r["compactions"]
    s["eng_launch"] = eng_table(r)
    s["writes"] = [{"kst": w["kst"], "path": w["path"]} for w in r["writes"]]
    s["background_jobs"] = r["background_jobs"]
    s["git_commits"] = [{"kst": g["kst"], "desc": g["desc"], "result_head": g["result"][:400]} for g in r["git_commits"]]
    return s

o1, o2, o2f = R["opt1"], R["opt2"], R["opt2full"]
cost = o1.get("cost_state") or {}
cost1 = {"totalCostUSD": round(cost.get("totalCostUSD", 0), 2),
         "totalAPIDuration_h": round(cost.get("totalAPIDuration", 0) / 3.6e6, 2),
         "totalToolDuration_h": round(cost.get("totalToolDuration", 0) / 3.6e6, 2),
         "totalDuration_h": round(cost.get("totalDuration", 0) / 3.6e6, 2),
         "totalLinesAdded": cost.get("totalLinesAdded"), "totalLinesRemoved": cost.get("totalLinesRemoved")} if cost else None

MILESTONES = [
    # (id, kst, phase, event, evidence / how matched, confidence)
    ("opt1_prompt", "2026-12-08 22:18:18", "1차", "1차 최적화 지시 프롬프트(사람)", "사람 입력(promptSource=typed) 원문", "exact"),
    ("simp_review_plan", "2026-12-08 22:23:31", "1차", "진행 계획 문서 PLAN_knuckle_lightweight.md 작성 — 'SIMP 위상최적화는 쓸 수 있다, 다만 세 가지를 맞춰야 한다'(질량 최소화 목적 부재→가중 min-max+체적률 이분 탐색 등)", "Write 도구 호출(파일 경로·본문 'SIMP … 쓸 수 있다')", "exact"),
    ("first_baseline_fe", "2026-12-08 22:27:17", "1차", "첫 기준(원본) 강성 FE 해석: PrePoMax(MCP run_job 'base_h6') → 22:28:25 헤드리스 run_fea.sh 재현 → 22:29~22:35 메시 4·3 mm 수렴 확인(백그라운드)", "mcp__prepomax__run_job 호출 시각, 첫 run_fea.sh 명령, 22:30:50 assistant '기준 강성은 나왔고'", "exact"),
    ("to_run_written", "2026-12-08 22:44:23", "1차", "SIMP 실행 래퍼 scripts/to_run.py 작성", "Write 도구 호출", "exact"),
    ("first_simp_run", "2026-12-08 22:56:53", "1차", "첫 SIMP 위상최적화 실행(h=5 mm, 체적률 0.30, 가중 min-max) — 23:39 완료", "to_run.py 를 실행하는 Bash(run_in_background) 첫 호출 + 완료 알림", "exact"),
    ("first_full_chain", "2026-12-09 00:21:09", "1차", "형상 재구성→FreeCAD CAD→gmsh→PrePoMax/CalculiX 검증 사슬(pipe.sh) 첫 실행(기준 쌍둥이)", "pipe.sh 첫 실행 명령(설명 '전체 사슬 스크립트 작성 후 기준 쌍둥이로 끝까지 실행')", "exact"),
    ("first_opt_shape_fe", "2026-12-09 00:49", "1차", "첫 최적 형상(체적률 0.20)을 솔리드로 재구성해 CalculiX 검증", "백그라운드 명령 설명", "exact"),
    ("oom_kills", "2026-12-09 02:23:47", "1차", "PC 메모리 부족으로 백그라운드 작업 2건 강제 종료 → 02:27 한 번에 하나씩 재개 (1차 세션 전체 killed 4건)", "task-notification status=killed", "exact"),
    ("w2_vf19_pass", "2026-12-09 05:20:44", "1차", "5 mm 격자 합격 형상 w2_vf19: 3.203 kg, 15개 병진 강성 합격(최소 1.031) — '최종 형상으로 확정'(05:34)", "백그라운드 완료 알림 + HANDOFF 갱신 Bash 본문", "exact"),
    ("fcstd_v1", "2026-12-09 05:31:50", "1차", "조립 모델 CN7_FrontSuspension_KnuckleOpt.FCStd 저장(헤드리스 FreeCAD, 원본 FCStd 미수정)", "mcp__freecad__execute_code_headless 본문의 doc.save()", "exact"),
    ("report1_md", "2026-12-09 05:49:37", "1차", "결과 보고서 REPORT_knuckle_lightweight.md 생성(결과 json 에서 수치를 읽는 스크립트)", "Bash 명령 설명 '결과 파일에서 수치를 읽어 결과 보고서 생성' + 본문 '# CN7 LH 너클(주조) 경량화 — 결과 보고서'", "exact"),
    ("report1_html", "2026-12-09 06:19:32", "1차", "HTML 보고서 생성 + 06:20:03 claude.ai 아티팩트 게시(사용자 06:17 '모바일에서도 볼 수 있게' 요청)", "make_report_html.py 실행 Bash, mcp__claude-artifacts__publish_files", "exact"),
    ("grid_study", "2026-12-09 08:37", "1차", "사용자 질문('복셀 5 mm 가 최선?') 후 격자 5·4·3·2.5 mm 솔버 시간·GPU 메모리 측정(08:37~10:11)", "백그라운드 작업 설명", "exact"),
    ("drop_void", "2026-12-09 14:08:40", "1차", "사용자 승인('권장한 첫번째 방법으로 진행', 14:05) 후 위상최적화 저장소에 drop_void 솔버 옵션 추가 → 14:10~15:47 pytest(전용·전체 회귀·GPU)", "Bash/Edit 본문의 drop_void, pytest 실행 명령", "exact"),
    ("simp_2p5mm", "2026-12-09 14:29", "1차", "2.5 mm 격자 SIMP 재최적화 3회: 14:29(vf 0.23) → 15:56(vf 0.19, 보정1) → 17:12(vf 0.19, 보정2 = h25w2_vf19)", "to_run.py 실행 명령 3건", "exact"),
    ("h25w2_vf19_adopted", "2026-12-09 18:26:31", "1차", "h25w2_vf19 CalculiX 검증 결과: 3.245 kg(−31.4 %), 병진 최소 강성비 1.059 → 18:27~18:28 새 최종안 제시, 18:33 보고서 스크립트에 '채택 형상'으로 반영", "pipe.sh 결과(tool_result) + assistant 텍스트 + Edit 본문 'FIN = h25w2_vf19 # 채택 형상'", "high (채택 선언은 assistant 판단; 사용자 별도 승인 메시지 없음)"),
    ("fcstd_v2", "2026-12-09 18:30:48", "1차", "CN7_FrontSuspension_KnuckleOpt_v2.FCStd 생성(복사 후 FreeCAD MCP 로 형상 교체·저장 18:31)", "Bash cp 명령 + mcp__freecad__execute_code", "exact"),
    ("report1_v2", "2026-12-09 18:35:21", "1차", "보고서 MD/HTML 을 2.5 mm 결과로 재작성, 18:36:32 아티팩트 재게시", "Bash 설명 'MD 보고서를 결과 파일에서 새 수치로 다시 작성'", "exact"),
    ("to_repo_commit", "2026-12-09 19:20:26", "1차", "위상최적화 저장소 커밋 1f64ee7(drop_void) + 병합 1846ca8(19:20:31) — 사용자 요청 19:20:10", "git commit 명령 결과 + git log", "exact"),
    ("final_checks_1", "2026-12-09 22:29:12", "1차", "3 mm 메시 재확인(최소 1.059 동일)·응력 비교 완료 보고, 22:29:03 아티팩트 재게시 — 1차 핵심 작업 종료", "assistant 텍스트", "exact"),
    ("report1_stress", "2026-12-11 00:51:31", "1차 마무리", "응력 비교해석을 보고서에 포함(사용자 00:44 요청) 후 아티팩트 재게시", "publish_files", "exact"),
    ("commit_opt1", "2026-12-11 00:53:51", "1차 마무리", "커밋 4ab0ffb '위상최적화 경량화: 스크립트·결과·보고서 추가'(브랜치 feat/knuckle-lightweight), 00:56:15 커밋 a578a45(작업 조건 원문 명기)", "git log", "exact"),
    ("opt2_prompt_draft", "2026-12-11 00:59:21", "2차 준비", "사용자가 2차 조건(꽉 찬 단일 솔리드, 최소 두께) 설명 → 01:01:49 AI 가 엔지니어링 프롬프트 초안 제안(8 mm 본 조건, 12 mm 비교 조건)", "사람 입력 + assistant 텍스트", "exact"),
    ("opt2_prompt", "2026-12-11 01:10:37", "2차", "2차(주조성 제약) 최적화 지시 프롬프트 — /clear 후 새 세션", "사람 입력 원문", "exact"),
    ("opt2_simp_review", "2026-12-11 01:14:39", "2차", "SIMP 코드가 주조성 제약 1~4를 다룰 수 있는지 루프 직접 검토 → 01:23 높이장(빼기 방향 Y) 주조 매개변수화로 결정, cast_param.py(01:24)·to_cast.py(01:25) 작성", "assistant 진행 텍스트 + Write", "high"),
    ("first_to_cast", "2026-12-11 01:29:35", "2차", "첫 to_cast 실행(h=5 mm 시험). 앞서 01:25~01:29 민감도 유한차분 점검 4회. 01:33:14 본 실행 c8_a(2.5 mm 격자, 8 mm)", "to_cast.py 실행 명령", "exact"),
    ("check_cast_pipe", "2026-12-11 01:37:54", "2차", "주조성 실측 check_cast.py(01:34)·검증 파이프라인 cast_pipe.sh 작성 → 01:51 첫 검증(c8_a)", "Write + 첫 cast_pipe.sh 실행", "exact"),
    ("api_error", "2026-12-11 04:22:47", "2차", "API 연결 오류로 응답 중단 → 사용자 '다시 시도'(06:06:50) 까지 1.7 h 공백", "<synthetic> assistant 메시지(API Error)", "exact"),
    ("c12_e_done", "2026-12-11 06:56:02", "2차", "12 mm 비교안 c12_e(06:32 실행) 검증 완료 → 응력 해석 착수(06:56:18). 4.452 kg(−5.4 %)", "백그라운드 완료 알림 + 다음 명령", "high"),
    ("c8_g_adopted", "2026-12-11 07:06:31", "2차", "8 mm 채택안 c8_g(06:43 실행, 07:05 검증 완료) '최종 형상 확정': 4.227 kg(쌍둥이 대비 −10.2 %), 병진 최소 강성비 1.026, 공동 0·새 개구부 0", "HANDOFF 갱신 Bash 본문 '최종 형상 확정' (문서 안의 '12-11 09:10' 표기는 AI 가 적은 시각으로, 실제 기록 시각과 다름)", "exact"),
    ("fcstd_v3", "2026-12-11 07:09:11", "2차", "CN7_FrontSuspension_KnuckleOpt_v3_cast8.FCStd 저장(헤드리스 freecadcmd)", "Bash 본문 + 결과 'saved'", "exact"),
    ("report2", "2026-12-11 07:27:00", "2차", "REPORT2_knuckle_castable.md 작성", "Write 도구 호출", "exact"),
    ("final_checks_2", "2026-12-11 08:01:20", "2차", "3 mm 메시 재확인(08:00) 후 2차 결과 최종 보고 — 2차 핵심 작업 종료", "assistant 텍스트", "exact"),
    ("report_html_7", "2026-12-11 08:52:02", "2차 후속", "통합 HTML 보고서(7절 두 번째 최적화) 재생성·아티팩트 재게시(사용자 08:47 요청)", "Edit make_report_html.py 08:51 + publish_files", "exact"),
    ("simp_extension_q", "2026-12-11 09:35:33", "2차 후속", "사용자 질문 'SIMP 코드를 주조성 제약용으로 업데이트할 필요?' → AI '지금 목적에는 필요 없다' 답변, 09:36 /brain 기록", "사람 입력 + assistant 텍스트", "exact"),
    ("docs_update", "2026-12-11 20:53:11", "2차 후속", "루트 CLAUDE.md·README.md 작성(사용자 20:49 요청). 이 시점부터 모델이 claude-opus-5-5 로 바뀜(20:49:40)", "Write 도구 호출, assistant message.model", "exact"),
    ("commit_opt2", "2026-12-12 10:24:03", "2차 후속", "커밋 8e894b7 '두 번째 형상 최적화(주조성 제약) 추가' + 5e210d6(루트 문서), master 로 fast-forward(사용자 10:21 'main으로 merge 해'). 10:25:36 커밋 2df8785 는 CN7 전륜 모델 v2(너클 작업 아님)", "git commit 명령 결과 + git log", "exact"),
    ("deck_request", "2026-12-12 10:39:48", "발표 준비", "슬라이드 제작 요청 — 이후 이벤트는 지표에서 제외", "사람 입력", "exact"),
    ("opt3_prompt", "2026-12-13 10:11:03", "3차", "매끈한 최종 형상 요청(사람): '최종 최적화 결과의 표면이 울퉁불퉁해서 … 엔지니어링적으로 정확한 지오메트리가 아니더라도 매끈하게 보여줄 수 있다면'", "사람 입력 원문", "exact"),
    ("brep_render", "2026-12-13 11:35:02", "3차", "첫 시도(원본 CAD 에 B-spline 조각을 끼운 기둥 교체 B-rep, 4.302 kg) 렌더 비교 그림 전달 — 10:17 '좋아 진행해봐' 후 1.3 h", "SendUserFile compare_smooth_cad.png", "exact"),
    ("brep_rejected", "2026-12-13 21:47:28", "3차", "사람 판정: '이 방법은 못쓰겠는데? … 이질적으로 결합된 모습' → 폐기. 렌더 전달 후 10.2 h 공백(사람 부재)", "사람 입력 원문", "exact"),
    ("sdf_start", "2026-12-13 22:59:05", "3차", "/compact 뒤 'HANDOFF.md 문서 확인하고 진행해' → 거리장 방식 착수(23:00 make_smooth_sdf.py 작성)", "사람 입력 + Write", "exact"),
    ("sdf_render", "2026-12-13 23:26:50", "3차", "거리장 방식 다섯 판 끝에 sdf5 렌더 비교 그림 전달(착수 후 28분)", "SendUserFile compare_sdf.png", "exact"),
    ("opt3_adopted", "2026-12-14 00:25:03", "3차", "사람 판정: '이 방법으로 진행 … 이 결과를 세번째 결과로 하자 … 강성해석 진행' → 3차 결과 지정", "사람 입력 원문", "exact"),
    ("opt3_fe", "2026-12-14 01:01:05", "3차", "해석 솔리드(가공 여유를 비설계 체결부로 제한, mmgs 0.3) CalculiX 18 단위하중 완료 — 병진 12/15 ≥ 1.0", "백그라운드 완료 알림(00:50:21 실행)", "exact"),
    ("final_report_3", "2026-12-14 01:11:35", "3차", "강성·틈·주조성 확인과 보고서 9절·HANDOFF 갱신 후 최종 보고 — 3차 핵심 종료(지정 후 47분)", "assistant 텍스트", "exact"),
]

timeline = {
    "generated_kst": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M:%S"),
    "sources": {
        "opt1": o1["file"], "opt2": o2["file"], "opt3": R["w3core"]["file"],
        "note_opt3": "opt3(12-14 추가)는 세션 전체가 아니라 3차 구간(12-13 10:11:03 ~ 12-14 01:11:35)만 잘라 셈. totals_excluding_deck_phase 는 1·2차만.",
        "note": "opt2 지표는 슬라이드 요청(2026-12-12 10:39:48 KST) 직전까지로 자름. opt2 세션은 아직 진행 중(발표 자료 제작)이며 그 부분은 post_cutoff 에 따로 둠.",
    },
    "definitions": {
        "timestamps": "트랜스크립트 이벤트 timestamp(UTC) + 9h = KST",
        "active_hours_gap_lt_20min": "대화 이벤트(user/assistant/system/attachment) 사이 간격이 20분 미만인 구간의 합",
        "active_incl_background_union_hours": "위 구간 ∪ 백그라운드 작업(실행~완료 알림) 구간의 합집합 — 백그라운드 구간에는 until 대기도 포함될 수 있음",
        "turn_duration_sum_hours": "system/turn_duration 이벤트 durationMs 합(사람 입력·알림으로 시작된 턴이 끝날 때까지 걸린 시간)",
        "assistant_api_responses": "고유 assistant message.id 수(모델 응답 1회 = 1)",
        "human_prompts": "사람이 친 자연어 입력(tool_result·system-reminder·task-notification·compact 요약·isMeta 제외). 슬래시 명령(/brain, /compact, /clear)은 slash_commands 로 따로 셈",
        "eng_launch": {
            "direct_commands": "해당 도구를 직접 실행한 Bash/PowerShell 호출 수(heredoc 본문·grep/tasklist/Get-Process 같은 조회 구문 제외)",
            "direct_invocations": "한 호출 안에서 &&,;,| 로 이어진 실행 구문 수",
            "incl_wrappers_*": "래퍼 스크립트가 내부에서 부르는 것까지 포함: run_fea.sh=PrePoMax(헤드리스)+CalculiX, pipe.sh=make_shape→remesh→freecadcmd make_cad→gmsh(make_tets)→run_fea.sh, cast_pipe.sh=to_eval(noeval 아니면)→pipe.sh→check_cast, cast_geom.sh=make_shape→remesh→freecadcmd→check_cast",
            "est_runs_loop_expanded": "for 루프(literal 목록)의 반복 수까지 곱한 추정 실행 횟수",
            "calculix_solve": "CalculiX 는 한 번도 ccx 로 직접 실행되지 않았고 모두 헤드리스 PrePoMax(run_fea.sh) 안에서 돌았음 → 래퍼 기준으로만 셈",
        },
    },
    "sessions": {
        "opt1_SIMP": {**session_summary(o1), "human_prompts": prompts(o1, full_ids=(0, 13, 14)), "cost_state_session_total": cost1},
        "opt2_castable": {**session_summary(o2), "human_prompts": prompts(o2, full_ids=(0,))},
        "opt3_smooth": {**session_summary(R["w3core"]), "human_prompts": prompts(R["w3core"], full_ids=(0,))},
    },
    "windows": {},
    "post_cutoff_opt2_deck_phase": {
        "tool_calls": o2f["tool_calls_total"] - o2["tool_calls_total"],
        "assistant_api_responses": o2f["assistant_api_responses_unique_msg_id"] - o2["assistant_api_responses_unique_msg_id"],
        "last_event_kst_at_parse": o2f["last_event_kst"],
        "note": "발표 자료 제작 중(서브에이전트 2개 포함) — 최적화 작업 지표에 넣지 않음",
    },
    "milestones": [{"id": a, "kst": b, "phase": c, "event": d, "evidence": e, "confidence": f} for a, b, c, d, e, f in MILESTONES],
    "results_quoted_in_transcripts": {
        "original_mass_kg": 4.731,
        "opt1_final": {"shape": "h25w2_vf19 (SIMP, 2.5 mm 격자)", "mass_kg": 3.245, "change_vs_original": "-31.4 %", "min_translational_stiffness_ratio": 1.059},
        "opt1_previous_5mm": {"shape": "w2_vf19 (5 mm 격자)", "mass_kg": 3.203, "min_ratio": 1.031},
        "opt2_final_8mm": {"shape": "c8_g", "mass_kg": 4.227, "change": "-10.2 % (기준 쌍둥이 4.709 kg 대비)", "min_translational_stiffness_ratio": 1.026},
        "opt2_compare_12mm": {"shape": "c12_e", "mass_kg": 4.452, "change": "-5.4 %"},
        "note": "수치는 트랜스크립트 안의 AI 보고 문장에서 인용(결과 파일로 재검증하지 않음)",
    },
    "cross_checks": {
        "git_log": "커밋 시각이 git log 와 일치: 1f64ee7/1846ca8(TO 저장소 12-09 19:20), 4ab0ffb(12-11 00:53:51), a578a45(00:56:15), 8e894b7·5e210d6(12-12 10:24:03), 2df8785(10:25:36)",
        "run_folders_on_disk": "knuckle_opt/to/runs 에 SIMP 결과 폴더 11개(h5_* 8, h25* 3) — to_run 추정 실행 수 11 과 일치. 주조 최적화 폴더 12개(c8_a~g, c12_a~e)",
    },
    "caveats": [
        "opt1 세션 파일은 20:47:31 에 열렸지만 첫 사람 입력은 22:18:18 — 실작업 시작은 첫 프롬프트 기준이 맞음",
        "1차 세션은 12-09 22:32 ~ 12-10 23:07 사이 24.6 h 동안 이벤트가 없음(작업 없음). 벽시계 시간은 이런 공백을 포함",
        "2차 세션 04:22~06:06 공백은 API 연결 오류 때문(사람이 '다시 시도'로 재개)",
        "실행 횟수는 명령 문자열 패턴으로 센 하한/추정치. for 루프 외의 반복(스크립트 내부 루프, until 대기)은 반영 못 함. MCP 경유 PrePoMax(run_job 1회)·FreeCAD(execute_code 계열 19회)는 tool_counts 에 따로 있음",
        "서브에이전트는 최적화 작업에서 쓰지 않음(Agent 호출 0). opt2 의 Agent 2회는 발표 자료 제작 단계(제외 구간)",
        "비용(cost-state)은 opt1 세션 파일에만 있음(세션 종료 시 기록). opt2 는 진행 중이라 없음. 발표 사용 여부는 판단 필요",
        "모델: 두 최적화의 엔지니어링 작업은 전부 claude-fable-5-2. 12-11 20:49 이후(문서 갱신·병합·발표 준비)는 claude-opus-5-5",
        "/remote-control 이 12-09 00:54 에 켜졌고 이후 사람 입력 다수가 'queued'(작업 중 대기열 입력) — 휴대폰 입력 여부는 기록만으로 단정 못 함",
    ],
}
for w, label in [("w1core", "1차 핵심: 첫 프롬프트 ~ 최종 검증 보고(12-08 22:18 ~ 12-09 22:29)"),
                 ("w1wrap", "1차 마무리: /brain·보고서 응력 반영·커밋(12-10 23:07 ~ 12-11 00:56)"),
                 ("w1draft", "2차 프롬프트 다듬기(12-11 00:59 ~ 01:04)"),
                 ("w2core", "2차 핵심: 프롬프트 ~ 최종 보고(12-11 01:10 ~ 08:01)"),
                 ("w2post", "2차 후속: HTML 보고서·SIMP 질의·문서·병합(12-11 08:47 ~ 12-12 10:28)"),
                 ("w3core", "3차 핵심: 매끈한 형상 요청 ~ 강성 확인 최종 보고(12-13 10:11 ~ 12-14 01:11)")]:
    r = R[w]
    timeline["windows"][w] = {
        "label": label, "first_kst": r["first_event_kst"], "last_kst": r["last_event_kst"],
        "wall_hours": r["wall_clock_hours"], "active_hours": r["active_hours_gap_lt_20min"],
        "active_incl_background_hours": r["active_incl_background_union_hours"],
        "human_prompts": len(r["human_prompts"]), "slash_commands": len(r["slash_commands"]),
        "assistant_api_responses": r["assistant_api_responses_unique_msg_id"], "tool_calls": r["tool_calls_total"],
        "background_jobs": r["background_jobs_launched"], "compactions": len(r["compactions"]),
        "eng_launch_est_runs": {k: v["est_runs_loop_expanded"] for k, v in r["eng_launch"].items() if v["est_runs_loop_expanded"]},
    }

tot = lambda k: o1[k] + o2[k]
timeline["totals_excluding_deck_phase"] = {
    "human_prompts": len(o1["human_prompts"]) + len(o2["human_prompts"]),
    "slash_commands": len(o1["slash_commands"]) + len(o2["slash_commands"]),
    "assistant_api_responses": tot("assistant_api_responses_unique_msg_id"),
    "tool_calls": tot("tool_calls_total"),
    "bash_calls": o1["tool_counts"].get("Bash", 0) + o2["tool_counts"].get("Bash", 0),
    "background_jobs": tot("background_jobs_launched"),
    "compactions": len(o1["compactions"]) + len(o2["compactions"]),
    "active_hours": round(tot("active_hours_gap_lt_20min"), 2),
    "active_incl_background_hours": round(tot("active_incl_background_union_hours"), 2),
    "eng_est_runs": {k: o1["eng_launch"][k]["est_runs_loop_expanded"] + o2["eng_launch"][k]["est_runs_loop_expanded"]
                     for k in o1["eng_launch"] if o1["eng_launch"][k]["est_runs_loop_expanded"] + o2["eng_launch"][k]["est_runs_loop_expanded"]},
}
json.dump(timeline, open("timeline.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", json.dumps(timeline["totals_excluding_deck_phase"], ensure_ascii=False))

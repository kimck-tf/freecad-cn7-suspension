# 조향 너클 경량화의 산업·학계 실무: 하중·제약·검증·재료·공정 (2026-12 기준 조사 노트)

> 조사 범위: 승용차 전륜(주로 맥퍼슨) 조향 너클의 위상/형상 최적화·경량화 사례, OEM/Tier-1 검증 방식, 재료·공정 대안, 위상최적화(TO) 형상을 주조 가능하게 만드는 공정, 연성주철 너클의 현실적 경량화 폭.
> 출처 등급 표기: **[1차]** 동료심사 논문·SAE 논문·공급사 공식 문서 원문 확인, **[초록]** 초록/메타데이터만 확인, **[2차]** 재게재·언론·검색 스니펫, **[의심]** 신뢰도 낮음.
> 우리 문제(CN7 LH 너클, GCD/GJS 계열 E 169 GPa, 원본 4.73 kg, 입력점 병진 강성 15개 ≥ 원본, 응력/피로/미스유즈 제약 없음)와 비교한 해석은 각 절의 Inferences 에만 적었다.

---

## Q1. 공개된 조향 너클 위상/형상 최적화·경량화 사례 — 하중, 제약, 절감률, 재료, 공정

### Takeaway
공개 사례에서 **주조성을 유지한 연성주철 너클의 절감률은 대체로 5~15 %(공정 제약 포함 TO/파라메트릭) ~ 약 30 %(공급사의 바이오닉 재설계 + 고강도 재질 교체)** 이고, 30~43 % 이상은 거의 모두 제약 없는 TO·AM 시제품·시뮬레이션 전용 결과다. 하중은 "정적 한계 g-하중(범프 3~3.5 g, 제동 1.5 g, 선회 2 g)" + "미스유즈(포트홀)" + "피로(도로하중 스펙트럼)" 3층 구조가 표준이고, 제약은 강성만이 아니라 **응력/소성변형률(PEEQ)·피로 안전계수**가 함께 걸린다.

### Cited Findings

#### 사례 표 (연도·출처 등급 포함)

| # | 인용 (연도) | 대상·재료 | 방법/도구 | 하중 | 제약 | 결과(질량) | 공정 | 등급 |
|---|---|---|---|---|---|---|---|---|
| 1 | Chen, Huang, Weng, *Mech. Sci.* 10:465 (2019) | 5인승 EV 너클, GCD450 (YS 370 MPa) | 2단계 TO, ABAQUS+TOSCA; FE-Safe 피로 | 노면충격 3.5 g 수직(8532 N); 급제동 1.5 g 종+1.5 g 수직(각 3652 N); 선회 횡미끄럼 2 g 수직+2 g 횡(각 4870 N); 1 g 휠하중 2435 N (Fan et al. 2011 인용) | 목적: 질량 최소화, 제약: 응력(σy); 하드포인트 치수 고정 | 3.88 → 3.64 kg (**−6.2 %**), 충격 시 최대 314 MPa | 주조 형상 유지 | [1차] |
| 2 | Kim, Han, Lee, *Sci. World J.* 2014:763692 (2014) | 소형차 너클, GCD450 3.4 kg → Al6082 | 형상최적화(두께 변수 6개), Kriging + VisualDOC; Abaqus, MSC.Fatigue | 정적 12 케이스(제동 2·**포트홀 6**·휠범프 2·선회 2), 내구 23 케이스(회사 A 제공); 하중은 타이로드·스트럿·볼조인트에 입력, **스트럿에 모멘트 입력**, 휠센터 구속 | "강성" 제약 = 각 케이스 **PEEQ ≤ 사내 허용치**, 피로 SF ≥ SFa (변형률-수명법) | 1.140 kg (논문 표기 −60 %, 표 값으로는 −66 %); **PEEQ(포트홀) 제약 active, 피로 제약 inactive**; GCD450 원본 최대 PEEQ 0.0034(포트홀, 스트럿 연결부) | 단조 예정(향후 과제) | [1차] |
| 3 | Almonti et al., *J. Manuf. Mater. Process.* 9:252 (2025) | 맥퍼슨 너클(GVM 1313 kg, Corolla급 가정), SG iron A536 65-45-12 | SIMP(Ansys 2023R2), 컴플라이언스 최소/체적 50 % 유지, **제조 제약 없음** | 제동 1.5 mg(4825 N), 횡 1.5 mg, 조향 100 N, 허브 X·Y 3 mg(9650 N), Z 1 mg | 정적 응력만; 피로·시험 없음 | 2.61 → 1.87 kg (**−30 %**), 응력 250→280 MPa, SF 1.25→1.11 | **DLP 수지 패턴 3D프린팅 → 정밀주조**(설계·시뮬레이션만, 실주조 검증 없음) | [1차] |
| 4 | Ghungarde et al. (NIT Calicut + **Tata Motors**), *IOP MSE* 624:012023 (2019) | 승용차 너클, SG 500/7 | Altair Inspire, 강성 최대화 + 질량 30 % 제약, 바이오닉 해석 | 미기재(초록) | 강도·강성 "요구 충족" | **−35 %** | 시제품은 **AlSi10Mg AM** | [초록] |
| 5 | GF Automotive (Georg Fischer) 사례, 2023 재게재 기사 | 승용차 너클, GJS 400-15, 4.39 kg | 바이오닉 설계 | 미공개 | 미공개 | 바이오닉 −22 %, + SiboDur 700-10 재질·설계 −10 % 추가(합계 약 −31 %로 2차 보도); VW 너클은 GJS 450-10 SSF + 바이오닉(수치 없음); VW wheel mount −31 % | 사형주조(양산) | [2차] |
| 6 | Waupaca Foundry / Hitachi Metals 사례(2019 PDF, 현재 404), Casting Source 2020 블로그 재수록 | OEM 전륜 너클: 알루미늄 단조 6.05 kg vs 연성주철 개념안 10.80 kg | 고강도 DI(HNM 계열로 추정) 재설계·최적화 | 미공개 | 목표 질량 7.98 kg | 최적화 DI **7.37 kg**(개념안 대비 −32 %, Al 단조 대비 +1.32 kg); Al 대비 **강도 +20 %, 강성 +25 %, 원가 −40 %** | 사형주조(양산) | [2차]/[1차 블로그 일부] |
| 7 | Dobre et al., *Machines* 14:1202 (2026) | LCV 더블위시본 너클, **EN-GJS-450-10** | CATIA 파라메트릭 + FEA(SimScale) | 급제동·선회·장애물충격, 동적증폭 kd = 2 (Zr 14,537 N, Xr 5,451 N) | 정적 응력, SF 2.18(142 MPa) | 2.627 → 2.364 kg (**−10 %**), "주조 규칙(R5 등) 보존"을 이유로 보수적 | 사형주조 전제 | [1차] |
| 8 | Ma et al. (WUT), *J. Phys. Conf. Ser.* 3057:012075 (2025) | 알루미늄 너클, 저압주조 | ADAMS 하중 → Ansys TO + **공정 제약 후처리** → ProCAST 주조해석 | ADAMS 주요 극한 조건 | 강도 | **−4.2 %**, 극한조건 SF +0.0388; 수축·SDAS 저감 | **LPDC** | [초록] |
| 9 | Zoroufi & Fatemi, SAE 2004-01-0628 (2004); 후속 최적화 보고 | 단조강 vs 주철 vs 주조Al 너클 | 재료·부품 피로시험 + FE | 하중제어 부품 피로시험 | 피로 | 단조강 너클 최적화로 **≥12 % 질량, ≥5 % 원가** 절감(언론 요약) | 열간단조 | [초록]+[2차] |
| 10 | Hasan, Lu, Liu, *WEVJ* 14:233 (2023) | FSAE 너클, 강 3종 | TO(질량제약 40 %, 48 %) + S-N 피로 | FSAE 조건 | 강도·강성·안전율 | 4130강 −42.7 % | 레이싱 | [초록] |
| 11 | Akilan & Reddy, *Cogent Eng.* 11:2416487 (2024) | 승용 너클 | 밀도법 TO + 모달·조화해석, AM 복잡도계수 | 정적 | 응력·변형·고유진동수 변화 허용범위 | **−14.8 %** | AM 전제 | [초록] |
| 12 | Kia Motors (Kim M. et al.), SAE 2011-01-0537 (2011) | **고강도 Al 주조-단조(cast-forged) 너클** | 신합금 설계 | 전륜 서스펜션 모듈 정적강도·내구 시험 | 강도·내구 | 기존 합금 대비 강도 +20 %, 연신 +40 %; 모듈 시험 통과 | 주조-단조 | [초록] |
| 13 | KSM Castings (Greven, Loganathan), SAE 2014-01-0999 (2014) | 후륜구동 프리미엄차 너클, 신 AlSi7Mg+Cr | CPC(counter-pressure casting) | 부품 정·동적 시험 | 양산 승인 | A356/EN AC-42100 CPC: YS >260 MPa, A >8 %; 신합금 T6: **YS >310 MPa, A 7 %** | CPC | [초록] |
| 14 | voxeljet·Altair·Click2Cast·HBM nCode 기술 데모 백서 (2015) | 빌렛 가공 Al 업라이트 → 주조 Al | Inspire/OptiStruct TO(제조성 고려) + nCode DesignLife 피로 + 주조해석 | 급제동·최대 선회·범프; **5개 노면 35 h 피로 스케줄** | 동일 질량 | **동일 질량에서 강성 3~5배** | 3D프린팅 PMMA 패턴 정밀주조 | [1차] |
| 15 | SAE 2026-28-0010 (2026) | Al-탄소섬유 하이브리드 너클 TO | — | — | — | 회색주철 대비 −86.5 % 주장 | — | [의심: 초록 스니펫만, 비교 기준 비현실적] |
| 16 | Johansson, Andersson, Nilsson, *Int. J. Automobile Eng.* 7(2) (2026), DOI 10.22271/27078205.2026.v7.i2a.79 | B세그 단조강 너클 3.74 kg | SIMP, 4 mm 최소부재 | 1.2 g 제동, 0.8 g 선회, 1.0 g+0.6 g 복합, 3.0 g 포트홀 | 응력, Goodman SF ≥ 1.30 | −24.3 % | — | **[의심]**: 저자 소속 없음, 약탈적 출판사 계열 DOI(22271), 38MnVS6 항복강도 359 MPa 표기(통상 값과 불일치), SIMP 5회 반복 수렴 등 비현실적 — 인용 비권장 |

- Chen et al. (2019) 표 1의 하중계수 출처는 Fan et al. (2011)이며, 세 케이스 중 **노면충격(3.5 g)** 만 상세 최적화에 사용했다 — [Chen et al. 2019, Mech. Sci.](https://ms.copernicus.org/articles/10/465/2019/) (PDF 표 1에서 직접 확인: 3.5 G 8532 N / 1.5 G 3652 N ×2 / 2 G 4870 N ×2).
- Chen et al. 의 피로: ISO 8608 노면 A~D, 40 km/h, rainflow + Miner; A·B급은 무한수명(>10⁶), C급 5.6×10³, D급 24 사이클 — [Chen et al. 2019](https://ms.copernicus.org/articles/10/465/2019/).
- Kim et al. (2014)는 원래 GCD450 너클의 최대 PEEQ가 포트홀 케이스 스트럿 연결부에서 발생(0.0034)했고, 알루미늄 최적화에서 **PEEQ 제약이 활성, 피로 제약은 비활성**이었다 — [Kim, Han, Lee 2014, PMC4068085](https://pmc.ncbi.nlm.nih.gov/articles/PMC4068085/).
- Almonti et al. (2025)은 연결부 보강으로 약 10 % 질량이 되돌아왔다고 기술; 금속학적 검증은 향후 과제 — [Almonti et al. 2025, JMMP](https://www.mdpi.com/2504-4494/9/8/252).
- GF 사례 원문은 GF 자체 사이트에서 확인하지 못했고 중국 업체 사이트의 2023-02-23 재게재 글로만 확인 — [diecasting-mould.com 재게재](https://diecasting-mould.com/news/continuously-develop-innovative-applications-of-lightweight-castings-gf-lightweight-casting-cases).
- Waupaca 원본 PDF(2019)는 현재 404; 6.05/10.80/7.37/7.98 kg 수치는 검색 색인 스니펫으로만 확인, "Al 단조 대비 +1.32 kg, 원가 −40 %, 강도 +20 %, 강성 +25 %"는 Waupaca 사례 페이지의 Halonen(Casting Source 2020) 글 재수록에서 확인 — [Waupaca Lightweighting case studies](https://www.waupacafoundry.com/case-study/lightweighting); [원본 PDF URL(404)](https://waupacafoundry.com/getmedia/e18e2052-17fb-4b82-a3c3-e4f1360c7050/20190502-Lightweighting_Knuckle_Conversion_Case-Study_LowRes_FNL.pdf).
- Dobre et al. (2026)은 문헌의 알고리즘 TO가 15~25 % 절감을 보고하는 데 비해 자신들의 10 %는 "바이오닉 설계처럼 5축 가공이나 전용 주형이 필요 없도록" 주조 규칙을 지킨 보수적 결과라고 명시 — [Dobre et al. 2026, Machines](https://doi.org/10.3390/machines14101202).
- 단조강 너클 연구(FIERF/AISI 후원, Toledo대): 단조강 항복강도가 주조 Al 대비 +140 %, 주철 대비 +85 %; 동일 응력에서 주조 Al 대비 약 100배 피로수명 — [New Equipment Digest 요약](https://www.newequipment.com/plant-operations/article/21922331/steel-forgings-are-superior-according-to-safetycritical-application-study); 원 논문 [SAE 2004-01-0628](https://doi.org/10.4271/2004-01-0628) (업계 후원 연구임에 유의).
- 주조 부품 TO에 다이 방향(draw direction) 제약은 Altair OptiStruct에 2003년경부터 구현되어 실무 적용 — [Nelson, SAE 2003-01-1306](https://doi.org/10.4271/2003-01-1306); Opel(GM) 주조부품 TO 리뷰 2부작 — [Harzheim & Graf 2005, SMO 31:388 (II, 제조 제약)](https://doi.org/10.1007/s00158-005-0554-9), [Part I](https://doi.org/10.1007/s00158-005-0553-x).
- 응력 제약 + 주조성(castable) TO 정식화 연구 — [Wang et al. 2021, IJNME](https://doi.org/10.1002/nme.6788).

### Inferences
- 우리 결과 2(8 mm 최소두께 −10 %, 12 mm −5 %)는 **주조 규칙을 지킨 공개 사례들(−4 %~−10 %, Chen −6 %, Dobre −10 %, Ma −4 %)과 같은 범위**이고, 결과 1(−31 %)은 제약 없는 TO/AM/시뮬레이션 전용 사례(−30 %~−35 %)와 같은 범위다. 즉 우리 숫자 자체는 비현실적이지 않다.
- 공개 산업 사례에서 −30 %대(GF, Waupaca)는 **기준 형상이 비최적(개념안·구형 설계)** 이었고 **고강도 재질 교체**가 함께 들어간 값이다. 우리처럼 "같은 재질, 이미 다듬어진 양산형 기준"에서 출발하면 −10 % 내외가 현실적 기대치로 보인다.
- 공개 사례 대부분이 강성이 아니라 **응력/PEEQ/피로**를 제약으로 쓴다. 우리 정식화(입력점 강성만)는 공개 사례와 비교해 가장 큰 결손이 강도 계열 제약이다.

### Gaps
- 현대·기아·모비스의 주철 너클 TO 사례(KSAE 논문 등)는 찾지 못했다. 기아는 Al 주조-단조 너클(SAE 2011)만 확인. CN7 실차 너클 재질·질량의 공개 출처 없음.
- GF·Waupaca 사례의 하중·제약은 비공개. SAE 2026-28-0010, Hasan 2023 등은 본문 미확인.
- JSAE(일본) 너클 TO 논문은 이번 조사에서 확인하지 못했다.

---

## Q2. OEM/Tier-1의 너클 검증: 하중 스펙트럼, 내구 시험, 주철 피로평가, 미스유즈, 강성·NVH 목표

### Takeaway
양산 너클 검증은 (1) 프루빙그라운드 **도로하중(RLD, 휠 6분력계)** 또는 MBD로 만든 **다축 하중 이력/블록** 기반 피로(변형률-수명, 다축), (2) **포트홀·연석충돌 미스유즈를 비선형(소성) 해석으로** 평가하고 허용 소성변형률·파단 예측을 쓰며, (3) 강성은 입력점 강성이 아니라 **휠 접지점 기준 캠버 강성·셀프얼라이닝토크(토) 강성** 같은 휠 단 컴플라이언스 목표로 관리한다. 주철 피로는 주조결함·주조면 효과를 별도로 반영(FKM의 NDT 연계 안전계수, √area/극값통계, NDT 기반 국부 노치계수)한다.

### Cited Findings
**하중 획득·내구**
- 프루빙그라운드에서 스핀들 변위·가속도를 계측 → 시험대(rig) 구동 신호로 재현 → 그 이력을 FE 입력으로 쓰는 서스펜션 내구 CAE 절차 — [Lin et al., SAE 2006-01-1624](https://doi.org/10.4271/2006-01-1624); 리그·PG 측정 다축 하중을 서스펜션/전차량 CAE에 적용 — [Lin et al., SAE 2007-01-1649](https://doi.org/10.4271/2007-01-1649).
- MBD로 RLD를 대체해 Job#1 4~5년 전부터 서스펜션 하중 이력을 생성하는 접근은 1987년부터 SAE에 보고 — [Thomas, SAE 871940 (1987)](https://doi.org/10.4271/871940). Toyota는 서스펜션 제어 포함 전차량 MBD로 악로 피로수명 예측 — [Sawa et al., SAE 2010-01-0952](https://doi.org/10.4271/2010-01-0952).
- Chery: 너클 피로평가를 부품/서브시스템/시스템 모델 수준별로 비교하고 설계 단계별 실무 절차 제안 — [Qu et al., SAE 2009-01-1411](https://doi.org/10.4271/2009-01-1411) [초록].
- CAERI: 도로하중 스펙트럼 기반 너클 **다축 피로시험** — [Tang et al., SAE-China 2017 (LNEE)](https://doi.org/10.1007/978-981-10-8506-2_50) [초록]. 전통 벤치가 단축하중만 주는 한계 → 4축 너클 시험기 개발(최대 하중오차 0.95 kN / 허용 ±2.5 kN) — [Jixie Qiangdu 2022, DOAJ](https://doaj.org/article/dc59f2061a0142a89becf07057fac4f2) [초록].
- 휠 6분력계(WFT)는 수직·종·횡력과 모멘트를 계측하며 PG 하중수집과 실험실 drive-file 반복(rig iteration)에 같은 센서를 쓴다 — [MTS SWIFT Evo](https://www.mts.com/en/products/test-system-components/swift-evo); [Kistler 내구 계측](https://www.kistler.com/JP/en/vehicle-durability-testing/C00000076).
- 기아 Al 너클은 "전륜 서스펜션 **모듈** 정적강도·내구 시험" 통과로 검증(부품 단독이 아니라 모듈 단위 시험) — [Kim M. et al., SAE 2011-01-0537](https://doi.org/10.4271/2011-01-0537) [초록].
- 연성주철(ASTM A536 65-45-12) 너클 VAL 피로: Adams/Car 전차량 MBD(직진 95 %, 고속선회 5 %), 1670 kg 차량; 실험 평균 423,758 블록 대비 예측오차 Goodman 56 %, Gerber 40 %, 시간영역 von Mises(36 평면) 21 %; 임계부 = 타이로드(스티어링 링키지) 연결부 뿌리 — [Kashyzadeh et al. 2022, Applied Mechanics 3(2):30](https://www.mdpi.com/2673-3161/3/2/30). 재료 상수: Rm 480, Rp 328 MPa, E 144.7 GPa, S'f 585 MPa, b −0.075, ε'f 0.666, c −0.751 (같은 출처).
- 단조강·주조 Al 너클의 정하중 진폭 부품 피로시험 vs 변형률-수명 예측 — [Zoroufi & Fatemi, Proc. IMechE D (2006)](https://doi.org/10.1243/09544070jauto310) [초록].
- 내구 해석 하중 개수 실례: Kim et al.(2014)은 회사 A의 **23개 내구 하중 케이스**(비제동/제동 분리, 제동 시 휠센터 Y축 회전 자유·캘리퍼 연결을 스프링으로)로 변형률-수명 평가 — [PMC4068085](https://pmc.ncbi.nlm.nih.gov/articles/PMC4068085/).
- voxeljet/Altair 데모: 5개 노면 **35시간** 피로 스케줄 + 단위하중 응력 중첩으로 전 위치 응력이력 구성(nCode DesignLife) — [voxeljet/Altair 백서 2015, Hannover Messe 배포본](https://www.messe.de/apollo/hannover_messe_2019/obs/Binary/A891953/891953_01848501.pdf).

**미스유즈(포트홀·연석) — 소성 허용**
- 연석충돌·포트홀 같은 극단 고객 남용 케이스에서는 구조물이 비선형(소성) 변형을 겪으며, MBD 안에서 비선형 구조해석을 수행하는 방법 제안 — [SAE 2026-01-0219 "Curb Impact"](https://saemobilus.sae.org/papers/curb-impact-non-linear-structural-fe-analyses-multibody-dynamics-models-2026-01-0219) [초록].
- 전륜 연석충돌 시 서스펜션·크래들 하중을 ADAMS로 예측(단순 타이어-연석 접촉) — [SAE 2005-01-1401](https://saemobilus.sae.org/content/2005-01-1401) [초록].
- Honda(HDMA)+OSU: **너클용 철계 주물**의 소성·연성파단 거동(응력삼축도·Lode각 기반 파단 포락선)을 시편으로 구하고, 너클 하중 케이스에서 예측 파단하중을 실물 시험과 비교 — [George et al., SAE Int. J. Engines 10(2) 2017-01-0318](https://doi.org/10.4271/2017-01-0318) [초록].
- Ford 지정 표준 기동 중 **연석충돌(kerb strike)과 포트홀 제동**을 최악 하중으로 사용한 비선형 연석충돌 해석 박사논문 — [v. Chappuis, Loughborough 2013](https://dspace.lboro.ac.uk/2134/12367) [검색 스니펫, 본문 403].
- 측면 연석충돌·포트홀 동적 사건을 등가정적하중으로 변환(응력·변형률 분포가 같도록 조정), 동적하중계수는 피크하중보다 서브어셈블리 기본진동수에 좌우 — [Chalmers 석사논문 "Converting dynamic impact events to equivalent static loads in vehicle chassis"](https://odr.chalmers.se/handle/20.500.12380/251445) [검색 스니펫].
- Kim et al.(2014)의 미스유즈 판정 = **케이스별 PEEQ ≤ 사내 허용치**(포트홀 6 케이스) — [PMC4068085](https://pmc.ncbi.nlm.nih.gov/articles/PMC4068085/).
- 너클은 "치명적 안전부품"이며 OEM 사양은 **최소 연신율 8 %, 일부 10 %** 를 요구해 파단 전 굽힘(bend before break)을 보장 — [Halonen, Casting Source 2018](https://www.castingsource.com/articles/2018/04/18/application-castings-wheel-end-and-suspension).

**주철 피로평가(결함·표면)**
- FKM 지침은 주강/주철 부품에 대해 **품질관리에 쓴 비파괴검사(NDT) 방법에 따라 달라지는 안전계수**를 제시하며, 이 일반 안전계수가 과설계를 낳는다는 비판이 있다 — [Schuscha et al. 2019, Metals 9:1097](https://www.mdpi.com/2075-4701/9/10/1097); FKM 범위에 GJS·ADI 포함 — [검색 요약, Springer 2025 s10010-025-00779-1](https://link.springer.com/article/10.1007/s10010-025-00779-1) [2차].
- Fraunhofer LBF: 두꺼운 구상흑연주철의 수축공·드로스·청키흑연 결함재와 고용강화(SSF) 신재질의 주기거동 비교, **초음파·X선으로 측정한 국부 밀도 → 국부 피로노치계수**로 결함부 허용 피로강도 평가 — [Bleicher et al., SAE Int. J. Engines 10(2), 2017-01-0344](https://doi.org/10.4271/2017-01-0344) [초록].
- 주조면 그대로(숏블라스트) 쓰는 연성주철의 피로는 표면조도·표층 조직전이·결함·잔류응력이 얽힘; **표면조도를 등가 결함으로 보고 √area 모델 + 극값통계로 최대 결함 크기 추정** — [Yamabe & Kobayashi, FFEMS 29:403 (2006)](https://doi.org/10.1111/j.1460-2695.2006.01017.x); 파단 기점은 대부분 주조면 근처 결함(슬래그·핀홀), Nf < 10⁷ — [Yamabe et al., JSME A 71:1690 (2005)](https://www.jstage.jst.go.jp/article/kikaia1979/71/712/71_712_1690/_pdf).
- 소결함·기지조직·하중조건이 연성주철 피로강도에 미치는 영향(√area 모델) — [Endo & Yanase, TAFM (2013)](https://doi.org/10.1016/j.tafmec.2013.12.005); 표면 근처 결함이 피로균열 발생을 지배 — [Serrano-Munoz et al., Sci. Rep. 7:45239 (2017)](https://doi.org/10.1038/srep45239); 후육부 응고결함 포함 피로강도 예측 — [Borsato, Ferro, Berto, FFEMS (2018)](https://doi.org/10.1111/ffe.12815).
- 실차 연성주철 너클 피로 파손 파면 분석 사례 — [Triantafyllidis et al., J. Fail. Anal. Prev. (2009)](https://doi.org/10.1007/s11668-009-9245-y) [메타데이터]; 노듈러 주철 너클의 S-N 곡선 추정 — [Jiménez-Martínez et al., IJAT (2014)](https://doi.org/10.1007/s12239-014-0125-4) [메타데이터].

**강성 목표**
- Volvo Cars 산학 석사논문: 서스펜션 개발은 핸들링·승차감·NVH·내구 목표를 위해 하드포인트 → 너클 CAD → FE 컴플라이언스 검증을 반복하며, CAE 엔지니어가 정한 너클의 **운동학적 강성 목표 = 캠버 강성, 셀프얼라이닝토크(조향각) 강성**(하중은 **타이어 접지점**에 작용)을 검사한다; 프레임 모델(후륜 너클 3.45~3.83 kg 상당)로 FE 대비 −17 %/−22 % 근사 — [Kumar, Chalmers MSc 2024 (Volvo 공동)](https://odr.chalmers.se/bitstreams/08c9acdb-e5a8-4405-9240-06300abc7a63/download) (PDF 본문 확인, 수치 목표값은 비공개).
- 너클·스핀들은 핸들링을 위해 높은 **횡·조향·캠버 강성**이 필요하다고 특허에 기술 — [US 5263731](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5263731) [검색 스니펫].
- voxeljet/Altair: 휠캐리어 변형이 노면 유지 성능에 크게 영향하므로 "강성이 핵심" — [백서 2015](https://www.messe.de/apollo/hannover_messe_2019/obs/Binary/A891953/891953_01848501.pdf).

**NVH/모달**
- 너클 모달시험 + FE(CMM 모델 오차 5.21 %, 매끈한 모델 2.58 %) — [IJE 30(11) 2017](https://doi.org/10.5829/ije.2017.30.11b.20) [초록]; TO 후 고유진동수·조화응답이 원설계와 허용 범위 내인지 확인 — [Akilan & Reddy 2024](https://doi.org/10.1080/23311916.2024.2416487) [초록]; 4축 시험기는 사용 하중 주파수대 공진 회피를 모달해석으로 확인 — [Jixie Qiangdu 2022](https://doaj.org/article/dc59f2061a0142a89becf07057fac4f2).
- 국내: FCD600 주철 대비 Al 6061 너클의 동강성 약 30 % 우수(CAE) — [김기주, 한국산학기술학회논문지 17(9) 2016](https://www.kais99.org/jkais/journal/Vol17No09/p74/vol17no9p74.pdf) [검색 요약].

### Inferences
- 우리 정식화의 "허브 플랜지 고정 + 입력점 단위하중 강성"은 실무의 **휠 접지점 기준 캠버/토 컴플라이언스**와 하중 경로가 반대(실차는 타이어 접지점에서 하중이 들어와 스트럿·볼조인트·타이로드로 빠짐)다. 상반정리상 일부는 등가일 수 있으나, 실무 목표는 "접지점 Fy·Mz 에 대한 캠버각·토각 변화"로 정의하는 편이 맞다.
- 맥퍼슨에서는 스트럿이 굽힘 모멘트를 받으므로(Kim 2014도 스트럿에 모멘트를 입력) **스트럿 클램프 모멘트 강성 저하(0.51~0.91배)는 캠버 강성 저하로 직결될 가능성이 높다**. 실무 기준이라면 제약 누락으로 볼 사안이다.
- 공개 사례에서 지배 제약은 **미스유즈(포트홀) 소성** 또는 **충격 g-하중 응력**이었다(Kim 2014, Chen 2019, Dobre 2026). 우리 결과 1에서 타이로드 케이스 von Mises +42~82 %는 Kashyzadeh(2022)가 지목한 임계부(타이로드 연결부 뿌리)와 같은 곳이라 위험 신호다.

### Gaps
- OEM의 구체 목표값(캠버 강성 N·m/deg, 허용 PEEQ, 블록 사이클 수, 시험 하중 진폭)은 모두 비공개였다. 현대 사내 시험 규격(ES 규격) 공개본은 찾지 못했다.
- FKM 지침의 주철 NDT 등급별 안전계수 수치표는 원문(유료)에서 확인하지 못했다.
- 너클 전용 고유진동수 목표(예: 브레이크 스퀼 회피 대역)는 공개 자료에서 찾지 못했다.
- 포트홀·연석 미스유즈의 대표 g 값은 동료심사 출처를 못 찾았다. 포럼 수준 정보(수직 4~5 g, 종 3~4 g, 동적 배수 2)만 있어 근거로 쓰기 어렵다 — [Eng-Tips 스레드](https://eng-tips.com/threads/design-criteria-for-maximum-vertical-and-lateral-impact-loads-on-suspension-components.521923) [의심/비공식]. 단, Dobre(2026)는 동적증폭계수 1.5~3(모터스포츠 최대 5)을 문헌 인용으로 제시 — [Machines 2026](https://doi.org/10.3390/machines14101202).

---

## Q3. 재료·공정 대안과 이 급 너클의 전형적 질량·원가

### Takeaway
승용 전륜 너클은 **연성주철(사형주조)과 주조 알루미늄(A356-T6 계열: 스퀴즈·CPC·Cobapress·LPDC)** 이 양분하고(2018년 24개 차종 조사에서 전륜 Al 15 : 주철 9), 단조 Al·단조강·ADI는 틈새다. 주철 너클은 대략 **3~5 kg(C세그 급), 큰 차는 7~11 kg**, Al 전환 시 **30~47 %** 가벼워지지만 원가는 주철이 크게 유리(최적화 주철이 Al 단조보다 40 % 저렴 주장)하다. 고용강화 페라이트 연성주철(SSF: GJS-450-18/500-14/600-10)과 GF SiboDur는 같은 질량에서 강도를 올려 **약 10 % 추가 절감** 여지를 준다. 다만 SSF의 충격인성 우려가 보고된다.

### Cited Findings
**시장 구성·요구 물성**
- 24개 차종 조사: 전륜 너클 **주조 Al 15, 주철 9**; Al은 A356-T6 추정, 공정 후보 = 중력/경동 금형, VRC/PRC, 스퀴즈캐스팅, COBAPRESS, 카운터프레셔; 주철은 **65-45-12(연신 12 %)** 가 흔함; OEM 최소 연신 8 %(일부 10 %) — [Halonen, Casting Source 2018](https://www.castingsource.com/articles/2018/04/18/application-castings-wheel-end-and-suspension).

**전형적 질량**
- 페라이트계 연성주철 너클 "전형 질량 3~4 kg", Al 전환으로 40 % 절감(1996) — [WardsAuto, Amcast 1996](https://wardsauto.com/software-defined-vehicles/amcast-automotive-leads-in-critical-component-conversion-to-aluminum).
- 소형차 GCD450 3.4 kg — [Kim et al. 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4068085/); 5인승 EV GCD450 3.88 kg — [Chen et al. 2019](https://ms.copernicus.org/articles/10/465/2019/); 승용 GJS 400-15 4.39 kg — [GF 사례 재게재](https://diecasting-mould.com/news/continuously-develop-innovative-applications-of-lightweight-castings-gf-lightweight-casting-cases); Corolla급 가정 단순형 2.61 kg — [Almonti et al. 2025](https://www.mdpi.com/2504-4494/9/8/252); LCV(3.5 t) GJS-450-10 2.627 kg — [Dobre et al. 2026](https://doi.org/10.3390/machines14101202).
- 대형(차종 비공개) 전륜: Al 단조 6.05 kg, DI 개념안 10.80 kg, 최적화 DI 7.37 kg — [Waupaca 사례(검색 스니펫)](https://waupacafoundry.com/getmedia/e18e2052-17fb-4b82-a3c3-e4f1360c7050/20190502-Lightweighting_Knuckle_Conversion_Case-Study_LowRes_FNL.pdf) [2차]; CI 13.95 kg → Al 6.5 kg (−47 %, 차급 미상) — [APA Engineering](https://apaengineering.com/?p=89779) [2차].

**연성주철 등급**
- EN 1563 SSF 등급 최소값(공급사 표): GJS-450-18 Rp0.2 350 / Rm 450 / A 18 %; GJS-500-14 400 / 500 / 14 %; GJS-600-10 470 / 600 / 10 % — [J J Siddons 등급표](https://www.jjsiddons.co.uk/?p=2252) [2차]; EN 1563:2018이 2011판을 대체 — [BSI](https://knowledge.bsigroup.com/products/founding-spheroidal-graphite-cast-irons-1).
- SSF는 Si 약 3.2~4.3 wt %로 페라이트 기지 고용강화; GJS-500-14는 500-7 대비 높은 항복·연신, 경량·저원가 후보 — [Sakarya Univ. 연구(검색 요약)](https://dergipark.org.tr/en/download/article-file/1169350) [2차]; Mahindra도 SSF SG iron을 경량 설계용으로 개발 — [Magendran & Anandeswaran, SAE 2021-26-0244](https://doi.org/10.4271/2021-26-0244) [초록].
- **주의**: GF 연구에서 EN-GJS-500-14는 타격(strike) 하중에서 실제로 연성적이지 않고 상온 샤르피 흡수에너지가 약 3 J로 500-7 수준이라는 보고 — [검색 요약: scientific.net MSF 925 (GF, Menk 등)](https://www.scientific.net/MSF.925.224.pdf) [2차, 본문 403으로 미확인]. 박육(5 mm)에서 500-14가 연신 요건을 약간 미달했다는 학위논문 보고도 있음 — [Padova 학위논문](https://thesis.unipd.it/bitstream/20.500.12608/27738/1/Luise_Mattia_1153284.pdf) [2차, 미확인].
- GF SiboDur: 700-10 = 인장 700 MPa / 연신 10 %; SiboDur 450 ≈ GJS-450-18급; VW 골프 계열 트랜스버스 링크가 단조품에서 SiboDur 주물로 전환 — [Foundry Management & Technology](https://www.foundrymag.com/issues-and-ideas/article/21927961/an-extra-dose-of-chemistry-for-iron-thats-hard-and-ductile); [검색 요약(MSF 925)](https://www.scientific.net/MSF.925.224.pdf) [2차].
- Hitachi Metals(현 Proterial) HNM 고강도 연성주철: BMW X3·X4 너클 하우징 적용 전시, NMS600CM 고인성 DI 하부암 25 % 경량(JSAE 2014 전시) — [MarkLines 전시 아카이브](https://www.marklines.com/en/top500/cf/s500_455_exhibit) [2차]; Ford CD4 하부암을 Al → HNM 500M DI로 전환(8.7 kg, Al 대비 −2.8 kg로 표기) — [Waupaca Ford CD4 사례 PDF](https://waupacafoundry.com/getmedia/938b44b7-b287-43ac-88b7-e61b432683a3/WFI_AG173-Case-Study_FordCD4_Control-Arm_FNL_HiRes.pdf) [검색 스니펫].
- ADI: 높은 비강도·피로강도·파괴인성, "같은 질량으로 Al을 대체해 원가 절감 가능" 주장 — [SAE 2000-01-2563](https://saemobilus.sae.org/content/2000-01-2563) [초록]; Ni 첨가 ADI 너클 ±4.7 kN 10⁷ 사이클 무손상 — [Ramkumar et al., Arch. Metall. Mater. 2020](https://journals.pan.pl/Content/114499/PDF/AMM-2020-1-02-Ramkumar.pdf) [검색 요약].

**알루미늄**
- 스퀴즈캐스트 영구금형(SCPM) Al 전륜 너클: Delphi + CTC(Amcast·Izumi JV), 1994년 착수, 연 150만 대 이상 규모의 최초 고용량 2-캐비티 전환 — [Gerken & Neal, SAE 1999-01-0344](https://doi.org/10.4271/1999-01-0344) [초록].
- CPC Al 너클: A356/EN AC-42100으로 YS >260 MPa, A >8 % 양산 가능; Cr 첨가 신합금 T6로 YS >310 MPa, A 7 % — [Greven & Loganathan, SAE 2014-01-0999](https://doi.org/10.4271/2014-01-0999) [초록].
- 기아 고강도 Al 주조-단조 너클: 강도 +20 %, 연신 +40 % — [SAE 2011-01-0537](https://doi.org/10.4271/2011-01-0537) [초록]; 국내 Al 6061 신주조공정 너클 연구 — [Jeon et al., Metals 8:857 (2018)](https://www.mdpi.com/2075-4701/8/10/857) [메타데이터].
- Kobelco 단조 Al 서스펜션(너클·캐리어 포함), 자사 합금 KD610, "주철 대비 40 % 이상 경량"(다른 문단은 강 대비) — [Kobelco](https://www.kobelco.co.jp/english/products/advanced-materials/suspension/car.html).
- Cobapress(Saint Jean Industries): A356 주조 예비성형체를 단조; 연 1,500만 개 이상 생산, Hexcel과 탄소섬유/Al 하이브리드 너클로 전-Al 대비 강성 +26 % — [CompositesWorld (403, 검색 스니펫)](https://www.compositesworld.com/articles/hybrid-carbon-fiberaluminum-suspension-knuckle) [2차].
- 주조 Al 대비 주철/단조강의 피로 우위(동일 응력 수명 약 100배 차) — [Zoroufi & Fatemi SAE 2004-01-0628](https://doi.org/10.4271/2004-01-0628) 및 [요약 기사](https://www.newequipment.com/plant-operations/article/21922331/steel-forgings-are-superior-according-to-safetycritical-application-study).

**원가**
- 최적화 DI 너클이 Al 단조 대비 **원가 −40 %, 강도 +20 %, 강성 +25 %**, 질량 +1.32 kg — [Waupaca 사례 페이지(Halonen 2020)](https://www.waupacafoundry.com/case-study/lightweighting) [공급사 주장].
- 단조강 너클 최적화로 원가 ≥5 % 절감 — [New Equipment Digest](https://www.newequipment.com/plant-operations/article/21922331/steel-forgings-are-superior-according-to-safetycritical-application-study) [2차].

### Inferences
- 우리 원본 4.73 kg는 공개된 승용 주철 너클(3.4~4.4 kg)보다 약간 무거운 편이다. 역설계 모델이라 실차보다 살이 많을 가능성도 있다(추정).
- 재료 교체만으로 얻는 몫(SSF·SiboDur로 약 10 %, GF 사례)이 형상 최적화 몫과 거의 비슷하다. 정식화에 **재질을 설계 변수로 넣거나(GJS-400-15 → GJS-500-14/600-10) 허용응력을 등급별로 바꾼 시나리오**를 두는 것이 실무와 맞다. 다만 SSF의 충격인성 우려 때문에 미스유즈 제약을 같이 걸어야 한다.
- E는 연성주철 등급·출처마다 145~170 GPa로 흩어져 있다(Kashyzadeh 144.7, Kim 170). 강성 비교는 상대값이라 영향이 적지만, 절대 강성 목표를 쓸 때는 등급별 E를 맞춰야 한다.

### Gaps
- C세그 세단(Elantra/Golf/Corolla/Civic) 전륜 너클의 실측 질량 비교표는 공개 자료로 찾지 못했다(A2Mac1 등 유료 벤치마크 영역).
- 등급별 kg당 원가, Al vs 주철 부품 단가는 정량 출처가 없다(Waupaca의 −40 %가 유일한 정량 주장).
- EN 1563:2018 원문 표(두께 구간별 값, 충격값)는 유료라 공급사 표로만 확인했다.

---

## Q4. TO식 유기형상을 주조 가능하게 하는 공정과 실제 사례(3D 프린팅 사형·중자, 로스트폼, 정밀주조, AM 업라이트)

### Takeaway
바인더젯 **3D 프린팅 사형·중자**는 언더컷·역구배를 허용해 TO 형상을 주물로 만들 수 있지만, 미결합 모래 제거를 위한 분할면 설계와 사전 주조해석이 필수다. 산업 사례는 대부분 **시제품·소량·데모**(voxeljet/Altair 휠캐리어, Arup/3Dealise 노드, Penn State/Humtown 로봇암, ÖGI 농기계 부품)이고, 양산 승용 너클에 TO 유기형상 + 3D 프린팅 주형을 쓴 공개 사례는 찾지 못했다. AM 업라이트는 하이퍼카(Czinger 21C)와 학생 포뮬러에 한정된다.

### Cited Findings
- 바인더젯 사형·중자는 TO 설계를 금속 주물로 만들 수 있게 하나, "TO 설계는 언더컷·역구배 때문에 표준 주조로 만들 수 없는 경우가 많고", **미결합 모래를 완전히 제거할 수 있도록 주형 분할면을 신중히 설계**해야 하며 첫 주입 성공을 위해 탕구·압탕을 주조해석으로 미리 설계해야 한다 — [Druschitz et al. (Virginia Tech + ExOne), SAE 2017-01-1663](https://doi.org/10.4271/2017-01-1663) [초록].
- 3D 사형 프린팅(3DSP) 전용 설계 규칙과 **제약 TO**를 결합한 최초의 체계적 프레임워크, 기존 부품 사례로 검증 — [Penn State, Int. J. Metalcasting 13(1) 2019 "Re-Thinking Design Methodology for Castings: 3D Sand-Printing and Topology Optimization"](https://pure.psu.edu/en/publications/re-thinking-design-methodology-for-castings-3d-sand-printing-and-/) [초록]; 같은 계열의 로봇암 재설계는 240 → 165 lb(−40 %) — [nTopology 디자인 브리프](https://ntopology.com/blog/design-brief-3d-printed-casting-of-3-foot-long-robot-arm/).
- voxeljet·Altair·Click2Cast·HBM nCode(2015): 빌렛 Al 휠캐리어를 TO(제조성 고려) → 피로 → 주조해석 → voxeljet이 PMMA 패턴을 프린팅해 정밀주조; 같은 질량에서 강성 3~5배; "툴링 투자 없음"을 장점으로 들었다 — [백서](https://www.messe.de/apollo/hannover_messe_2019/obs/Binary/A891953/891953_01848501.pdf).
- Arup: TO 강 노드를 DMLS로 만들었을 때 원가가 기존의 10~20배, 생산이 느리고, 건설 안전 기준이 핵심 위치의 금속 AM 부품을 허용하지 않음 → 3Dealise가 대형 사형 프린터로 주형을 뽑아 파운드리에서 **전통 주조**한 하이브리드 방식으로 **기존 설계 대비 −75 %** 주장(기준 불명확) — [RIBA Journal](https://ribaj.com/products/3d-casting-products-stephen-cousins) [2차]; [MaterialDistrict](https://materialdistrict.com/article/3d-printed-steel-nodes/) [2차].
- ExOne/오스트리아 주조연구소(ÖGI): 용접 강 농기계 부품 → TO 주물로 **−36 %** — [ExOne OGI 사례](https://www.exone.com/en-US/OGI).
- 정밀주조: DLP 레진 패턴(Anycubic Photon Mono M7 Max) + 탕구·압탕·구리 냉금 설계, 1300 °C 주입 조건으로 연성주철 너클 정밀주조 경로 제시(실주조 미검증) — [Almonti et al. 2025](https://www.mdpi.com/2504-4494/9/8/252).
- AM 시제품: Tata Motors 협업 너클 TO 결과를 AlSi10Mg AM으로 시제품화 — [Ghungarde et al. 2019](https://doi.org/10.1088/1757-899x/624/1/012023); FSAE EV 너클 TO + DfAM — [Zach & Dudescu, MATEC 343:04011 (2021)](https://doi.org/10.1051/matecconf/202134304011); 국내 SUS630 SLM 너클 TO(한국정밀공학회지) — [KoreaScience 검색 결과](https://koreascience.kr/article/JAKO201818459283439.pdf) [검색 요약].
- 하이퍼카: Czinger 21C는 Divergent DAPS로 업라이트·캘리퍼를 일체화한 "BrakeNode"를 프린팅, 회사 측 주장 결합 구조 −40 %; 21C Spyder는 업라이트·캘리퍼·유압 통로를 일체화해 기존 프린팅 업라이트 대비 비현가질량 −2.7 kg 추가, 제동거리 최대 −15 %(회사 주장); 전·후륜 표기 불일치 보도 — [ASME](https://www.asme.org/Topics-Resources/Content/3D-Printing-Meets-High-Performance-in-Czinger-Hypercars); [TCT Magazine](https://www.tctmagazine.com/czinger-debuts-23-3d-printed-21c-spyder-2-75m-hypercar/); [Motor1 인터뷰](https://www.motor1.com/features/729523/kevin-czinger-interview/) [2차, 회사 주장].
- 양산 연성주철은 DISAMATIC류 **수직 무상자 생형(green sand)** 이 고용량 기반(D5 최대 450 몰드/h); Waupaca도 자체 수직 생형 설비 사용 — [DISAMATIC (Wikipedia)](https://Www.Wikipedia.org/wiki/DISAMATIC); [Foundry Management & Technology](https://www.foundrymag.com/molds-cores/article/21930769/a-new-look-for-highvolume-moldmaking) [2차]. 단, 너클을 DISA로 만든다는 직접 출처는 못 찾음.
- 로스트폼: Grede가 고강도 연성주철·로스트폼 철 주물을 경량화 수단으로 제시(너클은 안전부품 예시) — [VehicleServicePros/Grede 보도](https://www.vehicleservicepros.com/industry-news/press-release/11364171/grede-lightweight-castings-for-truck-applications) [2차, 너클 로스트폼 양산 여부 미확인].

### Inferences
- 양산 너클 경로(수직 생형 + 금형 패턴)에서는 우리 결과 2처럼 **단일 빼기방향 + 구배 + 필렛 + 분할선**이 실질 제약이다. 3D 프린팅 사형은 시제품·소량 검증용으로는 결과 1식 형상을 열어 주지만, 대당 원가 때문에 C세그 양산(연 수십만 대)에는 맞지 않는다(Arup 사례의 금속 AM 원가 10~20배, voxeljet의 "툴링 투자 없음" 논리는 소량에 유리하다는 정황 기반 추정).
- 현실적 중간 해법은 (a) 2방향(분할면 양측) 빼기 + 중자 1~2개 허용, (b) TO 결과를 리브·포켓 형상으로 해석해 재설계(GF "바이오닉", Dobre "파라메트릭")하는 것이다. 이 두 가지가 공개 산업 사례의 주류다.

### Gaps
- 현대·기아·모비스, BMW, GM의 **TO 유기형상 + 3D 프린팅 사형 양산 너클** 사례는 찾지 못했다. BMW의 3D 프린팅 중자 양산은 실린더헤드 쪽으로 알려져 있으나 이번 조사에서 출처를 확보하지 않았다.
- 3D 프린팅 사형의 주물 대당 원가, 생산 속도의 정량 비교 출처는 못 찾았다.
- TUM mediaTUM의 관련 학위논문은 봇 차단으로 열람 실패.

---

## Q5. 주조성을 지킨 연성주철 너클의 현실적 경량화 폭과 지배 제약

### Takeaway
주조성 유지 조건에서 **같은 재질의 형상 최적화만으로는 약 5~15 %**, **고강도 DI(SSF·SiboDur·HNM) 교체를 더하면 약 25~32 %**(비최적 기준 대비)가 공개된 범위다. 지배 제약은 경우에 따라 다르지만 공개 사례에서는 **미스유즈/충격 강도(포트홀 PEEQ, 3.5 g 충격 응력)** 가 가장 자주 활성화되고, Al 전환 시에는 **강성**이 추가로 지배한다. 피로는 정적 강도 제약을 통과한 설계에서 비활성인 경우가 많았다.

### Cited Findings
- 같은 재질·주조 형상 유지: GCD450 −6.2 %(응력 제약 TO, 충격 3.5 g가 설계 케이스) — [Chen et al. 2019](https://ms.copernicus.org/articles/10/465/2019/); GJS-450-10 −10 %(주조 규칙 보존, 장애물 충격이 최대 응력 케이스) — [Dobre et al. 2026](https://doi.org/10.3390/machines14101202); Al LPDC −4.2 %(공정 제약 후처리) — [Ma et al. 2025](https://doi.org/10.1088/1742-6596/3057/1/012075).
- 바이오닉 재설계 −22 % + SiboDur 700-10로 −10 % 추가(GJS 400-15, 4.39 kg 기준) — [GF 사례 재게재](https://diecasting-mould.com/news/continuously-develop-innovative-applications-of-lightweight-castings-gf-lightweight-casting-cases) [2차].
- 고강도 DI 최적화: 10.80 kg 개념안 → 7.37 kg(−32 %), 그래도 Al 단조보다 1.32 kg 무거움 — [Waupaca 사례](https://www.waupacafoundry.com/case-study/lightweighting) [공급사 주장].
- 제약 없는 TO/AM/시뮬레이션: −30 %(Almonti), −35 %(Ghungarde, AM 시제품), −14.8 %(Akilan, AM) — Q1 표 참조.
- 지배 제약 실례: Al 너클 형상최적화에서 PEEQ(포트홀 미스유즈) **active**, 피로 SF **inactive** — [Kim et al. 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4068085/); "강도 미달 시 구조 수정 후 피로를 노면 등급별로 평가" 순서 — [Chen et al. 2019](https://ms.copernicus.org/articles/10/465/2019/); 휠캐리어는 "강성이 핵심" — [voxeljet/Altair 2015](https://www.messe.de/apollo/hannover_messe_2019/obs/Binary/A891953/891953_01848501.pdf); 최적화 DI가 Al 대비 강성 +25 %(DI 전환이 강성 문제를 푸는 근거로 제시) — [Waupaca](https://www.waupacafoundry.com/case-study/lightweighting).
- 주조 결함 때문에 FKM식 일반 안전계수가 과설계(=경량화 여지 축소)를 낳는다는 지적, NDT 정보로 국부 허용치를 올리는 방향이 경량화 수단으로 연구됨 — [Schuscha et al. 2019](https://www.mdpi.com/2075-4701/9/10/1097); [Bleicher et al. 2017](https://doi.org/10.4271/2017-01-0344).
- 연신 8~10 % 최소 요구는 고강도·저연신 등급(예: 500-7, 700-10)의 적용을 제한하는 요인 — [Halonen 2018](https://www.castingsource.com/articles/2018/04/18/application-castings-wheel-end-and-suspension).

### Inferences
- 우리 문제에서 "입력점 강성 ≥ 원본"만 걸고 −10 %(8 mm)를 얻었다는 것은, 강도 계열 제약(포트홀·연석 PEEQ, 3~3.5 g 충격 응력, 타이로드부 피로)을 추가하면 **절감률이 같거나 더 줄어들 가능성이 높다**는 뜻이다(공개 사례에서 강도 제약이 지배적이었으므로). 반대로 재질을 GJS-500-14/600-10 급으로 올리는 시나리오를 함께 두면 약 10 % 추가 여지가 있다.
- 정식화 업그레이드 우선순위(공개 실무와의 차이가 큰 순서, 추정):
  1. 하중: Fan(2011)/Chen(2019)식 정적 한계 케이스(3.5 g 수직, 1.5 g 제동 + 1.5 g 수직, 2 g 횡 + 2 g 수직, 1 g 기준 = 해당 코너 정적 휠하중)를 **타이어 접지점/휠센터**에 넣고 스트럿·볼조인트·타이로드 반력으로 지지. 제동 시 캘리퍼 러그 반력 포함.
  2. 미스유즈: 포트홀(종·수직 복합)·연석충돌(횡) 케이스를 비선형 재료로 풀어 PEEQ 허용치(예: 연신율 대비 여유) 또는 "영구변형 허용, 파단 불가" 기준 적용(Kim 2014, George 2017 방식).
  3. 강성: 입력점 강성 대신(또는 추가로) **접지점 횡력·SAT에 대한 캠버/토 컴플라이언스**(Volvo 방식)와 **스트럿 클램프 모멘트 강성**.
  4. 피로: 단위하중 응력 × 하중 이력(MBD 또는 블록) 중첩, 주조면 표면계수·결함 고려(FKM/√area), 타이로드·스트럿 클램프 뿌리 감시.
  5. 공정: 구배 1.5~3°(사형 일반값), 필렛, 분할선, 박육 하한은 등급별(SSF는 박육에서 연신 미달 보고 있음).
- 사형 일반 구배 1~2°/1.5~3°, 균일 두께 원칙은 일반 설계 가이드 수준 출처다 — [Engineers Edge 사형 가이드](https://www.engineersedge.com/sand_cast.htm) [2차]. 연성주철 전용 최소 두께·필렛비 공식 표는 찾지 못했다.

### Gaps
- "주조성 유지 연성주철 너클의 절감률"을 체계적으로 모은 리뷰는 없었다. 위 범위는 개별 사례 6~8건에서 귀납한 것이다.
- 실차 시험(내구·미스유즈)까지 통과한 TO 기반 주철 너클의 공개 사례는 GF·Waupaca 공급사 주장뿐이며, 하중·시험 조건은 비공개다.
- 우리 차급(C세그, 전축 정적하중 약 7~8 kN → 코너당 약 3.5~4 kN, 추정치이며 출처 없음)에 맞는 포트홀·연석 하중 크기는 공개 동료심사 출처로 확정하지 못했다.

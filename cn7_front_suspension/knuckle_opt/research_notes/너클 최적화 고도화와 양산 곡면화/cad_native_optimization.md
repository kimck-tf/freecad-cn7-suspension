# CAD-native 구조 최적화 기법 비교 — 주철 조향 너클(4.73 kg) 적용 관점 (2026-12-12 기준)

검증 표기: [본문] = 원문 전문(PDF/HTML)을 직접 읽고 확인, [초록] = 초록/요약 페이지만 확인, [서지] = OpenAlex 로 저자·제목·연도·DOI 만 확인(내용은 제목 수준), [미검증] = 출처를 읽지 못해 확인 못 한 주장.
GitHub 메타데이터(라이선스·마지막 push·star)는 2026-12-12 에 `gh api` 로 조회한 값이다. 라이선스가 `NOASSERTION`/`none` 으로 나온 저장소는 실제 라이선스를 README/LICENSE 로 따로 확인해야 한다.

## Q1. Feature-mapping / explicit TO (MMC·MMV·Geometry Projection·RBF parametric level set)

### Takeaway
MMC/MMV/GP 는 설계변수가 위치·길이·두께·각도 같은 "CAD형 고수준 파라미터"라서 CAD 친화적이라고 홍보되지만, 이 분야의 표준 리뷰(Wein·Dunning·Norato 2020)는 "CAD 로 쉽게 옮겨진다는 이점을 입증한 근거가 문헌에 거의 없다"고 못박고, 국소해·초기설계 의존성을 핵심 난제로 꼽는다. 공개 코드는 MATLAB 정격자(2D 188줄, 3D 256줄, GP MATLAB)이고, 주조 드로우 방향을 직접 다룬 3D MMC/GP 사례는 찾지 못했다 — 너클(웹·리브형 주조품)에는 단기 후보가 아니다.

### Cited Findings
- 기원: Guo, Zhang, Zhong (2014) "Doing topology optimization explicitly and geometrically — a new moving morphable components based framework", J. Appl. Mech. 81(8) — MMC 의 출발점, 피인용 1,373 [서지] — https://doi.org/10.1115/1.4027609 (OA: https://arxiv.org/abs/1404.4820)
- 2D 교육용 코드: Zhang, Yuan, Zhang, Guo (2016) "A new topology optimization approach based on MMC and the ersatz material model", SMO 53(6):1243–1260 — 여기에 188줄 MATLAB 코드가 실려 있다고 Du et al. (2022) 초록이 명시 [본문: Du 2022 에서 확인] — https://doi.org/10.1007/s00158-015-1372-3 ; 파이썬 포팅(비공식): https://github.com/ThomasRochefortB/MMC188_python (24★, 2026-04 갱신)
- 3D: Zhang, Li, Yuan, Song, Guo (2017) "A new three-dimensional topology optimization method based on MMCs", Comput. Mech. [서지] — https://doi.org/10.1007/s00466-016-1365-0 ; Zhang et al. (2017) "Explicit three dimensional topology optimization via Moving Morphable Void (MMV) approach", CMAME [서지] — https://doi.org/10.1016/j.cma.2017.05.002 ; Guo et al. (2016) MMC with curved skeletons, CMAME [서지] — https://doi.org/10.1016/j.cma.2016.07.018
- Du, Cui, Liu, Zhang, Guo, Guo (2022) "An efficient and easy-to-extend Matlab code of the MMC method for 3D topology optimization", SMO [본문] — https://doi.org/10.1007/s00158-022-03239-4 / https://arxiv.org/abs/2201.02491
  - "256-line Matlab code", 함수 집약(aggregation)으로 정확한 감도, 하중전달경로 밖 DOF 제거로 FEA 가속. 2D 218줄 개정판 동봉.
  - 비설계 고체영역(non-design solid domains)을 TDF 에 합쳐 처리하는 예제 포함.
  - 캔틸레버 예제: 128×16×64 육면체 요소, 초기 16개 부품 × 9변수 = 144 설계변수, 171회 반복에서 수렴(i9 노트북, 64 GB, MATLAB, Windows 10).
  - CAD 관련 주장: "relatively little postprocessing work is necessary before importing the obtained design into CAD/CAE system"; Remark 1 "tens to hundreds of components … only hundreds to thousands [design variables] even in three-dimensional case … very helpful to convert the optimized results to CAD/CAE models".
  - 제조 제약: "feature control and manufacturing constraints can be handled relatively easily by only setting some upper/lower bounds of design variables".
  - 저자들 스스로 공개 MATLAB 코드들이 "medium-sized (with 10^5 to 10^6 DOFs) or smaller 3D" 문제용이라고 서술.
- Geometry projection: Norato, Bell, Tortorelli (2015) CMAME [서지] — https://doi.org/10.1016/j.cma.2015.05.005 ; Smith & Norato (2020) "A MATLAB code for topology optimization using the geometry projection method", SMO [서지] — https://doi.org/10.1007/s00158-020-02552-0 ; 저장소 https://github.com/jnorato/GPTO (MATLAB, GitHub 라이선스 표기 없음, 마지막 push 2022-08-14, 31★)
- GP 확장: 곡면 판(Caterpillar 공저) Zhang, Gain, Norato (2018) IJNME [서지] — https://doi.org/10.1002/nme.5737 ; supershapes, Norato (2018) SMO [서지] — https://doi.org/10.1007/s00158-018-2034-z ; 바 결합 위치·각도 기하 제약, Smith & Norato (2019) SAMPE [초록] — https://doi.org/10.33599/nasampe/s.19.1518 ; Airbus 의 Generalized Geometry Projection, Coniglio et al. (2020) ACME [서지] — https://doi.org/10.1007/s11831-019-09362-8
- 리뷰: Wein, Dunning, Norato (2020) "A review on feature-mapping methods for structural optimization", SMO [본문] — https://doi.org/10.1007/s00158-020-02649-6 / https://arxiv.org/abs/1910.10770
  - 동기: "to provide a geometric representation that is directly understood by computer aided design (CAD) systems".
  - 결론부: "An often discussed benefit of feature-mapping approaches is the potentially straightforward transfer of optimized designs to the CAD environment … However, there is little evidence to demonstrate this benefit in the literature."
  - "The issue of local minima and initial design-dependent solutions is currently one of the key challenges of feature-mapping methods"; "feature-mapping methods for topology optimization are more prone to falling into poor local minima" (§4.4 에 h/L 두 국소해 예시).
  - "Feature-mapping methods for topology optimization have mostly considered Boolean unions of components or holes" — 교집합·차집합(CAD 식 CSG)은 TO 에서 미시연.
  - 부품 수가 많으면 부품 간 분리 제약도 그만큼 많이 필요하다는 서술(§4.4 부근).
  - 향후과제로 "manufacturing constraints" 를 명시.
- Parametric level set / RBF: Wang, Wang, Guo (2003) CMAME [서지] — https://doi.org/10.1016/S0045-7825(02)00559-5 ; Wang & Wang (2006) RBF level set, IJNME [서지] — https://doi.org/10.1002/nme.1536 ; Luo et al. (2008) parametric level set, IJNME [서지] — https://doi.org/10.1002/nme.2092
- B-spline 피처형: Zhou et al. (2016) feature-driven TO with signed distance function, CMAME [서지] — https://doi.org/10.1016/j.cma.2016.06.027 ; Zhang W. et al. (2017) "Topology optimization with closed B-splines and Boolean operations", CMAME [서지] — https://doi.org/10.1016/j.cma.2016.11.015 ; Zhou et al. (2021) B-spline Offset Feature, CMAME [서지] — https://doi.org/10.1016/j.cma.2021.114081
- 두께·길이 스케일: moving morphable bars (Hoang & Jang 2017, CMAME) [서지] — https://doi.org/10.1016/j.cma.2016.12.004 ; 3D moving morphable patches with thickness control (Nguyen, Hoang, Jang 2020, CMAME) [서지] — https://doi.org/10.1016/j.cma.2020.113186 ; MMC 최소 길이 스케일(ECS, Wang et al. 2019, CMAME) [서지] — https://doi.org/10.1016/j.cma.2019.04.007
- 부품 간 매끈함 문제: Otsuka et al. (2023, AIAA J.) 는 기존 MMC 의 문제로 "lack of C1 continuity between components, difficulty in describing a smooth rollup shape, and difficulty in generating a rigid joint" 를 지적 [초록] — https://doi.org/10.2514/1.J062210
- CAD 연동 주장: Kambampati, Taber, Kumar, Kim (2023) "A CAD-aware plug-and-play topology optimization framework using moments", SMO (inTACT) [서지, 본문 미확인] — https://doi.org/10.1007/s00158-023-03497-w
- 주조 제약 TO(대부분 밀도법): Gersborg & Andreasen (2011) casting 파라미터화, SMO [서지] — https://doi.org/10.1007/s00158-011-0632-0 ; Vatanabe et al. (2016) 통합 투영 제조제약 [서지] — https://doi.org/10.1016/j.advengsoft.2016.07.002 ; 다이캐스팅 다부품 MTO-D (Zhou, Zhang, Zhou, Saitou 2019, SMO) [서지] — https://doi.org/10.1007/s00158-019-02317-4 ; 파팅면 위치 고려 (Wang C. et al. 2020) [서지] — https://doi.org/10.1016/j.advengsoft.2020.102886 ; 서베이 Liu & Ma (2016) [서지] — https://doi.org/10.1016/j.advengsoft.2016.07.017

### Inferences
- Feature-mapping 은 정의상 "고정 격자 FE 로 투영"하는 방식이라(Wein 2020 정의), 현재 GPU voxel FE(cuDSS, void DOF 제거)를 그대로 재사용할 수 있다. Du 2022 의 "하중경로 밖 DOF 제거"는 사용자가 이미 쓰는 void-DOF 제거와 같은 발상이다. → FE 측 도입 비용은 낮다. 그러나 voxel-FE 와 최종 CalculiX tet-FE 의 10–36 % 불일치는 그대로 남는다.
- "부품 = B-rep 프리미티브"는 절반만 사실이다. 각 부품(초타원 직육면체·바·판)은 OCC 프리미티브/스윕으로 바로 만들 수 있지만 합집합 결과에 필렛·구배·주조 R 이 없고, 부품 간 C1 불연속(Otsuka 2023)이 있다. 주조 너클에 쓰려면 결국 CAD 재설계가 필요하고, 이는 Wein 2020 의 "근거 부족" 지적과 맞는다.
- 드로우 방향: 부품 축을 hub 축에 정렬하는 bound 제약은 가능하다. 하지만 여러 부품의 합집합에 undercut 이 없다는 보장은 표현에 내장되지 않는다. 별도 제약을 개발해야 한다.
- 15개 강성 제약: Du 2022 코드는 compliance+volume 단일 제약용이다. MMA 로 다중 제약을 넣는 확장은 표준 작업이지만, 부품 수가 적고 비볼록성이 커서 초기 배치 의존이 심할 것이다.
- 결론: 너클에는 "트러스형 경량 브래킷"을 다시 만드는 셈이 된다. 이는 SIMP 결과가 주조 불가능했던 이유(트러스화)를 되풀이할 위험이 크다.

### Gaps
- 3D MMC/MMV/GP 를 다중 하중 + 주조 드로우 방향 + 최소두께로 자동차 주조 부품(너클 등)에 적용하고 STEP 으로 직접 내보낸 사례는 찾지 못했다(OpenAlex 시맨틱 검색 2회에서 미발견).
- Kambampati 2023(CAD-aware moments)의 실제 출력 형식(B-rep 여부)은 본문을 읽지 못해 확인하지 못했다.
- MMC 3D 코드의 실행시간(초/반복)은 본문에서 수치를 찾지 못했다. 반복수(171)만 확인했다.

## Q2. Spline 기반 TO·형상최적화 (B-spline/NURBS/THB, IGA, "CAD-integrated TO")

### Takeaway
B-spline/NURBS 로 밀도장·레벨셋·경계를 표현하는 TO 는 2D 와 3D 미세구조에서는 성숙했다. 그러나 3D 실부품을 트림 NURBS B-rep 으로 바로 내놓는 TO 는 2026년 말에도 연구 단계다. 2026-11 의 "트림 기하 위 IGA-TO" 논문조차 TO 예제는 2D 뿐이다. 3D 솔리드 IGA 는 체적 스플라인 파라미터화(V-rep)가 선결 과제다. 실용적인 길은 "IGA 해석"이 아니라 "설계 경계만 B-spline 으로 표현하고 해석은 일반 FE"로 하는 쪽이다.

### Cited Findings
- IGA 기원: Hughes, Cottrell, Bazilevs (2005) CMAME (피인용 7,424) [서지] — https://doi.org/10.1016/j.cma.2004.10.008 ; IGA 형상최적화: Wall, Frenzel, Cyron (2008) CMAME [서지] — https://doi.org/10.1016/j.cma.2008.01.025
- Seo, Kim, Youn (2010, KAIST) "Isogeometric topology optimization using trimmed spline surfaces", CMAME [서지] — https://doi.org/10.1016/j.cma.2010.06.033. Gao et al. (2020) 리뷰의 요약: "trimmed surface analysis treats topologically complex spline surfaces using trimming information provided by CAD systems" [본문: Gao 리뷰]
- Qian (2013) "Topology optimization in B-spline space", CMAME [서지] — https://doi.org/10.1016/j.cma.2013.06.001. Gao 리뷰의 요약: "an arbitrarily shaped design domain is embedded into a rectangular domain … tensor-product feature of B-splines to develop the density field" [본문: Gao 리뷰]
- Wang & Benson (2016) IGA 기반 parametric level-set TO, Comput. Mech. [서지] — https://doi.org/10.1007/s00466-015-1219-1
- Explicit + IGA: Hou et al. (2017) MMC 기반 explicit ITO, CMAME [서지] — https://doi.org/10.1016/j.cma.2017.08.021 ; Xie et al. (2018) R-function MMC-ITO [서지] — https://doi.org/10.1016/j.cma.2018.04.048 ; Gai et al. (2020) closed B-spline 경계 MMV-ITO, SMO [서지] — https://doi.org/10.1007/s00158-019-02398-1 ; Zhang, Li, Kang, Guo, Youn (2020) IGA-MMV, CMAME [서지] — https://doi.org/10.1016/j.cma.2019.112685
- 리뷰: Gao, Xiao, Zhang, Gao (2020) "A comprehensive review of isogeometric topology optimization", Chin. J. Mech. Eng. 33:87 [본문] — https://doi.org/10.1186/s10033-020-00503-w. 결론에서 IGA 가 "unify Computer-Aided Design (CAD) model and Computer-Aided Engineering (CAE) into a same mathematical language" 한다고 서술. 리뷰 속 3D 사례는 주로 미세구조·메타재료다.
- 코드: IgaTop (Gao, Wang, Luo, Gao 2021) MATLAB, SMO [서지] — https://doi.org/10.1007/s00158-021-02858-7 ; "compact Matlab code implementation for ITO" 저장소 https://github.com/NcuMikeXie/igatop (8★, IgaTop 논문과 동일 코드인지는 [미검증]) ; ITO 결과/B-spline 면을 IGES 로 내보내는 MATLAB 유틸 https://github.com/lijiayi2126/top2iges (4★, 2D 결과 + 2D/3D B-spline surface → IGES)
- 최신(2026): Su, Guarino, Wei (2026-11) "Stabilized Isogeometric Topology Optimization on Trimmed Geometries", arXiv:2611.29940 [본문] — https://arxiv.org/abs/2611.29940. Cahn–Hilliard 위상장, Nitsche 안정화, immersed boundary-conformal 로 "complex non-design domains" 를 처리한다. 그러나 예제는 "a three-dimensional biharmonic problem and several two-dimensional topology optimization examples" 로, 3D TO 는 없다.
- 기타 최신: Teixeira, Krenn, Gangl, Marussig (2025) "Isogeometric Topology Optimization Based on Topological Derivatives", arXiv:2509.09236 [서지] — https://arxiv.org/abs/2509.09236 ; 적응형 IGA 위상장 TO + 매끈한 IGA 해를 3D 프린팅으로 넘기는 워크플로 (Carraturo et al. 2021, GAMM-Mitt.) [초록] — https://doi.org/10.1002/gamm.202100013
- 체적 표현 문제: Antolin, Buffa, Martinelli (2019) "Isogeometric analysis on V-reps: first results", CMAME [서지] — https://doi.org/10.1016/j.cma.2019.07.015 ; Massarwi & Elber (2016) B-spline 체적 모델링 프레임워크, CAD [서지] — https://doi.org/10.1016/j.cad.2016.05.003
- IGA 해석 라이브러리(설계 코드 아님):
  - GeoPDEs 3.0 (Vázquez 2016, CAMWA) [서지] — https://doi.org/10.1016/j.camwa.2016.05.010 ; https://github.com/rafavzqz/geopdes (MATLAB/Octave, GitHub 라이선스 표기 없음, 마지막 push 2025-03, 126★)
  - tIGAr (Kamensky & Bazilevs 2019, CMAME) [서지] — https://doi.org/10.1016/j.cma.2018.10.002 ; https://github.com/david-kamensky/tIGAr (LGPL-3.0, Python/legacy FEniCS, 마지막 push 2024-09)
  - pyiga https://github.com/c-f-h/pyiga (NOASSERTION, 2025-02)
  - splinepy https://github.com/isosuite/splinepy (구 tataratat, NOASSERTION, 마지막 push 2026-12-06, 61★) 와 gustaf https://github.com/isosuite/gustaf
  - G+Smo https://github.com/gismo/gismo (MPL-2.0, C++, 마지막 push 2026-12-10, 442★)
- "B-spline 밀도장 + 일반 FE": Guo Z. et al. (2023) multi-resolution TO using B-spline density field, Adv. Eng. Softw. [서지] — https://doi.org/10.1016/j.advengsoft.2023.103478 ; Khan et al. (2023) TO 결과의 적응형 B-spline 표현 [서지] — https://doi.org/10.1016/j.advengsoft.2023.103552

### Inferences
- 출력이 정말 "트림 NURBS B-rep"인 것은 2D 판·셸(Seo 2010 계열)이다. 3D 솔리드 TO 에서 B-rep 을 직접 내는 공개 사례는 확인하지 못했다. 3D 밀도/레벨셋 ITO 도 최종 형상은 등위면이므로 결국 표면 추출이 필요하다.
- 너클의 실질적 기회는 IGA 해석이 아니라 "설계 표현만 스플라인화"하는 데 있다. 사용자의 heightfield 는 이미 드로우 축(hub 축) 방향의 두 높이함수 [bot(x,y), top(x,y)] 와 외곽선으로 이루어져 있다. 이를 같은 매듭벡터의 텐서곱 B-spline 면 두 장과 닫힌 B-spline 외곽 곡선(Gai 2020 / Zhang W. 2017 식)으로 바꾸면 다음이 성립한다. (a) 드로우 방향 무-undercut 이 표현에 내장된다. (b) B-spline 볼록포 성질(기저 비음수·분할 1)에 따라 "모든 제어점 쌍에서 c_top − c_bot ≥ 8 mm" 는 "전 영역 두께 ≥ 8 mm" 의 충분조건(선형 제약)이 된다. (c) OCC `Geom_BSplineSurface` → 외곽선 트림 → 측벽 ruled/draft → STEP 으로 곧바로 매끈한 B-rep 이 된다. (b) 는 수학적 성질에서 나온 추론이며 특정 논문의 결과가 아니다.
- 기존 열(column) 감도에서 제어점 감도로 가는 것은 선형 사상(기저함수 값)의 전치곱이므로, 기울기 코드를 거의 그대로 재사용할 수 있다.

### Gaps
- 3D 실부품(다중 하중, 비설계 경계)에 IGA-TO 를 적용해 트림 NURBS 솔리드 B-rep 을 STEP 으로 직접 출력한 동료심사 사례는 찾지 못했다.
- THB-spline 기반 3D 구조 TO 의 공개 코드는 확인하지 못했다.
- splinepy·GeoPDEs·mmg 등 `NOASSERTION`/`none` 라이선스의 실제 조건은 확인하지 않았다.

## Q3. Body-fitted level-set TO + 재메싱 (Allaire–Dapogny–Frey–Feppon, mmg3d `-ls`)

### Takeaway
매 반복 영 등위면을 사면체 메시에 명시적으로 새겨 넣는(body-fitted) 방식은 경계가 매끈하고, "해석 메시 = 최종 형상 메시"라서 voxel-FE 와 tet-FE 사이 불일치를 원리적으로 없앤다. 임의 개수 부등식 제약용 Null-space optimizer 와 공개 3D 튜토리얼 코드(sotuto base3d)가 있고, 튜토리얼에 "7개 하중 상황의 compliance 제약 7개" 예제까지 있어 15개 강성 제약 문제와 구조가 같다. 다만 출력은 B-rep 이 아니라 고품질 삼각 표면이다. 두께·몰딩 방향 제약은 논문으로는 정식화되어 있지만 공개 코드에는 없다. 그리고 sotuto 는 POSIX 셸을 쓰므로 Windows 에서는 WSL 이 사실상 필요하다.

### Cited Findings
- 기반: Allaire, Jouve, Toader (2004) JCP — compliance 형상 미분 기반 레벨셋 TO (피인용 3,134) [서지] — https://doi.org/10.1016/j.jcp.2003.09.032 ; Allaire, Dapogny, Frey (2014) "Shape optimization with a level set based mesh evolution method", CMAME [서지] — https://doi.org/10.1016/j.cma.2014.08.028 ; Dapogny & Frey (2012) 적응 삼각분할 위 부호거리 계산, Calcolo [서지] — https://doi.org/10.1007/s10092-011-0051-z
- 튜토리얼: Dapogny & Feppon (2023) "Shape optimization using a level set based mesh evolution method: an overview and tutorial", C. R. Math. [본문] — https://doi.org/10.5802/crmath.498
  - 알고리즘: 부호거리(mshdist) → 레벨셋 이류(advection) → 재메싱(mmg). 레벨셋을 메시에 새기는 단계: "T is split into several sub-triangles (in 2d) or sub-tetrahedra (in 3d), so that [the boundary] explicitly appears in the resulting mesh" (marching tetrahedra 패턴 분할 후 mmg 로 품질 개선).
  - 제약: §4.6 null space 알고리즘은 "allows to treat an arbitrary number of equality and inequality constraints".
  - 부록 A.10.3: "a 2d bridge submitted to 7 constraints on its compliance in as many load situations" — 다중 하중 compliance 제약 예제(코드 공개).
  - 부록 A.10.4: 3D 캔틸레버(FreeFem 3D + mmg3d), 200회 반복, 코드 https://github.com/dapogny/sotuto (base3d).
  - Remark 7: "there is no obstruction in replacing FreeFem++ with another, e.g. commercial finite element solver … minor adaptations to convert the meshes processed by mmg".
  - 3D 계산비용(유체 예제, 구조 아님): 양력-항력 3D 는 "20 CPUs", 최종 메시 "154,982 vertices and 846,138 tetrahedra"; 3D 가열장치는 메시 22,000–278,100 정점, 30 프로세스로 "approximately 2 days".
  - 서론에서 "thickness, curvature radii, etc., as imposed by the manufacturing process" 를 기하 제약의 예로 들며, 두께 제약 모델링은 참고문헌 [10]으로 미룸.
- sotuto 코드 직접 확인 [본문: 소스 열람] — https://github.com/dapogny/sotuto (Python + FreeFEM .edp, 마지막 push 2026-07-09, 16★). 라이선스는 GitHub API 로는 GPL-3.0, README 로는 "GNU Lesser General Public License" 로 서로 다르다.
  - `base3d/sources/mshtools.py`: `mmg3d mesh -ls -sol phi -hmin -hmax -hausd -hgrad -rmc` (레벨셋 이산화 모드 + 작은 연결성분 제거)
  - `lstools.py`: `mshdist mesh -dom -fmm` (재거리화), `advect -s vel -c phi -dt step -nocfl` (이류)
  - `inout.py` 등은 `subprocess.Popen(..., shell=True)` 로 `mkdir -p`, `rm -rf`, `> /dev/null` 같은 POSIX 셸 구문을 씀
- Null-space optimizer: Feppon, Allaire, Dapogny (2020) ESAIM:COCV [서지] — https://doi.org/10.1051/cocv/2020015 ; PyPI `nullspace-optimizer` 1.3.0, GPL-3, 문서 https://null-space-optimizer.readthedocs.io/en/latest/ ; 저장소 https://gitlab.com/florian.feppon/null-space-optimizer (튜토리얼 각주에서 확인). 밀도법과 비교한 튜토리얼: Feppon (2024) SMO [서지] — https://doi.org/10.1007/s00158-023-03710-w. FreeFEM/medit 파이썬 인터페이스 pyfreefem·pymedit 은 https://gitlab.com/florian.feppon/ (튜토리얼 각주).
- 산업 3D 적용(열-유체-구조, Safran 공저): Feppon et al. (2019) SeMA [서지] — https://doi.org/10.1007/s40324-018-00185-4 ; Feppon, Allaire, Dapogny, Jolivet (2020) "… body-fitted meshes and parallel computing", JCP [서지] — https://doi.org/10.1016/j.jcp.2020.109574 ; 같은 저자 (2021) 2D/3D 열교환기, CMAME [서지] — https://doi.org/10.1016/j.cma.2020.113638
- 대규모 3D 구조: Li, Yamada, Jolivet, Furuta, Kondoh, Izui, Nishiwaki (2021) "Full-scale 3D structural topology optimization using adaptive mesh refinement based on the level-set method", FEAD 194 [서지, 본문 미열람] — https://doi.org/10.1016/j.finel.2021.103561
- 제조 제약 정식화(레벨셋):
  - Allaire, Jouve, Michailidis (2016) "Thickness control in structural optimization via a level set method", SMO [서지] — https://doi.org/10.1007/s00158-016-1453-y
  - Allaire, Jouve, Michailidis (2016) "Molding direction constraints in structural optimization via a level-set method", Springer Optim. Appl. 챕터 [서지] — https://doi.org/10.1007/978-3-319-45680-5_1
  - Michailidis (2014) 박사논문 "Manufacturing constraints and multi-phase shape and topology optimization via a level-set method" [서지] — https://pastel.hal.science/pastel-00937306
  - 적층 overhang 제약, Allaire et al. (2017) JCP [서지] — https://doi.org/10.1016/j.jcp.2017.09.041
  - 주조 부품 레벨셋, Wang & Kang (2017) IJNME [서지] — https://doi.org/10.1002/nme.5503
  - 3D 밀링성(실제 공구) 레벨셋, Colling, Schumacher, Mecking (2024) SMO [초록] — https://doi.org/10.1007/s00158-024-03928-2
  - 고해상 3D 레벨셋 길이 스케일 제어, Aage, Giele, Andreasen (2021) SMO [서지] — https://doi.org/10.1007/s00158-021-02904-4
- FreeFEM 구조최적화 원조: Allaire & Pantz (2006) SMO [서지] — https://doi.org/10.1007/s00158-006-0017-y
- 도구 상태(2026-12-12 `gh api`):
  - mmg https://github.com/MmgTools/mmg (C, 마지막 push 2026-11-05, 496★, 최신 릴리스 v5.8.0 = 2024-10-31, 릴리스 바이너리 자산 없음 → 소스 빌드 필요), ParMmg https://github.com/MmgTools/ParMmg (2026-11-17)
  - ISCD Mshdist https://github.com/ISCDtoolbox/Mshdist (GPL-3.0, 2025-10), Advection https://github.com/ISCDtoolbox/Advection (LGPL-3.0, 2024-04), LinearElasticity https://github.com/ISCDtoolbox/LinearElasticity (GPL-3.0, 2023-04)
  - FreeFEM https://github.com/FreeFem/FreeFem-sources 최신 v4.17 (2026-07-13), `FreeFEM-4.17-amd64-win64.exe` Windows 설치본 제공
- SIMP → 레벨셋 정제 하이브리드(최신): Ježek et al. (2026-05) "Sequential topology optimization: SIMP initialization for level-set boundary refinement", arXiv:2605.04735 — 초록 서두: 밀도법은 "diffuse material boundaries", 레벨셋은 "sharp interfaces but are sensitive to the initial design" [초록 일부] — https://arxiv.org/abs/2605.04735 ; 같은 그룹의 SIMP→SDF 부피보존 추출 (2025-12) arXiv:2512.06976 [초록 일부] — https://arxiv.org/abs/2512.06976
- 기타 body-fitted 변형: reaction-diffusion 레벨셋 + body-fitted 메시 (Zhuang, Xie, Zhou 2021, CMAME) [서지] — https://doi.org/10.1016/j.cma.2021.113829

### Inferences
- 15개 점강성 제약이 "하중점·하중방향의 변위(= 자기 하중의 compliance)"로 정의된다면 각 제약은 자기수반(self-adjoint)이다. 이 경우 형상 미분은 경계 위 변형에너지 밀도로 주어지므로(Allaire 2004 의 compliance 형상미분) adjoint 해석이 필요 없다. CalculiX 의 하중케이스별 응력·변형률 출력만으로 15개 제약 기울기를 만들 수 있다. (하중점과 측정점·방향이 다르면 adjoint 하중케이스 15개가 추가로 필요하다.)
- body-fitted 메시를 그대로 CalculiX(C3D10)로 넘기면 "최적화에 쓴 FE = 검증 FE"가 되어, 현재의 보정계수 피드백(10–36 % 불일치)이 사라진다. Remark 7 이 이 교체를 허용한다고 명시한다.
- 비설계 인터페이스(볼트·가공면)는 초기 메시에서 별도 참조번호 영역으로 두고 해당 영역의 속도장을 0 으로 고정하는 방식이 자연스럽다. 다만 mmg `-ls` 가 기존 다중 참조(서브도메인)를 보존하는 구체 옵션은 확인하지 않았다(아래 Gaps).
- 드로우 방향·8 mm 최소두께: 공개 코드에는 없다. Allaire–Jouve–Michailidis(2016) 정식화를 직접 구현하거나, 사용자의 heightfield 방식처럼 "속도장을 드로우 축 방향 성분으로 제한 + 열(column)당 구간 하나"를 유지하는 근사가 현실적이다.
- 런타임(추정, 근거 없음): 0.5 M 사면체에서 1회 반복 = CalculiX 15 하중케이스 + mshdist + advect + mmg3d. 형상 미분만 쓰고 주파수 해석이 없다면 반복당 수 분 수준, 100–200회면 수 시간~하루로 예상한다. 이는 3D 유체 사례(2일/30 프로세스)보다 가볍다. 실측이 필요하다.
- 레벨셋의 초기설계 의존은 −31 % SIMP 결과나 −10 % heightfield 결과로 초기화해 완화할 수 있다(Ježek 2026 의 SIMP→레벨셋 하이브리드와 같은 발상).
- 출력은 매끈한 삼각 표면이지 B-rep 이 아니다. STEP 이 필요하면 표면 맞춤(NURBS fitting/서브디비전 → B-rep) 단계가 따로 필요하다. 그래도 voxel marching cubes 보다 입력 품질이 훨씬 좋다.

### Gaps
- 3D 선형탄성 구조, 약 0.5 M 사면체, 다중 하중 조건에서 body-fitted 레벨셋 1회 반복의 실측 시간을 보고한 출처는 찾지 못했다(Li et al. 2021 FEAD 본문은 미열람).
- 몰딩 방향 제약(2016 챕터)과 두께 제약(2016 SMO)의 구체적 수식, 그리고 body-fitted 메시에서 시연했는지 고정 메시(ersatz)에서 시연했는지는 HAL 접근이 차단(Anubis)되어 확인하지 못했다.
- mmg3d `-ls` 모드에서 기존 다중 서브도메인/필수(required) 경계를 보존하는 옵션의 존재와 용법은 미확인이다.
- mmg·advect·mshdist 의 Windows 네이티브 빌드 성공 여부는 확인하지 않았다(릴리스 바이너리 없음).

## Q4. 파라메트릭 CAD 기반 형상최적화 · CAD 형상감도 · 메시 모핑

### Takeaway
피처 파라미터를 직접 설계변수로 쓰면 출력이 그대로 편집 가능한 B-rep(피처 트리)이다. 그래서 (i) 인터페이스 동결, (iii) 구배·최소두께, (iv) 매끈한 B-rep 에서는 가장 강하다. 그러나 위상은 바뀌지 않고, 설계자유도는 사람이 만든 파라미터화의 품질에 갇힌다. 기울기는 유한차분(N+1 해석)이나 "design velocity + adjoint"(Agarwal 2018)로 얻는다. 재메싱 노이즈는 RBF/FFD 메시 모핑으로 줄인다. FreeCAD 1.0(2024-11)의 위상 명명 문제(TNP) 완화로 FreeCAD 를 루프 안에 넣는 실현성이 좋아졌다.

### Cited Findings
- 고전: Chen & Tortorelli (1997) "Three-dimensional shape optimization with variational geometry", Struct. Optim. [서지] — https://doi.org/10.1007/BF01199226
- Robinson, Armstrong, Chua, Othmer, Grahs (2012) "Optimizing parameterized CAD geometries using sensitivities based on adjoint functions", CAD&A 9(3):253–268 [서지; OA PDF 확보] — https://doi.org/10.3722/cadaps.2012.253-268
- Agarwal, Robinson, Armstrong, Marques, Vasilopoulos, Meyer (2018) "Parametric design velocity computation for CAD-based design optimization using adjoint methods", Eng. Comput. 34:225–239 (OA) [본문] — https://doi.org/10.1007/s00366-017-0534-x
  - "the parameters defining the features in a feature-based CAD model are used as design variables"; adjoint 를 쓰므로 비용이 "essentially independent of the number of design variables".
  - design velocity 를 "CAD models created in commercial CAD systems (e.g. CATIA V5 or Siemens NX)" 에서 계산하고, "validated against analytical and finite-difference results", "compatible with different commercial CAD packages and computational fluid dynamics solvers".
  - 메시 노드를 직접 추적하는 방식은 "persistent naming problem" 때문에 어렵다고 지적하고, 패싯 표현에 GMSH 를 사용.
- Banović, Mykhaskiv, Auriemma, Walther, Legrand, Müller (2018) "Algorithmic differentiation of the Open CASCADE Technology CAD kernel and its coupling with an adjoint CFD solver", Optim. Methods Softw. [서지] — https://doi.org/10.1080/10556788.2018.1431235
- Engineering Sketch Pad: Haimes & Dannenhoffer (2013) AIAA 2013-3073 [서지] — https://doi.org/10.2514/6.2013-3073 ; Dannenhoffer & Haimes (2015) "Design sensitivity calculations directly on CAD-based geometry", AIAA 2015-1370 [서지] — https://doi.org/10.2514/6.2015-1370
- pyGeo (MDO Lab): "geometric design variables and constraints suitable for gradient-based optimization", Apache-2.0, 마지막 push 2026-11-18 — https://github.com/mdolab/pygeo (pyGeo 가 FFD 외에 ESP/OpenVSP 파라미터화를 지원한다는 점은 [미검증])
- PyGeM (Tezzele, Demo, Mola, Rozza 2021, Software Impacts) [서지] — https://doi.org/10.1016/j.simpa.2020.100047 ; README [본문]: "deform a given geometry or mesh with different deformation techniques such as FFD, RBF and IDW", CAD 파일 ".iges, .step, and .stl" 지원(CAD 서브모듈은 `pythonocc-core` 필요), 예시 "morphing of the bulbous bow starting from an industrial .iges CAD file" — https://github.com/mathLab/PyGeM (NOASSERTION, 마지막 push 2026-06, 426★)
- RBF 메시 변형: de Boer, van der Schoot, Bijl (2007) Comput. Struct. [서지] — https://doi.org/10.1016/j.compstruc.2007.01.013 ; Biancolini (2017) "Fast Radial Basis Functions for Engineering Applications", Springer [서지] — https://doi.org/10.1007/978-3-319-75011-8 ; Sieger, Menzel, Botsch (2015, Honda 공저) 형상변형 기법 비교 [서지] — https://doi.org/10.1007/978-3-319-06053-8_14
- 노드 기반(CAD-free) 매끈한 형상최적화: Vertex Morphing, Hojjat, Stavropoulou, Bletzinger (2014) CMAME [서지] — https://doi.org/10.1016/j.cma.2013.10.015 ; traction (H1 gradient) method, Azegami & Wu (1996) JSME Int. J. [서지] — https://doi.org/10.1299/jsmea1993.39.2_272
- FE 기반 오픈소스 형상최적화: cashocs (Blauth 2021, SoftwareX) [서지] — https://doi.org/10.1016/j.softx.2020.100646 ; https://github.com/sblauth/cashocs (GPL-3.0, 마지막 push 2026-12-11) ; Fireshape (Paganini & Wechsung 2021, SMO) [서지] — https://doi.org/10.1007/s00158-020-02813-y ; https://github.com/fireshape/fireshape (LGPL-3.0, 2026-11-09)
- 위상 명명 문제: Kripac (1997) CAD [서지] — https://doi.org/10.1016/S0010-4485(96)00040-1 ; FreeCAD 1.0 (2024-11-18) 에 realthunder 의 TNP mitigation 알고리즘이 들어갔고 Sketcher·PartDesign 에 적용되었으며 다른 영역으로 확대 중 — https://wiki.freecad.org/Topological_naming_problem/en , https://freecad.github.io/Website/news/freecad-version-1-0-released/ ; "fix 가 아니라 (major) mitigation" 이라는 평가 — https://librearts.org/2024/11/freecad-1-0/ [검색 요약 기반, 영문 릴리스노트 원문은 미열람]
- 참고(비 CAD-native): CalculiX 용 BESO 파이썬 코드(FreeCAD 연동) https://github.com/calculix/beso (LGPL-3.0, 486★, 2025-04) — 요소 기반이라 출력은 여전히 메시다.

### Inferences
- 너클에 맞는 역할은 "최종 다듬기(detail) 단계"다. 위상(창·포켓 배치)이 정해진 뒤 리브 두께·포켓 깊이·필렛 R·구배각 등 10–40개 피처 파라미터를 FreeCAD 모델로 최적화하는 식이다. 인터페이스 형상은 피처 트리에서 건드리지 않으면 자동으로 동결된다.
- 비용(추정): 유한차분이면 반복당 N+1 회 CalculiX 해석이 필요하다. 프로젝트 규칙상 hmax 3 해석은 약 14 GB 를 써서 한 번에 하나만 돌릴 수 있으므로, N = 20 이면 반복당 21회 순차 해석이다. hmax 를 키운 대리 해석이나 adjoint/design-velocity(Agarwal 방식: 파라미터를 섭동해 경계 노드 법선 이동량을 얻고, CalculiX 경계 변형에너지 밀도와 곱함)로 낮출 수 있다. compliance 계열이면 adjoint 가 필요 없다(Q3 Inferences 참조).
- 유한차분 노이즈: 파라미터마다 재메싱하면 메시 위상이 바뀌어 노이즈가 생긴다. 기준 메시를 PyGeM RBF 로 모핑해 같은 메시 위상에서 차분하면 줄일 수 있다. 다만 모핑 메시는 B-rep 과 미세하게 어긋나므로 최종 검증은 재메싱으로 한다.
- 단독으로는 −10 % 를 크게 넘기 어렵다. 새 포켓을 만드는 위상 변화가 없기 때문이며, 이는 사용자의 heightfield 결과가 보여 준 상한과 비슷할 것으로 추정한다.

### Gaps
- FreeCAD(OCC) 피처 모델 + CalculiX 를 루프로 돌려 주조 부품을 다중 하중 강성 제약으로 최적화한 동료심사 사례는 찾지 못했다.
- Banović 2018 의 AD-OCCT 코드가 공개되었는지는 확인하지 못했다.
- ESP 의 Windows 지원·라이선스(LGPL 로 알려져 있으나 [미검증])는 확인하지 않았다.

## Q5. Neural implicit / SDF 기반 TO (TOuNN, NTopo, 2022–2026)

### Takeaway
신경망 재파라미터화는 이론상 해상도와 무관한 연속(암시적) 표현을 주지만, 실제 3D 출력은 여전히 marching cubes 메시다. 계산비용은 같은 문제의 SIMP 대비 수십 배이고(NTopo 2D 33–66분 vs SIMP 34–114초), 2025 SMO 분석은 "수렴에 더 많은 반복이 필요하고, 대규모에서 검증되지 않았다"고 결론짓는다. 너클(약 0.3–0.5 M DOF, 15 제약, 주조 제약)에는 비권장이다.

### Cited Findings
- Hoyer, Sohl-Dickstein, Greydanus (2019) "Neural reparameterization improves structural optimization", arXiv:1909.04240 [서지] — https://arxiv.org/abs/1909.04240
- TOuNN: Chandrasekhar & Suresh (2021) SMO [서지] — https://doi.org/10.1007/s00158-020-02748-4 ; https://github.com/UW-ERSL/TOuNN (GPL-3.0, 마지막 push 2021-09, 28★) ; 같은 저자 (2022) "Approximate length scale filter in topology optimization using Fourier enhanced neural networks", CAD [서지] — https://doi.org/10.1016/j.cad.2022.103277
- Deng & To (2021) "A parametric level set method for topology optimization based on deep neural network", J. Mech. Des. 143 [서지] — https://doi.org/10.1115/1.4050105
- NTopo: Zehnder, Li, Coros, Thomaszewski (2021) NeurIPS [본문] — https://proceedings.neurips.cc/paper_files/paper/2021/file/55d99a37b2e1badba7c8df4ccd506a88-Paper.pdf ; https://github.com/JonasZehn/ntopo
  - 표 1(2D, 약 28,300–31,250 DOF): SIMP 34 s·47 s·114 s·72 s 대 NTopo 33 min·33 min·66 min·33 min. compliance 는 NTopo 가 약간 낮음.
  - 해공간 학습은 "280 iterations in total, leading to 37.3 hours".
  - 3D 결과도 "The mesh has been generated using a marching-cubes algorithm".
- Woldseth, Aage, Bærentzen, Sigmund (2022) "On the use of artificial neural networks in topology optimisation", SMO [본문] — https://doi.org/10.1007/s00158-022-03347-1 / https://arxiv.org/abs/2208.02563. "it is not expected that one can instantly outperform state-of-the-art large scale TO (millions of elements and constraints)"; 지도학습형 모델은 훈련비용을 회수하려면 훈련 샘플 수 이상 재사용되어야 한다고 지적(333,000 샘플 예시).
- Sanu, Aragón, Bessa (2025) "Neural topology optimization: the good, the bad, and the ugly", SMO [본문: arXiv v1] — https://doi.org/10.1007/s00158-025-04135-3 / https://arxiv.org/abs/2407.13954
  - "NNs introduce non-convexities even in otherwise convex landscapes, potentially delaying convergence in convex problems"
  - "neural TO usually requires more iterations to converge as compared to the baseline method … This is an important limitation in practice"
  - "conventional TO has reached giga-voxel resolution, while neural TO has not been tested at that scale"; 연구 최대 해상도 576×288.
- 2023–2026 동향(가속·생성형 중심): DMF-TONN (Joglekar, Chen, Kara 2023) arXiv:2305.04107 [초록] — https://arxiv.org/abs/2305.04107 ; NITO (Nobari et al. 2024) arXiv:2402.05073 [초록] — https://arxiv.org/abs/2402.05073 ; "Optimize Any Topology" 기초모델 (Nobari et al. 2025) arXiv:2510.23667 [초록] — https://arxiv.org/abs/2510.23667 ; 메타러닝 neural TO (Kuszczak et al. 2025) arXiv:2502.01830 [초록] — https://arxiv.org/abs/2502.01830 ; 진화하는 암시적 영역 위 미분가능 탄성해석 (Daviet, Shen, Sharp, Levin 2024) arXiv:2410.09417 [초록] — https://arxiv.org/abs/2410.09417

### Inferences
- SDF/암시적 표현이라도 CAD 에 넘기려면 등위면 추출 → 표면 맞춤이 필요하다. 현재 voxel 파이프라인과 비교해 CAD 측 이점이 사실상 없다.
- 8 GB GPU 에서 3D 0.3–0.5 M DOF + 15 하중케이스 + MMA 를 신경망 재파라미터화로 돌리면 반복수·시간이 늘어날 가능성이 높다(Sanu 2025). 주조 제약을 신경망 출력에 거는 방법도 표준화되어 있지 않다.

### Gaps
- 2024–2026 에 neural implicit TO 를 3D 산업 부품(다중 하중·제조 제약)에 적용해 B-rep/STEP 으로 직접 출력한 사례는 찾지 못했다.

## Q6. 너클 적용성 종합 — (i) 비설계 인터페이스 (ii) 15 강성 제약·다중 하중 (iii) 드로우 방향·최소두께 (iv) 매끈한 B-rep 직출 — 및 순위

### Takeaway
단기(수 주) 1순위: 기존 heightfield 최적화를 "스플라인 heightfield"로 바꾼다. 상·하면은 B-spline 면, 외곽선은 닫힌 B-spline 곡선으로 두고 OCC 로 STEP 을 직접 출력한다. 마무리는 FreeCAD 파라메트릭 미세조정이다. 주조성이 표현에 내장되어 있고 기존 코드·기울기를 대부분 재사용한다. 중기 1순위: body-fitted 레벨셋(mmg3d `-ls` + Null-space optimizer, FE = CalculiX)을 SIMP/heightfield 결과로 초기화한다. FE 불일치를 없애고 위상 자유도가 크지만, 드로우·두께 제약을 직접 구현해야 하고 출력이 B-rep 은 아니다. MMC/GP·IGA-TO·neural TO 는 관찰 대상이다. 같은 "드로우 축 방향 재료 구간 하나" 표현이 2026-10 CAST 논문에서도 채택되어, 사용자의 heightfield 접근이 타당하다는 외부 근거가 된다.

### Cited Findings
- CAST (Kim, Kwon, Kang, 2026-10) "Cast-Admissible Generative Design and Shape Optimization with Paired Depth Images", arXiv:2610.26309 [초록] — https://arxiv.org/abs/2610.26309
  - "Each valid depth pair defines one material interval along a selected mold-opening direction, so reconstructions exclude undercuts in that direction by construction"
  - FEA 기반 최적화기가 두 깊이 경계를 부피 벌점과 함께 정제. SimJEB 브래킷 211개로 학습했고, 생성 후보 200개 중 193개에서 compliance 감소(중앙값 36.8 %).
  - 코드 공개는 확인되지 않음.
- 상용 기준선: Autodesk Fusion 생성설계 casting 설정은 사출(ejection) 방향 X/Y/Z(복수 선택 가능), 최소 구배각, 최소두께로 구성된다. 최소두께는 목표일 뿐이며 "the casting outcomes may have areas smaller than the target minimum thickness to meet other constraints" — https://help.autodesk.com/cloudhelp/ENU/Fusion-GenerativeDesign/files/GD-CASTING-REF.htm [본문]. Altair OptiStruct 는 위상최적화용 "Draw Direction Constraints" 를 제공 — https://2025.help.altair.com/2025/hwsolvers/altair_help/topics/solvers/os/mfg_topology_draw_direction_constraints_r.htm [검색결과 제목만]
- 재구성(사후 CAD화) 계열 — CAD-native 의 대안으로 다른 연구 노트와 교차 참조용 [서지/초록]:
  - AMRTO (Ren et al. 2024, CMAME) — https://doi.org/10.1016/j.cma.2024.117673
  - lofting 기반 재구성 (Amroune et al. 2021, CAD) — https://doi.org/10.1016/j.cad.2021.103183
  - RMF 기반 편집 가능 CAD (Feng et al. 2025, JCDE) — https://doi.org/10.1093/jcde/qwaf091
  - sparse optimization 기반 (Wen et al. 2025) — https://doi.org/10.1016/j.advengsoft.2025.103977
  - Catmull–Clark 서브디비전 → "smooth, watertight, and CAD-compatible B-rep" (Wang & Ma 2026, CAGD) — https://doi.org/10.1016/j.cagd.2026.102557
  - 주조품 방향성 응고 보증(MAT 기반, Erber et al. 2022, CAD) — https://doi.org/10.1016/j.cad.2022.103394
- 근거가 되는 구성요소: 닫힌 B-spline 경계 + Boolean (Zhang W. 2017) — https://doi.org/10.1016/j.cma.2016.11.015 ; closed B-spline MMV (Gai 2020) — https://doi.org/10.1007/s00158-019-02398-1 ; 다중 compliance 제약 null-space 예제 (Dapogny & Feppon 2023 A.10.3) — https://doi.org/10.5802/crmath.498 ; compliance 형상미분 (Allaire et al. 2004) — https://doi.org/10.1016/j.jcp.2003.09.032 ; CAD 파라미터 design velocity (Agarwal 2018) — https://doi.org/10.1007/s00366-017-0534-x ; FreeCAD 1.0 TNP 완화 — https://wiki.freecad.org/Topological_naming_problem/en

### Inferences
(이 절의 평가·노력 추정은 위 출처를 바탕으로 한 연구자 판단이며, 실측이 아니다.)

| 접근 | (i) 비설계 인터페이스 | (ii) 15 제약·다중 하중 | (iii) 드로우·8 mm | (iv) 매끈한 B-rep 직출 | 위상 자유도 | 우리 스택 도입 노력 | 성숙도 |
|---|---|---|---|---|---|---|---|
| A. 스플라인 heightfield (B-spline 상/하면 + B-spline 외곽선, 기존 MMA·voxel FE 재사용 → 후기 CalculiX tet FE 전환) | 좋음 — 인터페이스 솔리드를 OCC Boolean 으로 합집합, 해당 열 고정 | 좋음 — 기존 weighted min-max + MMA 그대로 | 매우 좋음 — 표현에 내장, 8 mm 는 제어점 선형제약(충분조건) | 매우 좋음 — Geom_BSplineSurface → STEP | 낮음~중간(열당 구간 1개, 외곽선 변형으로 포켓 개폐 제한적) | 낮음 — 약 1–3 주(제어점 사상·OCC 출력·검증) | 자체 기술 + CAST(2026) 유사 |
| B. Body-fitted 레벨셋 (mmg3d `-ls` + mshdist + advect + null-space, FE = CalculiX 또는 FreeFEM) | 좋음 — 비설계 영역 속도 0 (mmg 참조 보존은 확인 필요) | 매우 좋음 — 임의 개수 부등식 제약, 7-하중 예제 존재 | 보통 — 정식화는 있으나(2016) 공개 코드 없음 → 직접 구현 | 보통 — 매끈한 삼각 표면, B-rep 은 표면 맞춤 필요 | 높음(구멍 생성은 위상미분 등 추가 필요) | 중~높음 — WSL + mmg/ISCD 빌드 + CalculiX 연동, 약 4–8 주 | 학계 성숙, 3D 산업 사례는 열유체 중심 |
| C. 파라메트릭 FreeCAD + CalculiX (FD 또는 design velocity, PyGeM 모핑) | 매우 좋음 — 피처 트리에서 동결 | 좋음 — 변수 수가 적어 MMA/SLSQP 로 충분 | 매우 좋음 — 구배·두께를 피처로 직접 | 최고 — 편집 가능한 피처 B-rep | 없음(파라미터화 한계) | 낮~중 — 약 2–4 주, 해석비용이 병목(N+1 × 약 14 GB 해석 순차) | 산업 성숙(상용), 오픈소스 조합은 자체 구성 |
| D. MMC/MMV/GP 3D (GPU voxel FE 재사용) | 보통 — 비설계 고체영역 지원(Du 2022) | 보통 — 확장 필요, 국소해 심함 | 나쁨 — 드로우 제약 미내장 | 보통 — 프리미티브 합집합, 필렛·구배 없음 | 중간 | 중간 — MATLAB → cupy 포팅 약 3–6 주 | 2D/교과서 수준, CAD 이전 근거 부족(Wein 2020) |
| E. IGA-TO / 트림 NURBS | 연구 중(2026 immersed 비설계) | 가능 | 미시연 | 2D 셸에서만 진정한 트림 B-rep | 중간 | 매우 높음(체적 파라미터화) | 3D 실부품 미시연 |
| F. Neural implicit TO | 가능 | 가능하나 느림 | 미표준 | 나쁨(marching cubes) | 높음 | 중간 | 연구 초기(Sanu 2025) |

- 추천 경로(단기): A 를 먼저 하고 C 로 마무리한다.
  1. heightfield 의 열별 bot/top 을 B-spline 제어점(예: 드로우 평면에 20×30 격자, 상·하 2장)으로 바꾸고, 외곽선을 닫힌 B-spline 으로 바꾼다. 감도는 기존 열 감도의 선형 사상이다.
  2. 8 mm 는 c_top − c_bot ≥ 8 (제어점별 선형 부등식)으로 건다. 드로우는 표현이 보장한다. 측벽 구배는 외곽선을 하면에서 오프셋하는 식으로 근사한다.
  3. OCC 로 상·하 B-spline 면을 외곽선으로 트림하고, 측벽 ruled 면과 인터페이스 솔리드를 합집합해 STEP 을 만든 뒤 CalculiX 로 검증한다. 수렴 막바지 몇 회는 이 tet-FE 로 직접 평가해 보정계수 루프를 줄인다.
  4. 결과 B-rep 을 FreeCAD 피처(포켓 깊이·필렛·리브 두께)로 재파라미터화해 C 로 미세조정한다.
- 추천 경로(중기): B 를 시험한다. 초기 레벨셋 = A 의 결과 또는 −31 % SIMP 결과(Ježek 2026 하이브리드 발상)로 둔다. 15 제약은 null-space optimizer 로 처리하고, compliance 형 제약이면 CalculiX 의 하중케이스별 경계 변형에너지만으로 기울기를 만든다. 드로우 방향은 "속도장 = 드로우 축 성분만 허용 + 열당 단일 구간 검사"로 먼저 근사한 뒤 Allaire–Jouve–Michailidis 정식화로 대체한다. 출력 STEP 은 Q6 재구성 계열(서브디비전/NURBS 맞춤)과 결합한다.
- 왜 A 가 B 보다 먼저인가: 이미 −10 % / 8 mm 해가 있고, 남은 병목은 voxel→STEP 재구성과 FE 불일치다. A 는 재구성을 없애고(직접 B-spline), FE 불일치도 마지막 단계의 tet 평가로 줄인다. B 는 추가 감량(위상 자유도)의 잠재력이 크지만, 주조 제약을 새로 구현해야 하고 Windows 툴체인 비용이 있다.
- 장기: E(IGA-TO)는 3D 트림 솔리드 TO 가 시연되면 재검토한다(2026-11 논문은 2D TO 만). D·F 는 주조 너클에는 비권장이다.

### Gaps
- A(스플라인 heightfield)를 주조 부품 다중 하중 강성 제약에 적용한 공개 선례는 CAST(생성형 + 깊이 이미지, 브래킷, 코드 미공개) 외에는 찾지 못했다. 효과(−10 % 를 넘을지)는 실험해 봐야 안다.
- B 의 0.5 M tet 규모 런타임, mmg `-ls` 의 다중 서브도메인 보존, Windows 빌드 가능성은 미확인이다.
- 상용 도구(Fusion, OptiStruct)의 casting 결과가 편집 가능한 B-rep(T-spline 등)으로 나오는지는 확인하지 못했다. Autodesk 블로그(https://www.autodesk.com/products/fusion-360/blog/?p=69914, 검색 요약 기반)는 "modifiable solid" 라고만 했고 T-spline 여부는 미확인이다.
- 표의 노력(주 단위) 추정은 근거 문헌이 없는 연구자 판단이다.

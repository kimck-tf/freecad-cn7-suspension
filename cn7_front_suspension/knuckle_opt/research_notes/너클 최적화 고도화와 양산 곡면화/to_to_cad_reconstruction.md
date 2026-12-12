# 위상최적화(TO) 결과 → 매끈한 양산형 형상(고품질 메시 / NURBS B-rep) 재구성: 방법·상용 워크플로·오픈소스 부품·후보 파이프라인

조사 기준일 2026-12-12. GitHub 메타데이터(라이선스·최종 push)는 같은 날 `gh api` 로 조회한 값이다. 출처를 직접 열어 확인한 것과 검색 스니펫 수준에서 멈춘 것은 각 항목에 구분해 적었다. 대상 형상: (a) free-SIMP 유기형(트러스형 팔과 개구부), (b) 주조성 제약형(빼기 방향 Y로 2.5 mm 기둥마다 재료 구간이 한 개 [bot(x,z), top(x,z)]인 형상. 즉 높이장 두 장과 평면 외곽선, 수직 포켓 벽으로 이루어지고 구배·필렛은 없다).

## 1. 리뷰와 분류 체계: TO 후처리는 어떤 갈래로 나뉘는가

### Takeaway
기준 리뷰는 Subedi·Verma·Suresh(2020, JCISE)다. 후처리 방법을 "대상 용도"와 "기반 전략" 두 축으로 분류하고, 하류 요구를 TO 제약으로 넣기보다 후처리를 분리하는 편이 견고하다고 본다. 2021~2026년에 나온 것은 종합 리뷰보다 각 논문 서론의 분류가 대부분이다. 그 분류는 대체로 (i) 메시 스무딩·암시 표면, (ii) 자유곡면 패치 피팅(역설계), (iii) 템플릿·불리언(구멍 템플릿 차감), (iv) 골격(곡선/표면) 기반 스윕·로프트, (v) 특징 기반 파라메트릭 재구성, (vi) 학습 기반의 여섯 갈래로 정리된다.

### Cited Findings
- Subedi, Verma, Suresh, "A Review of Methods for the Geometric Post-Processing of Topology Optimized Models", J. Comput. Inf. Sci. Eng., 2020, DOI 10.1115/1.4047429. 초록: TO 결과는 FE 메시에서 뽑은 "dense, poor quality, and lack feature/parametric control" 삼각형 모델이다. 하류 요구를 TO 제약으로 넣으면 설계공간이 좁아지고 "may even lead to TO failure"이므로 "Separation of post-processing from TO is more robust and flexible". 후처리 방법을 "based both on targeted applications and underlying strategies"로 분류한다. 인용 90회(OpenAlex) — [OpenAlex W3040226701](https://openalex.org/W3040226701) · [DOI](https://doi.org/10.1115/1.4047429)
- Amroune, Cuillière, François(CAD 145:103183, 2022)의 3분류: ① 여러 단면을 만들어 보간하는 lofting 계열(Marsan & Dutta, Tang & Chang, Hsu et al.), ② 초기 체적에서 미리 정한 구멍 템플릿을 불리언으로 빼는 계열(Lin & Chao, Lin & Chou, Larsen & Jensen 2009), ③ 자유곡면 패치로 경계를 복제하는 역설계 계열(Koguchi & Kikuchi: 등밀도 삼각형 → 특징(능선·모서리) 검출 → 사각 메시 → biquartic surface spline. Park et al.: k-means 곡률 분할 → B-spline 패치). ③에 대한 평가는 "CAD models generated with it are not easily editable"와 "the large number of free-form surfaces ... makes that subsequent FEA is generally complex and costly". ②의 약점은 "a large set of primitives is needed", "semi-automatic and only limited to predefined convex templates". 여기에 빔형(tubular) 결과를 곡선 골격으로 해석하는 계열(Nana et al. 2017, Cuillière et al. 2018, Kresslein et al. 2018)을 따로 다룬다 — [Amroune et al. 2022 OA 원고](https://depot-e.uqtr.ca/id/eprint/10116/1/CUILLIERE_JC_31_POST.pdf) · [DOI](https://doi.org/10.1016/j.cad.2021.103183)
- Mayer, Denk, Wartzack(ICED23, 2023)의 골격 기반 재구성 정리: 곡선 골격(contraction·thinning) 방법은 "suited for beam-like structures"이지만 접합부 단면 결합이 어렵고 "non-beam-like structures are challenging"이다. 대안으로 표면 골격(Denk et al. 2021: 표면 골격 경계를 subdivision 제어격자로)과 MAT(medial axis transform)가 있다 — [Mayer et al. 2023, DOI 10.1017/pds.2023.302](https://doi.org/10.1017/pds.2023.302)
- 2021~2026 스무딩 전용 연구: Bacciaglia·Ceruti·Liverani(SMO 2021)는 정점 이동형 스무딩이 "high mesh shrinkage and loss of important geometry features like holes and surface planarity" 문제를 갖는다고 보고, Vollmer 스무딩을 개량해 동결할 특징(구멍·평면)을 자동 인식하는 알고리즘을 냈다 — [DOI 10.1007/s00158-021-03027-6](https://doi.org/10.1007/s00158-021-03027-6). Šotola et al.(IJAM 2024)은 Laplacian과 Taubin을 비교했다 — [DOI 10.1142/s1758825124500868](https://doi.org/10.1142/s1758825124500868). Li, Lee, Yao, Xie(AES 2022)는 미리 만든 lookup table로 스무딩한다(초록 미확보, 제목만 확인) — [DOI 10.1016/j.advengsoft.2022.103204](https://doi.org/10.1016/j.advengsoft.2022.103204)
- 2024~2025 자동 CAD 재구성: AMRTO(Ren et al., CMAME 2024, [DOI](https://doi.org/10.1016/j.cma.2024.117673)), Feng et al.(JCDE 2025, 빔형용 회전최소화 프레임 lofting, [DOI](https://doi.org/10.1093/jcde/qwaf091)), Wen·Zhai·Kang(AES 2025, "From density to CAD ... via sparse optimization", [DOI](https://doi.org/10.1016/j.advengsoft.2025.103977)). AMRTO와 Wen 2025는 초록을 확보하지 못해 방법 세부는 확인하지 못했다.
- 학습 기반 TO 해석: YOLOv8-TO(Rochefort-Beaudoin et al., EAAI 2024)는 이진 밀도장을 MMC(moving morphable components) 파라미터로 역변환하고, 골격화 대비 Dice가 평균 13.84% 개선됐다고 보고했다(2D MMC 부품 기반) — [DOI 10.1016/j.engappai.2024.109732](https://doi.org/10.1016/j.engappai.2024.109732)

### Inferences
- 우리 파이프라인(복셀 → 가우시안 → 부피보존 등위면 → MC → mmgs → 패싯 솔리드)은 분류상 (i) 스무딩 계열에서 멈춰 있다. "CAD 복원(사용자 면은 CAD 유지)"은 (iii)/(v)의 하이브리드다. 다음 단계는 (ii) 자유곡면 피팅(특히 quad 리메시 → subdivision → NURBS)이나, (b) 형상이라면 (v) 특징 기반(스케치·돌출·구배) 재구성이 된다.
- Amroune의 평가(자유곡면 패치가 많으면 편집이 어렵고 FEA가 비싸다)는 우리 문제와 정확히 맞는다. PrePoMax 메셔가 실패하는 원인은 수만 개의 평면 패싯 면이다. 패치 수가 수백~수천인 NURBS B-rep이면 이 문제가 완화될 가능성이 크다(검증 필요).

### Gaps
- Subedi 2020 본문(유료)의 세부 분류표(카테고리 이름, 장단점 표)는 직접 열람하지 못했고 초록만 확인했다.
- 2021~2026년에 "TO 후처리"만을 다룬 새 종합 리뷰는 OpenAlex 검색(제목/초록 키워드, 시맨틱)으로 찾지 못했다. 최근 논문들은 서론에서 Subedi 2020을 기준 리뷰로 인용한다(Mayer 2023 등).

## 2. 방법 계열별 핵심 논문과 유기형 TO 형상에 대한 적합성

### Takeaway
유기형(a)에서 G1/G2 NURBS로 가는 가장 성숙한 경로는 "특징 정렬 quad 리메시 → Catmull–Clark subdivision 제어망 피팅 → B-spline 패치 변환(특이점 주변은 G1)"이다. 상용 PolyNURBS·Fusion T-spline·Rhino SubD가 모두 이 계열이다. 골격 기반 lofting은 빔형에만 맞고, 접합부는 G0에 머무는 경우가 많다. 학습 기반 B-rep 복원(Point2CAD, ComplexGen, NVD-Net)은 기계 CAD 데이터셋(ABC)에서 학습·평가돼 유기형 TO에는 분포 밖이다. 스무딩 쪽에서는 SDF+RBF 부피보존 추출(Ježek 2025)과 RBF 레벨셋 추출 + 형상최적화(Swierstra 2020)가 우리의 부피 수축 문제를 직접 다룬다.

### Cited Findings
**(1) 스무딩·페어링**
- Taubin(SIGGRAPH 1995) λ|μ 필터는 수축을 억제하는 신호처리형 스무딩이다 — [DOI 10.1145/218380.218473](https://doi.org/10.1145/218380.218473). Desbrun et al.(SIGGRAPH 1999)은 암시적 시간적분 확산과 곡률 흐름을 사용한다 — [DOI 10.1145/311535.311576](https://doi.org/10.1145/311535.311576). Botsch & Kobbelt(SIGGRAPH 2004)는 thin-plate·bi-Laplacian 계열 자유형 변형 프레임워크다(OpenAlex 매칭 "uncertain") — [DOI 10.1145/1186562.1015772](https://doi.org/10.1145/1186562.1015772)
- Amroune et al.: TO 원시 경계 삼각망에 문헌의 스무딩 기법을 시험한 결과 "none of these techniques can be used, as is, to efficiently process the very noisy rough shapes provided by TO". 수축을 막는 Taubin과 매끈함을 주는 Laplacian을 조합해 목표 부피분율 3%에 대해 3.2%를 얻었다 — [Amroune 2022 OA](https://depot-e.uqtr.ca/id/eprint/10116/1/CUILLIERE_JC_31_POST.pdf)
- Tosca Structure.smooth(상용 참고): 등위값을 올리면 표면이 안쪽으로 들어가 부피가 준다. 얇은 구조에서는 0.7을 넘기지 말라고 권하고, 스무딩 사이클은 5~10회면 충분하며 너무 많으면 작은 부재가 가늘어지거나 수축한다 — [Abaqus 2024 Tosca 문서](https://docs.software.vt.edu/abaqusv2024/English/TsoUserMap/tso-c-usr-validation-smooth-resTopo.htm), [Isosurface and smoothing parameters](https://docs.software.vt.edu/abaqusv2025/English/TsoUserMap/tso-c-usr-validation-smooth-isoPar.htm) (검색 요약 기반)
- OptiStruct OSSmooth: 밀도에서 등밀도 표면을 만들고 Laplacian 스무딩을 하는데, 이 스무딩은 위상은 유지하지만 밀도분포에서 벗어날 수 있으므로 출력되는 최대·평균 스무딩 오차를 확인하라고 한다 — [Altair OSSmooth 문서](https://help.altair.com/hwsolvers/os/topics/solvers/os/ossmooth_design_interpretation_r.htm) (검색 요약 기반)

**(2) 더 나은 등위면 추출(필터 밀도·서브복셀 레벨셋·SDF)**
- Ježek et al.(AES 2025): 밀도 등고선의 SDF를 만든 뒤 RBF로 형상을 정제하는 2단계 방법. 기존 후처리가 "smooth boundaries, preserve volume fraction, and maintain topological features"를 동시에 만족하지 못한다는 문제를 다루고, 경계가 연속 전이되므로 최대 등가응력이 줄 수 있으며 암시 표현을 그대로 제조 포맷으로 내보낸다고 주장한다 — [DOI 10.1016/j.advengsoft.2025.104071](https://doi.org/10.1016/j.advengsoft.2025.104071) (OA)
- Swierstra, Gupta, Langelaar(2020): RBF 레벨셋으로 형상을 추출한 뒤 Finite Cell Method로 경계 근처를 국부 세분해 형상최적화하는 완전자동 절차로, 스무딩 때문에 잃은 최적성을 되찾는다 — [arXiv 2004.05448](https://arxiv.org/abs/2004.05448)
- Dual contouring(Ju et al., TOG 2002)은 Hermite 데이터(법선)로 날카로운 특징을 보존하는 등위면 추출이다 — [DOI 10.1145/566654.566586](https://doi.org/10.1145/566654.566586)

**(3) 골격 기반 스윕·로프트**
- Amroune et al. 2022: 곡선 골격 → 경계 삼각망과 교차시켜 닫힌 단면 계산 → 닫힌 cubic B-spline(예: 제어점 13개)으로 보간 → lofting으로 가지 표면 생성 → 접합부 구멍을 B-spline filling surface로 막음 → sewing → 솔리드. 커널은 OpenCascade, TO는 Code_Aster SIMP. 설계 부피 차이는 2% 이하(브리지만 6%). 한계로 "limited to beam-like TO result"이며 "only G0 continuity is ensured across connections between branches and junctions surfaces"를 들었다 — [Amroune 2022 OA](https://depot-e.uqtr.ca/id/eprint/10116/1/CUILLIERE_JC_31_POST.pdf)
- Feng et al.(JCDE 2025): 빔형 대상. 회전최소화 프레임(RMF)으로 비틀림을 최소화한 lofting 표면과 다중 자유형 단면을 만들고, 비설계 영역과 불리언 합집합해 편집 가능한 닫힌 CAD를 만든다 — [DOI 10.1093/jcde/qwaf091](https://doi.org/10.1093/jcde/qwaf091)
- Yin, Xiao, Cirak(CMAME 2020): 위상보존 skeletonization → 가중 그래프 → 공간 프레임 → 부재 단면·배치를 재최적화 → 원통·구 프리미티브의 CSG로 trimmed NURBS B-rep을 만든다. "fully automated and topologically accurate" — [arXiv 1906.07631](https://arxiv.org/abs/1906.07631) · [DOI](https://doi.org/10.1016/j.cma.2020.113102)
- Cuillière, François, Nana(CAD&A 2018), Nana et al.(Comput. Struct. 2017): 빔 재구성은 원형 단면만 지원하고, 골격의 중심성·위상 보존이 불만족스럽다는 점이 지적됐다(Amroune의 평가) — [DOI 10.1080/16864360.2017.1353726](https://doi.org/10.1080/16864360.2017.1353726), [DOI 10.1016/j.compstruc.2017.04.018](https://doi.org/10.1016/j.compstruc.2017.04.018)
- Larsen & Jensen(CAD&A 2009): 2D 파라메트릭 구멍 형상을 lofting해 설계공간에서 불리언으로 뺀다 — [DOI 10.3722/cadaps.2009.407-418](https://doi.org/10.3722/cadaps.2009.407-418). Hsu & Hsu(Comput. Struct. 2005): 단면 보간 계열 — [DOI 10.1016/j.compstruc.2004.09.005](https://doi.org/10.1016/j.compstruc.2004.09.005)

**(4) 표면 골격·MAT·특징 기반**
- Denk, Rother, Paetzold(ICED 2021): 체적격자에서 거리변환을 이용해 표면 골격을 만들고, 이를 subdivision 제어격자로 자동 변환한다. 중립면형 파라메트릭 표현으로, 제어격자나 국부 두께를 바꿔 수정할 수 있다 — [DOI 10.1017/pds.2021.538](https://doi.org/10.1017/pds.2021.538)
- Mayer(DFX 2022): 비빔형(non-beam-like) TO 결과의 표면 골격을 해석적 면 또는 다각형 면으로 분해해 B-rep으로 재구성하는 두 접근 — [DOI 10.35199/dfx2022.21](https://doi.org/10.35199/dfx2022.21)
- Mayer, Denk, Wartzack(2023): Voronoi 기반 MAT 표면 골격을 Blender에서 "manually revised into a quadrangular skeleton"하고, MAT 반경으로 양방향 두께를 준 quad 체적 메시를 CAD로 옮긴다. 이때 "automatically converted to T-Spline faces first and then to parametric faces"이며, 비설계 영역은 원래 CAD를 그대로 붙인다 — [DOI 10.1017/pds.2023.302](https://doi.org/10.1017/pds.2023.302)
- Stangl & Wartzack(ICED 2015) 특징 기반 해석·재구성 — [OpenAlex W2507285849](https://openalex.org/W2507285849). Shannon et al.(SMO 2023)은 MMC 결과를 템플릿 특징의 불리언 합으로 만든 특징 기반 CAD로 변환하고 상용 CAD와 연동했다 — [DOI 10.1007/s00158-023-03650-5](https://doi.org/10.1007/s00158-023-03650-5)

**(5) B-spline/NURBS 표면 피팅(고전)**
- Eck & Hoppe(SIGGRAPH 1996): 임의 위상의 점군에서 B-spline 패치 네트워크와 매개화를 자동으로 만들고, surface spline 구성으로 "maintaining tangent plane continuity"(G1)를 확보하며, 허용오차를 만족할 때까지 적응 세분한다 — [DOI 10.1145/237170.237271](https://doi.org/10.1145/237170.237271)
- Krishnamurthy & Levoy(SIGGRAPH 1996): 패치 경계를 "interactively painting"으로 지정하고, spring grid로 재샘플링한 뒤 tensor-product B-spline과 변위맵으로 피팅한다(자동화 아님) — [DOI 10.1145/237170.237270](https://doi.org/10.1145/237170.237270)
- Ma & Kruth(CAD 1995): 무작위 측정점의 매개화와 최소제곱 B-spline 피팅 — [DOI 10.1016/0010-4485(94)00018-9](https://doi.org/10.1016/0010-4485(94)00018-9)
- Bertolino et al.(2019, HAL): TO 결과 삼각망을 tessellation mapping(분할·매개화)한 뒤 표면 피팅하는 반자동 절차 — [hdl 10985/16996](http://hdl.handle.net/10985/16996). Costa, Montemurro, Pailhès(2019)는 아예 TO를 NURBS hyper-surface로 정식화해 결과가 CAD와 호환되게 했다 — [DOI 10.1080/15376494.2019.1582826](https://doi.org/10.1080/15376494.2019.1582826)

**(6) Quad 리메시 → subdivision → NURBS**
- 서베이: Bommes et al., "Quad-Mesh Generation and Processing: A Survey", CGF 2013 — [DOI 10.1111/cgf.12014](https://doi.org/10.1111/cgf.12014). Campen, "Partitioning Surfaces Into Quadrilateral Patches: A Survey", CGF 2017 — [DOI 10.1111/cgf.13153](https://doi.org/10.1111/cgf.13153)
- QuadWild(Pietroni et al., TOG 2021): 능선(crease) 같은 특징선을 "by construction" 패치 경계로 재현하는 순수 quad 리메싱으로, "an ideal candidate for CAD models"라고 한다. Thingi10K 전체에서 실패율이 0.5% 미만이다 — [DOI 10.1145/3450626.3459941](https://doi.org/10.1145/3450626.3459941)
- Bi-MDF(Heistermann, Warnett, Bommes, TOG 2023): T-mesh 양자화 문제. QuadWild 대비 정확해 솔버가 런타임 0.49%(17.06 s 대 3491 s)로 에너지 11%가 낮고, 근사해는 0.09%(3.19 s)에 에너지가 24% 높다 — [DOI 10.1145/3592437](https://doi.org/10.1145/3592437)
- Instant Meshes(Jakob et al., TOG 2015): 국소 스무딩 연산자로 등방 tri/quad-dominant 메시를 만들고 날카로운 특징에 정렬·스냅하며, 수십만 면을 1초 미만에 처리한다 — [DOI 10.1145/2816795.2818078](https://doi.org/10.1145/2816795.2818078). QuadriFlow(Huang et al., CGF 2018): 특이점 수가 Instant Meshes의 약 1/4이고, 모델당 10초 미만이다 — [DOI 10.1111/cgf.13498](https://doi.org/10.1111/cgf.13498). QEx(Ebke et al., TOG 2013): 매개화에서 견고하게 quad 메시를 추출한다 — [DOI 10.1145/2508363.2508372](https://doi.org/10.1145/2508363.2508372)
- Marinov & Kobbelt(Graph. Models 2005): 산포 데이터를 subdivision surface로 근사하는 최적화 방법 — [DOI 10.1016/j.gmod.2005.01.003](https://doi.org/10.1016/j.gmod.2005.01.003). Marinov, Amagliani, Charrot(Autodesk UK, C&G 2019), "Boundary conforming mesh to T-NURCC surface conversion" — [DOI 10.1016/j.cag.2019.05.012](https://doi.org/10.1016/j.cag.2019.05.012) (초록 미확보, 제목·소속만 확인)
- Loop & Schaefer(TOG 2008, ACC): quad면마다 geometry patch 하나와 tangent patch 한 쌍을 만든다. geometry patch는 "smooth everywhere except along patch edges containing an extraordinary vertex where the patches are C0"이고, tangent patch는 셰이딩용 연속 법선장일 뿐이다(GPU 렌더링 프록시) — [DOI 10.1145/1330511.1330519](https://doi.org/10.1145/1330511.1330519)
- Peters(SIGGRAPH 2000, PCCM): 세분된 Catmull–Clark 메시에서 "large, smoothly joining bicubic Nurbs patches"를 만든다. 패치 하나가 가장 거친 quad facet 하나에 대응하고, 패치들은 "parametrically C2" 결합하되 특이점 근방에서는 "at least with tangent continuity" — [DOI 10.1145/344779.344908](https://doi.org/10.1145/344779.344908)
- Alsayed Ahmad, Hojjat(BMW), Bletzinger(2023): 폴리큐브 매개화와 subdivision surface로 수밀(watertight) 표면 메시를 CAD로 재구성한다(초록 미확보) — [DOI 10.1007/978-3-031-33758-1_10](https://doi.org/10.1007/978-3-031-33758-1_10)

**(7) 학습 기반 B-rep 복원**
- Point2CAD(Liu et al., CVPR 2024): 분할된 점군에서 해석적 프리미티브와 자유곡면용 implicit neural representation을 섞어 구조화된 CAD를 만들고, ABC 벤치마크에서 SOTA를 보고했다 — [DOI 10.1109/cvpr52733.2024.00361](https://doi.org/10.1109/cvpr52733.2024.00361)
- ComplexGen(Guo et al., TOG 2022): 정점·모서리·패치를 chain complex로 검출하고 전역 최적화로 구조적 타당성을 확보한다. "large scale CAD datasets"로 시험했다 — [DOI 10.1145/3528223.3530078](https://doi.org/10.1145/3528223.3530078)
- NVD-Net / Split-and-Fit(Liu et al., TOG 2024): 점군 또는 거리장에서 B-rep 프리미티브의 Voronoi 분할을 예측해 split한 뒤 fit한다 — [DOI 10.1145/3658155](https://doi.org/10.1145/3658155)
- ParSeNet(Sharma et al., ECCV 2020): 점군용 파라메트릭 표면 피팅 네트워크(초록 미확보, 제목만 확인) — [DOI 10.1007/978-3-030-58571-6_16](https://doi.org/10.1007/978-3-030-58571-6_16)
- 2026년 동향: BRepFacetGen(arXiv 2612.03899, 2026-12)은 생성형 면 분할로 B-rep을 역설계한다 — [arXiv](https://arxiv.org/abs/2612.03899). Topology-Constrained NeuroB-Rep(IEEE Access 2026)은 학습 기반 파이프라인이 "inter-surface contacts, G1 continuity, and self-intersection avoidance"를 거의 강제하지 못한다는 문제를 다룬다 — [DOI 10.1109/access.2026.3719250](https://doi.org/10.1109/access.2026.3719250)

**(8) 암시(SDF) 모델링과 매끈한 블렌드**
- nTop은 암시 바디를 허용오차 안의 CAD 바디로 바꾸는 "CAD Body from Implicit Body"(Beta) 블록을 제공한다. 허용오차가 클수록 면 수가 줄고, 중간 복잡도용이다 — [nTop 블록 문서](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/beta/utilities/cad-body-from-implicit-body) (검색 요약 기반)
- libfive: 암시 함수 기반 솔리드 모델링 라이브러리로, 라이브러리와 Python 바인딩은 MPL-2.0, Studio는 GPL-2.0+이고 macOS·Linux·Windows를 지원한다 — [libfive README](https://github.com/libfive/libfive)

### Inferences
- (a) 형상의 너클은 팔(빔형) + 허브 보스(덩어리형) + 브레이크 캘리퍼·스트럿 마운트(가공면)가 섞여 있다. 곡선 골격 lofting(Amroune, Feng, Yin)만으로는 덩어리 부위를 다루지 못하고, 표면 골격(Denk, Mayer)은 수작업 quad 보정이 필요했다. 따라서 (a)에는 quad 리메시 → subdivision → NURBS 계열이 가장 범용적이다.
- Loop–Schaefer ACC는 특이점 주변이 C0인 렌더링 프록시라 CAD(G1) 용도에는 맞지 않는다. CAD용으로는 Peters PCCM처럼 특이점 근방 G1을 보장하는 구성이나 상용 ToNURBS(G1 이상)를 써야 한다.
- 학습 기반 방법은 ABC 같은 기계부품(평면·원통 위주) 데이터에서 학습·평가됐으므로 유기형 TO 결과에 그대로 적용하기 어렵다. 오히려 (b) 형상의 가공면·포켓 벽 같은 해석적 면 분할(segmentation) 보조에는 쓸 만할 수 있다(미검증).
- Ježek 2025(SDF+RBF, 부피보존)와 Swierstra 2020(RBF 레벨셋 + 형상최적화)은 "가우시안 + 부피보존 iso"의 대안 또는 개선으로 직접 시험해 볼 만하다. 사내 관찰(레벨셋 스무딩이 부피 3~7% 수축, Taubin이 셀 규모 구멍을 메우고 설계공간 밖으로 부풂)은 Bacciaglia 2021과 Tosca 문서의 경고와 같은 종류의 현상이다.

### Gaps
- AMRTO(2024)와 Wen et al.(2025)의 방법 세부는 초록을 얻지 못해 확인하지 못했다(SSRN 403).
- Marinov et al. 2019(Autodesk)이 Fusion의 mesh → T-spline 변환의 실제 기반 기술인지는 확인하지 못했다(저자 소속에서 나온 추정).
- 유기형 TO 결과에 학습 기반 B-rep 복원을 적용·평가한 연구는 찾지 못했다.

## 3. 상용 워크플로: 무엇을 출력하는가(G1/G2? 패치 수? 편집성?)

### Takeaway
상용 도구는 거의 모두 "스무딩된 삼각망 → quad 제어망(cage) → subdivision/T-spline/PolyNURBS → NURBS B-rep" 구조다. 문서로 확인된 연속성 등급은 nTop 중간복잡도 G1과 Rhino ToNURBS 특이점 G1(G2 옵션은 국부 요철 유발)뿐이고, G2 전역 보장을 명시한 문서는 찾지 못했다. 패치 수는 Inspire PolyNURBS 기본 2500면, nTop 저복잡도 "수백~수천 면" 수준이며, 결과는 "추가 편집이 필요"하다고 공급사 스스로 적고 있다.

### Cited Findings
- **Altair Inspire – Fit PolyNURBS**: 스무딩 후 적용을 권장한다("It is best to smooth the results before attempting to fit"). 파라미터는 PolyNURBS 면 수(기본 2500, "fewest number ... that still captures the geometry" 권장), Curvature(기본 50%), Shrinkwrap 크기, Auto Creasing(꺾임각 초과 모서리에 high sharpening), Intersect(원 설계공간으로 트림해 비설계 영역과 정렬), Symmetry다. 설계·비설계 공간을 함께 shrinkwrap해 피팅하며, "can be exported to most CAD systems" — [Altair Fit PolyNURBS 문서](https://help.altair.com/inspire/en_us/topics/inspire/structure/fit_polynurbs_c.htm). 튜토리얼은 run-ready 모델을 위해 후속 편집이 필요하다고 적는다 — [Generating CAD from Optimization Results](https://help.altair.com/inspire/en_us/topics/inspire/tutorials/tut_analyzingshape_c.htm) (검색 요약 기반)
- PolyNURBS 정의: 투명한 quad 전용 polymesh cage가 NURBS 표면을 둘러싼 형태이고, cage를 편집해 형상을 바꾼다 — [Altair Studio PolyNURBS](https://help.altair.com/studio/en_us/topics/studio/polynurbs/polynurbs_c.htm). Inspire의 Subdivision 옵션은 표시·속도용이며 해제하면 NURBS로 돌아간다 — [Inspire Subdivision Surface](https://help.altair.com/inspire/en_us/topics/shared/geometry/subdivision_surface_c.htm) (둘 다 검색 요약 기반). 연속성 등급(G1/G2)과 Parasolid/STEP 내보내기 형식은 문서에서 확인하지 못했다.
- **Altair OptiStruct – OSSmooth**: 반자동 design interpretation 도구로, FE 벌크 데이터·IGES 면·STL·Hyper3D로 출력한다(기본 출력이 STL 삼각형인지 IGES인지는 문서마다 다르게 적혀 있다) — [OSSmooth 문서](https://help.altair.com/hwsolvers/os/topics/solvers/os/ossmooth_design_interpretation_r.htm), [OSSmooth parameter file](https://help.altair.com/hwdesktop/hwx/topics/pre_processing/optimization/ossmooth_parameter_file.htm) (검색 요약 기반)
- **Abaqus/Tosca – Structure.smooth**: Abaqus/CAE Extract에서 .inp 또는 STL을 고르고, 설계 사이클과 등위값을 지정해 TOSCA_POST로 출력한다. STL은 "design draft"로 취급된다. 명령행 파라미터는 TASK=iso, ORIGINAL_SURFACE_SMOOTHING(off/shrink/full) — [Abaqus 2017 Extracting a smoothed mesh](https://abaqus-docs.mit.edu/2017/English/SIMACAECAERefMap/simacae-t-anaoptmansmoothbtn.htm), [Tosca smooth 명령](https://abaqus-docs.mit.edu/2017/English/TsoCmdMap/tso-r-cmd-smooth.htm) (검색 요약 기반). 출력은 삼각망이고 NURBS가 아니다.
- **Autodesk Fusion – Generative Design**: "Create design from outcome"은 3D 솔리드를 만들고 Form(T-Spline) 도구로 편집한다. 전형적 이력은 base feature 2개(preserve·obstacle) + T-Spline Form + Boundary Fill + Combine — [Fusion: Create designs from outcomes](https://help.autodesk.com/cloudhelp/ENU/Fusion-GenerativeDesign/files/GD-DESIGN-FROM-OUTCOME.htm), [포럼: base feature만 생기는 경우](https://forums.autodesk.com/t5/fusion-support/generative-design-export-not-able-to-create-history/m-p/10078037) (검색 요약 기반). "Mesh design from outcome"은 메시로 표면을 표현한다 — [Fusion mesh design 문서](https://help.autodesk.com/cloudhelp/ENU/Fusion-GenerativeDesign/files/GD-EXPLORE-MESH-DESIGN-FROM-OUTCOME.htm). Autodesk는 유기형 변환을 tri-mesh → quad-mesh → T-spline → B-rep의 "three conversions in one"으로 설명하고, mesh → B-rep/T-spline 변환의 메시 요소 한도를 약 10,000개로 안내한다 — [Autodesk blog: Converting a Mesh into a Solid Body](https://www.autodesk.com/products/fusion-360/blog/mesh-into-solid-body-conversion/), [Import and convert mesh bodies to T-splines](https://help.autodesk.com/cloudhelp/ENU/Fusion-Sculpt/files/GUID-F8CFD835-9035-41F6-A428-F9D13900FD96.htm) (검색 요약 기반. 1만 요소 한도는 원문 문장을 직접 확인하지 못함)
- **nTop**: 복잡도 3단계로 나눈다. Low(TO 결과·미충진 쉘 등)는 "a few hundred to a few thousand faces", Medium은 "50k or fewer faces"로 변환 가능하고, High는 수천~수백만 면이다. 저복잡도 경로는 "NURBS are nicely aligned with the body's features"로 면이 적고 편집이 쉽지만 "only works reliably on pretty simple models, such as those produced by topology optimization"이다. 중간복잡도 경로는 "not necessarily nicely arranged, but the output is G1, tangent continuous"이다. Quad 메시(OBJ)는 NX Realize Shape, CATIA Imagine & Shape, Creo Freestyle에서 subdivision cage로 읽힌다. NX·SolidWorks 등 Parasolid 기반 시스템은 삼각망을 "more-or-less the same as classical curvy b-reps"로 다룬다 — [nTop export workflows](https://docs.ntop.com/help-articles/knowledge-base/interop/how-to-export-geometry-overview-of-export-workflows)
- **Rhino 8 – QuadRemesh → SubD → ToNURBS**: 공식 문서는 QuadRemesh(NURBS·메시 → quad 메시 → SubD)를 "Reverse engineering" 경로로 소개하고, SubD를 "high-precision Catmull Clark subdivision surfaces"라 부른다 — [Rhino 8 SubD objects](https://docs.mcneel.com/rhino/8/help/en-us/seealso/sak_subd.htm), [QuadRemesh](https://rhino3d.com/features/quadremesh). ToNURBS의 Packed 옵션은 quad 면 격자를 큰 NURBS 면으로 합치고, unpacked는 SubD 면 하나당 NURBS 면 하나를 만든다. 특이점(star point)은 근사만 가능하다. Rhino 9 문서의 G1xx는 특이점에서 G1이고, G2 강제는 특이점 주변에 bulge·dent를 만든다(버전마다 옵션 이름이 G0/G1x/G2 또는 G1/G1x/G1xx/G2로 다름) — [Rhino 8 ToNURBS](https://docs.mcneel.com/rhino/8/help/en-us/commands/tonurbs.htm), [Rhino 9 ToNURBS](https://docs.mcneel.com/rhino/9/help/en-us/commands/tonurbs.htm), [McNeel 포럼: SubD to NURBS G0 continuity](https://discourse.mcneel.com/t/subd-to-nurbs-g0-continuity-problem/101540) (검색 요약 기반). 사용자 보고로는 QuadRemesh가 중요한 날카로운 모서리를 무디게 만들므로, 리메시 전에 경질 모서리를 검출해 crease를 지정하는 우회가 필요하다 — [McNeel 포럼](https://discourse.mcneel.com/t/why-do-stl-to-subd-workflows-lose-sharp-edges-or-fail-on-messy-meshes/223049). 패치 수에 대한 불만("one polygon becomes one NURBS surface")도 있다 — [포럼: What is ToNURBS's limit?](https://discourse.mcneel.com/t/what-is-tonurbss-limit/219422)
- **Geomagic Design X – Auto Surface**: 사용자가 미리 보고 노드를 옮길 수 있는 곡선망으로 패치 경계를 정하고, NURBS를 생성한다. 날카로운 모서리가 뭉개질 수 있어 Construct Patch Network → Fit Surface Patches의 유도 경로를 권한다 — [RangeVision 해설](https://rangevision.com/en/application/examples/helpful-articles/geomagic-design-x-reverse-engineering-of-organic-forms-3d-scan-processing/), [Design X 2014 사용자 가이드 PDF](https://www.engineering.pitt.edu/contentassets/52314f399aba40fa86709314a569641c/geomagicdesignx2014userguide.pdf) (검색 요약 기반. 연속성 등급은 공식 문서로 확인 못함)
- **Siemens NX**: TO 결과는 JT facet body로 나오고, convergent facet body로 변환하면 일반 CAD 바디와 함께 쓸 수 있다. 일반 CAD 바디로 다시 만들려면 NX Reverse Engineering 기능을 권장한다. NX Realize Shape의 "Cage from Facet Body"로 제어 cage를 만들 수 있으나 Average Size를 작게 하면 계산시간이 크게 늘어난다 — [Siemens KB000065759](https://support.sw.siemens.com/en-US/okba/KB000065759_EN_US/Reuse-the-results-of-a-Topology-optimization/index.html), [Siemens NX blog](https://blogs.sw.siemens.com/nx-design/topology-optimization-a-new-way-to-create-3d-designs) (검색 요약 기반)
- 학술 사례: Mayer et al. 2023은 quad 체적 메시를 상용 CAD에서 T-Spline 면으로 바꾼 뒤 파라메트릭 면으로 변환했다(CAD 시스템 이름은 발췌 범위에서 확인 못함) — [DOI 10.1017/pds.2023.302](https://doi.org/10.1017/pds.2023.302)

### Inferences
- 상용 경로들의 공통 결론: (1) 입력 메시 스무딩 품질이 cage 품질을 좌우한다. (2) 특이점(valence≠4)은 G1이 실질적 상한이고 G2는 국부 왜곡과 맞바꾼다. (3) 패치 수와 편차, 연속성은 서로 상충한다. 너클 주조형상 공구(목형·3D 프린트 사형)의 설계에는 G1 + 큰 필렛이면 실무상 충분할 가능성이 높다. A-class 수준의 G2는 외관 부품 요건이다.
- PrePoMax(내부 메셔는 OCC 기반으로 추정) 실패는 "삼각 패싯 B-rep"을 일반 B-rep처럼 다루지 못해서 생기는 것으로 보인다. nTop 문서가 Parasolid 계열만 메시를 B-rep처럼 다룬다고 쓴 점과 맞아떨어진다. 패치 수백~수천의 NURBS 바디라면 개선될 가능성이 크다(실험 필요).
- 비용을 감수할 수 있다면 Rhino 8(QuadRemesh + ToNURBS, 상용이지만 비교적 저가)이 오픈소스 파이프라인의 기준선(baseline) 겸 검증 도구로 가장 현실적이다.

### Gaps
- ANSA의 TO 결과 → 표면 재구성 기능은 조사하지 못했다.
- Inspire PolyNURBS, Fusion T-spline → B-rep, Design X Auto Surface 결과의 연속성 등급(G1/G2)과 대표 패치 수를 명시한 공식 문서는 찾지 못했다.
- Fusion의 약 1만 요소 한도, Inspire의 Parasolid/STEP 내보내기 등은 원문을 직접 열지 못한 검색 요약 수준이다.

## 4. 오픈소스 부품(실재·저장소·라이선스·언어·Windows·최근 활동)

### Takeaway
quad 리메시(QuadWild-BiMDF는 Windows 바이너리 제공, Instant Meshes, QuadriFlow), subdivision 평가(OpenSubdiv), B-spline 피팅·필링·구배·필렛·연속성 분석(OCCT. FreeCAD Python에서 바로 호출 가능), 곡면 품질 도구(CurvesWB: Zebra·반사선·구배해석·연속성 검사·Gordon·블렌드), 메시 처리(CGAL, libigl, PyMeshLab, mmg, geogram), 레벨셋(OpenVDB), 스플라인(splinepy, geomdl)이 모두 실재하고 활발히 유지된다. 공개 도구 중 "subdivision(SubD) → NURBS STEP" 변환기는 찾지 못했으므로 OpenSubdiv 패치 + OCC 조립으로 직접 만들어야 한다.

### Cited Findings
(최종 push와 라이선스는 2026-12-12 `gh api repos/...` 조회 결과. "NOASSERTION"은 GitHub가 라이선스를 자동 판별하지 못한 경우다.)
- **QuadWild-BiMDF**: [github.com/cgg-bern/quadwild-bimdf](https://github.com/cgg-bern/quadwild-bimdf). GPL-3.0, C/C++, push 2026-08-03. README에 따르면 "pre-built binaries ... for Linux, Windows and MacOS"를 제공하고 Bi-MDF 양자화 시연이 목적이다. 원본 QuadWild: [github.com/nicopietroni/quadwild](https://github.com/nicopietroni/quadwild), GPL-3.0, push 2022-09
- **Instant Meshes**: [github.com/wjakob/instant-meshes](https://github.com/wjakob/instant-meshes). 라이선스 NOASSERTION, C++, push 2022-01. README에 Windows 64-bit 사전컴파일 바이너리가 있다.
- **QuadriFlow**: [github.com/hjwdzh/QuadriFlow](https://github.com/hjwdzh/QuadriFlow). README는 MIT(의존성 Boost/Lemon 등은 별도, `BUILD_FREE_LICENSE`로 MPL2 대체 가능), C++, CMake로 Windows 빌드 지원, push 2019-12(사실상 정지).
- **libQEx**: [github.com/hcebke/libQEx](https://github.com/hcebke/libQEx). GPL-3.0(상업 라이선스 협의 가능), C++, push 2026-05.
- **OpenSubdiv**: [github.com/PixarAnimationStudios/OpenSubdiv](https://github.com/PixarAnimationStudios/OpenSubdiv). 라이선스 NOASSERTION, C++(코어는 표준 라이브러리 외 의존성 없음), Visual Studio 빌드 지원, push 2026-10-26. Far::PatchTable에서 REGULAR는 "Bi-cubic B-spline patches"(제어점 16개)이고, 불규칙 면은 한 단계 더 세분해 quad화하며, 특이점 근방은 GREGORY_BASIS("Bi-cubic quadrilateral Gregory patches") 등으로 표현한다. Limit stencil로 극한면의 점과 접벡터를 평가한다 — [OpenSubdiv Far overview](https://opensubdiv.org/docs/far_overview.html)
- **OCCT(Open CASCADE Technology)**: [github.com/Open-Cascade-SAS/OCCT](https://github.com/Open-Cascade-SAS/OCCT). LGPL-2.1, C++, push 2026-12-10. 저장소 검색으로 다음 클래스가 있음을 확인했다: `GeomAPI_PointsToBSplineSurface`, `BRepOffsetAPI_MakeFilling`(N면 필링), `BRepFill_Filling`, `BRepOffsetAPI_DraftAngle`, `BRepCheck_Analyzer`, `LocalAnalysis_SurfaceContinuity`, `GeomConvert_ApproxSurface`. `GeomAPI_PointsToBSplineSurface`는 근사(DegMin=3, DegMax=8, Continuity 기본 GeomAbs_C2, Tol3D 기본 1e-3, 매개화 ChordLength/Centripetal/IsoParametric), 변분 스무딩(Weight1·길이 + Weight2·곡률 + Weight3·비틀림 최소화), 그리고 **정규격자 높이장** `Init(ZPoints, X0, dX, Y0, dY, ...)`(P(i,j) = (X0+(i-1)dX, Y0+(j-1)dY, Z(i,j)), 결과 S(U,V) = (U, V, Z(U,V)))을 지원한다 — [OCCT 레퍼런스](https://occt3d.com/dev/doc/refman/html/class_geom_a_p_i___points_to_b_spline_surface.html)
- **FreeCAD 1.1 Python 노출**: `Part.BSplineSurface.approximate()`는 키워드 `Points, DegMin, DegMax, Continuity, Tolerance, X0, dX, Y0, dY, ParamType, LengthWeight, CurvatureWeight, TorsionWeight`를 받는다. 즉 위 OCC 높이장·변분 근사를 FreeCAD에서 바로 쓸 수 있다 — [FreeCAD BSplineSurfacePyImp.cpp](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/Part/App/BSplineSurfacePyImp.cpp). FreeCAD 저장소: LGPL-2.1, push 2026-12-12 — [github.com/FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD)
- **FreeCAD Reverse Engineering 워크벤치**(소스의 명령 목록으로 확인): Approximate B-Spline Curve/Surface, Plane/Cylinder/Sphere/Polynomial Surface 근사, Mesh Segmentation(면 유형 기반), Manual Segmentation, Segments From Components, Wire From Mesh Boundary, Poisson 표면재구성, Structured Point Clouds 삼각화. App 모듈에 BSplineFitting·RegionGrowing·SampleConsensus 등이 있다 — [ReverseEngineering/Gui/Command.cpp](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/ReverseEngineering/Gui/Command.cpp). (FreeCAD 위키는 봇 차단으로 열지 못함)
- **Curves 워크벤치(tomate44/CurvesWB)**: [github.com/tomate44/CurvesWB](https://github.com/tomate44/CurvesWB). LGPL-2.1+, Python, push 2026-12-02, FreeCAD 애드온(Windows 경로 안내 있음). 저장소 모듈로 `ZebraTool`, `ReflectLinesFP`(반사선), `DraftAnalysisFP`(구배 해석), `continuity_check`, `ParametricComb`(곡률 빗), `gordon`/`gordonFP`(Gordon 곡면), `blendSurface`/`blendSolids`, `PlateSurface`, `curves_to_surface`, `approximate`, `nurbs_surface_match`, `TrimFace`, `SurfaceAnalysisFP`를 확인했다 — [CurvesWB 트리](https://github.com/tomate44/CurvesWB/tree/main/freecad/Curves)
- **CGAL**: [github.com/CGAL/cgal](https://github.com/CGAL/cgal). 라이선스 NOASSERTION, C++, push 2026-12-11. Polygon Mesh Processing 패키지에 `approximate_Hausdorff_distance()`, `bounded_error_Hausdorff_distance()`(사용자 오차한계 내 추정), `does_self_intersect()`, `self_intersections()`가 있다. 리메싱·스무딩은 별도 패키지로 옮겨졌고 홀 채움은 Polygon Mesh Repair에 있다 — [CGAL PMP 문서](https://doc.cgal.org/latest/Polygon_mesh_processing/index.html)
- **libigl**: [github.com/libigl/libigl](https://github.com/libigl/libigl). GitHub 판정 GPL-3.0, C++(헤더 전용 + Python 바인딩), push 2026-12-04.
- **PyMeshLab / MeshLab**: [github.com/cnr-isti-vclab/PyMeshLab](https://github.com/cnr-isti-vclab/PyMeshLab) GPL-3.0, push 2026-02-03. [MeshLab](https://github.com/cnr-isti-vclab/meshlab) push 2026-11-02.
- **OpenVDB**: [github.com/AcademySoftwareFoundation/openvdb](https://github.com/AcademySoftwareFoundation/openvdb). Apache-2.0, C++, push 2026-12-08.
- **geogram / Graphite**: [github.com/BrunoLevy/geogram](https://github.com/BrunoLevy/geogram). README 배지 BSD-3-Clause, C++, Python 바인딩(pyGeogram), push 2026-12-06. [GraphiteThree](https://github.com/BrunoLevy/GraphiteThree) push 2026-12-09.
- **mmg**: [github.com/MmgTools/mmg](https://github.com/MmgTools/mmg). README에 LGPL, C, push 2026-11-05.
- **splinepy / gustaf**: 저장소가 tataratat에서 isosuite로 옮겨졌다. [github.com/isosuite/splinepy](https://github.com/isosuite/splinepy)(라이선스 NOASSERTION, Python ≥3.10, Windows 휠 `pip install splinepy`, push 2026-12-06). [github.com/isosuite/gustaf](https://github.com/isosuite/gustaf)(push 2025-11-17).
- **NURBS-Python(geomdl)**: [github.com/orbingol/NURBS-Python](https://github.com/orbingol/NURBS-Python). MIT, Python, push 2026-11-15.
- **libfive**: [github.com/libfive/libfive](https://github.com/libfive/libfive). 라이브러리 MPL-2.0 / Studio GPL, Windows 지원, push 2026-10-16.
- **학습 기반 코드**: Point2CAD [github.com/prs-eth/point2cad](https://github.com/prs-eth/point2cad)(Apache-2.0, push 2024-09). ComplexGen [github.com/guohaoxiang/ComplexGen](https://github.com/guohaoxiang/ComplexGen)(MIT, push 2026-01). ParSeNet [github.com/Hippogriff/parsenet-codebase](https://github.com/Hippogriff/parsenet-codebase)(라이선스 없음, push 2020-09). NVD-Net [github.com/yilinliu77/NVDNet](https://github.com/yilinliu77/NVDNet)(GPL-3.0, push 2024-08).
- "subdivision NURBS STEP"·"topology optimization CAD reconstruction" GitHub 저장소 검색(`gh search repos`)은 결과가 0건이었다.

### Inferences
- 우리 환경(FreeCAD 1.1 OCC + Python numpy/scipy + gmsh + mmg)에서 새로 들여야 할 핵심 부품은 (1) quad 리메셔(QuadWild-BiMDF Windows 바이너리), (2) Catmull–Clark 극한면 평가·피팅(OpenSubdiv. 직접 구현하거나 Python에서 극한 stencil을 쓰는 간이 구현), (3) 곡면 품질 검사(CurvesWB)다. 나머지 B-spline 근사·필링·구배·필렛·검사는 FreeCAD 안에 이미 있다.
- GPL 도구(QuadWild, libigl 일부, PyMeshLab, libQEx)는 내부 사용에는 문제가 없지만, 결과 파이프라인을 배포할 계획이 있다면 라이선스 경계를 검토해야 한다.
- OpenSubdiv의 REGULAR 패치는 그 자체로 bicubic B-spline이라 OCC `Geom_BSplineSurface`(차수 3, 제어점 4×4)로 손실 없이 옮길 수 있다. 특이점 주변 Gregory 패치는 표준 NURBS가 아니므로 근사(예: `GeomAPI_PointsToBSplineSurface`로 재피팅, 또는 Peters PCCM 방식 G1 구성)가 필요하다.

### Gaps
- Instant Meshes, OpenSubdiv, CGAL, splinepy의 정확한 라이선스 문구는 GitHub 자동판정이 NOASSERTION이라 이번에 확인하지 못했다. 통상 OpenSubdiv는 "Modified Apache 2.0", CGAL은 GPL/LGPL 이중이라고 알려져 있으나 미검증이다.
- CGAL의 `fair()`(bi-Laplacian 페어링), `smooth_shape()`, `angle_and_area_smoothing()`의 현재 위치와 시그니처는 이번에 연 문서 페이지에 없어 확인하지 못했다.
- Blender의 QuadriFlow 리메셔 내장 여부도 이번에 확인하지 않았다.
- OCC `BRepOffsetAPI_DraftAngle`이 B-spline 벽면에서도 안정적으로 동작하는지는 문서·사례를 찾지 못했다.

## 5. "양산 품질"의 기준과 프로그램적 검사 방법

### Takeaway
실무 판정 항목은 (1) 유효·수밀 B-rep(BRepCheck), (2) 면 사이 연속성 G0/G1/G2(국소 해석 + 제브라·반사선 시각 검사), (3) 원본 대비 편차(대칭 Hausdorff, 예: ≤0.1~0.3 mm 목표), (4) 면·패치 수, (5) 구배각 분포(빼기 방향 대비), (6) 최소 필렛 반경·최소 두께, (7) STEP 스키마(AP214/AP242)다. OCC·FreeCAD·CurvesWB·CGAL로 모두 자동화할 수 있다.

### Cited Findings
- 연속성 등급의 문서상 실제 값: nTop 중간복잡도 출력은 "G1, tangent continuous" — [nTop export workflows](https://docs.ntop.com/help-articles/knowledge-base/interop/how-to-export-geometry-overview-of-export-workflows). Rhino ToNURBS는 특이점에서 G1(G1xx), G2 강제는 국부 요철 — [Rhino 9 ToNURBS](https://docs.mcneel.com/rhino/9/help/en-us/commands/tonurbs.htm). Amroune 2022는 가지-접합부 사이가 G0뿐 — [Amroune OA](https://depot-e.uqtr.ca/id/eprint/10116/1/CUILLIERE_JC_31_POST.pdf). Eck–Hoppe는 G1(tangent plane continuity) — [DOI](https://doi.org/10.1145/237170.237271). Peters PCCM은 C2이고 특이점 근방은 최소 G1 — [DOI](https://doi.org/10.1145/344779.344908)
- OCC 검사 도구(저장소에서 존재 확인): `BRepCheck_Analyzer`(형상 유효성), `LocalAnalysis_SurfaceContinuity`(두 면 사이 국소 연속성), `GeomAPI_PointsToBSplineSurface`의 Tol3D(점-면 거리 상한) — [OCCT](https://github.com/Open-Cascade-SAS/OCCT), [OCCT 레퍼런스](https://occt3d.com/dev/doc/refman/html/class_geom_a_p_i___points_to_b_spline_surface.html)
- FreeCAD 안의 곡면 품질 도구(CurvesWB): Zebra, 반사선, 구배 해석, 연속성 검사, 곡률 빗 모듈 — [CurvesWB](https://github.com/tomate44/CurvesWB/tree/main/freecad/Curves)
- 편차: CGAL `bounded_error_Hausdorff_distance()`(오차한계 보장), `approximate_Hausdorff_distance()`(대칭 버전 포함), `does_self_intersect()` — [CGAL PMP](https://doc.cgal.org/latest/Polygon_mesh_processing/index.html)
- 상용도 편차 확인을 요구한다: OSSmooth는 최대·평균 스무딩 오차 출력을 확인하라고 한다 — [OSSmooth](https://help.altair.com/hwsolvers/os/topics/solvers/os/ossmooth_design_interpretation_r.htm). Tosca는 등위값과 부피의 관계를 명시한다 — [Tosca](https://docs.software.vt.edu/abaqusv2024/English/TsoUserMap/tso-c-usr-validation-smooth-resTopo.htm)
- 면 수 기준: Inspire 기본 2500 PolyNURBS 면 — [Altair](https://help.altair.com/inspire/en_us/topics/inspire/structure/fit_polynurbs_c.htm). nTop 저복잡도 수백~수천 면, 중간 ≤5만 면 — [nTop](https://docs.ntop.com/help-articles/knowledge-base/interop/how-to-export-geometry-overview-of-export-workflows)
- 구조 성능 확인: Amroune는 재구성 CAD와 TO 형상을 FEA(컴플라이언스·변위·접합부 응력)로 비교해 차이 2~4%를 보고했다 — [Amroune OA](https://depot-e.uqtr.ca/id/eprint/10116/1/CUILLIERE_JC_31_POST.pdf). Ježek 2025는 경계 연속화로 최대 등가응력이 감소한다고 주장한다 — [DOI](https://doi.org/10.1016/j.advengsoft.2025.104071)
- 주조 품질(기하 기반): Heuver 원법(최대 내접구 반경이 피더 쪽으로 단조 증가해야 방향성 응고)과 Chvorinov 계수(V/A)² — Mayer et al. 2023 — [DOI](https://doi.org/10.1017/pds.2023.302). Erber et al.(CAD 2022)은 MAT로 TO 주조품의 방향성 응고를 자동 검증·최적화한다 — [DOI 10.1016/j.cad.2022.103394](https://doi.org/10.1016/j.cad.2022.103394)

### Inferences
- 자동 검사 스크립트 초안(FreeCAD/OCC + numpy):
  1) `shape.isValid()`/`BRepCheck_Analyzer` 통과, 셸 1개·솔리드 1개, free edge 0개.
  2) 모든 공유 모서리에서 샘플점마다 양쪽 면 법선각(G1 판정: 예 <0.5°)과 곡률 차(G2 판정)를 계산한다(`LocalAnalysis_SurfaceContinuity` 또는 `Face.normalAt`·`curvatureAt` 직접 계산).
  3) 원본 0/1 복셀 등위면 또는 스무딩 메시 대비 대칭 Hausdorff와 RMS. FreeCAD 테셀레이션 후 CGAL/trimesh로 계산한다.
  4) 면 수와 패치 크기 분포.
  5) 구배: 면 샘플 법선 n과 빼기 방향 d=±Y 사이의 구배각 asin(|n·d|) 히스토그램. 0°에 가까운 면 = 수직 벽 = 구배 부족.
  6) 최소 필렛 반경: 각 면의 최대 주곡률 역수 최소값.
  7) STEP 쓰기 후 다시 읽어 위 검사를 반복한다(round-trip).
- 제브라·반사선은 시각 검사라 자동 판정에는 2)의 수치 지표를 쓰고, 보고서용 그림에만 CurvesWB Zebra를 쓰는 편이 현실적이다.

### Gaps
- 주철 너클 사형주조에 대한 정량 기준(최소 구배각, 최소 필렛 반경, 최소 살두께, 허용 편차)을 다룬 공개 표준은 이번 범위에서 찾지 못했다(별도 주조 설계 지침 조사 필요).
- OCC/FreeCAD의 STEP AP242 쓰기 설정(스키마 선택 파라미터)과 AP214 대비 차이는 이번에 확인하지 못했다.

## 6. 높이장형 형상 (b): z = f(x,y) 직접 B-spline 피팅 + 외곽선 트림 + 구배 벽 + 필렛

### Takeaway
"기둥마다 구간 하나" 구조는 B-rep으로 옮기기에 가장 유리한 형태다. 윗면·아랫면을 정규격자 높이장으로 직접 B-spline 근사하는 기능이 OCC(`GeomAPI_PointsToBSplineSurface` ZPoints 오버로드)와 FreeCAD(`Part.BSplineSurface.approximate(X0,dX,Y0,dY…)`)에 이미 있다. 외곽선은 2D 곡선 피팅 → 구배 돌출, 필렛은 OCC로 처리하면 된다. 다만 이 조합을 TO 주조품에 적용한 문헌은 찾지 못했다. 가까운 선행연구는 MAT·골격 기반 특징 재구성(Mayer 2023), 다이캐스팅용 파팅면 동시 TO(Fu & Saitou 2026), MAT 응고 검증(Erber 2022)이다.

### Cited Findings
- OCC 높이장 근사: `Init(ZPoints, X0, dX, Y0, dY, DegMin=3, DegMax=8, Continuity=GeomAbs_C2, Tol3D=1e-3)`, `Interpolate(ZPoints, X0, dX, Y0, dY)`(차수 3, C2, 점 통과) — [OCCT 레퍼런스](https://occt3d.com/dev/doc/refman/html/class_geom_a_p_i___points_to_b_spline_surface.html). FreeCAD 노출 — [BSplineSurfacePyImp.cpp](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/Part/App/BSplineSurfacePyImp.cpp)
- OCC 구배·필링: `BRepOffsetAPI_DraftAngle`, `BRepOffsetAPI_MakeFilling` 클래스 존재 확인 — [OCCT 저장소](https://github.com/Open-Cascade-SAS/OCCT). CurvesWB `DraftAnalysisFP`로 구배를 해석할 수 있다 — [CurvesWB](https://github.com/tomate44/CurvesWB/tree/main/freecad/Curves)
- Mayer, Denk, Wartzack(ICED 2023): TO 결과를 MAT 표면 골격과 반경으로 바꾸고, 반경을 Heuver 원법(피더 쪽으로 반경 증가)에 맞게 편집한 뒤 두께 특징으로 체적화한다. 위시본(서스펜션 컨트롤 암) 데모(Ansys 2019 R2, 부피 25%)에 적용했다. 골격의 quad화는 Blender에서 수작업이다 — [DOI 10.1017/pds.2023.302](https://doi.org/10.1017/pds.2023.302)
- Erber et al.(CAD 2022): 알루미늄 주조품 TO 형상의 방향성 응고를 MAT와 그래프 이론으로 자동 검증·최적화하고, 수정된 표면 파일로 되돌린 뒤 유한체적 공정해석으로 확인한다 — [DOI 10.1016/j.cad.2022.103394](https://doi.org/10.1016/j.cad.2022.103394). Rosnitschek et al.(Materials 2021): 구조최적화와 주조공정 보증 결과를 암시 모델링(implicit modelling)으로 결합해 주조형상을 자동 생성한다 — [DOI 10.3390/ma14133715](https://doi.org/10.3390/ma14133715)
- Fu & Saitou(J. Mech. Des. 2026): 주조 가능 형상, 임의 곡면 파팅면, 필요 시 측면 다이까지 동시 설계하는 TO로 "undercut-free final topology with optimal draw direction is guaranteed" — [DOI 10.1115/1.4071713](https://doi.org/10.1115/1.4071713) (OA). 선행: Fu & Saitou IDETC 2024 — [DOI 10.1115/detc2024-143876](https://doi.org/10.1115/detc2024-143876). Wang et al.(AES 2020) 파팅면 위치를 고려한 주조품 TO — [DOI 10.1016/j.advengsoft.2020.102886](https://doi.org/10.1016/j.advengsoft.2020.102886)
- 박판·리브형 대안: Denk et al. 2021의 표면 골격 → subdivision 중립면 + 두께 표현 — [DOI 10.1017/pds.2021.538](https://doi.org/10.1017/pds.2021.538)

### Inferences
- (b)의 데이터 구조(bot/top 두 높이장과 평면 마스크)를 그대로 쓰면 3D 스무딩(Taubin·레벨셋)의 부작용(구멍 메움, 설계공간 밖 부풂, 부피 수축)을 피할 수 있다. 스무딩을 2D 문제 두 개(높이장 thin-plate/biharmonic 스무딩, 외곽선 곡선 스무딩)로 나누면 부피를 수식으로 정확히 맞출 수 있다(Σ(top−bot)·셀면적 = 목표 부피).
- 권장 B-rep 구성: ① 마스크 외곽선을 marching squares → 2D 스무딩 → 주기 B-spline 곡선(OCC `GeomAPI_PointsToBSpline` 계열)으로 만든다. ② 외곽선을 Y 방향으로 구배 돌출(`BRepOffsetAPI_MakeDraft` 또는 PartDesign Pad의 taper)해 "구배 프리즘"을 만든다. ③ top/bot 높이장 B-spline 면으로 프리즘을 자른다(면으로 반공간을 만들어 불리언, 또는 `BRepAlgoAPI_Splitter`). ④ 벽-윗면 모서리에 `BRepFilletAPI_MakeFillet`을 건다. ⑤ 가공면·볼트구멍은 기존 해석적 CAD 공구로 불리언 차감한다.
- 구배를 고려한 피팅의 함정: 2.5 mm 기둥 해상도에서 수직 벽은 계단 형태이므로 외곽선은 마스크 경계(셀 중심)를 쓰고, 구배 방향(빼기 측으로 넓어짐)을 지키도록 각 Y 높이의 외곽선이 단조 포함관계가 되게 해야 한다. 상·하 금형 분할면(top/bot 사이 파팅)을 별도로 정해야 양방향 구배를 줄 수 있다.
- 높이장 영역마다 포켓 바닥면과 리브 윗면처럼 불연속(단차)이 있다면 한 장의 B-spline으로 근사하면 링잉(진동)이 생긴다. 이때는 영역 분할(단차선을 따라 여러 패치) 후 각각 피팅하거나 단차를 벽면으로 따로 모델링해야 한다.

### Gaps
- "높이장 B-spline + 외곽선 트림 + 구배 벽 + 필렛"을 TO 주조품(리브·포켓)에 적용한 논문이나 도구는 찾지 못했다. 다이캐스팅·사출 금형 CAD 분야의 일반 기법으로 존재할 가능성은 높지만 이번 조사로 확인하지 못했다.
- OCC 필렛이 B-spline 높이장 면과 구배 B-spline 벽 사이에서 얼마나 견고한지에 대한 정량 자료는 없다(실험으로 확인해야 함).

## 7. 후보 파이프라인 (a)·(b)와 위험요소

### Takeaway
(a) 유기형에는 ① FE·3D 프린트 사형용 "고품질 메시" 경로(SDF/RBF 부피보존 추출 + 특징 고정 페어링 + 편차 검증)와 ② "QuadWild-BiMDF → Catmull–Clark 피팅 → B-spline 패치(OpenSubdiv) → OCC 봉합 STEP" 경로를 권장한다. 상용 기준선으로 Rhino 8 QuadRemesh/ToNURBS(또는 Inspire Fit PolyNURBS)를 병행한다. (b)에는 ① "높이장 B-spline + 구배 외곽선 + OCC 필렛"의 완전 오픈소스 B-rep 경로와 ② 스케치·Pad(taper) 기반의 편집 가능한 FreeCAD PartDesign 재구성 경로를 권장한다. 메시만 필요하면 ③ 2D 스무딩 높이장에서 직접 수밀 메시를 만드는 경로가 가장 싸다.

### Cited Findings
- 경로의 근거: quad 리메시는 특징선을 패치 경계로 보장한다(QuadWild) — [DOI](https://doi.org/10.1145/3450626.3459941). Bi-MDF는 QuadWild 대비 매우 빠르다 — [DOI](https://doi.org/10.1145/3592437). Windows 바이너리 — [quadwild-bimdf](https://github.com/cgg-bern/quadwild-bimdf). OpenSubdiv REGULAR = bicubic B-spline — [Far overview](https://opensubdiv.org/docs/far_overview.html). PCCM은 특이점 근방 G1 — [Peters 2000](https://doi.org/10.1145/344779.344908). 상용 경로도 같은 구조다(Fusion tri → quad → T-spline → B-rep — [Autodesk blog](https://www.autodesk.com/products/fusion-360/blog/mesh-into-solid-body-conversion/); Rhino QuadRemesh → SubD → ToNURBS — [Rhino SubD](https://docs.mcneel.com/rhino/8/help/en-us/seealso/sak_subd.htm)).
- 스무딩·추출 대안: Ježek 2025 SDF+RBF 부피보존 — [DOI](https://doi.org/10.1016/j.advengsoft.2025.104071). Swierstra 2020 RBF 레벨셋 + FCM 형상최적화 — [arXiv](https://arxiv.org/abs/2004.05448). 특징 동결 스무딩 — [Bacciaglia 2021](https://doi.org/10.1007/s00158-021-03027-6)
- 비설계 영역 처리의 선례: Inspire의 Intersect(설계공간으로 트림) — [Altair](https://help.altair.com/inspire/en_us/topics/inspire/structure/fit_polynurbs_c.htm). Mayer 2023은 비설계 영역을 원래 CAD 그대로 붙인다 — [DOI](https://doi.org/10.1017/pds.2023.302). Feng 2025는 비설계 영역과 불리언 합집합한다 — [DOI](https://doi.org/10.1093/jcde/qwaf091)
- 위험의 근거: Rhino QuadRemesh가 날카로운 모서리를 무디게 만든다 — [포럼](https://discourse.mcneel.com/t/why-do-stl-to-subd-workflows-lose-sharp-edges-or-fail-on-messy-meshes/223049). 특이점에서 G2를 강제하면 요철 — [Rhino 9 ToNURBS](https://docs.mcneel.com/rhino/9/help/en-us/commands/tonurbs.htm). 가지-접합부 G0 — [Amroune](https://depot-e.uqtr.ca/id/eprint/10116/1/CUILLIERE_JC_31_POST.pdf). 자유곡면이 많으면 FEA가 비싸고 편집이 어렵다 — [Amroune](https://depot-e.uqtr.ca/id/eprint/10116/1/CUILLIERE_JC_31_POST.pdf). Fusion mesh → B-rep 약 1만 요소 한도(검색 요약) — [Autodesk blog](https://www.autodesk.com/products/fusion-360/blog/mesh-into-solid-body-conversion/)

### Inferences
**(a) 유기형 — 파이프라인 A1: 고품질 메시(FE·3D 프린트 사형용)**
1. 0/1 복셀(2.5 mm) → 서브복셀 SDF(필터 밀도 또는 거리변환) → Ježek식 RBF 정제 또는 OpenVDB 레벨셋. 등위값은 부피 목표에 맞춰 이분법으로 정한다(현행 유지).
2. MC/DC 추출 → mmgs(또는 CGAL isotropic remeshing)로 등방 리메시. 가공면·CAD 복원면과의 경계 정점은 고정한다.
3. 최적화 면에만 페어링(bi-Laplacian, 경계 정점 고정)을 적용한다. Taubin은 쓰지 않거나 적게 쓴다. 설계공간 밖으로 나간 정점은 설계공간 SDF로 투영(clamp)한다.
4. 검사: 원 등위면 대비 대칭 Hausdorff·RMS, 부피 오차, 자기교차, 최소 두께(MAT/거리장).
5. 출력: STL/3MF(사형 프린트), gmsh C3D10(FE).
- 위험: 메시 그대로는 여전히 CAD가 아니다. PrePoMax 메셔 실패 문제는 남는다(gmsh로 우회해야 함).

**(a) — 파이프라인 A2: 오픈소스 NURBS B-rep(G1, 특이점 근방 G1)**
1. A1의 매끈한 삼각망 → 특징선(가공면·CAD 복원면 경계, 날카로운 모서리)을 지정해 QuadWild-BiMDF로 coarse quad 메시를 만든다(패치 목표 수백~2천).
2. Catmull–Clark 제어망 피팅: quad 메시를 초기 cage로 두고, 극한면(OpenSubdiv limit stencil)과 원 메시 사이 거리 최소제곱 + 정규화(Marinov–Kobbelt식)로 cage 정점을 갱신한다. 경계·특징선은 crease로 둔다.
3. 변환: 정규 영역은 패치마다 bicubic B-spline(4×4)으로 그대로 옮긴다. 특이점 주변은 PCCM식 G1 패치로 만들거나, 극한면 샘플을 `GeomAPI_PointsToBSplineSurface`로 재피팅한다. 같은 방향 격자는 병합해 면 수를 줄인다(Rhino Packed 유사).
4. OCC `BRepBuilderAPI_Sewing` → 셸 → 솔리드 → 기존 해석적 CAD(가공면·볼트구멍·허브 보어)와 불리언 → `BRepCheck_Analyzer` → 5절의 검사 → STEP.
- 위험: 2~3단계는 직접 구현이 필요하다(공개 "SubD → STEP" 도구 없음). 특이점의 G1 구성은 까다롭다. CAD 면과 자유곡면 사이 경계는 G0이 되기 쉬우므로 OCC 필렛이나 블렌드로 G1을 만들어야 하고, 이것이 실패할 위험이 있다. 작업 규모는 수 주로 추정한다.

**(a) — 파이프라인 A3: 상용 기준선(병행 권장)**
- Rhino 8: A1의 메시 → QuadRemesh(경질 모서리를 crease로 사전 지정) → ToSubD → ToNURBS(Packed, 특이점 G1x/G1xx) → STEP → FreeCAD에서 가공 특징 불리언. 또는 Altair Inspire Fit PolyNURBS(면 수 2500 이하, Intersect로 비설계 영역 정렬).
- 위험: 라이선스 비용. 특이점과 패치 배치 수정에 수작업이 들고, 결과 연속성 등급을 문서로 보장받기 어렵다.

**(a) — 보조 옵션: 골격 lofting**
- 팔(빔형) 부위만 Amroune/Feng식 단면 lofting(OCC `BRepOffsetAPI_ThruSections`)으로 만들고, 허브 덩어리는 A2로 처리하는 하이브리드. 접합부 G0 문제와 영역 분할이 위험이다.

**(b) 주조 제약형 — 파이프라인 B1: 높이장 NURBS B-rep(완전 오픈소스, FreeCAD 내)**
1. 입력: bot(x,z), top(x,z), 평면 마스크 M(x,z)(2.5 mm 격자).
2. 2D 스무딩: 외곽선(marching squares) → 곡률 페어링 → 주기 B-spline. top/bot은 마스크 안에서 biharmonic(thin-plate) 스무딩하고 부피를 정확히 보정한다. 단차가 있는 곳은 영역을 나눈다.
3. 면 생성: `Part.BSplineSurface().approximate(Points=Z, X0, dX, Y0, dY, DegMin=3, DegMax=5, Continuity=C2, Tolerance=0.1~0.3 mm)`. 외곽선은 마스크보다 넉넉하게 외삽한 격자에서 피팅한다(트림 경계 밖 링잉 방지).
4. 외곽선을 빼기 방향 ±Y로 구배 돌출(파팅면을 기준으로 양쪽 테이퍼) → top/bot 면으로 분할·교차 → 수직 포켓 벽도 같은 방식으로 구배 포켓 처리한다.
5. `BRepFilletAPI_MakeFillet`으로 벽-윗면·벽-바닥 필렛(주조 최소 R)을 건다 → 가공 특징 불리언 → 검사(구배 히스토그램, Hausdorff, BRepCheck) → STEP.
- 위험: B-spline 면과 구배 벽 교차선이 복잡해 필렛이 실패할 수 있다(필렛 반경을 단계적으로 줄이거나 CurvesWB 블렌드로 대체). 2.5 mm 해상도 계단을 외곽선으로 옮길 때 형상 편차가 생긴다. 구배를 추가하면 질량과 강성이 바뀌므로 재해석이 필요하다.

**(b) — 파이프라인 B2: 편집 가능한 PartDesign 재구성(반자동)**
- 외곽선·포켓 윤곽을 Sketcher 스케치(선·원호·스플라인)로 피팅 → Pad/Pocket에 taper(구배) → top 높이장을 B-spline 면으로 만들어 Split/Trim 또는 "면까지 Pad" → PartDesign Fillet. Mayer 2023처럼 파라미터 편집이 가능한 특징 기반 모델이 되므로 금형 설계자가 수정하기 쉽다.
- 위험: 스케치 피팅 자동화(직선·원호 인식)를 구현해야 하고, FreeCAD 위상 명명 문제로 수정 시 깨질 수 있다.

**(b) — 파이프라인 B3: 메시 전용(가장 저비용)**
- 2D 스무딩된 top/bot 격자와 외곽선 벽 띠로 수밀 메시를 직접 조립하고, 구배는 외곽선을 Y에 따라 오프셋해 넣는다 → mmgs → gmsh. 3D 스무딩 부작용이 없다.

**공통 권고**
- 단계마다 FE로 재검증한다(Amroune식 컴플라이언스·응력·부피 비교). 원본 FCStd는 덮어쓰지 않는다.
- 검사 지표(5절)를 먼저 스크립트로 만들어 두고 A1·A2·A3·B1을 같은 기준으로 비교하면 의사결정이 쉬워진다.

### Gaps
- A2의 "Catmull–Clark cage 피팅 + B-spline 변환"을 TO 결과에 적용한 공개 구현이나 정량 결과(패치 수, 편차, 소요시간)는 찾지 못했다.
- B1을 실제 너클 (b) 형상에 적용했을 때의 필렛 성공률, 구배 추가 후 질량·강성 변화는 실험으로만 알 수 있다.
- 사형 3D 프린트용 메시의 해상도와 편차 요건(프린터 층두께 대비)은 이번 범위 밖이었다.

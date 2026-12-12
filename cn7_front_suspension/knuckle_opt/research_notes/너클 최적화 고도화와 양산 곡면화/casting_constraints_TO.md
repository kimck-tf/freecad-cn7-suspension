# 위상·형상 최적화의 주조/성형 제약 — 문헌·상용·오픈소스 지도와 높이장(heightfield) 방법 비교

작성 2026-12-12. 대상: 구상흑연주철 전륜 너클(4.73 kg), 강성 15개 ≥ 원본 조건의 질량 최소화. 비교 기준은 우리 두 번째 최적화
(Y=허브 축 한 방향 높이장, 기둥마다 [bot, top] 한 구간 + 고정 중간면 웹, 골격 둘레 측지거리 띠 윤곽, p-norm 열림 연산 리브 폭,
웹 두께 하한, MMA 약 9,700 변수, 2.5 mm 격자, 결과 −10.2 %(8 mm)/−5.4 %(12 mm); 근거: `REPORT_knuckle_lightweight.md` 7절).

표기: **[검증]** = 이번 세션에 초록·원문·공식 문서 본문을 직접 확인. **[제목만]** = 서지(제목·저자·연도·DOI)만 OpenAlex 로 확인,
방법 설명은 확인 못 함. **[미검증]** = 기억·2차 요약에 근거한 설명이라 원문 대조가 필요함. 인용 DOI 는 모두 OpenAlex
`resolve_references` 로 존재를 확인했다(Xia et al. 2010 "A level set based method for the optimization of cast part" 만 OpenAlex 에서 못 찾음).

---

## Q1. 밀도법 주조·성형 제약: 빼기 방향/압출/투영 필터, 2판 금형, 분할면(고정 vs 최적화), 다방향·다조각 금형, 구배, 언더컷·구멍 금지(연결성). 무엇을 보장하고 어떻게 실패하나

### Takeaway
밀도법 주조 제약의 주류는 "빼기 방향을 따라 밀도가 단조(monotone)" 가 되게 만드는 매개변수화/투영(Gersborg–Andreasen 2011, Guest–Zhu 2012, Vatanabe et al. 2016, 상용 OptiStruct/Tosca)이고, 이것이 보장하는 것은 **그 한 방향의 언더컷·내부 공동 금지뿐**이다 — 빼기 방향 관통 구멍(창), 최소 두께, 구배, 갈라지는 암은 별도 장치(NO HOLE, 가상온도 연결성, 길이척도)가 필요하고 그 장치들도 "근사적"이다. 2020년 이후 흐름은 분할면 위치·방향을 설계 변수로 넣는 것(Wang C. 2020, Wang S. 2023, Fu–Saitou 2024/2026의 비평면 분할면+사이드 다이)이다.

### Cited Findings
**고전: 빼기 방향 단조 매개변수화/투영**
- Gersborg AR, Andreasen CS (2011) "An explicit parameterization for casting constraints in gradient driven topology optimization", *Struct Multidisc Optim* 44(6):875–881 — [doi:10.1007/s00158-011-0632-0](https://doi.org/10.1007/s00158-011-0632-0). [제목만] 서지 확인. Lazarov–Wang–Sigmund(2016) 리뷰는 이 논문을 "Heaviside 투영에 기반한 주조 제약의 명시적 매개변수화(explicit parametrization for casting constraints based on a Heaviside projection)"로 요약 — [Lazarov et al. 2016, Arch Appl Mech, doi:10.1007/s00419-015-1106-4 (DTU OA PDF)](https://backend.orbit.dtu.dk/ws/files/140201797/main.pdf) [검증]. 빼기 방향 누적합 → Heaviside 로 밀도 단조성을 구조적으로 보장한다는 세부는 [미검증].
- Guest JK, Zhu M (2012) "Casting and Milling Restrictions in Topology Optimization via Projection-Based Algorithms", ASME IDETC 2012 — [doi:10.1115/DETC2012-71507](https://doi.org/10.1115/detc2012-71507) [검증, 초록]: 투영 함수 설계로 제조 제약이 "추가 제약 없이 자연스럽게" 충족되고 민감도 계산이 간단하다는 장점, "neighborhood map 저장이 필요해 비정렬 메시에서 부담"이 단점이라고 저자가 명시.
- Vatanabe SL, Lippi TN, de Lima CR, Paulino GH, Silva ECN (2016) "Topology optimization with manufacturing constraints: A unified projection-based approach", *Adv Eng Softw* 100 — [doi:10.1016/j.advengsoft.2016.07.002](https://doi.org/10.1016/j.advengsoft.2016.07.002) [제목만]. 최소/최대 부재 크기·대칭·압출·주조·단조·회전체 등을 하나의 투영 틀로 다룬다는 내용은 [미검증](원문 403).
- Zhou M, Fleury R, Shyy YK, Thomas H, Brennan J (2002) "Progress in Topology Optimization with Manufacturing Constraints", 9th AIAA/ISSMO MAO — [doi:10.2514/6.2002-5614](https://doi.org/10.2514/6.2002-5614) [제목만] (Altair 저자들; OptiStruct draw-direction 제약의 원전으로 널리 인용됨 [미검증]).
- Nelson EA (2003) "Draw Direction Constraints in Topology Optimization – A Practical Example", SAE 2003-01-1306 — [doi:10.4271/2003-01-1306](https://doi.org/10.4271/2003-01-1306) [검증, 초록]: OptiStruct 에 구현된 die-direction 제약의 자동차 구조 실무 적용 사례.
- Harzheim L, Graf G (2005/2006) "A review of optimization of cast parts using topology optimization" I(제약 없음)·II(제조 제약 포함), *SMO* 30·31 — [I: doi:10.1007/s00158-005-0553-x](https://doi.org/10.1007/s00158-005-0553-x), [II: doi:10.1007/s00158-005-0554-9](https://doi.org/10.1007/s00158-005-0554-9) [제목만] (Opel/GM 주조 부품 실무 리뷰).
- Lazarov et al.(2016) [검증]: "대부분의 주조·가공 제약은 **솔리드 영역의 길이척도에 명시적 영향을 주지 않는다**. 주로 설계 외피의 볼록성과 void 쪽 길이척도에 관련된다" — 즉 주조 제약만으로는 최소 두께가 생기지 않는다 — [Lazarov et al. 2016](https://backend.orbit.dtu.dk/ws/files/140201797/main.pdf).
- 2D/3D 주조 제약 TO 는 "속이 빈 트러스형"이 되기 쉬워 해석·제조가 어렵다는 문제의식 — Lu J, Chen Y (2012) "Manufacturable mechanical part design with constrained topology optimization", *Proc IMechE B* — [doi:10.1177/0954405412457643](https://doi.org/10.1177/0954405412457643) [검증, 초록 일부].

**AM 오버행 필터(유사체)**
- Langelaar M (2017, 온라인 2016) "An additive manufacturing filter for topology optimization of print-ready designs", *SMO* — [doi:10.1007/s00158-016-1522-2](https://doi.org/10.1007/s00158-016-1522-2) [제목만; OA]. 층별로 아래층 지지 영역의 (평활) max 를 취해 지지되지 않은 밀도를 제거하는 필터 [미검증 세부]. pyMOTO 에 `OverhangFilter` 로 구현돼 있음 — [pyMOTO 예제](https://pymoto.readthedocs.io/en/latest/auto_examples/topology_optimization/ex_compliance_overhang.html) [검증]; pyMOTO v2.0.0(2025-11-25)에서 45° 외 오버행 각을 쓸 수 있게 됨 — [Zenodo](https://zenodo.org/records/17713127) [검색 요약 기반].
- Gaynor AT, Guest JK (2016) "Topology optimization considering overhang constraints: eliminating sacrificial support material in AM through design", *SMO* — [doi:10.1007/s00158-016-1551-x](https://doi.org/10.1007/s00158-016-1551-x) [제목만].

**구멍·공동 금지(연결성) — 가상온도/가상물리**
- Liu S, Li Q, Chen W, Tong L, Cheng G (2015) "An identification method for enclosed voids restriction in manufacturability design for additive manufacturing structures", *Front Mech Eng* 10 — [doi:10.1007/s11465-015-0340-3](https://doi.org/10.1007/s11465-015-0340-3) [제목만].
- Li Q, Chen W, Liu S, Tong L (2016) "Structural topology optimization considering connectivity constraint", *SMO* 54 — [doi:10.1007/s00158-016-1459-5](https://doi.org/10.1007/s00158-016-1459-5) [제목만].
- Li Q, Chen W, Liu S, Fan H (2017) "Topology optimization design of cast parts based on virtual temperature method", *Comput-Aided Des* — [doi:10.1016/j.cad.2017.08.002](https://doi.org/10.1016/j.cad.2017.08.002) [제목만]. 일반적 설명: void 에 가상 열원, 외부 경계 온도 0 의 가상 열전도를 풀고 최고 온도를 제약하면 닫힌 공동(외부로 열이 빠지지 않는 void)이 고온이 되어 억제됨 [미검증 세부].
- Yamada T, Noguchi Y (2022) "Topology optimization with a closed cavity exclusion constraint for additive manufacturing based on the fictitious physical model approach", *Addit Manuf* 52 — [doi:10.1016/j.addma.2022.102630](https://doi.org/10.1016/j.addma.2022.102630) [제목만].
- Luo Y, Sigmund O, Li Q, Liu S (2020) "AM oriented TO of structures with self-supported enclosed voids", *CMAME* — [doi:10.1016/j.cma.2020.113385](https://doi.org/10.1016/j.cma.2020.113385) [제목만].
- Sato Y, Yamada T, Izui K, Nishiwaki S (2017) "Manufacturability evaluation for molded parts using fictitious physical models, and its application in topology optimization", *Int J Adv Manuf Technol* 92 — [doi:10.1007/s00170-017-0218-0](https://doi.org/10.1007/s00170-017-0218-0) [제목만; OA(교토대 리포지토리)].

**분할면(parting surface)·빼기 방향 최적화, 다조각/사이드 다이 (2019–2026)**
- Wang C, Xu B, Meng Q, Rong J, Zhao Y (2020) "Topology optimization of cast parts considering parting surface position", *Adv Eng Softw* 149:102886 — [doi:10.1016/j.advengsoft.2020.102886](https://doi.org/10.1016/j.advengsoft.2020.102886) [제목만; 키워드 "density filter, loading path"].
- Wang S, Zheng X, Wang C, Luo H, Jing S (2023) "Simultaneous Optimization of Part and Parting Surface for Hybrid Casting and Additive Manufacturing", *J Manuf Sci Eng* — [doi:10.1115/1.4062662](https://doi.org/10.1115/1.4062662) [검증, 초록]: 분할면을 **위치 기반 Heaviside 함수**로 표현, 밀도 구배로 언더컷·오버행 전역 제약을 만들고, "**밀도 구배는 설계 영역 경계에서 사라지므로**" 영역 밖 언더컷을 막는 추가 전역 제약 2개가 필요했다고 명시. 분할면 위치와 빼기 방향을 동시에 최적화.
- Fu H, Saitou K (2024) "Topology Optimization for Die Casting With Nonplanar Parting Surfaces", ASME IDETC 2024 — [doi:10.1115/DETC2024-143876](https://doi.org/10.1115/detc2024-143876) [검증, 초록]: 금형 반쪽 2개를 다부품 TO(MTO)의 부품처럼 분할해 그 경계를 **임의 비평면 분할면**으로 표현, 각 반쪽의 빼기 방향을 확률분포로 두어 조기 수렴을 피하고, 언더컷은 밀도 구배로 평가.
- Fu H, Saitou K (2026) "Topology Optimization for Die Casting With Nonplanar Parting Surfaces and Side Dies", *J Mech Des* 148(11):111703 — [doi:10.1115/1.4071713](https://doi.org/10.1115/1.4071713) [검증, 초록, CC-BY]: 임의 곡면 분할면 + 필요 시 **측면 다이(side dies)** 를 포함해 "최적 빼기 방향에서 언더컷 없는 최종 위상을 보장"한다고 주장; 분할면에서 sigmoid 분류 함수로 언더컷이 사라지게 함.
- Fu H (2025) 박사논문 "Multi-component Multi-material Multi-process Topology Optimization (M3TO)", U. Michigan — [doi:10.7302/26872](https://doi.org/10.7302/26872) [제목·초록 일부].
- Zhou H, Zhang J, Zhou Y, Saitou K (2019) "Multi-component topology optimization for die casting (MTO-D)", *SMO* — [doi:10.1007/s00158-019-02317-4](https://doi.org/10.1007/s00158-019-02317-4) [제목만]; Zhang J, Wang S, Zhou H, Shu C (2021) *Proc IMechE B* — [doi:10.1177/09544054211035067](https://doi.org/10.1177/09544054211035067) [검증, 초록 일부]: 벡터법 + Heaviside 로 주조품 성형성 제약을 구성하고 금형 재료비를 제약으로 둔 조립체 TO.
- Leiva JP, Watson BC, Kosaka I (2004) "An Analytical Bi-Directional Growth Parameterization to Obtain Optimal Castable Topology Designs", 10th AIAA/ISSMO MAO — [doi:10.2514/6.2004-4596](https://doi.org/10.2514/6.2004-4596) [검증, 초록]: "**최적 분할면**을 가진 주조 가능 위상"을 설계 영역 매개변수화로 얻고, 경사 기반 TO 에 적합, 산업용 **비정렬 메시**와 **최소 부재 크기**를 고려.
- Yang L, Ogawa S, Suzuki K (2025) "Determination of the Optimal Parting Line and Drawing Direction During the Casting Process for Topology-optimized Structures Accelerated by Deep Neural Network", SSRN preprint — [doi:10.2139/ssrn.5784724](https://doi.org/10.2139/ssrn.5784724) [제목만].
- Xia Q, Shi T, Wang MY, Liu S (2011) "Simultaneous optimization of cast part and parting direction using level set method", *SMO* — [doi:10.1007/s00158-011-0690-3](https://doi.org/10.1007/s00158-011-0690-3) [제목만].
- 기타 2021–2024 주조 제약 TO: 응력 제약 + 주조(Wang C et al. 2021, *IJNME* — [doi:10.1002/nme.6788](https://doi.org/10.1002/nme.6788) [검증, 초록 일부]; Han & Wang 2021 *Eng Comput* — [doi:10.1007/s00366-021-01512-6](https://doi.org/10.1007/s00366-021-01512-6) [제목만]), 고유진동수 + 주조(Xu et al. 2018 *Eng Optim* — [doi:10.1080/0305215X.2018.1506771](https://doi.org/10.1080/0305215x.2018.1506771) [검증, 초록 일부]), 치수 수축 고려(Wang C et al. 2023 *Appl Math Model* — [doi:10.1016/j.apm.2023.01.001](https://doi.org/10.1016/j.apm.2023.01.001); 2024 *Adv Eng Softw* — [doi:10.1016/j.advengsoft.2024.103692](https://doi.org/10.1016/j.advengsoft.2024.103692) [제목만]), 등기하 TO + 주조(Nie et al. 2026, ICCES — [doi:10.1007/978-3-032-28967-4_10](https://doi.org/10.1007/978-3-032-28967-4_10) [제목만]).
- 구배(draft)를 밀도법 TO 의 제약으로 넣은 학술 논문은 OpenAlex 질의("topology optimization" ∧ "draft angle" ∧ casting/molding)에서 1건(무관한 커넥팅로드 사례)만 나옴 — [OQL 결과](https://api.openalex.org/?oql=get%20works%20about%20(%22topology%20optimization%22%20AND%20(%22draft%20angle%22%20OR%20%22draft%20angles%22%20OR%20%22taper%20angle%22)%20AND%20(casting%20OR%20molding%20OR%20moulding%20OR%20%22die%20casting%22))) [검증]. 구배를 다루는 것은 상용(Tosca pull cone, Fusion min draft — Q5)과 CAST(2026, Q6) 정도.

### Inferences
- **보장 범위 정리(밀도법)**: 방향 단조 투영/매개변수화 = (빼기 방향 언더컷 0, 그 방향의 내부 공동 0) 은 구조적으로 보장되나, (a) 빼기 방향으로 **빈 기둥 → 관통 창**은 허용된다(OptiStruct 가 별도 NO HOLE 을 두는 이유), (b) 최소 두께·필렛·구배 없음(Lazarov 2016 진술과 일치), (c) 회색 밀도·Heaviside 연속법에 따라 "거의" 만족, (d) 분할면이 고정 평면이면 원본처럼 분할선이 굽은 부품에서 질량 손해. 우리 높이장은 (a)를 "골격 띠 윤곽"으로, (c)를 "구간 표현(밀도 아님)"으로 이미 해결했다는 점이 밀도법 대비 강점이다.
- **밀도 구배형 언더컷 측정(Wang S 2023, Fu–Saitou)** 의 공통 실패 모드: 구배가 영역 경계에서 0 → 경계 언더컷을 놓침(저자들이 추가 제약으로 보완). 우리처럼 기둥 구간으로 형상을 직접 표현하면 이 문제는 없다.
- **AM 필터 ↔ 주조 필터의 대응**: Langelaar 필터는 층마다 "아래층 지지 영역의 max"(팽창형)이다. 한쪽 빼기(single draw) 주조는 "다음 층 단면 ⊆ 현재 층 단면"(단조)이므로 지지 영역을 자기 기둥 1칸으로 좁힌 AM 필터와 같다. **구배 θ** 를 넣으면 "다음 층 단면 ⊆ 현재 층 단면을 Δ·tanθ 만큼 침식"(min/erosion형) 이 된다. Δ=2.5 mm, θ=2° 이면 층당 침식량 0.087 mm 로 격자보다 훨씬 작아, 층별 스텐실로는 표현이 안 되고 누적 오프셋(부호거리/연속 높이)으로만 표현 가능하다.
- **다방향**: 단일 부품에서 "주 빼기 방향 + 국부 측면 코어/슬라이드"를 동시에 최적화하는 학술 방법은 Fu–Saitou(2026)가 가장 가깝다. 상용 Tosca `MID_PLANE=SURFACE`(요소별 빼기 방향 = 가까운 표면 법선, Q5)는 방향을 미리 고정하는 휴리스틱이다.
- 원본 너클에 Y 로 구간이 2개 이상인 기둥이 1,961개 있다는 사실(REPORT 7.5)은 실제 금형이 "Y 2판 + 코어/측면 방향"일 가능성을 시사한다 → 다방향(영역별 높이장, Q6 추론 참조) 확장의 근거.

### Gaps
- Gersborg–Andreasen(2011), Vatanabe et al.(2016), Li et al.(2017 CAD), Wang C(2020), MTO-D(2019), Zhou Y(2022) 의 원문(Springer/Elsevier)은 접근 차단(403·로그인 리디렉트)으로 수식·실패 사례를 직접 확인하지 못했다.
- 밀도법에서 "구배각"을 명시 제약으로 둔 피어리뷰 논문은 찾지 못했다(검색 결과 0에 가까움 — 이는 신호이지 부재의 증명은 아님).
- 2판 금형에서 "고정 평면 분할 vs 최적 분할면"의 질량 이득을 너클 유사 3D 부품으로 정량 비교한 결과는 찾지 못했다(Fu–Saitou 의 예제 수치 미확인).

---

## Q2. 길이척도(두께) 제어: robust(침식/중간/팽창), 기하 제약, 최대 길이척도, level-set 두께 제어, 골격 기반 — 거친 격자에서 8 mm 같은 절대 하한을 얼마나 지키나

### Takeaway
밀도법에서 최소 길이척도의 "엄밀 보장"은 아직 완전한 해법이 없다(Lazarov 2016: "완벽한 정식화는 아직 발견되지 않았다"). robust 3-장(field) 정식화는 위상이 모든 실현에서 같을 때만 길이척도가 보장되고, Zhou et al.(2015) 기하 제약이 이를 명시 제약으로 바꿔 "엄밀"을 주장하지만 필터 반경이 요소 수 개~10개는 돼야 한다. 2.5 mm 격자에서 8 mm(3.2칸)는 상용 소프트웨어 기본 최소 부재(요소 3배)와 같은 수준이라, 우리처럼 0.5–1.0 mm 여유를 두고 최종 형상에서 광선 두께로 검사하는 방식이 업계·문헌 관행과 일치한다.

### Cited Findings
- Wang F, Lazarov BS, Sigmund O (2011, 온라인 2010) "On projection methods, convergence and robust formulations in topology optimization", *SMO* 43 — [doi:10.1007/s00158-010-0602-y](https://doi.org/10.1007/s00158-010-0602-y) [제목만] (robust 3-field 정식화 원전).
- Lazarov BS, Wang F, Sigmund O (2016) "Length scale and manufacturability in density-based topology optimization", *Arch Appl Mech* — [doi:10.1007/s00419-015-1106-4](https://doi.org/10.1007/s00419-015-1106-4), [DTU OA PDF](https://backend.orbit.dtu.dk/ws/files/140201797/main.pdf) [검증, 본문]:
  - "길이척도는 설계 위상이 모든 가능한 실현에서 **변하지 않을 때만** 보장된다"; 광결정·음향·컴플라이언트 메커니즘에서 위상 변화 사례가 보고됨.
  - 표준 robust 정식화에서 길이척도는 "최적화의 **결과**이지 모든 설계에 보장되지 않는다"; Zhou et al.(2015)처럼 명시 제약으로 요구해야 "최종 설계가 최소 길이척도를 가짐이 보장"된다.
  - "최소 길이척도를 부과하는 **완벽한 정식화는 아직 발견되지 않았다**"; Zhou 방식도 제약이 초기 위상에 대해 적용되므로 최적화 중 위상이 바뀔 수 있음.
  - 최대 길이척도: Guest(2009)는 각 점 주변 재료량을 제한(설계변수 수만큼의 국부 제약); 대안으로 band-pass 필터(FFT)와 형태학 연산 — band-pass 방식은 "최대 길이척도가 주파수 영역에서 느슨하게만 정의되는" 한계.
  - robust 정식화가 실무에 덜 쓰이는 주 이유로 계산비용(실현마다 FE 해석)을 듦.
- Zhou M, Lazarov BS, Wang F, Sigmund O (2015) "Minimum length scale in topology optimization by geometric constraints", *CMAME* 293 — [doi:10.1016/j.cma.2015.05.003](https://doi.org/10.1016/j.cma.2015.05.003), [DTU OA PDF](https://backend.orbit.dtu.dk/ws/files/128050147/Minimum_length_scale_in_topology_optimization_by_geometric_constraints.pdf) [검증, 본문]: 필터–임계(filtering-threshold) 체계 위에 값싼 기하 제약 2개를 더해 "**엄밀한(strict) 최소 길이척도**"를 얻고 **추가 FE 해석이 필요 없음**. robust 정식화는 "실현들이 같은 위상일 때만 중간(blueprint) 설계에 길이척도를 부과하고, 길이척도는 사후에만 확인 가능하며 계산비용이 크다"고 비판. 반대로 이 방식은 "길이척도는 보장하나 설계 변동에 대한 강건성은 보장하지 않는다". 예제 필터 반경 R = **요소 10개**, 400×150 요소; 지시 함수가 "최소 한 요소 이상" 값을 갖게 하는 조건을 둠.
- Trillet D, Duysinx P, Fernández E (2021) "Analytical relationships for imposing minimum length scale in the robust topology optimization formulation", *SMO* — [doi:10.1007/s00158-021-02998-w](https://doi.org/10.1007/s00158-021-02998-w), [arXiv:2101.08605](https://arxiv.org/abs/2101.08605) [검증, 초록]: 밀도법에서 솔리드·보이드 최소 크기는 필터·Heaviside 매개변수로 "암묵적으로만" 부과되고 그 값을 찾는 일이 번거롭다 → 최소 길이척도와 매개변수의 **명시적 해석식** 제공, MATLAB 코드 공개. 솔리드·보이드 동시 제어에는 침식·중간·팽창 **3장 모두**가 문제에 관여해야 하며, 컴플라이언스+체적 문제에서는 목적함수는 침식 설계만, 체적 제약은 팽창 설계에 걸면 된다고 결론.
- Hägg L, Wadbro E (2018) "On minimum length scale control in density based topology optimization", *SMO* 58:1015–1032 — [doi:10.1007/s00158-018-1944-0](https://doi.org/10.1007/s00158-018-1944-0) [검증, 본문]: "양의 최소 길이척도를 갖는 집합 = **형태학적으로 열린(open) 집합**", 내부·외부 모두 양의 길이척도 ⇔ "열림이면서 (본질적으로) 닫힘"; 이산 이진 설계에서는 "**열림(opening) = 닫힘(closing)**" 조건. 또한 "open-close/close-open 필터로는 두 상의 길이척도 하한을 **보장할 수 없다**(Schevenels & Sigmund 2016)"고 인용. 예제는 2048×2048 요소의 고해상도.
- Schevenels M, Sigmund O (2016) "On the implementation and effectiveness of morphological close-open and open-close filters for topology optimization", *SMO* — [doi:10.1007/s00158-015-1393-y](https://doi.org/10.1007/s00158-015-1393-y) [제목만; OA].
- Sigmund O (2007) "Morphology-based black and white filters for topology optimization", *SMO* — [doi:10.1007/s00158-006-0087-x](https://doi.org/10.1007/s00158-006-0087-x) [제목만].
- Guest JK, Prévost JH, Belytschko T (2004) *IJNME* — [doi:10.1002/nme.1064](https://doi.org/10.1002/nme.1064) [검증, 초록]: 절점 변수를 최소 길이척도 기반 함수로 요소에 투영해 최소 길이척도 부과(한 상에만).
- Poulsen TA (2003) *IJNME* — [doi:10.1002/nme.694](https://doi.org/10.1002/nme.694) [검증, 초록]: 계산이 싼 단일 제약(값 0 이 이상적)으로 최소 길이척도.
- Fernández E, Yang K, Koppen S, Alarcón P, Bauduin S, Duysinx P (2020) "Imposing minimum and maximum member size, minimum cavity size, and minimum separation distance between solid members in topology optimization", *CMAME* 368:113157 — [doi:10.1016/j.cma.2020.113157](https://doi.org/10.1016/j.cma.2020.113157), [arXiv:2003.00263](https://arxiv.org/abs/2003.00263) [제목만]. 최대 크기 구현 코드: [edofersan/MaximumSize_on_TopOpt_in_PETSc](https://github.com/edofersan/MaximumSize_on_TopOpt_in_PETSc) (Q7).
- Carstensen JV, Guest JK (2018) "Projection-based two-phase minimum and maximum length scale control", *SMO* — [doi:10.1007/s00158-018-2066-4](https://doi.org/10.1007/s00158-018-2066-4) [제목만].
- Li Q, Liang G, Luo Y, Zhang F, Liu S (2022) "An explicit formulation for minimum length scale control in density-based topology optimization", *CMAME* — [doi:10.1016/j.cma.2022.115761](https://doi.org/10.1016/j.cma.2022.115761) [제목만].
- 최대 길이척도: Guest JK (2009) *SMO* — [doi:10.1007/s00158-008-0250-7](https://doi.org/10.1007/s00158-008-0250-7); Lazarov BS, Wang F (2017) *CMAME* — [doi:10.1016/j.cma.2017.02.018](https://doi.org/10.1016/j.cma.2017.02.018); Wu J, Aage N, Westermann R, Sigmund O (2018) 국부 체적 제약 *IEEE TVCG* — [doi:10.1109/TVCG.2017.2655523](https://doi.org/10.1109/tvcg.2017.2655523); Costa G et al. (2019) NURBS 기반 최대 길이척도 *CIRP Ann* — [doi:10.1016/j.cirp.2019.04.048](https://doi.org/10.1016/j.cirp.2019.04.048) [모두 제목만].
- Level-set 두께 제어: Allaire G, Jouve F, Michailidis G (2016) "Thickness control in structural optimization via a level set method", *SMO* 53(6):1349–1382 — [doi:10.1007/s00158-016-1453-y](https://doi.org/10.1007/s00158-016-1453-y) [제목·키워드만: 부호거리함수, 형상미분, 적분 범함수, 위상 변화]. Michailidis 박사논문(2014) 3장은 부호거리함수로 **최대·최소 특징 크기와 부재 간 최소 거리** 3종 제약을 정식화 — [pastel-00937306](https://pastel.hal.science/pastel-00937306) [검증, 초록]. 최소 두께를 "경계점에서 안쪽 법선 방향 선분이 d_min 동안 형상 안에 있는가"로 적분화한다는 세부는 [미검증](HAL 차단).
- 골격 기반: Guo X, Zhang W, Zhong W (2014) "Explicit feature control in structural topology optimization via level set method", *CMAME* — [doi:10.1016/j.cma.2014.01.010](https://doi.org/10.1016/j.cma.2014.01.010); Xia Q, Shi T (2015) "Constraints of distance from boundary to skeleton…", *CMAME* — [doi:10.1016/j.cma.2015.07.015](https://doi.org/10.1016/j.cma.2015.07.015) [제목만].
- Hybrid: Andreasen CS, Elingaard MO, Aage N (2020) "Level set topology and shape optimization by density methods using cut elements with length scale control", *SMO* — [doi:10.1007/s00158-020-02527-1](https://doi.org/10.1007/s00158-020-02527-1) [제목만; OA].
- 필렛 관련(보이드 최소 길이척도 = 오목 모서리 반경): Liu J, Yu H, Ma Y (2016) "Minimum void length scale control in level set topology optimization subject to machining radii", *CAD* — [doi:10.1016/j.cad.2016.09.007](https://doi.org/10.1016/j.cad.2016.09.007) [제목만].
- 상용 기본값(격자 대비): OptiStruct draw 제약의 최소 부재 기본값은 "관련 부품 평균 메시 크기의 **3배**", 사용자 값이 기본값보다 작으면 기본값으로 대체 — [Altair 2025 help](https://2025.help.altair.com/2025/hwsolvers/altair_help/topics/solvers/os/mfg_topology_draw_direction_constraints_r.htm) [검증]. Ansys level-set member size 는 "최대 크기 > 평균 요소 크기 4배"로 메시를 만들라고 권고 — [Ansys help](https://ansyshelp.ansys.com/public/Views/Secured/corp/v242/en/mech_struct_opt/ds_topo_manufact_constraint.html) [검색 요약 기반]. Fusion 은 최소 두께가 "다른 제약을 맞추려고 목표보다 작은 영역이 생길 수 있다"고 명시 — [Autodesk Fusion help](https://help.autodesk.com/cloudhelp/ENU/Fusion-GenerativeDesign/files/GD-CASTING-REF.htm) [검증].

### Inferences
- **우리 방법의 위치**: 리브 폭을 "높이 변수의 p-norm 열림 연산"으로 제어한 것은 Hägg–Wadbro 의 특성화(최소 길이척도 ⇔ 열린 집합)를 2D 윤곽(X–Z) 에 그대로 적용한 셈이라 이론적으로 정합적이다. 다만 그들이 지적하듯 open-close 필터로는 **두 상(솔리드·보이드) 동시 하한이 보장되지 않는다** — 우리 문제에서 보이드 쪽(포켓 폭 = 공구/코어 최소 크기, 오목 필렛)은 아직 제약이 없다.
- **격자 해상도**: 8 mm/2.5 mm = 3.2칸, 12 mm = 4.8칸. 문헌 예제는 필터 반경 R = 10요소(Zhou 2015), 2048² 요소(Hägg 2018)로 길이척도 대비 해상도가 훨씬 높다. 상용 기본(요소 3배)과 같은 수준인 우리 8 mm 조건에서 0.01 % 표본이 6.7 mm 까지 내려간 것은 격자 한계로 설명되며, 정밀하게 맞추려면 (a) 높이·윤곽을 **연속 변수(서브복셀)** 로 바꾸거나(현재 기둥 끝은 이미 연속값; 윤곽만 복셀), (b) 윤곽 경계를 부호거리 기반 레벨셋으로 표현하거나, (c) 최종 단계에 경계 적합 메시 형상 최적화(Allaire 계열 두께 제약, Dapogny–Feppon 메시 진화)를 붙이는 것이 문헌상 대안이다.
- **robust 3-장의 우리 문제 적용성**: 15 케이스 × 3 실현 = FE 해석 3배(우리 반복당 4.3 s → 약 13 s)이고, 높이장에서는 침식/팽창을 "높이·폭 ±δ" 로 정의하면 되므로 구현은 쉽다. 하지만 Zhou(2015) 지적대로 robust 는 길이척도를 사후 확인만 가능 → 우리처럼 두께를 **변수 하한/열림 연산으로 직접 부과**하는 편이 보장 면에서 낫다. robust 의 가치는 오히려 "주조 치수 편차(±1 mm)에 대한 강성 강건성"이다.
- **최대 두께**(Q4 핫스팟과 연결): 높이장에서는 `top−bot ≤ t_max` 와 윤곽 폭 상한으로 매우 싸게 걸 수 있다(Guest 2009 의 "각 점 국부 제약"이 기둥당 1개로 줄어듦).

### Gaps
- Allaire–Jouve–Michailidis(2016) 두께 제약의 실제 수식·수치 한계, Vatanabe(2016)의 최소/최대 부재 투영 세부는 원문 미확인(HAL 의 봇 차단, Elsevier 403).
- "거친 격자에서 절대 최소 두께를 몇 요소면 지킬 수 있나"를 정량 제시한 문헌은 찾지 못했다. Trillet(2021) 해석식이 1D 연속 가정이라 이산 오차를 별도 논의한다는 점까지만 확인.

---

## Q3. Level-set 성형/주조 제약과 분할면 공동 최적화

### Takeaway
Level-set 계열은 경계 법선 n 과 성형 방향 d 의 관계(예: 한쪽 성형에서 경계 어디서나 n·d 의 부호 조건)를 형상미분 속도장 투영이나 협대역 적분 제약으로 부과한다(Allaire–Jouve–Michailidis 2013/2016, Wang–Kang 2017). 두께 제약과 함께 쓰면 단순 속도 투영이 깨져 증강 라그랑지안으로 함께 풀어야 하고, 분할 방향은 Xia et al.(2011)이 level-set 으로 동시 최적화했다. Ansys Mechanical 의 Pull Out Direction 은 Allaire et al.(2016)을 근거로 구현돼 있다.

### Cited Findings
- Allaire G, Jouve F, Michailidis G (2013) "Casting constraints in structural optimization via a level-set method", WCSMO-10 — [HAL hal-01088775](https://hal.archives-ouvertes.fr/hal-01088775) [검증, 초록]: 1단계로 **속도장의 단순 투영**; 최적 형상이 **두께 제약을 위반하면 투영만으로 부족** → 일반 성형 제약과 두께 제어를 동시 적용, **증강 라그랑지안**으로 제약 부과, 3D 예제.
- Allaire G, Jouve F, Michailidis G (2016) "Molding Direction Constraints in Structural Optimization via a Level-Set Method", in *Variational Analysis and Aerospace Engineering* (Springer Optim Appl) — [doi:10.1007/978-3-319-45680-5_1](https://doi.org/10.1007/978-3-319-45680-5_1) [제목만; OA HAL hal-01242945 는 봇 차단으로 열람 실패].
- Michailidis G (2014) 박사논문 "Manufacturing Constraints and Multi-Phase Shape and Topology Optimization via a Level-Set Method", École Polytechnique — [pastel-00937306](https://pastel.hal.science/pastel-00937306) [검증, 초록]: 핵심 도구는 **부호거리함수**; 3장 두께(최대·최소·부재 간 거리), 4장 **성형 방향 제약과 두께 제약의 결합**, 5장 **주조 응고에서 오는 열적 제약**(여러 열 모델).
- Wang Y, Kang Z (2017) "Structural shape and topology optimization of cast parts using level set method", *IJNME* 111(13):1252–1273 — [doi:10.1002/nme.5503](https://doi.org/10.1002/nme.5503) [검증, 초록]: 점별(point-wise) 조건 대신 **재료 경계 근처 협대역(narrowband)의 영역 적분** 형태 주조 제약, level-set 함수 구배로 표현해 해석적 민감도; 속도장 설계변수 + 수리계획법(MMA 류)과 결합; **임의 초기 설계에서 시작 가능**(초기 설계가 주조 조건을 만족할 필요 없음).
- Xia Q, Shi T, Wang MY, Liu S (2011) "Simultaneous optimization of cast part and parting direction using level set method", *SMO* — [doi:10.1007/s00158-011-0690-3](https://doi.org/10.1007/s00158-011-0690-3) [제목만].
- Li H, Li P, Gao L, Zhang L, Wu T (2015, 온라인 2014) "A level set method for topological shape optimization of 3D structures with extrusion constraints", *CMAME* — [doi:10.1016/j.cma.2014.10.006](https://doi.org/10.1016/j.cma.2014.10.006) [제목만].
- AM 오버행의 level-set 대응(방향성 경계 조건이라는 점에서 동형): Allaire G, Dapogny C, Estevez R, Faure A, Michailidis G (2017) *J Comput Phys* — [doi:10.1016/j.jcp.2017.09.041](https://doi.org/10.1016/j.jcp.2017.09.041); Wang Y, Gao J, Kang Z (2018) *CMAME* — [doi:10.1016/j.cma.2018.04.040](https://doi.org/10.1016/j.cma.2018.04.040) [제목만].
- Ansys Mechanical: Pull Out Direction 은 Mixable Density·Level Set·Density Based 에 "전용 장치"로 구현되며 이론 근거로 Allaire et al.(2016)만 인용; one-sided/two-sided; **밀도법 two-sided 는 좌표계 원점을 지나고 축에 수직인 분할면을 자동 부과(고정)**; Level Set 에만 Stamping/No-Hole 옵션; "No-Hole 이어도 **작은 천공이 남을 수 있다**"; "Pull Out 은 가능 영역을 줄여 목적 개선이 작아진다"; 예제 컴플라이언스 손해 two-sided +0.9 %, one-sided +12.1 %, Stamping +11.3 %/+0.45 % — [Ansys 2025 R1 help, Pull Out Direction](https://ansyshelp.ansys.com/public/Views/Secured/corp/v251/en/mech_struct_opt/ds_topo_manufact_const_theory_pull.html) [검증].
- Level-set 메시 진화 튜토리얼(경계 적합 메시에서 형상 최적화): Dapogny C, Feppon F (2023) *Comptes Rendus Math* — [doi:10.5802/crmath.498](https://doi.org/10.5802/crmath.498) [제목만; OA].

### Inferences
- Level-set 성형 제약은 경계가 명시적이라 구배·필렛(곡률 하한)·두께를 **경계 기하량**으로 정확히 표현하기 좋다. 반면 위상 변화(구멍 생성)는 위상 미분/핵생성이 따로 필요해 "새 관통구멍 금지"와는 오히려 궁합이 좋다(구멍을 만들지 않으면 됨). 우리 조건(새 구멍 금지, 단일 덩어리)에서는 **level-set/경계 적합 형상 최적화를 2단계(마감) 최적화로 쓰는 것**이 자연스럽다: 1단계 높이장 결과 → 표면 메시 → 성형 방향 제약 + 두께 제약 + 구배 제약 하의 형상 최적화.
- Allaire 계열이 보여준 "투영만으로는 두께 제약과 충돌" 문제는 우리 높이장에서는 발생하지 않는다(주조성은 매개변수화로, 두께는 변수 하한/열림으로 분리돼 있기 때문). 이 분리는 우리 방법의 구조적 장점이다.
- 분할면 공동 최적화: level-set(Xia 2011)은 방향만, 밀도법(Wang S 2023, Fu–Saitou 2024/2026)은 위치·곡면까지 다룬다. 우리 높이장에서 웹(중간면)이 사실상 분할면 역할을 하므로, **웹 위치를 Y 오프셋 필드(평활 B-스플라인 몇십 개 변수)로 설계 변수화**하면 Fu–Saitou 의 "비평면 분할면"을 높이장 안에서 값싸게 흉내 낼 수 있다(추론).

### Gaps
- Allaire et al.(2016) 성형 장(chapter)의 정확한 제약식(n·d ≥ 0 의 적분/페널티 형태, two-sided 의 분할면 처리)은 HAL 차단으로 원문 확인 실패. Ansys 문서도 수식을 이미지로만 제시.
- Xia et al.(2011) 이 분할 "방향"만 최적화했는지 분할면 위치도 다뤘는지 원문 미확인.

---

## Q4. 응고·급탕(feeding)·핫스팟을 고려한 설계: TO/형상 최적화와 응고 해석 결합, 기하 모듈러스(Chvorinov), 방향성 응고, 기공 기준(Niyama), 계산 가능한 기하 대리지표

### Takeaway
구조 TO 와 응고 해석을 직접 결합한 연구는 드물다: level-set 박사논문의 열 제약(Michailidis 2014), 라이저 위치/형상 TO(Tavakoli–Davami 2008), VW 의 주조 해석 통합 TO(Franke et al. 2017), 그리고 TO 결과를 **중간축 변환(MAT)** 으로 방향성 응고를 검증·수정하는 후처리(Erber et al. 2022)가 대표적이다. 실무적으로는 거리변환(내접구 반경)·기하 모듈러스·MAT 그래프의 "급탕 쪽으로 단조 증가" 조건이 가장 싸고 우리 1 mm 복셀 검사 체인에 바로 넣을 수 있는 대리지표다.

### Cited Findings
- Erber M, Rosnitschek T, Hartmann C, Alber-Laukant B, Tremmel S, Volk W (2022) "Geometry-based Assurance of Directional Solidification for Complex Topology-optimized Castings using the Medial Axis Transform", *Comput-Aided Des* 152:103394 — [doi:10.1016/j.cad.2022.103394](https://doi.org/10.1016/j.cad.2022.103394) [검증, 초록; CC-BY OA]: 알루미늄 주조용 TO 형상의 **방향성 응고를 자동 검증·최적화**; 부피를 **MAT** 로 매개변수화 → **그래프 이론**으로 평가·최적화 → 수정된 표면 파일로 되먹임 → **유한체적 주조 해석**으로 최종 평가. (최적화 루프 안이 아니라 TO 이후 단계.)
- Michailidis (2014) 박사논문 5장: 주조 응고에서 오는 **열적 제약**을 여러 열 모델로 level-set 형상 최적화에 도입 — [pastel-00937306](https://pastel.hal.science/pastel-00937306) [검증, 초록]. 제약의 형태(응고시간/온도 구배 등)는 [미검증].
- Franke T, Fiebig S, Paul K, Vietor T, Sellschopp J (2017) "Topology Optimization with Integrated Casting Simulation and Parallel Manufacturing Process Improvement", WCSMO-12 (Springer) — [doi:10.1007/978-3-319-67988-4_136](https://doi.org/10.1007/978-3-319-67988-4_136) [제목만] (Volkswagen).
- Tavakoli R, Davami P (2008) "Optimal riser design in sand casting process by topology optimization with SIMP method I: Poisson approximation of nonlinear heat transfer equation", *SMO* — [doi:10.1007/s00158-007-0209-0](https://doi.org/10.1007/s00158-007-0209-0); 같은 저자 "…with evolutionary topology optimization", *SMO* (2009) — [doi:10.1007/s00158-008-0282-z](https://doi.org/10.1007/s00158-008-0282-z) [제목만]. (부품이 아니라 **라이저**를 TO; 비선형 열전도를 Poisson 근사.)
- Ravi B, Srinivasan MN (1996) "Casting solidification analysis by modulus vector method", *Int J Cast Met Res* — [doi:10.1080/13640461.1996.11819638](https://doi.org/10.1080/13640461.1996.11819638) [검증, 초록]: 수치해석보다 빠르고 물성 의존이 적은 **기하 기반 응고 분석**을 리뷰하고, 각 점의 최대 열구배 방향으로 **핫스팟과 급탕 경로**를 찾는 방법 제안. Ravi B (2012) 급탕 경로 계산 산업 적용 *Trans IIM* — [doi:10.1007/s12666-012-0187-9](https://doi.org/10.1007/s12666-012-0187-9) [제목만].
- Havlíček F, Elbel T (2011) "Geometrical modulus of a casting and its influence on solidification process", *Archives of Foundry Engineering* — [OpenAlex W2099523914](https://openalex.org/W2099523914) [검증, 초록]: Chvorinov 가 처음 정의한 **기하 모듈러스**(부피/냉각면적)가 응고 제어 판정 기준이며, 응고 진행 중 잔류 용탕 부피가 냉각면보다 빨리 줄어 모듈러스가 일정하지 않다는 점을 분석.
- Pao WKS, Chen X, Lin C (2013) "Optimization of Insulation Padding for Directional Solidification", *J Appl Sci* — [doi:10.3923/jas.2013.321.325](https://doi.org/10.3923/jas.2013.321.325) [검증, 초록]: **중간축(medial axis) 보간**으로 온도 분포와 핫스팟을 간이 예측.
- Zhou J et al. (2016) "Feed paths and hot spots computation based on a time gradient method in casting", *Int J Adv Manuf Technol* — [doi:10.1007/s00170-016-8932-6](https://doi.org/10.1007/s00170-016-8932-6) [제목만].
- Niyama 기준의 한계: Ivanina ES, Monastyrskiy VP, Ershov MY (2022) — Niyama 기준은 **기공 형성의 정성 평가에만 적합**하다고 결론, *Inorg Mater Appl Res* — [doi:10.1134/S2075113322010130](https://doi.org/10.1134/s2075113322010130) [검증, 초록].
- 주조 결함을 구조 해석에 반영: Kwak SY et al. (2008) "Structural analysis considering shrinkage defect of cast part", *Int J Cast Met Res* — [doi:10.1179/136404608X362179](https://doi.org/10.1179/136404608x362179) [검증, 초록 일부].
- AM 쪽 유사 사례(국부 과열을 TO 제약으로): Ranjan R, Ayas C, Langelaar M, van Keulen F (2022) "Controlling local overheating in topology optimization for additive manufacturing", *SMO* — [doi:10.1007/s00158-022-03258-1](https://doi.org/10.1007/s00158-022-03258-1) [제목만; OA].
- CAST(2026)도 "벽·리브 규칙, 공차, **충전과 응고**, 내구성은 공정별 추가 평가가 필요"하다고 범위를 한정 — [arXiv:2610.26309 §6.2](https://arxiv.org/abs/2610.26309) [검증, 본문].

### Inferences
- **계산 가능한 대리지표(우리 `check_cast.py` 1 mm 복셀에 바로 추가 가능)**:
  1. **유클리드 거리변환(EDT)** r(x) = 내접구 반경. 판(두께 t)은 V/A ≈ t/2 = r, 긴 봉(반경 r)은 r/2, 구(반경 r)는 r/3 이므로 국부 모듈러스 M ≈ (1/3~1)·r 로 볼 수 있다(표준 기하; Chvorinov 응고시간 t_s ∝ M² 의 관례식은 이번 세션에서 원문 확인 안 함).
  2. **핫스팟 = EDT 국소 최대(중간축 위의 극대점)**. 리브 교차부·체결 보스 뿌리처럼 "두꺼운 마디가 얇은 벽으로 둘러싸인" 곳이 후보다.
  3. **방향성 응고 조건** = MAT 그래프에서 급탕부(라이저/게이트 위치) 쪽으로 r 이 단조 증가(Erber 2022 의 그래프 접근; Heuvers 원 같은 고전 규칙과 같은 취지 — 고전 규칙 자체는 미검증).
- **최적화 안에 넣는 가장 싼 방법**: 높이장에서 `top−bot ≤ t_max(x)`(웹 Y 두께 상한)과 윤곽 폭 상한(최대 길이척도, Guest 2009 의 기둥 단위 버전)을 두면 고립된 두꺼운 마디 생성을 억제할 수 있다. 다만 너클의 볼조인트·허브 보스는 비설계(동결) 영역이라 핫스팟 대부분은 **설계 영역과 동결 영역의 접합부**에서 생길 것으로 예상되며, 이는 우리가 "체결부 둘레 원본 살 9 mm 유지"로 만든 띠와 겹친다.
- 구상흑연주철은 흑연 팽창 때문에 강·알루미늄과 수축 거동이 달라 핫스팟 민감도가 다를 수 있다 — **[미검증, 일반 주조 지식]**. 실제 판정은 주조 해석(MAGMA/ProCAST/AnyCasting 등)이나 주물업체 검토로 해야 한다.

### Gaps
- 구조 TO 루프 안에서 과도 응고 해석(상변화)을 풀고 Niyama/응고시간 제약을 건 피어리뷰 논문은 찾지 못했다(라이저 TO, 후처리 MAT, level-set 열 제약 정도). Franke et al.(2017) 의 결합 방식은 원문 미확인.
- 구상흑연주철 너클 같은 철계 주물에 대한 TO+응고 사례는 찾지 못했다(검색된 사례는 알루미늄 중심).

---

## Q5. 상용 구현과 매개변수: OptiStruct DRAW, Tosca demold, Inspire, Ansys, SolidWorks, Fusion — 무엇을 강제하고 한계는

### Takeaway
상용 TO 는 모두 "빼기 방향 단조 + (선택) 구멍 금지 + 최소 부재 크기(요소 3배 이상)"의 조합이고, 분할면은 OptiStruct SPLIT·Tosca AUTO·Inspire Split 이 "최적 위치"를 찾고 Ansys 밀도법 two-sided 는 원점 고정이다. 구배는 Tosca 의 pull cone 각(0–20°)과 Fusion 의 최소 구배각만 노출되고, OptiStruct/Ansys 문서에는 구배 언급이 없다. 최소 두께는 Fusion 이 "목표일 뿐 미달 가능"이라고 명시하는 등 어디서도 절대 보장이 아니다.

### Cited Findings
**Altair OptiStruct (DTPL 카드 DRAW)** — [2025 help: Draw Direction Constraints](https://2025.help.altair.com/2025/hwsolvers/altair_help/topics/solvers/os/mfg_topology_draw_direction_constraints_r.htm) [검증], [DTPL bulk](https://help.altair.com/hwsolvers/os/topics/solvers/os/dtpl_bulk_r.htm) [검색 요약 기반]
- SINGLE: 다이 하나가 빼기 방향으로 미끄러져 빠짐(바닥면이 상대 형). SPLIT: 두 다이가 빼기 방향으로 갈라지고 "**두 다이의 분할면은 최적화 중에 최적화된다**".
- NO HOLE: 빼기 방향 관통 구멍 금지; "NO HOLE 에서는 위상이 경계에서 **한 층씩만** 진화할 수 있어" 한 층 제거에 여러 반복이 걸림. 빼기 방향에 수직인 구멍은 허용(DTPL 요약).
- STAMP: SINGLE 과만, 3D 설계 영역에서 셸로 해석 가능한 구조를 강제하며 두께 값 필요(권장 최소 두께 = 평균 메시 3배, DTPL 요약).
- 비설계 영역은 같은 DTPL 카드에 **장애물(OBST)** 로 정의해야 함; OBST 는 DRAW 플래그 없이 쓰면 오류, PSOLID 여야 함(DTPL 요약).
- 최소 부재 기본값 = 평균 메시 3배; 사용자 값이 이보다 작으면 기본값으로 대체. 서로 다른 PSOLID 에 서로 다른 제약 가능(부품별로 다른 빼기 방향을 줄 수 있음을 시사). 구배·다방향 결합에 대한 언급 없음.
- 대칭+빼기 방향 동시 적용 튜토리얼 존재 — [OS-T: 2060](https://help.altair.com/hwsolvers/os/topics/solvers/os/symmetry_and_draw_direction_constraints_applied_simultaneously_r.htm) [제목만].

**Altair Inspire (Shape Controls)** — [Single Draw](https://help.altair.com/inspire/en_us/topics/inspire/structure/draw_single_c.htm), [Split Draw](https://help.altair.com/inspire/en_us/topics/inspire/structure/draw_split_draw_c.htm), [Thickness Constraints](https://help.altair.com/inspire/en_us/topics/inspire/structure/optimization_thickness_constraints.htm) [검색 요약 기반]
- Single Draw: 분할면이 설계 영역 밖; Split Draw: "옵티마이저가 빼기 방향을 따라 분할면의 최적 위치를 정함"(위치 지정 불가); 내부 공동 제거 아이콘(no holes). 두께: 최소 기본 = 평균 요소 3배, 최대 기본 = 최소의 2배, 작은 두께는 계산시간 증가. Shape control 은 최적화에만 적용.

**SIMULIA Tosca Structure (DVCON_TOPO, CHECK_TYPE=CAST)** — [Abaqus/Tosca 2025 문서: Prevention of Undercuts](https://docs.software.vt.edu/abaqusv2025/English/TsoUserMap/tso-c-user-TopOpt-DesArea-Undercut.htm) [검증]
- "지정 요소군의 요소는 **빼기 방향으로 모델에서 제거 가능할 때만** 수정된다"; 판정은 각 요소 중심에서 시작하는 **pull cone** 으로 하며 `ANGLE` 은 **0–20°** 허용(구배/공차 원뿔로 해석 가능 — 해석은 추론).
- `MID_PLANE`: NONE(한 방향), POINT(점+방향으로 고정 중간면, 양방향 탈형), **AUTO("Tosca 가 영역마다 중간면의 최적 위치를 정함")**, SURFACE(요소별 빼기 방향 = 주조군 표면의 가장 가까운 점 법선; 최적화 중 갱신 안 됨; 빼기 방향을 모를 때). 검색 요약에 따르면 AUTO_TIGHT, STAMP 도 있음(문서 버전 차이 가능).
- `ELEMENT_GROUP`(주조군, 설계군의 부분집합)·`CHECK_GROUP`: 주조군 밖이지만 검사군에 든 요소는 **장벽**으로 취급 → 동결 요소가 뒤에 여분 재료를 강제할 수 있어 원치 않으면 검사군에서 뺌.
- `FILTER_MAT=YES`: 매 사이클 후 순수 기하 재료 필터 — 목적값·수렴에 영향, 표준 제약이 부족할 때만 권장. 제조 제약 없이 먼저 돌리고 제약 포함 2차 실행 권장.
- Stuttgart 대학 2024 포스터: Tosca 내장 주조 매개변수화가 void 영역에 고밀도 요소를 남겨 언더컷이 생길 수 있어 요소 체적분율 기반으로 수정 — [IBB 포스터 PDF](https://www.ibb.uni-stuttgart.de/dokumente/abschlussarbeiten/poster/2024/2024-05_Shankar_Poster.pdf) [검색 요약 기반, 학생 포스터].

**Ansys Mechanical** — [Pull Out Direction (2025 R1)](https://ansyshelp.ansys.com/public/Views/Secured/corp/v251/en/mech_struct_opt/ds_topo_manufact_const_theory_pull.html) [검증], [Manufacturing Constraints (2024 R2)](https://ansyshelp.ansys.com/public/Views/Secured/corp/v242/en/mech_struct_opt/ds_topo_manufact_constraint.html) [검색 요약 기반]
- Q3 참조(밀도법 two-sided 는 원점 고정 분할면, level-set 만 Stamping/No-Hole, No-Hole 이어도 작은 천공 가능, 구배 언급 없음). 최대 부재 크기 4 mm 를 함께 걸면 "두꺼운 영역을 얇은 리브(nerves)로 바꿔" 결과가 약간 좋아졌다는 예. 사면체(SOLID187)+Pull Out 에는 Member Size 병용 권고; 대칭과 함께 쓰면 빼기 방향이 대칭면 안에 있어야 함; Pull Out/Extrusion 은 Uniform 과 결합 불가(검색 요약).

**Autodesk Fusion Generative Design (Casting)** — [Casting parameters](https://help.autodesk.com/cloudhelp/ENU/Fusion-GenerativeDesign/files/GD-CASTING-REF.htm) [검증]
- Ejection Direction: X/Y/Z(전역 좌표축) 중 선택, **여러 방향을 고르면 방향마다 별도 결과 세트**를 생성(한 부품의 다방향 금형이 아님). Minimum Draft Angle(빼기 방향에 평행한 면은 구배 필요). Minimum Thickness: "다른 제약을 맞추려고 **목표보다 얇은 영역이 생길 수 있음**". 기본값·범위는 문서에 없음.

**SolidWorks Simulation Topology** — "De-mold Control" PropertyManager 존재 — [SolidWorks 2018 help](https://help.solidworks.com/2018/english/SolidWorks/cworks/hidd_demold_control.htm) [제목만].

### Inferences
| 기능 | OptiStruct | Inspire | Tosca | Ansys | Fusion | 우리 높이장 |
|---|---|---|---|---|---|---|
| 한 방향 언더컷 금지 | SINGLE/SPLIT | Single/Split | CAST | Pull Out | Ejection dir. | 매개변수화로 보장 |
| 분할면 | SPLIT: 최적화 | Split: 최적 위치 | AUTO: 영역별 최적 | 밀도법 2면: 원점 고정 | (문서 없음) | 고정 웹(비평면) |
| 빼기 방향 관통구멍 금지 | NO HOLE(근사, 느림) | No holes 아이콘 | (문서 없음) | Level-set No-Hole(천공 잔존 가능) | (문서 없음) | 골격 띠 윤곽으로 보장 |
| 구배 | 없음 | 없음 | pull cone 0–20° | 없음 | 최소 구배각 | 없음 |
| 최소 두께 | 기본 3×메시 | 기본 3×요소 | (이번에 문서 미확인) | Member size | 목표(미달 가능) | 열림+하한, 격자 정밀도 |
| 다방향 | PSOLID 별 다른 제약 | – | SURFACE 모드 | – | 방향별 별도 결과 | 없음 |

- 상용 중 **"새 관통구멍 금지 + 단일 덩어리 + 한 방향 포켓"을 동시에 보장**하는 것은 없다(모두 근사). 이 세 조건을 매개변수화로 보장한다는 점이 우리 방법의 차별점이고, 반대로 상용이 갖춘 **분할면 최적화·구배(Tosca/Fusion)·부품별 다른 방향(OptiStruct PSOLID 별)** 은 우리에게 없다.

### Gaps
- OptiStruct/Inspire 의 SPLIT 분할면 최적화 알고리즘(평면만인지, 곡면 허용인지), Tosca `ANGLE` 의 정확한 의미(구배 강제인지 판정 공차인지)는 문서에서 확정하지 못했다.
- Fusion 의 구배·두께 기본값, SolidWorks De-mold Control 의 옵션, Ansys 의 구배 지원 여부(문서상 없음)를 최신판으로 재확인하지 못했다.

---

## Q6. 높이장 / "2.5D 두께 분포" 매개변수화와 닮은 문헌 — 구배·필렛은 어떻게 다루나 (+ 우리 방법과의 비교·업그레이드 선택지)

### Takeaway
우리 방법과 가장 닮은 것은 (1) Leiva–Watson–Kosaka(2004, VR&D/GENESIS 계열)의 **분할면에서 양방향으로 자라는 성장 매개변수화**, (2) Kim–Kwon–Kang(2026, CAST)의 **위·아래 깊이 영상 쌍 = 기둥당 재료 한 구간** + FEA 기반 B-스플라인 경계 최적화다. CAST 는 구배를 "깊이장 기울기 상한 |∇D| ≤ cot θ"로 정식화했지만 실험에는 쓰지 않았고, 필렛은 어느 문헌도 높이장 안에서 다루지 않는다. 우리 고유 요소(골격 띠 윤곽으로 창 금지, 열림 연산 리브 폭)는 이들 문헌에 없는 강점이다.

### Cited Findings
- Leiva JP, Watson BC, Kosaka I (2004) "An Analytical Bi-Directional Growth Parameterization to Obtain Optimal Castable Topology Designs", AIAA MAO — [doi:10.2514/6.2004-4596](https://doi.org/10.2514/6.2004-4596) [검증, 초록]: 설계 영역의 매개변수화로 **최적 분할면**을 갖는 주조 가능 위상; 경사 기반; 비정렬 메시; 최소 부재 크기.
- Kim J, Kwon Y, Kang N (2026) "CAST: Cast-Admissible Generative Design and Shape Optimization with Paired Depth Images", arXiv:2610.26309 (cs.LG, 2026-10-19) — [arXiv](https://arxiv.org/abs/2610.26309) [검증, 본문 일부]:
  - "유효한 깊이 쌍 하나가 선택한 금형 열림 방향을 따라 **재료 한 구간**을 정의하므로 그 방향 언더컷이 구성상 배제"; 대신 "그 방향으로 가려진 **내부 공동·특징은 보존하지 못함**"(가려진 영역을 채우면 체적↑·변위↓).
  - FEA 기반 정제: **in-plane 발자국(footprint)은 고정**, 위·아래 경계만 빼기 방향으로 이동; 경계마다 **20×20 cubic B-스플라인 제어격자**(두 경계 800 변위 변수); FEA 전마다 설계 외피로 투영하며 **초기 재료 기둥에 최소 두께 부과**, 고정·하중 인터페이스 복원 및 주변 제어점 고정; 60회 반복.
  - **구배**: 격자 간격 Δx 에서 빼기 축으로부터 잰 구배각 θ 는 이웃 화소 p, q 에 대해 **|D_p − D_q|/Δx ≤ cot θ** 로 표현; 반대쪽 깊이장의 두께 여유를 확인하며 조정하는 예시 알고리즘(S3)을 부록에 제시했으나 "**보고된 실험에는 적용하지 않음**".
  - 빼기 방향에 수직인 장착 구멍은 깊이 재구성이 메우므로 별도 복원.
  - SimJEB 브래킷 200 후보 중 193개 컴플라이언스 감소, 중앙값 −36.8 %(최적화 FEA 모델 기준).
- Zhou Y, Sun Y, Xu S, Wang B (2022) "Variable-height stiffener design using topology optimization with anisotropic filter-based casting constraints", *SMO* 65(11):319 — [doi:10.1007/s00158-022-03428-1](https://doi.org/10.1007/s00158-022-03428-1) [제목·키워드만: variable mapping, Laplace equation, curved shell structures]. 곡면 셸 위 높이 가변 보강재를 이방성 필터 주조 제약으로 — 세부 [미검증].
- Pozo S, Golecki T, Gómez F, Carrión JE, Spencer BF (2023) "Minimum-thickness method for 2.5D topology optimization applied to structural design", *Eng Struct* — [doi:10.1016/j.engstruct.2023.116065](https://doi.org/10.1016/j.engstruct.2023.116065) [제목만].
- Chen YM, Fan KS, Shih BJ (2010) "2.5D Nodal based evolutionary structural optimisation" — 형상·위상·**두께 변화**를 동시에 — [doi:10.1080/02533839.2010.9671678](https://doi.org/10.1080/02533839.2010.9671678) [검증, 초록].
- 프레스(stamping) 계열 방향 밀도장: Yuan Z et al. (2024) "Topology Optimization Method of Stamping Structures Based on the Directional Density Field", *Materials* 17(3):656 — [doi:10.3390/ma17030656](https://doi.org/10.3390/ma17030656) [검증, 초록 일부: 균일 두께·닫힌 공동 없음 요구를 방향 밀도장으로]; Ji W, Bai Y (2025) *CMAME* — [doi:10.1016/j.cma.2025.118288](https://doi.org/10.1016/j.cma.2025.118288) [제목만]. OptiStruct STAMP(Q5)도 같은 계열.
- 그래픽스의 높이장 분해(다방향의 기하학적 해법):
  - Herholz P, Matusik W, Alexa M (2015) "Approximating Free-form Geometry with Height Fields for Manufacturing", *Comput Graph Forum* — [doi:10.1111/cgf.12556](https://doi.org/10.1111/cgf.12556) [제목만; OA MIT].
  - Muntoni A, Livesu M, Scateni R, Sheffer A, Panozzo D (2018) "Axis-Aligned Height-Field Block Decomposition of 3D Shapes", *ACM TOG* — [doi:10.1145/3204458](https://doi.org/10.1145/3204458) [제목만; OA].
  - Nakashima K et al. (2018) "CoreCavity: interactive shell decomposition for fabrication with two-piece rigid molds", *ACM TOG* — [doi:10.1145/3197517.3201341](https://doi.org/10.1145/3197517.3201341) [제목만; OA].
  - Alderighi T et al. (2019) "Volume-aware design of composite molds", *ACM TOG* — [doi:10.1145/3306346.3322981](https://doi.org/10.1145/3306346.3322981) [제목만].
  - Garau L (2026) "Rigid Multi-Piece Molds for Free-Form Shapes: Requirements and Open Challenges", Eurographics STAG — [doi:10.2312/stag.20261033](https://doi.org/10.2312/stag.20261033) [검증, 초록 일부: 각 금형 조각이 충돌 없는 강체 운동으로 빠져야 함].
- 사출성형 분할선·빼기 방향 범위의 기하 판정: Weinstein M, Manoochehri S (1996) *J Mech Des* — [doi:10.1115/1.2826853](https://doi.org/10.1115/1.2826853) [검증, 초록]: 오목/볼록 영역 바깥 법선 상호작용으로 빼기 방향 범위·분할선 위치 결정.
- 구배 일반 지침(다이캐스팅): 외벽 ≥ 약 1°, 내부 공동 ≥ 약 2° — [Wevolver die casting design tips](https://www.wevolver.com/article/die-casting-design-tips) [검색 요약 기반, 제3자 지침; 사형주조 구상흑연주철 값 아님].

### Inferences
**우리 방법 vs 문헌 비교(핵심)**

| 항목 | 우리 높이장(v3_cast8) | CAST 2026 | Leiva 2004 | 밀도법 투영(Gersborg/Vatanabe/상용) |
|---|---|---|---|---|
| 형상 표현 | 2.5 mm 기둥, [bot, top] 1구간, 고정 웹 포함 | 깊이 영상 쌍(B-스플라인 20×20) | 분할면에서 양방향 성장 | 요소 밀도 + 방향 투영 |
| 언더컷(한 방향) | 구성상 0 | 구성상 0 | 구성상 0 [미검증 세부] | 근사(회색·연속법) |
| 내부 공동 | 구성상 0 | 구성상 0(가려진 공동은 메움) | – | 방향 내 0 |
| 새 관통창 | 골격 띠로 구성상 0 | 발자국 고정이라 0 | – | 별도 NO HOLE(근사) |
| 발자국(in-plane) | 설계 변수(골격 띠 폭) | 고정 | 설계 | 설계 |
| 분할면 | 고정 웹 | 고정(선택 방향) | 최적화 | SPLIT/AUTO 최적화 |
| 최소 두께 | 변수 하한 + 열림, 격자 정밀도 | 투영으로 하한 | 최소 부재 | 3×메시 근사 |
| 구배 | 없음 | 식만 제시(미사용) | – | Tosca 원뿔, Fusion |
| 다방향 | 없음 | 없음 | – | Fu–Saitou 2026(사이드 다이) |

**업그레이드 선택지(추론 — 비용·효과 순)**
1. **구배(우선순위 높음, 저비용)**: 높이장에서 구배는 두 종류 벽에 필요 — (a) 포켓/리브 옆벽, (b) 외곽 윤곽 벽. 둘 다 Y 에 평행하므로 "웹에서 멀어질수록 단면이 tanθ 비율로 줄어드는" 조건이다. 수치 감: 리브 높이 H=20 mm, θ=1–3° 면 한쪽 오프셋 0.35–1.05 mm(H=40 mm 면 0.70–2.10 mm)로 **2.5 mm 격자보다 작다**. 따라서 CAST 식(|∇D| ≤ cot θ)을 2.5 mm 격자에 그대로 걸면 cot 2° × 2.5 mm ≈ 72 mm 단차까지 허용돼 사실상 무의미하다. 권장: ① 최적화 중에는 구배로 늘어나는 질량을 **리브 폭에 H·tanθ 를 더한 등가 폭**으로 반영(폭 9 mm 리브, H=20 mm 면 질량 +3.9 %(1°)~+11.6 %(3°)), ② 재구성(등치면 → FreeCAD 솔리드) 단계에서 윤곽·포켓 벽을 웹 기준으로 실제 구배 오프셋, ③ 최소 두께는 구배의 **얇은 끝(웹에서 먼 쪽)** 에서 판정. 근본적으로는 윤곽을 부호거리장/B-스플라인으로 바꾸면 서브복셀 구배가 정확해진다.
2. **분할면(웹) 위치 최적화(중간 비용)**: 웹 중간면을 Y 오프셋 B-스플라인 필드(수십 변수)로 두고 동결 영역 접합 조건을 유지 → Fu–Saitou 의 비평면 분할면, OptiStruct SPLIT, Tosca AUTO 에 해당. 분할면을 설계 변수로 둔 문헌들(Wang S 2023, Fu–Saitou)이 모두 고정 분할면 대비 성능 향상을 동기로 든다(정량 이득은 미확인).
3. **보이드 쪽 길이척도 = 필렛·코어/공구 최소 크기(저비용)**: 현재는 솔리드(리브 폭)만 열림 연산. 포켓(빈 기둥 영역 및 높이 함몰)에 **닫힘(closing) 연산 기반 하한**을 추가하면 오목 모서리 최소 반경(= 필렛 하한)과 좁은 포켓 금지가 같이 들어온다(Hägg–Wadbro: 두 상 동시 하한은 열림=닫힘 조건; open-close 필터만으로는 보장 안 됨 → 제약으로 걸 것). 볼록 모서리 필렛은 리브 폭 열림이 이미 일부 부과.
4. **다방향(고비용)**: 영역 분할 높이장 — 허브 플랜지·암은 Y, 스트럿 클램프/볼조인트 보스 주변은 X 또는 Z 의 별도 높이장으로 두고, 영역 경계에서 연결성(구간 겹침) 제약. 영역 분할 자체는 Herholz(2015)/Muntoni(2018)의 높이장 분해 아이디어나 원본의 다구간 기둥(1,961개) 분포로 정할 수 있다. Fu–Saitou(2026)의 사이드 다이 개념이 문헌상 근거.
5. **두께 정밀도(중간 비용)**: 기둥 끝은 이미 연속값이므로, 윤곽(in-plane 폭)을 연속 부호거리로 바꾸는 것이 8 mm 를 "딱 맞추는" 가장 직접적인 방법. 또는 최종 단계에 경계 적합 형상 최적화(level-set, Q3)로 마감.
6. **응고 대리지표(저비용, 검증용 → 이후 제약)**: Q4 의 EDT/MAT 핫스팟 검사를 `check_cast.py` 에 추가, 필요 시 높이장에 `top−bot ≤ t_max` 상한.

### Gaps
- Leiva et al.(2004)·Zhou Y et al.(2022)·Pozo et al.(2023) 원문을 보지 못해 "높이장형" 매개변수화에서 최소 두께·필렛을 어떻게 다뤘는지 직접 비교하지 못했다.
- CAST 의 구배 알고리즘은 부록 예시일 뿐 검증 결과가 없다. 높이장 표현에서 구배+최소두께+필렛을 함께 강제한 검증 사례는 찾지 못했다.
- 사형주조 구상흑연주철 부품의 표준 구배각·최소 벽 두께 값(예: 규격/주물업체 지침)은 이번 범위에서 확인하지 못했다.

---

## Q7. 주조·빼기 방향·길이척도 제약 TO 의 오픈소스 구현 (링크·언어·라이선스·최근 업데이트·성숙도)

### Takeaway
**주조/빼기 방향 제약을 구현한 공개 저장소는 GitHub 검색에서 찾지 못했다.** 쓸 만한 것은 길이척도·robust·AM 오버행 필터를 가진 범용 프레임워크(pyMOTO, TopOpt_in_PETSc 와 Python 래퍼)와 논문 부속 코드(Trillet 해석식 MATLAB, Fernández 최대 크기 PETSc)다. 주조 제약은 pyMOTO 의 OverhangFilter(지지 스텐실을 자기 기둥으로 좁힘)나 직접 구현으로 만들어야 한다.

### Cited Findings
(GitHub API 메타데이터는 2026-12-12 조회 [검증]; 일부는 API 한도 초과로 README 만 확인)
- **pyMOTO** — [github.com/aatmdelissen/pyMOTO](https://github.com/aatmdelissen/pyMOTO): Python, **MIT**, 마지막 push 2026-12-10, ★52. 예제에 `ex_compliance_overhang.py`(Langelaar AM 필터), `ex_compliance_robust.py`·`ex_compliance_robust_full.py`(robust), `ex_compliance_padding_filter.py`; 모듈 `pymoto/modules/filter.py`. 문서 — [pymoto.readthedocs.io](https://pymoto.readthedocs.io/); v2.0.0(2025-11-25, Zenodo)에서 오버행 각 가변 — [Zenodo](https://zenodo.org/records/17713127) [검색 요약 기반]. 성숙도: 활발히 유지, TU Delft/TNO 계열.
- **TopOpt_in_PETSc** — [github.com/topopt/TopOpt_in_PETSc](https://github.com/topopt/TopOpt_in_PETSc): C++, API 상 라이선스 미표기, push 2026-10-17, ★260. 3D 정렬 격자 컴플라이언스+체적, PETSc ≥3.11 요구; README 가 "제조 필터/제약을 포함한 확장 코드" 로 링크를 둠(링크 대상 미확인). 논문: Aage N, Andreassen E, Lazarov BS (2015) *SMO* — [doi:10.1007/s00158-014-1157-0](https://doi.org/10.1007/s00158-014-1157-0).
- **TopOpt_in_PETSc_wrapped_in_Python** — [github.com/thsmit/TopOpt_in_PETSc_wrapped_in_Python](https://github.com/thsmit/TopOpt_in_PETSc_wrapped_in_Python): Python, **LGPL-2.1**, push 2023-01-25, ★70. README: "**3-field 밀도 투영을 쓰는 robust 정식화**" 및 테스트(`test_michell.py`).
- **MaximumSize_on_TopOpt_in_PETSc** — [github.com/edofersan/MaximumSize_on_TopOpt_in_PETSc](https://github.com/edofersan/MaximumSize_on_TopOpt_in_PETSc): C++, 라이선스 미표기, push 2020-06-06, ★46. 최대 크기 제약 구현(Fernández et al. 2020 계열).
- **Analytical_Min_Size** — [github.com/DenisTri/Analytical_Min_Size](https://github.com/DenisTri/Analytical_Min_Size): MATLAB, 라이선스 미표기, push 2021-07-05, ★4. robust 정식화의 최소 크기–필터/투영 매개변수 관계 코드(Trillet et al. 2021).
- **FEniTop** — [github.com/missionlab/fenitop](https://github.com/missionlab/fenitop): Python(FEniCSx), **GPL-3.0**, push 2024-11-01, ★108 (병렬 TO; 주조 제약 여부 미확인).
- **GPTO** — [github.com/jnorato/GPTO](https://github.com/jnorato/GPTO): MATLAB 기하 투영 TO, 라이선스 미표기, push 2022-08-14, ★31.
- **TopOpt-MMA-Python** — [github.com/arjendeetman/TopOpt-MMA-Python](https://github.com/arjendeetman/TopOpt-MMA-Python): Python, 라이선스 미표기, push 2025-10-11, ★55 (GCMMA-MMA-Python 사용 예).
- DTU 교육용 Python TO 코드 모음 — [topopt.mek.dtu.dk Python codes](https://www.topopt.mek.dtu.dk/Apps-and-software/Topology-optimization-codes-written-in-Python); Ferrari & Sigmund (2020) top99neo/3D — [doi:10.1007/s00158-020-02629-w](https://doi.org/10.1007/s00158-020-02629-w) [제목만; arXiv OA].
- 검색 결과: GitHub 저장소 검색 "topology optimization casting", "draw direction", "casting constraint"(README 포함) 에서 관련 저장소 0건(무관한 Fusion 포트폴리오·PyMAPDL 노트북만) [검증]. 웹 검색에서도 "교육용 TO 코드 중 주조 빼기 방향 제약 구현"은 찾지 못함 — [검색 요약](https://www.topopt.mek.dtu.dk/apps-and-software/topology-optimization-codes-written-in-python).
- Level-set 계열 공개 코드: Dapogny–Feppon(2023) 튜토리얼 — [doi:10.5802/crmath.498](https://doi.org/10.5802/crmath.498) [제목만; 코드 저장소 위치 미확인].

### Inferences
- 우리 GPU SIMP 코드(동결 저장소)에 손대지 않고 쓸 수 있는 것은 **설계 매개변수화 쪽**(높이장 → 밀도) 확장뿐이다. 문헌·오픈소스를 볼 때 구배·분할면·보이드 길이척도는 모두 "밀도로 가는 사상(mapping)" 안에서 구현 가능하므로 솔버 동결 원칙과 충돌하지 않는다.
- pyMOTO 의 robust/오버행 예제는 "주조 필터를 층별 스텐실로 구현할 때 참고"로만 유용하고(구조가 다름), 높이장에는 CAST 의 B-스플라인 깊이장 + 투영 방식이 구현상 더 가깝다(CAST 코드 공개 여부는 미확인).

### Gaps
- GitHub API 한도 초과로 GitLab·Bitbucket·논문 부속 Zenodo(예: Langelaar AM 필터 MATLAB 코드, Gersborg/Vatanabe 코드 유무)는 조사하지 못했다.
- CAST(2026) 코드 공개 여부, Fu–Saitou 코드 공개 여부 미확인.
- TopOpt_in_PETSc README 가 가리키는 "제조 필터/제약 확장" 저장소의 정체와 주조 제약 포함 여부 미확인.

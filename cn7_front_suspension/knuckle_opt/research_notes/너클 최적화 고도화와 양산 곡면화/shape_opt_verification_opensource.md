# Post-TO shape optimization, stress/fatigue verification and constraints, and the open-source CAE ecosystem around CalculiX / FreeCAD / PrePoMax

Research date: 2026-12-12. Scope: what an open-source chain (CalculiX + FreeCAD + PrePoMax + Python) can do after a SIMP/heightfield TO result for a ductile-cast-iron steering knuckle: stress smoothing by node-based shape optimization, stress/fatigue constraints inside TO, fatigue post-assessment, and robust tet meshing. Where a fact was checked directly against a primary artifact (the CalculiX 2.24 HTML manual and test suite were downloaded from dhondt.de and grepped, GitHub/PyPI metadata pulled with `gh`/PyPI JSON on 2026-12-12), this is stated. Claims not verified this session are flagged "UNVERIFIED".

---

## Q1. CalculiX native node-based shape optimization (*DESIGN VARIABLES, *SENSITIVITY, *FEASIBLE DIRECTION, *FILTER, *GEOMETRIC CONSTRAINT, *OBJECTIVE/*CONSTRAINT): versions, docs, test decks, limits, PrePoMax support

### Takeaway
CalculiX (latest ccx 2.24) has a built-in, vertex-morphing-style, surface-node shape-sensitivity chain: coordinate design variables, adjoint/semianalytic sensitivities for MASS, STRAIN ENERGY, displacement norms, eigenvalues and KS-aggregated von Mises/principal stress and PEEQ, explicit or implicit (Helmholtz) sensitivity filters, and a *FEASIBLE DIRECTION step (gradient descent or gradient projection) that writes a mesh-motion deck (`jobname.equ`). It gives one search direction per run, not an optimizer loop: the user must script iterations (ccx → `.equ` mesh-motion run → coordinate update → repeat). All official test decks use C3D8/C3D20R and a single *STATIC load case; C3D10 and multi-load-case use are not demonstrated. No evidence was found that PrePoMax exposes these keywords in its GUI.

### Cited Findings
**Versions and documentation**
- Latest CalculiX is 2.24; the homepage links ccx_2.24.pdf, the HTML manual tarball and the test-example archive, and its acknowledgments credit Franz-Josef Ertl for "sensitivity, feasible direction and robust design analyses". — [CalculiX homepage](https://www.dhondt.de/); [ccx 2.24 manual PDF](https://www.dhondt.de/ccx_2.24.pdf); [HTML manual tarball](https://www.dhondt.de/ccx_2.24.htm.tar.bz2); [test suite](https://www.dhondt.de/ccx_2.24.test.tar.bz2)
- The ccx 2.24 "new features" list has no optimization items. It adds REPAIR ONLY on *REFINE MESH, interface loading and hourglass control for thermal C3D8R. — [new_calc.htm](https://www.dhondt.de/new_calc.htm)
- Version history from the Debian source trees (checked on sources.debian.org; only 2.11, 2.17, 2.20 and 2.23 are packaged, so the exact first versions in between are unknown):
  - ccx 2.11 (2016): already has `sensitivity.c`/`sensitivitys.f`. There is no stress-objective or feasible-direction source, and its manual already documents *DESIGNVARIABLES TYPE=COORDINATE/ORIENTATION. — [Debian ccx 2.11 src](https://sources.debian.org/src/calculix-ccx/2.11-1/ccx_2.11/src/); [ccx 2.11 manual *DESIGNVARIABLES](https://sources.debian.org/data/main/c/calculix-ccx-doc/2.11-1.1/ccx_2.11/doc/ccx/node224.html)
  - ccx 2.17: adds `objective_stress*.f` (stress design response) and `robustdesign.c`. — [Debian ccx 2.17 src](https://sources.debian.org/src/calculix-ccx/2.17-3/ccx_2.17/src/)
  - ccx 2.20: adds `feasibledirection.c` and `sensi_coor.c`, so *FEASIBLE DIRECTION exists by 2.20 but not in 2.17. — [Debian ccx 2.20 src](https://sources.debian.org/src/calculix-ccx/2.20-1/ccx_2.20/src/)
  - ccx 2.23: adds `calcfeasibledirection_gd.f`/`_gp.f`, i.e. the two METHOD options. — [Debian ccx 2.23 src](https://sources.debian.org/src/calculix-ccx/2.23-1/ccx_2.23/src/)
- PrePoMax v1.4.0 (Aug 2023) updated its bundled solver to CalculiX 2.21. The latest stable PrePoMax is v3.0.0 (2 Nov 2026), and v3.0.1 dev is dated 15 Nov 2026. — [PrePoMax downloads](https://prepomax.fs.um.si/downloads/)

**Keyword semantics (ccx 2.24 manual, read from the downloaded HTML; page numbers are the HTML node files)**
- *DESIGN VARIABLES (model definition): TYPE=COORDINATE or ORIENTATION. COORDINATE takes a node set. The nodes "should be part of the surface" and are moved "in a direction locally orthogonal to the structure". Only the first occurrence counts. Example deck: sensitivity_I. — [ccx 2.24 manual, *DESIGN VARIABLES (node267)](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)
- *SENSITIVITY (step) has optional READ/WRITE parameters, only for coordinate design variables. WRITE stores the raw, unfiltered sensitivities of all design nodes in `jobname.sen`, and READ re-reads them for further filtering. STRAIN ENERGY, MASS, ALL-DISP, MISESSTRESS, PS1STRESS, PS3STRESS and EQUIVALENT PLASTIC STRAIN need a preceding *STATIC step, EIGENFREQUENCY needs a *FREQUENCY step, and GREEN needs a *GREEN step. — [manual node344](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)
- *DESIGN RESPONSE (step, NAME required for COORDINATE): for COORDINATE the responses are ALL-DISP, X-/Y-/Z-DISP (root-sum-square of displacements over all nodes or a node set), EIGENFREQUENCY (eigenvalues), MASS (whole or element set), STRAIN ENERGY (whole or element set), MISESSTRESS, PS1STRESS, PS3STRESS, MODALSTRESS and EQUIVALENT PLASTIC STRAIN. The stress and strain maxima use a Kreisselmeier–Steinhauser function f = (1/ρ) ln Σ exp(ρ σ_i/σ̄), with ρ≈10 recommended and target stress σ̄ "not too far away from the actual maximum". Each COORDINATE *DESIGN RESPONSE keyword takes exactly one response function. — [manual node266](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)
- *OBJECTIVE (in a *FEASIBLE DIRECTION step) takes exactly one design response name. TARGET=MIN (default) or MAX. COORDINATE only. Example decks: opt1, opt3. — [manual node329](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)
- *CONSTRAINT takes LE or GE with a relative value and an absolute value. If the absolute value is 0, the initial value is used, e.g. `MASS_RESP,LE,1.,` means mass must not exceed its start value. The allowed responses are ALL-/X-/Y-/Z-DISP, EIGENFREQUENCY, MASS, STRAIN ENERGY, MISESSTRESS, PS1STRESS, PS3STRESS and EQUIVALENT PLASTIC STRAIN. — [manual node246](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)
- *FEASIBLE DIRECTION must be preceded by "one or more *SENSITIVITY steps". METHOD=GRADIENT DESCENT (default) is an interior-point method: the start must be feasible and it stays away from constraint bounds. METHOD=GRADIENT PROJECTION is an active-set method that projects the objective gradient onto the tangent subspace of the active constraints. The output normal motions are normed to max |value| = 1 and scaled by the "mesh modification size" (2nd line), and ccx auto-generates `jobname.equ`, a linear-elastic mesh-motion deck. — [manual node286](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)
- Theory chapter: gradient projection uses c = (I − N(NᵀN)⁻¹Nᵀ) b. Gradient descent uses s = −∇f/‖∇f‖ − ξ ∇g/‖∇g‖, with ξ of 0.9–1.0 recommended, and multiple constraints are assembled with a log-barrier Σ ∇g_i/(−g_i). The derivation is cited to Chen, Bletzinger, Geiser & Wüchner (2019). — [manual node197](https://www.dhondt.de/ccx_2.24.htm.tar.bz2); [Chen et al. 2019, SMO, doi:10.1007/s00158-019-02320-9](https://doi.org/10.1007/s00158-019-02320-9)
- *FILTER (in a *SENSITIVITY step) has TYPE=EXPLICIT (linear hat in a sphere) or IMPLICIT (default; Sobolev/Helmholtz PDE). It also offers BOUNDARY WEIGHTING (ramps sensitivities to 0 toward non-design nodes), EDGE PRESERVATION (keeps sharp corners) and DIRECTION WEIGHTING (weights by normal·normal). The 2nd line gives filter radius and boundary-weighting distance. — [manual node288](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)
- Postprocessing "follows the idea of vertex morphing", with backward filtering of sensitivities onto a control field and forward filtering of the feasible direction back to the nodes. The discrete gradient is converted to a continuous one with the inverse surface mass matrix, and the implicit filter solves (I − ε∇²)s = z, i.e. dG/dz = M_A(K_A+M_A)⁻¹ dG/ds. Filters are cited to Asl & Bletzinger (2023). — [manual node484](https://www.dhondt.de/ccx_2.24.htm.tar.bz2); [Asl & Bletzinger 2023, SMO 66:111, doi:10.1007/s00158-023-03548-2](https://doi.org/10.1007/s00158-023-03548-2)
- Implementation: the MASS sensitivity uses finite differences of a normal perturbation (`objective_mass_dx.f`). Strain energy, displacement and eigenvalue sensitivities use the adjoint/direct formulas DG/Ds = ∂G/∂s + ∂G/∂U·K⁻¹(∂F/∂s − ∂K/∂s·U), with ∂K/∂s·U computed at element level. — [manual node483](https://www.dhondt.de/ccx_2.24.htm.tar.bz2); [manual node196](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)
- *GEOMETRIC CONSTRAINT (in a feasible-direction step) has these types: MAXSHRINKAGE and MAXGROWTH (per node set), PACKAGING (must not grow beyond a bounding node set), and MAXMEMBERSIZE and MINMEMBERSIZE (distance between a node set and an "opposite" node set). The manual's example-file list for it is empty. — [manual node296](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)
- *ROBUST DESIGN, RANDOM FIELD ONLY generates geometric random fields from *GEOMETRIC TOLERANCES and *CORRELATION LENGTH. Example deck: beamprand. — [manual node341](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)

**Worked example and test decks**
- Manual §"Optimization of a simply supported beam" (opt1.inp, opt1.sh, opt2.fbl, opt3.inp): the objective is KS von Mises `MISESSTRESS,DESIGNNODES,10.,100.` under a non-increasing-mass constraint, with `*FILTER,TYPE=EXPLICIT,EDGE PRESERVATION=YES,DIRECTION WEIGHTING=YES` radius 3 and a mesh modification of 0.1. The `.equ` deck imposes the surface motion as *BOUNDARY, keeps sharp edges via equations and lowers the fictitious modulus with distance from the surface. After one iteration the peak Mises dropped from 114 to about 83 MPa. The manual says the procedure is "manual and by no way optimized", and that the mass constraint is linearized and therefore "will not be satisfied exactly". — [manual node23](https://www.dhondt.de/ccx_2.24.htm.tar.bz2)
- The opt1.sh loop: run ccx opt1 → `mv opt1.equ opt2.inp` → run ccx opt2 → `cgx -b opt2.fbl` (add displacements to coordinates) → rename the node file → run ccx opt3. — [ccx 2.24 test suite, opt1.sh](https://www.dhondt.de/ccx_2.24.test.tar.bz2)
- Test decks that use *DESIGN VARIABLES (ccx 2.24 test suite, grepped this session):
  - COORDINATE: beam_sens_freq_coord1/2/3, beam_sens_ps13, beam_sens_stress_coord1 (+_explicit/_implicit), beam_sens_stress_coord2, opt1, opt1dp (PEEQ objective), opt3, planestress3dsens, sens3d, sens_freq_disp_cyc_explicit/implicit, sens_modalstress, sensitivity_I/V/VI/VII, transition.
  - ORIENTATION: contact10, green2, greencyc2, sens_disp_orien(_nlgeom), sens_freq_orien.
  - *FEASIBLE DIRECTION is used only in opt1, opt1dp and opt3. No deck uses *GEOMETRIC CONSTRAINT. Every coordinate deck uses C3D8 or C3D20R (none C3D10), and each has exactly one *STATIC and one *SENSITIVITY step.
  — [ccx 2.24 test suite](https://www.dhondt.de/ccx_2.24.test.tar.bz2)

**Community scripts, tutorials and PrePoMax**
- fandaL/ccx-shape is a "simple shape optimization script which generates nodal shifting according to sensitivities calculated by CalculiX". LGPL-3.0, last push 2020-06-05, 7 stars. Its README (via search snippet) describes adding a DESIGNNODES set plus a SENSITIVITY step to a FreeCAD-generated deck. It reports a stress concentration of 209 → 131 MPa after 30 iterations and warns that overly large shifts distort elements until ccx stops printing sensitivities. — [github.com/fandaL/ccx-shape](https://github.com/fandaL/ccx-shape) (README details via search snippet, not opened in full)
- PrePoMax: none of the searches or PrePoMax manual excerpts found GUI support for *DESIGN VARIABLES, *SENSITIVITY or *FEASIBLE DIRECTION. The v2.2.0 manual's readable outline shows no optimization entries. — [PrePoMax v2.2.0 manual](https://prepomax.fs.um.si/wp-content/uploads/2024/10/PrePoMax-v2.2.0-manual.pdf); [PrePoMax downloads](https://prepomax.fs.um.si/downloads/)
- A PrePoMax forum thread exists on viewing SIMP TO results for CalculiX in PrePoMax (not read). — [PrePoMax discourse #3025](https://prepomax.discourse.group/t/topology-optimization-simp-for-calculix-view-results-in-prepomax/3025)
- Commercial counterparts for comparison:
  - Abaqus/Tosca sensitivity-based shape optimization, where design variables are the signed normal displacements of design nodes (DV_SHAPE). — [Abaqus 2017 Tosca: sensitivity-based shape optimization](https://abaqus-docs.mit.edu/2017/English/TsoUserMap/tso-c-usr-shape-general-sensShape.htm); [Abaqus 2024 DV_SHAPE](https://docs.software.vt.edu/abaqusv2024/English/TsoUserMap/tso-c-usr-shape-desArea-desVar.htm)
  - OptiStruct free-shape: grids move normal to the surface, and the tutorial minimizes max von Mises. Manufacturing constraints include draw direction, extrusion, symmetry, max grow/shrink, side constraints and mesh barriers. Without grid constraints the part thickens. — [Altair OS-T 5020](https://help.altair.com/hwsolvers/os/topics/solvers/os/3d_bracket_using_free_shape_method_r.htm); [Altair OS-T 5060](https://help.altair.com/hwsolvers/os/topics/solvers/os/3d_model_free_shape_with_mfg_constraints_r.htm)

### Inferences
- **Knuckle stress smoothing at constant mass and stiffness maps almost one-to-one onto ccx keywords.**
  - Objective: `MISESSTRESS` (KS, ρ≈10, σ̄ ≈ current peak) on a node set restricted to the hot-spot regions, minus singular nodes at BC/load-application points (the manual itself excludes support nodes).
  - Mass: `MASS,LE,1.,` gives mass ≤ the current mass.
  - Stiffness: one `X-/Y-/Z-DISP` response per load-point node set with `LE,1.,0` keeps each point displacement ≤ its initial value, i.e. point stiffness ≥ the original.
  - Interfaces: bearing bore, strut clamp, ball-joint and tie-rod tapers and brake-caliper bosses stay out of DESIGNNODES and get `BOUNDARY WEIGHTING=YES`.
  - Casting wall: `MINMEMBERSIZE` between opposite wall node sets could hold the 8 mm minimum, but no test deck exercises *GEOMETRIC CONSTRAINT, so treat it as experimental.
- **The 15 load cases are the main unknown.** The manual allows "one or more *SENSITIVITY steps" before *FEASIBLE DIRECTION, but every test deck has one *STATIC + one *SENSITIVITY. One option is a deck with STATIC(LC1) → SENSITIVITY(LC1 responses) → STATIC(LC2) → … → FEASIBLE DIRECTION, which must be tested first. The more robust fallback is to run ccx per load case with `*SENSITIVITY,WRITE` or `*NODE FILE` SEN output. The Python side then reads the filtered per-response sensitivities, solves the direction itself (MMA or SLP on the KS stress + 15 displacement constraints + mass), and feeds the nodal normal motion back through a ccx linear-elastic mesh-motion run modelled on `jobname.equ`.
- C3D10: ccx-shape worked from a FreeCAD-generated deck (normally C3D10), which suggests tets work, but no official test covers tets. The project's gmsh C3D10 meshes should be checked on a small coupon first: sensitivity output (SEN) present, no NaNs, `.equ` generated.
- At 330–525k nodes the extra sensitivity step costs roughly one more factorization per response type, plus the mesh-motion solve. With 14 GB RAM per hmax-3 run, only one ccx process at a time fits in 32 GB.
- The PrePoMax 3 scripting API would be used only to build BCs and export the deck. The optimization keywords would be appended to the exported .inp by text (PrePoMax's "CalculiX keywords" editor exists from memory but is UNVERIFIED here).

### Gaps
- No ccx changelog was found that names the exact first version of *SENSITIVITY with coordinates, the stress responses, *FILTER TYPE=IMPLICIT or *GEOMETRIC CONSTRAINT. Only the Debian-packaged versions (2.11/2.17/2.20/2.23) were checked.
- Whether several *STATIC/*SENSITIVITY pairs (multiple load cases) can feed one *FEASIBLE DIRECTION is undocumented and untested in the suite.
- C3D10 support for coordinate sensitivities and for `.equ` mesh motion is not demonstrated in official tests.
- Whether the MISESSTRESS sensitivity is fully analytic or partly finite-difference was not confirmed. The manual explicitly says MASS uses FD; the stress part of node483 was only partially read.
- PrePoMax 3.0 GUI or scripting support for these keywords: no source found either way.
- Franz-Josef Ertl's TUM dissertation (likely the theory behind the ccx implementation) returned access-denied: [mediatum PDF](https://mediatum.ub.tum.de/doc/1540852/9i8grcblelqcbvjqkjkao6gxt.Dissertation_Ertl_Franz-Josef.pdf). Its title was not confirmed, and OpenAlex had no record.

---

## Q2. Open-source optimization tools built on CalculiX / FreeCAD (BESO, ToOptiX, ccx-shape, helpers)

### Takeaway
The CalculiX-native ecosystem is thin and mostly dormant. BESO (calculix/beso, LGPL-3.0, last push 2025-04) is the only maintained CalculiX TO tool, and it is a stress (failure-index) driven heuristic with multi-load-case support but no manufacturing constraints beyond minimum void size. ToOptiX and ccx-shape are unmaintained since 2019/2020. The useful live pieces are ccx2paraview (frd→vtu), CalculiX-Examples, and, more importantly, the ccx built-in keywords from Q1 and external frameworks (Kratos, Q3).

### Cited Findings
- **BESO.** `github.com/fandaL/beso` now redirects to [calculix/beso](https://github.com/calculix/beso): LGPL-3.0, last push 2025-04-03, 486 stars, "Python code for topology optimization using CalculiX FEM solver". Prerequisites are CalculiX ≥ 2.17, numpy and FreeCAD ≥ 0.18, and Example 4 is a FreeCAD GUI. — [calculix/beso README](https://github.com/calculix/beso)
- BESO's capabilities (wiki "Basic description"):
  - It is a heuristic BESO following Huang & Xie (2008). The element sensitivity number is failure index / effective density, where failure index is stress / allowable.
  - Failing elements can be switched back to stronger states, and iteration stops at the goal mass or when a limit of failing elements is exceeded.
  - Multiple load cases are handled as multiple steps (`OP=NEW` to reset loads).
  - All CalculiX volume, shell, axisymmetric and plane elements are supported, and second-order elements use the first-order volume/CoG approximation.
  - Filters fight checkerboarding (stated "still not perfect") and enforce a minimum void size; "other manufacturing constraints are not implemented".
  - Results are not guaranteed optimal.
  — [BESO wiki: Basic description](https://github.com/calculix/beso/wiki/Basic-description)
- **ToOptiX.** `DMST1990/ToOptiX` redirects to [Foxelmanian/ToOptix](https://github.com/Foxelmanian/ToOptix): no license file, last push 2019-08-05, 54 stars, "Overview of the ToOptix Module and Addons". GPL-2.0 forks (sampaulp/ToOptiX, 2018; ScalableDesign/ToOptiX, 2019) describe "multiphysical topology optimization … combining structural, thermal … load cases". A FreeCAD forum thread links the original repo and a German master's thesis. — [sampaulp/ToOptiX](https://github.com/sampaulp/ToOptiX); [FreeCAD forum: Topology optimization](https://devtalk.freecad.org/t/topology-optimization/13334)
- **ccx-shape.** [fandaL/ccx-shape](https://github.com/fandaL/ccx-shape): LGPL-3.0, last push 2020-06-05, uses ccx *DESIGN VARIABLES/*SENSITIVITY. The fork [ScalableDesign/ccx-shape](https://github.com/ScalableDesign/ccx-shape) was last pushed 2019-02-23.
- **ccx2paraview.** [calculix/ccx2paraview](https://github.com/calculix/ccx2paraview): GPL-3.0, last push 2026-09-21, "frd to vtk/vtu … Generates Mises and Principal components for stress and strain tensors". On PyPI, ccx2paraview 3.2.0 was released 2024-12-19. — [PyPI ccx2paraview](https://pypi.org/project/ccx2paraview/)
- **CalculiX-Examples.** [calculix/CalculiX-Examples](https://github.com/calculix/CalculiX-Examples): MIT, last push 2026-08-28. These are Prof. Martin Kraska's CGX/CCX parametric examples.
- **pycalculix.** PyPI 1.1.4 dates from 2019-11-30, so it is stale. — [PyPI pycalculix](https://pypi.org/project/pycalculix/)
- **FreeCAD.** The FreeCAD core repo is active (last push 2026-12-12, LGPL-2.1). No built-in FreeCAD FEM topology or shape optimization feature was found in this session. BESO is the documented FreeCAD-integrated path. — [FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD); [calculix/beso](https://github.com/calculix/beso)
- **Other repos.** A `gh search repos "calculix shape optimization"` returned no repositories (2026-12-12).

### Inferences
- For this project, BESO matters mainly as a reference for stress-driven (failure-index) material removal with CalculiX on C3D10 and multi-step load cases. It would not replace the in-house GPU SIMP+MMA, which already handles 15 stiffness constraints with a weighted min–max. BESO offers no casting constraints, so it cannot reproduce the 8 mm heightfield result.
- The practical "open-source Tosca" on CalculiX is the ccx-native *SENSITIVITY/*FEASIBLE DIRECTION chain plus a small Python driver of the kind ccx-shape demonstrates, or Kratos ShapeOptimizationApplication used as the optimizer and filter layer with CalculiX as an external analyzer (see Q3).

### Gaps
- Martin Denk's authorship of ToOptiX could not be confirmed from the sources read. The repo owner is "Foxelmanian/DMST1990", and the thesis was not opened.
- No maintained FreeCAD workbench for shape (as opposed to topology) optimization was found.

---

## Q3. Free-form/node-based shape optimization for notch-stress reduction (CAO/SKO, Tosca/OptiStruct, Vertex Morphing, Kratos) and TO → geometry extraction → shape optimization chains

### Takeaway
The open-source state of the art for filtered node-based shape optimization is TUM's Vertex Morphing, implemented in Kratos ShapeOptimizationApplication (BSD, active, Windows wheels 10.4.4 on PyPI). CalculiX's own filter and feasible-direction code follows the same vertex-morphing lineage and cites the same TUM papers. Kratos can drive external responses (`"analyzer": "external"` and an external-analyzer object), so CalculiX-computed values and gradients can be plugged in. Its mesh format (.mdpa) is reachable from Abaqus/CalculiX .inp through meshio. Swierstra–Gupta–Langelaar (2020) is the reference TO → smooth geometry → shape-optimization chain.

### Cited Findings
**Classic notch-stress shape optimization**
- Mattheck & Burkhardt, "A new method of structural shape optimization based on biological growth", Int. J. Fatigue 12 (1990) 185–190. This is the CAO (Computer Aided Optimization) origin paper. — [doi:10.1016/0142-1123(90)90094-U](https://doi.org/10.1016/0142-1123(90)90094-U)
- Schnack, "An optimization procedure for stress concentrations by the finite element technique", IJNME 14 (1979) 115–124. — [doi:10.1002/nme.1620140109](https://doi.org/10.1002/nme.1620140109)

**Vertex Morphing theory**
- Hojjat, Stavropoulou & Bletzinger, "The Vertex Morphing method for node-based shape optimization", CMAME 268 (2014) 494–513. — [doi:10.1016/j.cma.2013.10.015](https://doi.org/10.1016/j.cma.2013.10.015)
- Bletzinger, "A consistent frame for sensitivity filtering and the vertex assigned morphing of optimal shape", SMO 49 (2014) 873–895. — [doi:10.1007/s00158-013-1031-5](https://doi.org/10.1007/s00158-013-1031-5)
- Bletzinger, "Shape Optimization", Encyclopedia of Computational Mechanics, 2nd ed. (2017). — [doi:10.1002/9781119176817.ecm2109](https://doi.org/10.1002/9781119176817.ecm2109)
- Najian Asl & Bletzinger, "The implicit bulk-surface filtering method for node-based shape optimization and a comparison of explicit and implicit filtering techniques", SMO 66:111 (2023), open access. This is the reference the ccx manual cites for its *FILTER. — [doi:10.1007/s00158-023-03548-2](https://doi.org/10.1007/s00158-023-03548-2)
- Chen, Bletzinger, Geiser & Wüchner, "A modified search direction method for inequality constrained optimization problems using the singular-value decomposition of normalized response gradients", SMO (2019). This is the reference for the ccx gradient-descent feasible direction. — [doi:10.1007/s00158-019-02320-9](https://doi.org/10.1007/s00158-019-02320-9)

**Kratos ShapeOptimizationApplication**
- The README says the application implements "the Vertex Morphing method for node-based shape optimization", works with the adjoint sensitivity analysis of StructuralMechanicsApplication and ConvectionDiffusionApplication, and "offers an interface to use external response functions via custom python code". Examples live in KratosMultiphysics/Examples (shape_optimization). — [Kratos ShapeOptimizationApplication README](https://github.com/KratosMultiphysics/Kratos/blob/master/applications/ShapeOptimizationApplication/README.md)
- Contents verified through the GitHub API on 2026-12-12:
  - Algorithms: steepest descent, penalized projection, gradient projection, relaxed gradient projection, trust region, bead optimization and shape-fraction optimization.
  - Geometric response functions: total_volume, plane_based_packaging, mesh_based_packaging, face_angle, surface_normal_shape_change and airfoil_2d.
  - Mesh controllers: basic_updating and with_solver (mesh motion).
  - Analyzers: internal and empty.
  — [algorithms dir](https://github.com/KratosMultiphysics/Kratos/tree/master/applications/ShapeOptimizationApplication/python_scripts/algorithms); [response_functions dir](https://github.com/KratosMultiphysics/Kratos/tree/master/applications/ShapeOptimizationApplication/python_scripts/response_functions); [mesh_controllers dir](https://github.com/KratosMultiphysics/Kratos/tree/master/applications/ShapeOptimizationApplication/python_scripts/mesh_controllers)
- External coupling: `optimizer_factory.CreateOptimizer(optimization_settings, model, external_analyzer=EmptyAnalyzer())`, and the default response setting is `"analyzer": "external"`. Responses flagged `"analyzer": "kratos"` are evaluated internally, everything else by the user-supplied external analyzer. — [optimizer_factory.py](https://github.com/KratosMultiphysics/Kratos/blob/master/applications/ShapeOptimizationApplication/python_scripts/optimizer_factory.py); [analyzer_factory.py](https://github.com/KratosMultiphysics/Kratos/blob/master/applications/ShapeOptimizationApplication/python_scripts/analyzers/analyzer_factory.py)
- Kratos's own structural adjoint responses: linear strain energy, local stress, max stress, nodal displacement, nodal reaction, plus eigenfrequency, mass and strain-energy utilities (finite-difference utility present). — [StructuralMechanics response_utilities](https://github.com/KratosMultiphysics/Kratos/tree/master/applications/StructuralMechanicsApplication/custom_response_functions/response_utilities)
- Kratos repo: last push 2026-12-11, 1,423 stars. The repo describes the license as BSD (GitHub shows NOASSERTION). The repo also contains a newer OptimizationApplication and a TopologyOptimizationApplication. — [KratosMultiphysics/Kratos](https://github.com/KratosMultiphysics/Kratos)
- PyPI: KratosMultiphysics, KratosShapeOptimizationApplication, KratosOptimizationApplication and KratosStructuralMechanicsApplication 10.4.4 were all uploaded 2026-09-28, with `win_amd64` wheels (cp310/cp311 seen). — [PyPI KratosShapeOptimizationApplication](https://pypi.org/project/KratosShapeOptimizationApplication/)
- meshio reads and writes Abaqus (.inp) and "Kratos/MDPA (.mdpa)". — [meshio README](https://github.com/nschloe/meshio)

**TO → geometry extraction → shape optimization chains**
- Swierstra, Gupta & Langelaar, "Automated and Accurate Geometry Extraction and Shape Optimization of 3D Topology Optimization Results", arXiv:2004.05448 (2020). They use an RBF level-set extraction followed by Finite-Cell-Method shape optimization with refined boundary resolution and bounded basis weights. Their motivation: a TO design "loses its optimality or even feasibility as soon as it is translated into a crisp and smooth geometry". OpenAlex lists only the arXiv preprint, with authors Swierstra, Gupta and Langelaar (no van Keulen). An earlier version appeared at NAFEMS 2019. — [arXiv:2004.05448](https://arxiv.org/abs/2004.05448); [NAFEMS 2019 resource](https://www.nafems.org/publications/resource_center/c_oct_19_opt_4/)
- A 2025 arXiv preprint, "Smooth geometry extraction from SIMP topology optimization: Signed distance function approach with volume preservation", appeared in search results. It was not read and is UNVERIFIED beyond its title. — [arXiv:2512.06976](https://arxiv.org/abs/2512.06976)

### Inferences
- **Recommended open-source post-TO stack** (pending a feasibility test):
  1. Extract a smooth surface from the SIMP or heightfield density.
  2. Mesh it robustly into C3D10 (Q5).
  3. In CalculiX, run per-load-case *STATIC + *SENSITIVITY for the KS-Mises response on hot-spot nodes, X/Y/Z-DISP at the 15 load points, and MASS.
  4. Filter and pick the direction with either (a) ccx *FEASIBLE DIRECTION, or (b) Kratos ShapeOpt with an external analyzer that returns the ccx values and gradients, letting Kratos's vertex-morphing mapper, gradient-projection or trust-region algorithm and mesh controller update the geometry.
  5. Repeat.
- Kratos needs its own Python environment. Project rules forbid installing packages into the TO `.venv`, so a separate venv with the 10.4.4 cp310/311 wheels would be required.
- Using Kratos's internal analyzer instead of CalculiX would require re-implementing 15 load cases and BCs in Kratos, which duplicates the PrePoMax chain. The external-analyzer route keeps CalculiX as the single source of truth for FE.
- CAO is easy to implement in CalculiX without any sensitivity code. In its standard description (background knowledge, UNVERIFIED this session), a surface layer is given a pseudo-temperature proportional to (σ_Mises − σ_ref) and a thermal-expansion run grows high-stress zones and shrinks low-stress ones. It suits local fillet and notch smoothing but has no rigorous mass or stiffness constraint handling.
- Kratos's `face_angle` response (name only; semantics UNVERIFIED, likely overhang or face-orientation control) may be a route to draft-angle-like casting constraints in shape optimization.

### Gaps
- Whether Kratos's tet10 solid elements and adjoint max-stress response handle 330–525k-node C3D10 meshes on 32 GB within acceptable time was not checked.
- Full Kratos ShapeOpt documentation (response list semantics, damping, mesh-motion parameters) was not read; only directory listings and factory code were.
- No published end-to-end example of Kratos + CalculiX coupling was found.

---

## Q4. Stress- and fatigue-constrained TO formulations and open codes; how they plug into an MMA-based in-house SIMP

### Takeaway
The mature formulation families are:
- Local constraints with relaxation (Duysinx & Bendsøe 1998).
- Aggregated p-norm/KS constraints, normalized or clustered (Le et al. 2010; Holmberg et al. 2013).
- Augmented-Lagrangian, aggregation-free local constraints (Senhora et al. 2020; PolyStress 2021; 3D at hundreds of millions of constraints in Silva et al. 2021).

Fatigue TO builds on these with S-N/Miner, Sines or Crossland-type criteria, non-proportional loads, rainflow and continuous-time damage (2014–2024). For an H8-voxel MMA code the most directly reusable open reference is the 3D H8 stress-sensitivity MATLAB code of Deng, Vulimiri & To (2021). PolyStress is 2D polygonal MATLAB, and its code is distributed with the paper (no GitHub repo found).

### Cited Findings
**Stress-constrained TO**
- Duysinx & Bendsøe, "Topology optimization of continuum structures with local stress constraints", IJNME 43 (1998) 1453–1478. — [doi:10.1002/(SICI)1097-0207(19981230)43:8<1453::AID-NME480>3.0.CO;2-2](https://doi.org/10.1002/(SICI)1097-0207(19981230)43:8%3C1453::AID-NME480%3E3.0.CO;2-2)
- Le, Norato, Bruns, Ha & Tortorelli, "Stress-based topology optimization for continua", SMO 41 (2010) 605–620. — [doi:10.1007/s00158-009-0440-y](https://doi.org/10.1007/s00158-009-0440-y)
- Holmberg, Torstenfelt & Klarbring, "Stress constrained topology optimization", SMO 48 (2013) 33–47. — [doi:10.1007/s00158-012-0880-7](https://doi.org/10.1007/s00158-012-0880-7)
- Senhora, Giraldo-Londoño, Menezes & Paulino, "Topology optimization with local stress constraints: a stress aggregation-free approach", SMO (2020). Note: this is the actual title; a request text paraphrased it as "a stable formulation with efficient analysis". — [doi:10.1007/s00158-020-02573-9](https://doi.org/10.1007/s00158-020-02573-9)
- Giraldo-Londoño & Paulino, "PolyStress: a Matlab implementation for local stress-constrained topology optimization using the augmented Lagrangian method", SMO 63 (2021) 2065–2097. — [doi:10.1007/s00158-020-02760-8](https://doi.org/10.1007/s00158-020-02760-8)
- da Silva, Aage, Beck & Sigmund, "Three-dimensional manufacturing tolerant topology optimization with hundreds of millions of local stress constraints", IJNME (2021), open access. — [doi:10.1002/nme.6548](https://doi.org/10.1002/nme.6548)
- Deng, Vulimiri & To, "An efficient 146-line 3D sensitivity analysis code of stress-based topology optimization written in MATLAB", Optim. Eng. (2021), open access on arXiv. — [doi:10.1007/s11081-021-09675-3](https://doi.org/10.1007/s11081-021-09675-3); [arXiv:2104.01210](https://arxiv.org/abs/2104.01210)
- Amir, "Efficient stress-constrained topology optimization using inexact design sensitivities", IJNME (2021). Its MATLAB code is public at [odedamir/topopt-stress-inexact-sensitivities](https://github.com/odedamir/topopt-stress-inexact-sensitivities) (last push 2026-08-01). — [doi:10.1002/nme.6662](https://doi.org/10.1002/nme.6662)
- Other public codes from `gh search` (2026-12-12): sharma2409/Stress-Constrained-TopOpt (MATLAB, based on the 99-line code) and pnfernandes/Python-Code-for-Stress-Constrained-Topology-Optimization-in-ABAQUS. No official PolyStress GitHub repository was found; the only hit, OwenNguyen-Civil/PolyStress-Showcase, is unrelated. — [sharma2409/Stress-Constrained-TopOpt](https://github.com/sharma2409/Stress-Constrained-TopOpt); [pnfernandes/…ABAQUS](https://github.com/pnfernandes/Python-Code-for-Stress-Constrained-Topology-Optimization-in-ABAQUS)
- pyMOTO, a "Modular Python framework for topology optimization": MIT, last push 2026-12-10. — [aatmdelissen/pyMOTO](https://github.com/aatmdelissen/pyMOTO)
- The KS aggregation function used by ccx and many TO codes goes back to Kreisselmeier & Steinhauser, "Systematic control design by optimizing a vector performance index", IFAC Proc. (1979). — [doi:10.1016/S1474-6670(17)65584-8](https://doi.org/10.1016/S1474-6670(17)65584-8)

**Fatigue-constrained TO**
- Holmberg, Torstenfelt & Klarbring, "Fatigue constrained topology optimization", SMO 50 (2014) 207–219, open access. — [doi:10.1007/s00158-014-1054-6](https://doi.org/10.1007/s00158-014-1054-6)
- Oest & Lund, "Topology optimization with finite-life fatigue constraints", SMO 56 (2017) 1045–1059. — [doi:10.1007/s00158-017-1701-9](https://doi.org/10.1007/s00158-017-1701-9); [AAU PDF](https://vbn.aau.dk/ws/files/271631747/Oest_Lund_2017_Topology_SMO.pdf)
- Zhang, Le, Gain & Norato, "Fatigue-based topology optimization with non-proportional loads", CMAME 345 (2019) 805–825. — [doi:10.1016/j.cma.2018.11.015](https://doi.org/10.1016/j.cma.2018.11.015)
- Suresh, Lindström, Thore, Torstenfelt & Klarbring, "Topology optimization using a continuous-time high-cycle fatigue model", SMO 61 (2020) 1011–1025. Follow-ups: "Topology optimization for transversely isotropic materials with high-cycle fatigue as a constraint" (SMO 2020) and "Acceleration of continuous-time, high-cycle fatigue constrained problems in topology optimization" (Eur. J. Mech. A/Solids 2022). — [doi:10.1007/s00158-019-02400-w](https://doi.org/10.1007/s00158-019-02400-w); [doi:10.1007/s00158-020-02677-2](https://doi.org/10.1007/s00158-020-02677-2); [doi:10.1016/j.euromechsol.2022.104723](https://doi.org/10.1016/j.euromechsol.2022.104723)
- Chen, Long, Wen & Saeed, "Fatigue-resistance topology optimization of continuum structure by penalizing the cumulative fatigue damage", Adv. Eng. Softw. (2020). — [doi:10.1016/j.advengsoft.2020.102924](https://doi.org/10.1016/j.advengsoft.2020.102924)
- Chen et al., "A fatigue-resistance topology optimization formulation for continua subject to general loads using rainflow counting", SMO (2023). — [doi:10.1007/s00158-023-03658-x](https://doi.org/10.1007/s00158-023-03658-x)
- Gu, Chen, Long & Wang, "Nonlinear fatigue damage constrained topology optimization", CMAME (2024). — [doi:10.1016/j.cma.2024.117136](https://doi.org/10.1016/j.cma.2024.117136)
- Sartorti, Kriegesmann, Hawla & Pedersen, "Topology optimization for fatigue reserve factors", SMO (2024), open access, with Dassault Systèmes co-authors. — [doi:10.1007/s00158-024-03849-0](https://doi.org/10.1007/s00158-024-03849-0)
- Nabaki, Shen & Huang, "Evolutionary topology optimization of continuum structures considering fatigue failure", Mater. Des. (2019). This is a BESO-type fatigue TO. — [doi:10.1016/j.matdes.2019.107586](https://doi.org/10.1016/j.matdes.2019.107586)
- Further recent items found:
  - Zhao et al., "Fail-safe topology optimization considering fatigue", SMO (2023). — [doi:10.1007/s00158-023-03588-8](https://doi.org/10.1007/s00158-023-03588-8)
  - Chen, Monteiro, Koutiri & Favier, "Fatigue-constrained topology optimization using the constrained natural element method", CMAME (2024). — [doi:10.1016/j.cma.2024.116821](https://doi.org/10.1016/j.cma.2024.116821)
  - Teng et al., "Structural Topology Optimization with Local Finite-Life Fatigue Constraints", Mathematics (2023). — [doi:10.3390/math11051220](https://doi.org/10.3390/math11051220)

### Inferences
- **Plugging stress into the existing GPU SIMP (H8, MMA, weighted min–max, 15 stiffness constraints)** follows the Le 2010 / Holmberg 2013 / Deng 2021 pattern:
  - Constraints: add per-load-case (or per load-case cluster) normalized p-norm or KS von Mises constraints, with qp- or ε-relaxation to avoid singular optima. Each aggregated constraint is just one more MMA row.
  - Adjoint cost: one extra adjoint solve per aggregated stress constraint per load case, about 15 extra solves per iteration if one aggregate per load case. On 8 GB GPU memory this probably requires reusing the preconditioner or factorization across RHS.
  - Augmented Lagrangian route: the Senhora/PolyStress approach is aggregation-free but replaces MMA's constraint handling with an AL outer loop. That changes the optimizer, and the project's frozen-core rule makes it an additive option that needs user approval.
- **Fatigue for a knuckle.** Its load spectrum is a set of quasi-static unit load cases scaled by service loads, so a practical first step is a stress-amplitude or Sines/Crossland-type constraint per load case using FKM-derived allowable amplitudes (Q5 material data). That is effectively a stress constraint with a material- and surface-dependent limit. Full rainflow or damage-based TO (Chen 2023, Gu 2024) needs time histories, which the project does not have.
- The voxel stress field near a staircase boundary is unreliable. That is the standard argument for TO with relaxed aggregated stress, followed by body-fitted shape optimization (Q1/Q3) for the final notch stresses, followed by verification on a body-fitted C3D10 mesh.

### Gaps
- PolyStress code distribution channel (supplementary material vs. a lab website) was not verified.
- No open 3D stress-constrained TO code in Python/CuPy for H8 + MMA was found. The 3D references are MATLAB (Deng 2021) or large-scale PETSc-type research codes (Silva 2021; its code availability UNVERIFIED).
- Whether pyMOTO includes stress-response modules was not checked.
- Method details of the fatigue papers above (criteria used, load-history handling) were not read beyond titles and venues.

---

## Q5. Open-source fatigue evaluation for cast iron: pyLife, fatpack, FKM implementations, feeding CalculiX .frd, EN-GJS data

### Takeaway
pyLife (Bosch Research, Apache-2.0, active; 2.3.1 with Windows wheels) is the most complete open fatigue library: rainflow, Wöhler-curve fitting, Miner damage, failure probability, mesh tools (stress gradient, hotspot, mesh mapping), VMAP I/O, and FKM nonlinear plus parts of FKM linear (since 2.3.0). Its FKM-linear constants include a "GJS" material group (f_W,σ = 0.34, f_W,τ = 0.65). Its FKM-nonlinear constants cover only Steel, SteelCast and Al_wrought, although custom materials can be added. pyLife has no CalculiX .frd reader. The route is frd → ccx2paraview (vtu) or ccx *EL PRINT → pandas → pyLife mesh accessors. fatpack (ISC) is a smaller rainflow and S-N tool.

### Cited Findings
- **pyLife repo and package.** [boschresearch/pylife](https://github.com/boschresearch/pylife): Apache-2.0, last push 2026-11-23, 207 stars, "a general library for fatigue and reliability". PyPI pylife 2.3.1 was uploaded 2026-04-28 with win_amd64 wheels. — [PyPI pylife](https://pypi.org/project/pylife/)
- **pyLife features.**
  - Docs: stress (rainflow, load collectives, equivalent stresses), strength ("Damage accumulation, failure probabilities and the FKM guideline, linear and nonlinear"), mesh (stress gradients, hotspot detection, mesh mapping, damage and lifetime across a mesh), and Wöhler fitting by "maximum likelihood or Bayesian methods". — [pyLife docs](https://pylife.readthedocs.io/en/latest/)
  - Modules seen in the source tree: `strength/` (damage_parameter, failure_probability, fatigue, fkm_linear/, fkm_nonlinear/, fkm_load_distribution, meanstress, miner, sn_curve, woehler_fkm_nonlinear), `materiallaws/` (hookeslaw, notch_approximation_law(_seegerbeste), rambgood, woehlercurve), `mesh/` (gradient, hotspot, meshmapping, meshsignal, surface) and `vmap/` (import/export). — [pyLife src tree](https://github.com/boschresearch/pylife/tree/HEAD/src/pylife)
  - CHANGELOG: 2.3.0 "Implement parts of FKM linear guideline", 2.3.1 is a fix release, and "Unreleased" mentions an odbserver (Abaqus .odb access tool). — [pyLife CHANGELOG](https://github.com/boschresearch/pylife/blob/HEAD/CHANGELOG.md)
- **pyLife FKM constants.**
  - FKM-linear: material groups CaseHard_Steel, Stainless_Steel, Forg_Steel, Steel, GS, GJS, GJM, GJL, Al_wrought and Al_cast. GJS has `fw_s` 0.34 and shear `fw_t` 0.650 (GS 0.577, GJM 0.750, GJL 1.000). — [fkm_linear/constants.py](https://github.com/boschresearch/pylife/blob/HEAD/src/pylife/strength/fkm_linear/constants.py)
  - FKM-nonlinear: material groups `Steel`, `SteelCast` and `Al_wrought` only, with values traced to "FKM nonlinear 2019" tables. The source notes later author corrections, e.g. d_RAJ and a_PZ_RAJ per a 2022 e-mail. The class is a singleton "so that custom materials added by" users persist. — [fkm_nonlinear/constants.py](https://github.com/boschresearch/pylife/blob/HEAD/src/pylife/strength/fkm_nonlinear/constants.py)
- **fatpack.** [Gunnstein/fatpack](https://github.com/Gunnstein/fatpack): ISC, last push 2026-03-28, "functions and classes for fatigue analysis of data series". PyPI 0.7.8 dates from 2024-09-06. — [PyPI fatpack](https://pypi.org/project/fatpack/)
- **CalculiX results → Python.** ccx2paraview converts .frd to .vtu with Mises and principal components (GPL-3.0). meshio has no .frd format in its README list but reads and writes Abaqus .inp. — [ccx2paraview](https://github.com/calculix/ccx2paraview); [meshio](https://github.com/nschloe/meshio)
- **Ductile cast iron fatigue data sources found (all open access unless noted):**
  - Fraunhofer LBF study on EN-GJS-400-15 casting skin: only the roughness of the casting skin is typically covered by a reduction factor in design, and this "neglects the influence of discontinuities such as inhomogeneous microstructures, imperfections, pores". — [Fraunhofer publica record](https://publica.fraunhofer.de/entities/publication/dc52c50e-08f6-4b98-ba6a-1f15bec01246)
  - Pelizzari, Campagnolo, Dengo & Meneghetti, "A Master Curve for Fatigue Design of Notched Nodular Cast Iron Components Based on the Local Averaged Strain Energy Density", Materials 17 (2024) 4807. The search snippet relates it to EN-GJS-500-7 off-highway axles. — [doi:10.3390/ma17194807](https://doi.org/10.3390/ma17194807)
  - Zanardi, Mapelli & Barella, "Reclassification of Spheroidal Graphite Ductile Cast Irons Grades According to Design Needs", Int. J. Metalcasting (2020). — [doi:10.1007/s40962-020-00454-x](https://doi.org/10.1007/s40962-020-00454-x)
  - Kutz, Martin & Bührig-Polaczek, "Microstructural Adjustment of the Degenerated Graphite Layer in Ductile Iron for Targeted Evaluation on the Fatigue Properties", Int. J. Metalcasting (2020). — [doi:10.1007/s40962-020-00455-w](https://doi.org/10.1007/s40962-020-00455-w)
  - Pittel, Bleicher, Lipp & Merten, "Production of Efficient Nodular Cast Iron Gears—Considering the Fatigue Strength and Rolling Contact Fatigue Strength Based on the Local Microstructure", Int. J. Metalcasting (2025). — [doi:10.1007/s40962-024-01525-z](https://doi.org/10.1007/s40962-024-01525-z)

### Inferences
- **Practical knuckle post-assessment pipeline:**
  1. Run ccx per unit load case with *EL PRINT/*NODE FILE stresses.
  2. Convert to vtu with ccx2paraview, or parse the .dat.
  3. Build a pandas DataFrame indexed (element_id, node_id) with S11…S23.
  4. Superpose unit cases × service-load amplitudes and mean values.
  5. Apply pyLife equivalent stress, mean-stress correction and the FKM-linear GJS factors, plus the stress gradient (`pylife.mesh.gradient`) for the support effect.
  6. Report utilization per node and hotspot (`pylife.mesh.hotspot`).

  This turns the qualitative "+42–82 % p99.9 Mises" finding into FKM-style degrees of utilization.
- pyLife's FKM-nonlinear path (P_RAM/P_RAJ) has no GJS constants. A local-strain assessment of GJS would need user-supplied cyclic parameters. FKM-linear with GJS is the natural fit for nominal or local elastic stress screening.
- pyLife wheels exist for Windows, but project rules forbid installing into the TO `.venv`, so a separate venv is needed.
- The casting-skin and defect issue (Fraunhofer) argues for a conservative surface factor on as-cast faces, distinct from machined interfaces. The shape-optimized free surfaces of the knuckle will be as-cast.

### Gaps
- The FKM guideline's own tables (edition 7, 2020, or later) for EN-GJS grades, roughness and casting-skin factors were not retrieved. The FKM guideline itself is a paid publication, and no open copy was found.
- Whether pyLife's FKM-linear implementation covers the full component assessment (support factors, roughness, safety factors) or only "parts" (per CHANGELOG) was not checked function-by-function.
- No ready-made CalculiX .frd → pyLife adapter was found.
- Concrete S-N parameters for EN-GJS-500-7 / 600-3 / 700-2 (k, N_D, σ_W) were not collected from the papers above.

---

## Q6. Robust tet meshing for organic/imperfect geometry → CalculiX-ready C3D10 with node sets

### Takeaway
For faceted, organic TO surfaces the robust open options are:
- fTetWild (MPL-2.0, active 2026-09; Windows supported; Python wrapper pytetwild 0.4.2 with Windows wheels), which tolerates imperfect input within an envelope ε.
- gmsh's discrete-geometry route (`classifySurfaces` + `createGeometry`, tutorial t13) to remesh an STL into parametrizable patches and then tet-mesh it.
- mmg (LGPL, v5.8.0) for remeshing and quality improvement.

gmsh can then elevate to second order (`Mesh.SecondOrderLinear` for discrete surfaces) and write Abaqus/CalculiX .inp with node sets per physical group (`Mesh.SaveGroupsOfNodes`). fTetWild's envelope means output faces are not exactly the input faces, so interface node sets must be re-identified geometrically.

### Cited Findings
- **fTetWild repo.** [wildmeshing/fTetWild](https://github.com/wildmeshing/fTetWild): MPL-2.0, last push 2026-09-23, 621 stars. The README says the code was "tested on Linux and Windows". On Windows `mpir.dll` must sit next to `FloatTetwild_bin.exe`. — [fTetWild README](https://github.com/wildmeshing/fTetWild)
- **fTetWild input, output and options** (README):
  - Input: .off/.obj/.stl/.ply triangle meshes. Output: .msh (default, with min dihedral angle stored per element) or .mesh.
  - `-e/--epsr` sets envelope ε = bbox_diag × epsr (default 1e-3). A smaller envelope "preserves features better but also takes longer".
  - Further options: `-l` ideal edge length, `--coarsen`, `--manifold-surface`, `--bg-mesh` (background sizing-field mesh), `--epsr-tags` (per-face envelope sizes), `--smooth-open-boundary`, `--disable-filtering`, and `--tag/--op` for Boolean union, intersection and difference.
  - "The orientation of input faces is as important as the position of their vertices".
  - The README publishes inputs and outputs for the whole Thingi10k (10k model) dataset.
  — [fTetWild README](https://github.com/wildmeshing/fTetWild)
- **fTetWild and TetWild papers and repos.**
  - Hu, Schneider, Wang, Zorin & Panozzo, "Fast tetrahedral meshing in the wild", ACM TOG 39(4) (2020). — [doi:10.1145/3386569.3392385](https://doi.org/10.1145/3386569.3392385); [arXiv:1908.03581](https://arxiv.org/abs/1908.03581)
  - Hu, Zhou, Gao, Jacobson, Zorin & Panozzo, "Tetrahedral meshing in the wild", ACM TOG 37(4) (2018). — [doi:10.1145/3197517.3201353](https://doi.org/10.1145/3197517.3201353)
  - The TetWild repo is GPL-3.0, last push 2023-04-27. — [Yixin-Hu/TetWild](https://github.com/Yixin-Hu/TetWild)
- **pytetwild.** PyPI pytetwild 0.4.2, uploaded 2026-08-17, "Python wrapper of fTetWild", win_amd64 wheels. — [PyPI pytetwild](https://pypi.org/project/pytetwild/)
- **gmsh.** PyPI gmsh 4.15.2 was uploaded 2026-03-24 (GPLv2+) with a win_amd64 wheel. Tutorial t13, "Remeshing an STL file without an underlying CAD model", calls `gmsh.model.mesh.classifySurfaces(angle, includeBoundary, forceParametrizablePatches, curveAngle)` and then `gmsh.model.mesh.createGeometry()`. — [PyPI gmsh](https://pypi.org/project/gmsh/); [gmsh t13.py](https://gitlab.onelab.info/gmsh/gmsh/-/blob/master/tutorials/python/t13.py)
- **gmsh .inp export options.**
  - `Mesh.SaveGroupsOfNodes` saves "groups of nodes for each physical group (for UNV, INP and Tochnog mesh formats)", and negative values select dimensions, e.g. −100 saves only surface groups.
  - `Mesh.SaveGroupsOfElements` works the same way for element groups, and for INP it can skip saving elements of a dimension.
  - With `Mesh.SecondOrderLinear`, new high-order nodes "are inserted by linear interpolation" instead of being snapped to the geometry.
  - The `-reclassify angle` and `-reparam angle` command-line options exist.
  — [gmsh reference manual](https://gmsh.info/doc/texinfo/gmsh.html)
- **mmg.** [MmgTools/mmg](https://github.com/MmgTools/mmg): LGPL ("terms of the GNU Lesser General Public License"), latest release v5.8.0 (2024-10-31), last push 2026-11-05. PyPI PyMMG 1.0.0 (2024-04-01, LGPL-3.0-or-later) ships a win_amd64 wheel. — [mmg README](https://github.com/MmgTools/mmg); [PyPI PyMMG](https://pypi.org/project/PyMMG/)
- **PrePoMax.** PrePoMax 3.0.0 is current (Nov 2026). No source was found on how it handles faceted STEP/STL meshing. — [PrePoMax downloads](https://prepomax.fs.um.si/downloads/)

### Inferences
- **Recommended C3D10 pipeline for TO-derived organic geometry:**
  1. Extract a smooth isosurface (marching cubes plus Taubin smoothing, or a level-set/SDF approach) and repair it.
  2. Run fTetWild (pytetwild) with a small `epsr` (e.g. 2e-4…5e-4 of the bbox diagonal, so tens of microns for a ~400 mm knuckle; value to be tuned) and `--bg-mesh` sizing to refine fillets and hotspots.
  3. Load in gmsh, then `setOrder(2)` with `Mesh.SecondOrderLinear=1` (no CAD to snap to).
  4. Optionally optimize with Netgen or HighOrder.
  5. Define physical surface groups for interfaces by proximity to the original analytic interface features (bore cylinder, taper cones, clamp faces).
  6. Write .inp with `Mesh.SaveGroupsOfNodes=-100` (surface node sets only) so CalculiX/PrePoMax get NSETs.

  This bypasses the PrePoMax Netgen/Gmsh failure on faceted STEP with tens of thousands of faces.
- **An alternative that keeps interfaces exact:** mesh the design domain from the smooth surface with gmsh classify/createGeometry (t13), Boolean-union it with exact CAD interface bosses in gmsh OCC, then tet-mesh. It is less robust than fTetWild on dirty input but gives exact interface surfaces.
- mmg3d can raise mesh quality after a shape-optimization step distorts elements. ccx's `.equ` mesh motion and ccx-shape both warn that large shifts distort elements, so periodic remeshing (mmg or fTetWild) becomes part of the shape-optimization loop.
- fTetWild's envelope tolerance makes the surface deviate from the input by up to ε. For stress hot spots that deviation is negligible compared with SIMP staircase artifacts, but it must be kept well below the shape-update step size.

### Gaps
- No quantitative head-to-head robustness or quality comparison of fTetWild vs gmsh vs Netgen vs mmg on CAD-like organic parts was read. The fTetWild paper reports Thingi10k results, but its numbers were not extracted.
- mmg's level-set discretization mode (`-ls`, turning a density/level-set field into a body-fitted mesh) is known from background knowledge but was not confirmed in the README excerpt read (UNVERIFIED).
- Netgen (standalone or the ngsolve wheel) was not researched this session.
- Whether gmsh's INP writer orders C3D10 mid-side nodes exactly as CalculiX expects was not re-verified. The project already runs gmsh C3D10 → CalculiX successfully, which suggests yes.

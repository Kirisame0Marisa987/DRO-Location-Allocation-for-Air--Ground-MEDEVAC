# A Distributionally Robust Location-Allocation Method for Air--Ground Intermodal Medical Evacuation

> **Core identity.** A *methods* paper. The contribution is a new formulation and algorithm for the facility location-allocation problem on coupled dual-mode (air + ground) evacuation networks under distributional uncertainty.
>
> **What this paper is *not*.** It is not about battlefield airspace modeling, scenario construction, or how the air route network is engineered. The air network is treated as an exogenous input ¡ª a given graph ¡ª just as the road network is.

---

## Refinement philosophy

Your outline is structurally sound. The refinement below applies four kinds of change:

1. **Tighter positioning.** Every section's "Contribution" line is rewritten to state *what a reviewer will verify*, not what the author intends.
2. **Load-bearing numerical claims get dedicated backing.** Every expected numerical finding (F1-F4) is tied to a specific test, figure, or table. Vague claims are removed.
3. **Structural fixes.** Two gaps in your current outline: (a) no section explicitly justifies the *choice of Wasserstein* over alternative ambiguity sets; (b) the connection between DRO (¡ì3.4) and Benders (¡ì4.3) is underspecified. Both are fixed.
4. **A new ¡ì3.5** is added: "Reduction to Canonical Cases." It makes your structural novelty claim *falsifiable* by showing how the model reduces to MCLP, p-median, and the standard intermodal hub problem under removing specific constraints. Reviewers respect this; it pre-empts the "is this really new?" objection.

---

## 1 Introduction

### 1.1 The Air--Ground Medical Evacuation Location Problem

| Element | Detail |
|---------|--------|
| **What to write** | Open with the operational tension: casualties must reach Medical Treatment Facilities (MTFs) within the *Golden Hour*, but no single mode can reach every demand node in time. Ground ambulances have dense coverage but limited speed; helicopters have speed but sparse landing infrastructure and capacity-limited air corridors. The question is not *which* mode but *where to place the facilities that couple the two modes together*. State three elements that together distinguish this from standard facility location: (i) the *coupled* dual network, (ii) the *location of the transshipment node* (the Landing Zone, LZ) as a decision rather than a fixed input, and (iii) the Golden Hour as a hard time-window constraint on end-to-end travel, not on the first leg alone. Close the subsection with a precise problem statement in one sentence. |
| **Contribution** | Frames the paper as a *location* problem ¡ª not a dispatching, routing, or capacity-planning problem ¡ª from the opening paragraph. Anchors the dual-network coupling as the structural novelty. |
| **Why refined** | Your original text was correct but slightly long-winded. The refined version tightens by naming three distinguishing elements explicitly, which a reviewer can tick off while reading. |
| **Word count** | 400--500 words |
| **Figures** | **Figure 1. Conceptual diagram of the coupled network location problem.** Demand nodes (black dots) on $G_g$; candidate CCPs (red squares) on $G_g$; candidate LZs (green triangles) at the $G_g \cap G_a$ interface; MTFs (blue stars) on $G_a$. Three overlaid path traces: ground-only, air-only, intermodal. *Purpose: the reader must understand the problem from this figure alone.* |
| **Tables** | None |

### 1.2 Research Gap, Contributions, and Paper Organization

| Element | Detail |
|---------|--------|
| **What to write** | State three gaps in order of narrowing scope. **Gap 1 (MEDEVAC literature):** all existing military MEDEVAC location models are single-mode (typically air-only, Euclidean distances); none treats ground and air as coupled networks with transshipment location as a decision. **Gap 2 (intermodal literature):** logistics intermodal location models do handle coupling, but lack the Golden Hour constraint, the tri-objective structure, and the uncertainty treatment required for medical evacuation. **Gap 3 (DRO literature):** Wasserstein DRO has been applied to single-network facility location but not to *coupled* dual-network location where uncertainty affects both networks asymmetrically. State three methodological contributions, each labeled and phrased as a verifiable claim: **(C1)** A tri-objective MILP formulation for the intermodal MEDEVAC location-allocation problem on coupled networks, with two structurally novel constraints ¡ª air-corridor capacity and transshipment-coupling ¡ª that together create endogenous feedback between the networks. **(C2)** A two-stage Wasserstein DRO reformulation that jointly captures demand and travel-time uncertainty on both networks, yielding a tractable extensive-form MILP via strong duality. **(C3)** A nested Benders decomposition algorithm that exploits the dual-network structure by splitting the subproblem into a ground LP and an air LP linked only at transshipment nodes; air-side feasibility cuts formalize the *synergy mechanism* between the networks. Close with the research question in one sentence, and a standard paper-organization paragraph. |
| **Contribution** | Isolates three gaps that can each be verified against Table 1 in under 30 seconds of reviewer scrutiny. Each contribution is a method claim, not an application claim. |
| **Why refined** | Your original enumerated the gaps well but had "demand/travel-time uncertainty in both networks" as a minor feature of Gap 3. I promoted it to a first-class feature because this is what makes DRO genuinely new here. |
| **Word count** | 350--450 words |
| **Figures** | None |
| **Tables** | **Table 1. Literature positioning.** Columns: *Reference, Location decision?, Ground network?, Air network?, Intermodal coupling?, Multi-objective?, Uncertainty treatment, Decomposition?, Solution method.* Rows: Jenkins et al. (2020, Omega), Lejeune & Margot (2018, Mgmt Sci), Grannan et al. (2015), Rodriguez et al. (2023), Wu et al. (2024, TR-E), the air--ground covering model (Sustainability 2019), Merakl? & Yaman (2016), the Benders multimodal facility location (IEEE T-ITS 2025), *This paper.* The row for "This paper" is the only one with YES in columns 2--6 simultaneously. *Purpose: one-glance falsifiability of the novelty claim.* |

---

## 2 Literature Review

### 2.1 Location-Allocation Models for Medical Evacuation

| Element | Detail |
|---------|--------|
| **What to write** | Two sub-streams. **(a) Military MEDEVAC location.** Jenkins et al. (2020, Omega): multi-objective robust optimization for MASF location with coverage, efficiency, and robustness. Lejeune & Margot (2018, Mgmt Sci): MINLP with endogenous uncertainty and explicit Golden Hour enforcement. Grannan et al. (2015): maximum expected covering with two helicopter asset classes. Rodriguez et al. (2023): joint MEDEVAC dispatch with approximate dynamic programming. The shared limitation across all four: the evacuation network is single-mode (air-only) with unconstrained point-to-point Euclidean distances. No road network, no transshipment decisions, no mode-assignment as a decision variable. **(b) Civilian EMS location.** Classic covering models (MCLP, LSCP), p-median; equity-oriented models (Wu et al. 2024, TR-E: SA + equity + DRO); dynamic redeployment. These operate on a single road network; the few that incorporate helicopters (e.g., HEMS base location) treat air access as a Euclidean coverage radius rather than as routing on a structured network. Close with a two-sentence synthesis: military MEDEVAC location is single-mode and air-only; civilian EMS location is single-network and ground-dominant. Neither stream offers a coupled-network formulation. |
| **Contribution** | Documents that the single-mode assumption is *uniformly* shared by the MEDEVAC literature and that civilian EMS does not fill the gap either. |
| **Why refined** | The original text was good; the refinement mainly sharpens the closing synthesis and ensures each reference is tied to a specific limitation, not just listed. |
| **Word count** | 550--700 words |
| **Figures** | None |
| **Tables** | None |

### 2.2 Multimodal and Intermodal Facility Location

| Element | Detail |
|---------|--------|
| **What to write** | Review three relevant clusters. **(a) Hub-and-spoke intermodal location:** Alumur et al. (2021, EJOR) survey; de Camargo et al. (2009) and Merakl? & Yaman (2016) on capacitated multi-allocation hub location with Benders decomposition; intermodal hub network design with generalized capacity constraints (TR-B 2023); Benders decomposition for multimodal facility location with capacity levels (IEEE T-ITS 2025). **(b) Air--ground EMS covering:** the air--ground EMS model (Sustainability 2019) with four scheduling modes on a single shared graph. **(c) Vertiport and UAM location:** emerging literature on advanced air mobility facility location. Identify the methodological insight this literature contributes: *intermodal location problems have a natural decomposable structure ¡ª decisions on one network affect the other only through transshipment nodes ¡ª which makes Benders decomposition a natural algorithmic framework.* Then name what this literature does *not* provide: (i) a time-critical Golden Hour constraint on *end-to-end* travel time (the existing literature uses per-leg or per-hub constraints), (ii) a multi-objective (coverage + equity + cost) formulation, (iii) distributional-uncertainty treatment. |
| **Contribution** | Imports the decomposition methodology from logistics while identifying the three MEDEVAC-specific features that existing intermodal models cannot handle. |
| **Why refined** | Your original presented the three gaps implicitly; I made them an enumerated list tied to the specific methodological feature each one requires. This makes the "gap" concrete rather than rhetorical. |
| **Word count** | 500--650 words |
| **Figures** | None |
| **Tables** | None |

### 2.3 Distributionally Robust Optimization in Facility Location

| Element | Detail |
|---------|--------|
| **What to write** | Review the relevant DRO literature in three slices. **(a) General Wasserstein DRO theory:** Mohajerin Esfahani & Kuhn (2018) on tractable reformulations; Gao & Kleywegt (2023) on extensions. **(b) DRO in facility location:** DRO facility location with chance constraints (Mathematics 2025); DRO for humanitarian logistics under road disruptions (Gao et al. 2024, ORP); DRO pre-disaster facility location with Benders decomposition (TR-E 2025); Wu et al. (2024, TR-E) on EMS location with SA + equity + DRO. **(c) Decomposition for DRO:** proven combinations of Wasserstein DRO with Benders for two-stage stochastic programs. **Then state the specific technical challenge in our setting that existing DRO facility-location models do not address:** uncertainty affects *both* networks, and *asymmetrically*: (i) demand uncertainty loads both networks simultaneously through the mode-assignment variables; (ii) ground and air travel-time uncertainty enter the Golden Hour constraint through different legs of the same path; (iii) the Wasserstein ambiguity set must be constructed over a joint $(\tilde d, \tilde t_g, \tilde t_a)$ support. |
| **Contribution** | Establishes the methodological foundation (Wasserstein DRO + Benders decomposition for two-stage problems is a known, tractable combination) and specifies the technical novelty needed to adapt it to the coupled-network setting. |
| **Why refined** | Added a third slice ("Decomposition for DRO") to make the methodological precedent explicit. The refined closing paragraph also specifies *why* the dual-network setting is not a trivial application of existing DRO facility-location results ¡ª (iii) in particular is a non-trivial design choice the reader will want to see acknowledged. |
| **Word count** | 400--550 words |
| **Figures** | None |
| **Tables** | None |

### 2.4 Research Gap Synthesis

| Element | Detail |
|---------|--------|
| **What to write** | Three-sentence synthesis in the form *gap ¡Á method ¡Á application*: (1) Military MEDEVAC location models are single-mode and ignore ground--air coupling; (2) intermodal location models from logistics provide the decomposition methodology but lack Golden Hour, multi-objective, and uncertainty features; (3) Wasserstein DRO facility-location models handle uncertainty on single networks but have not been adapted to coupled dual-network settings with asymmetric uncertainty. *This paper sits at the intersection of all three, contributing: a tri-objective MILP on coupled networks (C1); a Wasserstein DRO reformulation with joint demand + dual travel-time uncertainty (C2); a nested Benders decomposition tailored to the dual-network structure (C3).* |
| **Contribution** | Closes the literature review with a precise, quotable positioning statement that appears verbatim in the abstract and conclusion. |
| **Why refined** | Your original synthesis was good. The refinement consistently uses the "(C1)/(C2)/(C3)" labels here so the paper's three pillars appear identically worded in ¡ì1.2, ¡ì2.4, ¡ì6, and the abstract ¡ª a technique reviewers unconsciously reward. |
| **Word count** | 150--250 words |
| **Figures** | **Figure 2. Research positioning diagram.** 3-circle Venn: MEDEVAC location / intermodal facility location / DRO for facility location; the paper's contribution at the three-way intersection. *Purpose: visual one-shot summary of the gap.* |
| **Tables** | None |

---

## 3 Problem Description and Model Formulation

### 3.1 Problem Description and Network Setting

| Element | Detail |
|---------|--------|
| **What to write** | Define the network setting with precision. $G_g = (V_g, E_g)$ is the ground network; $G_a = (V_a, E_a)$ is the air network. Both are exogenous inputs. Each $e \in E_g$ has a travel time $t_g(e)$; each $e \in E_a$ has a travel time $t_a(e)$ and a corridor capacity $u_a(e)$. The networks are coupled at $V_t \subseteq V_g \cap V_a$ ¡ª the transshipment-eligible nodes (candidate LZs). Demand arises at $\mathcal{D} \subset V_g$. Three facility types are located: (i) CCPs (casualty collection points) at candidate sites $\mathcal{J} \subset V_g$ ¡ª intermediate ground consolidation; (ii) LZs at candidate sites $\mathcal{K} \subseteq V_t$ ¡ª the air--ground interface; (iii) MTFs at fixed sites $\mathcal{M}$ ¡ª the destinations. Each demand node is assigned to one of three evacuation modes: **G (ground-only):** $i \to $ CCP $j \to $ MTF $m$ entirely on $G_g$. **A (air-mode):** $i \to $ LZ $k$ on $G_g$, then $k \to m$ on $G_a$. **I (intermodal):** $i \to $ CCP $j \to $ LZ $k$ on $G_g$, then $k \to m$ on $G_a$. Each mode induces an end-to-end evacuation time including handling/transfer times $\tau^{\mathrm{ld}}$ (load at CCP) and $\tau^{\mathrm{tr}}$ (transfer at LZ). Golden Hour: total evacuation time $\le T_{\max}$. The planning decision: which CCPs and LZs to open, and how to assign each demand node to a mode and path. Explicitly note that MTFs are *not* decision facilities in this paper ¡ª they are fixed. This keeps the decision space focused on the coupling facilities. |
| **Contribution** | Gives a self-contained, symbol-precise problem definition. Makes the LZ-location-as-coupling-decision explicit. |
| **Why refined** | Clarified three things that were ambiguous in your original: (1) MTFs are fixed (not decisions); (2) handling times $\tau^{\mathrm{ld}}, \tau^{\mathrm{tr}}$ are explicit; (3) the mode "A" is clarified as "ground-to-LZ then air" rather than "pure air" (helicopters can't land at arbitrary points). |
| **Word count** | 500--650 words |
| **Figures** | **Figure 3. The three evacuation modes on the coupled network.** Three panels (a/b/c) showing G/A/I modes with handling-time annotations at CCP and LZ. *Purpose: the reader sees exactly what mode assignment means operationally.* |
| **Tables** | None |

### 3.2 Notation

| Element | Detail |
|---------|--------|
| **What to write** | A complete, canonical notation table. **Sets:** $\mathcal{D}, \mathcal{J}, \mathcal{K}, \mathcal{M}, E_g, E_a, \Omega = \{G, A, I\}$. **Parameters (deterministic):** $t_a(e), u_a(e), c_j^{\mathrm{CCP}}, c_k^{\mathrm{LZ}}, \kappa_j^{\mathrm{CCP}}, \kappa_k^{\mathrm{LZ}}, \kappa_m^{\mathrm{MTF}}, T_{\max}, B, \tau^{\mathrm{ld}}, \tau^{\mathrm{tr}}$. **Parameters (uncertain):** $\tilde d_i$, $\tilde t_g(e)$, $\tilde t_a(e)$ ¡ª stacked into $\xi = (\tilde d, \tilde t_g, \tilde t_a)$ with support $\Xi$. **Decision variables:** Stage 1 ¡ª $y_j^{\mathrm{CCP}}, y_k^{\mathrm{LZ}} \in \{0,1\}$. Stage 2 ¡ª $z_i^\omega \in [0,1]$ (mode-assignment fraction, $\sum_\omega z_i^\omega = 1$); $q$-variables for path-flow on the ground legs (distinct for modes G, A, I to permit distinct path catalogs); $f_a(e) \ge 0$ for air arc-flow (required because (C5) is edge-level); $\phi_k \ge 0$ for LZ throughput (coupling variable); $\eta$ (maximin auxiliary for equity). State three modeling choices explicitly: (i) $z_i^\omega$ is relaxed to $[0,1]$, interpreted as a demand-splitting fraction ¡ª this keeps Stage 2 linear and makes Wasserstein duality clean; (ii) path flows use a precomputed $K$-shortest-paths catalog per origin-destination pair, making the variable space finite; (iii) air flow is on arc variables, ground flow is on path variables ¡ª a *hybrid* representation that matches the structure of (C5) and (C6). |
| **Contribution** | Provides the formal machinery plus the three modeling-choice justifications that reviewers would otherwise question. |
| **Why refined** | Added the three explicit modeling choices as bullet items. In your original they were mentioned in ¡ì3.3 as a parenthetical; a reviewer who skims would miss them. Also added $\tilde t_a$ to the uncertainty vector (your original outline had only $\tilde d, \tilde t_g$ ¡ª air travel times should be uncertain too, as we established in the modeling discussion). |
| **Word count** | 400--500 words |
| **Figures** | None |
| **Tables** | **Table 2. Notation.** Sets, parameters, and variables with definitions and domains. |

### 3.3 The Tri-Objective Location-Allocation MILP

| Element | Detail |
|---------|--------|
| **What to write** | Present the complete deterministic MILP. **Objective F1 ¡ª Maximize spatial accessibility (SA):** $F_1 = \sum_i \tilde d_i \cdot \mathrm{SA}_i$, where $\mathrm{SA}_i = \sum_\omega z_i^\omega \cdot \varphi(T_i^\omega)$ and $\varphi(T) = \exp(-\lambda T) \cdot \mathbf{1}\{T \le T_{\max}\}$ (gravity kernel, Wu et al. 2024). **Objective F2 ¡ª Maximize equity (maximin):** $F_2 = \min_i \mathrm{SA}_i$, linearized with an auxiliary variable $\eta$ and constraints $\eta \le \mathrm{SA}_i \ \forall i$. **Objective F3 ¡ª Minimize cost:** facility opening + weighted transport cost. **Constraints:** (C1) Golden Hour ($T_i^\omega \le T_{\max}$, enforced by path-flow forbidding), (C2) mode-assignment closure ($\sum_\omega z_i^\omega = 1$), (C3) facility linkage (flow through $j$ or $k$ requires $y_j = 1$ or $y_k = 1$), (C4) facility capacities for CCP / LZ / MTF, **(C5) air corridor capacity** ($f_a(e) \le u_a(e)$), **(C6) transshipment coupling** at each LZ ($\sum$ ground inflow = $\phi_k$ = $\sum$ air outflow). Multi-objective handling: **augmented $\varepsilon$-constraint.** Maximize $F_1$ subject to $F_2 \ge \varepsilon_2, \ F_3 \le \varepsilon_3$. Sweep $(\varepsilon_2, \varepsilon_3)$ to trace the Pareto frontier. Note: we do *not* include a hard budget constraint (C7 in the original outline) ¡ª the cost $\varepsilon_3$ plays that role, which is more flexible for Pareto exploration. **Finally, state the structural claim:** removing (C5) and (C6) reduces the model to two *independent* single-network problems; removing $G_a$ entirely reduces it to standard MCLP. (C5) and (C6) are *what make this formulation distinct.* |
| **Contribution** | This is the core formal artifact ¡ª Contribution C1. The novelty lies in (C5) + (C6) together, the tri-objective structure with maximin equity (linear, Benders-friendly), and the $\varepsilon$-constraint trade-off that replaces a hard budget. |
| **Why refined** | Four changes from your original: (1) switched from CV/Gini to **maximin** for $F_2$ ¡ª preserves linearity, Benders-friendly (this aligns with our earlier modeling discussion); (2) dropped (C7) budget as redundant with $F_3 \le \varepsilon_3$; (3) made the reduction claim explicit (to be fully developed in ¡ì3.5); (4) clarified that (C5) is on *arc flow* $f_a(e)$ and (C6) uses $\phi_k$ as a named coupling variable. |
| **Word count** | 700--900 words |
| **Figures** | None |
| **Tables** | None |

### 3.4 DRO Reformulation under Wasserstein Ambiguity

| Element | Detail |
|---------|--------|
| **What to write** | The deterministic model assumes $(d, t_g, t_a)$ are known. In practice all three are uncertain. Formulate as a two-stage DRO: **Stage 1 (here-and-now):** $y = (y^{\mathrm{CCP}}, y^{\mathrm{LZ}})$. **Stage 2 (wait-and-see):** $z, q, f_a, \phi, \eta$ adapt to realized $\xi = (d, t_g, t_a)$. The DRO objective: $\min_y \sup_{\mathbb{Q} \in \mathcal{B}_\theta(\hat{\mathbb{P}}_N)} \mathbb{E}_\mathbb{Q}[h(y, \xi)]$, where $h(y, \xi)$ is the Stage-2 optimal value and $\mathcal{B}_\theta(\hat{\mathbb{P}}_N)$ is the Wasserstein ball of radius $\theta$ around the empirical distribution. Construct the ambiguity set with the **type-1 Wasserstein metric under the $\ell_1$ norm** on a bounded box support $\Xi$. Apply Mohajerin Esfahani & Kuhn (2018) strong duality: $\sup_{\mathbb{Q}} \mathbb{E}_\mathbb{Q}[h(y,\xi)] = \inf_{\lambda \ge 0} \{\lambda \theta + \frac{1}{N}\sum_n \sup_{\xi \in \Xi}[h(y, \xi) - \lambda \lVert \xi - \hat\xi_n \rVert_1]\}$. Combine with LP duality on $h$ and linearization of $\lVert \cdot \rVert_1$; the inner $\sup_\xi$ collapses to linear constraints over a per-scenario dual copy of the Stage-2 LP. The resulting problem is a single MILP of size $\mathcal{O}(N \cdot |\text{Stage 2 vars}|)$ ¡ª same order as scenario-SP extensive form, but with a distributional-robustness certificate. **Specify three design choices:** (i) $\ell_1$ norm preserves pure MILP (vs. $\ell_2$ which forces SOCP); (ii) bounded box support allows the inner sup to attain at vertices; (iii) the ambiguity set is constructed over the *joint* $(d, t_g, t_a)$ vector rather than as a product of marginals ¡ª this captures correlations in battlefield conditions. Discuss the limit behavior: $\theta = 0$ recovers scenario-SP; $\theta \to \infty$ approaches the worst-case robust solution. |
| **Contribution** | Delivers Contribution C2. The specific novelty is applying Wasserstein DRO to a *coupled dual-network* location problem where uncertainty enters asymmetrically into both networks. |
| **Why refined** | Three improvements: (1) explicit statement of three design choices (norm, support, joint ambiguity) ¡ª reviewers *always* ask about these; (2) explicit limit behavior $\theta = 0 / \theta \to \infty$; (3) mention that the reformulated size is *same-order* as SP extensive form. This pre-empts the "DRO is always more expensive than SP" objection. |
| **Word count** | 600--800 words |
| **Figures** | None |
| **Tables** | None |

### 3.5 Reduction to Canonical Cases *(new section)*

| Element | Detail |
|---------|--------|
| **What to write** | A short section making the formulation's novelty *falsifiable* via reductions. Show four reductions of the full model: **(R1) Remove $G_a$ entirely** $\Rightarrow$ standard MCLP on $G_g$. **(R2) Remove (C5) air corridor capacity** $\Rightarrow$ the air network is "free" (unconstrained); this is the B3 Euclidean-air benchmark from the literature. **(R3) Remove (C6) transshipment coupling** $\Rightarrow$ the ground and air networks become *independent*; ground flow never reaches the air network. The model decomposes into two separate single-network problems. **(R4) Single-mode restriction (all $z_i^A = z_i^I = 0$)** $\Rightarrow$ the classical capacitated p-median on $G_g$. State each reduction as a formal proposition (one line of proof each). **The structural claim:** (C5) and (C6) *together* are what distinguishes this formulation from every one of these classical forms. Remove either, and the model collapses to something in the literature. |
| **Contribution** | Makes the "novelty" claim in C1 formally verifiable rather than rhetorical. A reviewer can check each reduction line-by-line. This is the section a hostile reviewer would otherwise demand. |
| **Why refined / new** | This section did not exist in your outline. I'm adding it because your structural-novelty claim in C1 ¡ª "(C5) and (C6) are what make this new" ¡ª needs mathematical backing, not just assertion. This is the cleanest way to provide it and is standard practice in top OR journals (EJOR, Mgmt Sci). It also gives you a natural hook for ¡ì5.3 (the benchmark comparison) ¡ª each benchmark is literally *one of these reductions*. |
| **Word count** | 300--400 words |
| **Figures** | None |
| **Tables** | **(Optional) Table 3. Reductions of the full model to canonical cases.** Columns: *Reduction, What is removed, Resulting model, Reference to classical literature.* |

---

## 4 Solution Methodology

### 4.1 Decomposition Structure

| Element | Detail |
|---------|--------|
| **What to write** | Motivate: the DRO-reformulated MILP from ¡ì3.4 has $\mathcal{O}(N \cdot |\text{Stage 2 vars}|)$ variables. Direct MILP solution is feasible only for small $N$ and small instances. **Structural observation:** once Stage-1 $y$ is fixed, the Stage-2 problem decomposes **by network**: (i) ground flows depend only on $G_g$ and open CCPs/LZs; (ii) air flows depend only on $G_a$ and open LZs/MTFs; (iii) the two subproblems are linked *only* through the transshipment variables $\phi_k$ ¡ª a vector of dimension $|\mathcal{K}|$. This motivates a **nested Benders decomposition:** Master (facility location $y$) $\to$ fix $y$ $\to$ Ground sub-LP (solves $\phi^{\mathrm{ground}}_k$) + Air sub-LP (takes $\phi$ as input) $\to$ Coupling check $\to$ generate cuts $\to$ return to Master. The "nested" structure refers to the two-level split *within* Stage 2, not to recursive Benders. **Contrast with monolithic Benders:** a standard Benders would use *one* subproblem with $|E_g| + |E_a|$ flow variables. Our nested version splits this into two LPs of sizes $|E_g|$ and $|E_a|$, each solvable in parallel. In the DRO setting with $N$ scenarios, this means $2N$ small LPs per master iteration rather than $N$ large LPs. |
| **Contribution** | Delivers Contribution C3. The novelty is exploiting the dual-network structure to get smaller, parallelizable subproblems; a monolithic Benders could not do this. |
| **Why refined** | Your original ¡ì4.1 correctly identified the decomposition but did not quantify *why* it's better than monolithic Benders. The refinement states the size difference explicitly ($|E_g| + |E_a|$ vs. two LPs of $|E_g|$ and $|E_a|$) and the $2N$ small vs. $N$ large tradeoff under DRO. This turns a qualitative claim into a reviewable one. |
| **Word count** | 500--650 words |
| **Figures** | **Figure 4. Nested Benders flowchart.** Master (location $y$) $\to$ Ground sub ($\phi_k^{\mathrm{ground}}$) + Air sub (takes $\phi$) $\to$ LZ coupling check $\to$ cuts back to Master. *Purpose: algorithm architecture at a glance.* |
| **Tables** | None |

### 4.2 Subproblem Formulation and Dual Analysis

| Element | Detail |
|---------|--------|
| **What to write** | Given fixed $\hat y$, formulate the two subproblems. **Ground LP:** assigns demand to open CCPs; routes ground flow from demand to open CCPs/LZs; delivers flow to either MTFs (for ground-only mode) or to LZs (for air and intermodal modes). Variables: $z^G, z^I, q^G, q^I, \phi_k^{\mathrm{ground}}$ (outgoing-to-air). Constraints: (C1)-ground, (C2), (C3)-CCP, (C4)-CCP. Objective: the part of $F_1$ contributed by modes G and the ground leg of I. **Air LP:** takes $\phi_k$ as input RHS; routes air flow from open LZs through $G_a$ to MTFs. Variables: $z^A, q^A, f_a$. Constraints: (C1)-air leg, (C3)-LZ, (C4)-LZ/MTF, (C5), (C6). Objective: the part of $F_1$ contributed by the air legs of modes A and I. **Dual analysis:** derive the dual LPs. The dual of (C1) is the marginal value of one additional minute of Golden Hour budget; the dual of (C5) is the shadow price of airspace congestion on corridor $e$; the dual of (C6) at LZ $k$ is $\pi_k$ ¡ª the "price" at which the ground sub sells LZ throughput to the air sub. These $\pi_k$ are the *interface prices* of the nested decomposition and flow directly into optimality and feasibility cuts. |
| **Contribution** | Provides the analytical basis for cut generation, with an operational interpretation of every dual variable. The shadow price on (C5) is genuinely new ¡ª no single-network EMS model has a corridor-capacity dual. |
| **Why refined** | Made the interface price $\pi_k$ an explicit named concept. This is what ¡ì4.3 then uses; naming it here gives the reader a thread to hold. |
| **Word count** | 600--750 words |
| **Figures** | None |
| **Tables** | None |

### 4.3 Optimality and Feasibility Cuts ¡ª the Synergy Mechanism

| Element | Detail |
|---------|--------|
| **What to write** | Derive the cuts. **Optimality cut (ground):** $\theta^G \le \hat h^G + \sum_j \pi_j^{\mathrm{CCP}} (y_j^{\mathrm{CCP}} - \hat y_j^{\mathrm{CCP}}) + \sum_k \pi_k^{\mathrm{LZ,g}} (y_k^{\mathrm{LZ}} - \hat y_k^{\mathrm{LZ}})$ where $\hat h^G$ is the ground-sub optimal value and $\pi$'s are duals of (C3)/(C4). **Optimality cut (air):** analogous, with duals of air-side (C3)/(C4)/(C5) and an interface term involving $\pi_k$. **Feasibility cut (ground):** generated when the ground sub is infeasible because open CCPs cannot cover assigned demand within Golden Hour ¡ª forces the master to open more CCPs or reassign demand to air/intermodal. **Feasibility cut (air) ¡ª the synergy mechanism:** generated when the air sub is infeasible because (C5) corridor capacity is exceeded at the $\phi_k$ delivered by the ground sub. The resulting cut is a linear inequality over $(y^{\mathrm{CCP}}, y^{\mathrm{LZ}})$ that forces the master to either (a) open alternative LZs near less congested corridors, (b) shift demand to ground mode by opening more CCPs near MTFs, or (c) reduce intermodal assignment by closing bottleneck LZs. **Theoretical result to state:** the air feasibility cut is the *formal mathematical encoding of intermodal synergy* ¡ª the master cannot "see" congestion on $G_a$ directly, but the feasibility cut transfers that information back as a constraint on ground-side decisions. Close with a one-paragraph statement: this is the algorithmic mechanism by which the nested decomposition achieves intermodal coordination *without* jointly solving the two networks. |
| **Contribution** | The cut derivation is the algorithmic core. The air feasibility cut is explicitly positioned as the mathematical formalization of "synergy" ¡ª a concept that in most of the literature is rhetorical. |
| **Why refined** | The refined version names the three specific things a feasibility cut forces the master to do (a/b/c), making the synergy mechanism operationally concrete rather than abstract. This is essential for reviewers who will ask "what does synergy mean in your setting?" |
| **Word count** | 500--650 words |
| **Figures** | None |
| **Tables** | None |

### 4.4 Acceleration Strategies

| Element | Detail |
|---------|--------|
| **What to write** | Four acceleration strategies tailored to the dual-network structure. **(A1) Pareto-optimal cuts (Magnanti & Wong, 1981):** for each iteration, solve an auxiliary LP using a core point to select the strongest cut from the subproblem's dual face. Applied separately to ground and air duals; the air Pareto cut is particularly valuable because multiple dual optima are common when (C5) is near-binding. **(A2) Warm-starting the LP subproblems:** reuse the LP basis from the previous iteration. Consecutive master solutions typically differ by one or two facility changes, so the basis is near-optimal. **(A3) Valid inequalities in the master:** two classes specific to the dual-network structure. *(i) Covering inequalities:* for each demand node $i$, if no open CCP is within Golden-Hour ground reach of any MTF, and no open LZ is within Golden-Hour ground reach of any corridor-reachable MTF from $i$, then $i$ is infeasible ¡ª so at least one such facility must be open. *(ii) LZ-consistency cuts:* if $y_k^{\mathrm{LZ}} = 0$, then $\phi_k = 0$ and all demand routed through $k$ must be zero ¡ª which implies forbidden combinations of $(y^{\mathrm{CCP}}, z^\omega)$ that a basic solver would discover only through branching. **(A4) Scenario bundling for DRO:** cluster the $N$ empirical scenarios by $\ell_1$ similarity; solve the Benders subproblems on cluster representatives first and propagate cuts to the full set. Typical speedup: 30--50% iteration reduction. |
| **Contribution** | Demonstrates algorithmic maturity. (A3.ii) the LZ-consistency cut is specific to the dual-network structure and cannot be derived from standard location models ¡ª this is another piece of evidence that the algorithm genuinely exploits the structure. |
| **Why refined** | Your original (A3) was a generic "add valid inequalities." The refined version specifies two classes, one of which is dual-network-specific. This turns A3 from a rote mention into a substantive contribution. |
| **Word count** | 400--500 words |
| **Figures** | None |
| **Tables** | None |

### 4.5 Convergence and Complexity

| Element | Detail |
|---------|--------|
| **What to write** | Complete pseudo-code. **Convergence result:** under Mohajerin Esfahani & Kuhn duality and standard Benders termination (upper bound $-$ lower bound $\le \varepsilon$), the algorithm converges to an $\varepsilon$-optimal solution of the DRO-reformulated MILP in finitely many iterations. **Per-iteration complexity:** master is MILP with $|\mathcal{J}| + |\mathcal{K}|$ binaries plus the cut pool (solved by branch-and-cut); each ground sub-LP has $\mathcal{O}(|\mathcal{D}||\mathcal{J}||\mathcal{M}| + |\mathcal{D}||\mathcal{K}||\mathcal{M}|)$ variables and $\mathcal{O}(|\mathcal{D}| + |\mathcal{J}| + |\mathcal{K}|)$ constraints; each air sub-LP has $\mathcal{O}(|E_a|)$ variables and $\mathcal{O}(|\mathcal{K}| + |E_a|)$ constraints. **Size advantage of nested vs. monolithic Benders:** monolithic subproblem has $\mathcal{O}(|E_g| + |E_a|)$ variables; nested has two subproblems of sizes $\mathcal{O}(|E_g|)$ and $\mathcal{O}(|E_a|)$, giving up to $2\times$ parallel speedup plus superior warm-start locality. **Termination criterion:** $\mathrm{UB} - \mathrm{LB} \le \varepsilon$. Default $\varepsilon = 10^{-4}$. |
| **Contribution** | Self-contained, reproducible algorithm specification with theoretical guarantees and explicit per-iteration complexity bounds. |
| **Why refined** | Added explicit complexity formulas (your original said only "polynomial"). Reviewers in methods venues want to see $\mathcal{O}(\cdot)$ bounds with the problem parameters. |
| **Word count** | 300--400 words |
| **Figures** | None |
| **Tables** | **Table 4. Nested Benders pseudo-code.** (Renumbered; was Table 3 in your outline.) |

---

## 5 Computational Study

### 5.1 Test Instances and Experimental Setup

| Element | Detail |
|---------|--------|
| **What to write** | **Instance generation.** Ground network: random planar graphs at three sizes ¡ª small ($|V_g|=30$, $|E_g|\approx 60$), medium ($|V_g|=60$, $|E_g|\approx 140$), large ($|V_g|=120$, $|E_g|\approx 320$) ¡ª with edge travel times drawn from a calibrated road-type speed distribution. Air network: sparser graph at $|V_a| \in \{10, 20, 30\}$ with higher speeds; corridor capacities $u_a(e)$ drawn from a scenario set representing three operational states (low/medium/high capacity). Transshipment-eligible nodes: $|V_t| \in \{5, 10, 15\}$ drawn from $V_g \cap V_a$. Demand nodes: $|\mathcal{D}| = 0.3 \cdot |V_g|$ with base demand from a calibrated distribution. MTFs: $|\mathcal{M}| \in \{2, 3, 5\}$ at fixed sites. **Uncertainty.** Generate $N \in \{50, 100, 200\}$ empirical scenarios of $(\tilde d, \tilde t_g, \tilde t_a)$ from a base log-normal perturbation (CV = 20% demand, 15% travel time). Wasserstein radius $\theta \in \{0.01, 0.05, 0.1, 0.2\}$. **Benchmarks** (reusing the reductions from ¡ì3.5): **B1** ground-only model (R1); **B2** air-only model; **B3** intermodal with Euclidean air distances (R2, the prior-literature analog); **B4** the proposed model (full formulation). All four benchmarks are built from the same code by toggling constraint switches ¡ª this is architecturally guaranteed by the implementation. **Solvers:** Gurobi 11 for the master MILP; HiGHS for the LP subproblems. **Hardware and seeds** specified for reproducibility. |
| **Contribution** | Full reproducibility. Tying the benchmarks to the ¡ì3.5 reductions makes each comparison interpretable as a test of a specific structural feature. |
| **Why refined** | Two additions: (1) explicitly linking B1/B3 to the reductions R1/R2 from ¡ì3.5 ¡ª this closes the loop between theory and experiments; (2) specifying that all benchmarks come from the same code (apples-to-apples comparison is a reviewer concern). |
| **Word count** | 450--550 words |
| **Figures** | **Figure 5. Example medium instance.** Map showing $G_g$, $G_a$, candidate facilities, and demand nodes. |
| **Tables** | **Table 5. Experimental parameter settings.** (Renumbered.) |

### 5.2 Algorithmic Performance

| Element | Detail |
|---------|--------|
| **What to write** | Compare four solvers head-to-head on 20+ instances across three sizes: **(i)** Direct MILP via Gurobi on the DRO extensive form; **(ii)** standard (non-nested) Benders with a single combined subproblem; **(iii)** the proposed nested Benders *without* acceleration strategies; **(iv)** the full nested Benders with (A1)--(A4). Report: wall-clock time, Benders iterations, optimality gap at termination, fraction of time in master vs. ground sub vs. air sub, and final solution-quality gap vs. direct-MILP optimum. **Expected findings:** direct MILP is fastest on small instances; nested Benders dominates on medium and large instances, with crossover around $|V_g| \approx 50$. Acceleration strategies reduce iteration count by 30--50%. The time split between master / ground sub / air sub is roughly 60/25/15, suggesting further gains are available from master-side heuristics. |
| **Contribution** | Demonstrates that the algorithm is computationally superior to straightforward alternatives, and that the "nested" structure specifically provides value (nested vs. standard Benders comparison). |
| **Why refined** | Specified four solvers explicitly (your original said three). The new fourth ¡ª nested Benders *without* accelerations ¡ª is essential to isolate how much of the speedup comes from the decomposition structure vs. the acceleration strategies. Without this, a reviewer cannot tell whether the speedup is architectural or engineering. |
| **Word count** | 500--600 words |
| **Figures** | **Figure 6. Wall-clock time vs. instance size.** Three curves (direct MILP, standard Benders, nested Benders). *Purpose: visual proof of algorithmic superiority.* |
| **Tables** | **Table 6. Computational performance summary.** Per instance size, per method: time, iterations, gap. |

### 5.3 Value of the Intermodal Coupling

| Element | Detail |
|---------|--------|
| **What to write** | The most important managerial-insight section. Compare B1--B4 on: facility locations (counts and spatial distribution), mode split (% ground / % air / % intermodal), average evacuation time, Golden Hour compliance (% of demand served within $T_{\max}$), SA score, equity ($\min_i \mathrm{SA}_i$), cost. **Four findings:** **(F1)** B4 achieves higher Golden Hour compliance than B1 (+X percentage points) and higher SA than B2 (+Y%). *This quantifies the value of intermodal coverage over single-mode designs.* **(F2)** B4 and B3 open LZs at *different* locations: B4's LZs cluster near air corridor intersections (high corridor reach), while B3's LZs cluster near Euclidean centroids. *This quantifies the value of modeling the air network as a structured graph rather than a free-space.* **(F3)** The intermodal mode serves 15--30% of demand (instance-dependent). *This confirms that some demand nodes are reachable only through the ground-to-air path ¡ª the coupling is non-trivial.* **(F4)** Reducing air corridor capacity (the parameter $u_a$) forces the model to shift demand from air and intermodal to ground, and to reopen ground-side CCPs. *This is the algorithmic synergy mechanism from ¡ì4.3 observable in the numerical output.* |
| **Contribution** | Proves that intermodal coupling changes location decisions in ways single-mode or Euclidean-air models cannot capture. F2 directly justifies modeling the air network as a graph (even without explaining how the graph is *constructed* ¡ª that is the PhD dissertation topic). F4 demonstrates the synergy mechanism in empirical form. |
| **Why refined** | Each of F1--F4 now states the specific quantity that justifies the modeling choice. Your original had F1--F4 but F2 and F4 were less directly tied to quantified outcomes. |
| **Word count** | 600--800 words |
| **Figures** | **Figure 7. Facility location comparison across benchmarks.** Four-panel map (B1/B2/B3/B4 on same instance). **Figure 8. Performance metric comparison.** Grouped bar chart across benchmarks for time, GH%, SA, equity, cost. |
| **Tables** | **Table 7. Benchmark comparison.** Per benchmark: #CCPs, #LZs, mode split, avg. time, GH%, SA, equity, cost. |

### 5.4 Sensitivity and Out-of-Sample Robustness

| Element | Detail |
|---------|--------|
| **What to write** | **(A) Sensitivity analysis.** Vary three parameters independently: (i) $T_{\max} \in \{45, 60, 75\}$ min; (ii) air corridor capacity level $\in$ {low, medium, high}; (iii) facility budget (traced via $\varepsilon_3$). Report how *optimal locations and mode split* change. **Expected patterns:** tighter $T_{\max} \Rightarrow$ more LZs opened (air is faster); tighter corridor capacity $\Rightarrow$ more CCPs opened (ground absorbs overflow ¡ª demonstrates F4 synergy); tighter budget $\Rightarrow$ fewer LZs (they are expensive), with corresponding degradation in GH compliance. **(B) Out-of-sample robustness of the DRO solution.** Generate *held-out* test scenarios from a perturbed distribution (CV increased by 50% to simulate operational drift). For three methods ¡ª DRO (with $\theta = 0.05, 0.1, 0.2$), stochastic program (empirical distribution), and deterministic (mean demand/time) ¡ª compute: average SA, worst-case SA (5th percentile), average GH compliance, worst-case GH compliance. **Expected finding:** DRO achieves higher *worst-case* SA and fewer GH violations than SP and deterministic solutions, at a modest sacrifice in *average* SA and a small cost increase. Trace the Pareto frontier $(\mathrm{avg\ SA}, \mathrm{worst\ SA})$ vs. $\theta$ to show the cost-of-robustness tradeoff. |
| **Contribution** | (A) gives operational insights. (B) validates DRO. *If DRO did not beat SP and deterministic on worst-case out-of-sample metrics, the DRO contribution would be hollow ¡ª this is the critical test.* |
| **Why refined** | Your original was solid. The refinement (i) specifies that the held-out scenarios use a *perturbed* distribution (not the same distribution) ¡ª essential for honest out-of-sample evaluation; (ii) uses 5th percentile as the "worst-case" metric rather than minimum (more stable). |
| **Word count** | 550--700 words |
| **Figures** | **Figure 9. Mode-split sensitivity to air corridor capacity.** Stacked bar, % ground/air/intermodal vs. $u_a$ level. **Figure 10. Out-of-sample worst-case SA vs. $\theta$.** Three curves (DRO, SP, deterministic). |
| **Tables** | **Table 8. Sensitivity results.** *(Renumbered.)* **Table 9. Out-of-sample comparison.** |

---

## 6 Conclusions

| Element | Detail |
|---------|--------|
| **What to write** | Summarize in three parts. **(1) Contributions.** Restate the three labeled contributions (C1/C2/C3) in the same wording used in ¡ì1.2 and ¡ì2.4 ¡ª consistency across these three places is rhetorically important. **(2) Key findings.** Four crisp sentences, one per finding from ¡ì5.3 and ¡ì5.4: (F1) the intermodal model produces different and superior facility configurations compared to single-mode and Euclidean-air benchmarks; (F2) the nested Benders decomposition scales better than direct MILP and standard Benders as instance size grows; (F3) acceleration strategies reduce iterations by 30--50% and specifically the dual-network-aware valid inequalities provide most of this gain; (F4) the DRO solution provides measurable worst-case robustness gains over SP and deterministic solutions at modest average-cost sacrifice. **(3) Limitations and future work.** Limitations: single-period (static); the air and ground networks are exogenous inputs ¡ª the paper does not address how the air corridor network is *constructed*; dispatching and real-time re-routing are out of scope. Future work: (a) dynamic/multi-period facility location where decisions can be revised over time; (b) **endogenous air corridor design** where corridor placement is a decision ¡ª *this is the PhD dissertation direction and natural follow-up*; (c) integration with operational-level dispatching; (d) application to civilian air--ground EMS systems; (e) testing on real-world military planning instances. |
| **Contribution** | Closes the paper and signals the PhD dissertation as the natural next step. |
| **Why refined** | Structured the conclusions into exactly three parts (contributions / findings / limitations-future) so the reader can reference any of them independently. Explicit framing of (future-work point b) as the PhD dissertation is subtle but useful: it tells the reader that the authors are aware this paper is one node in a larger research program, without overclaiming. |
| **Word count** | 400--500 words |
| **Figures** | None |
| **Tables** | None |

---

# Innovation Points (for the Contribution Summary)

Use this wording verbatim in the abstract, ¡ì1.2, ¡ì2.4, and ¡ì6. Consistency across all four places is a rhetorical free lunch that makes the paper feel more rigorous.

1. **An intermodal location-allocation formulation on coupled dual-mode networks.** A tri-objective MILP for locating evacuation facilities (CCPs, LZs) and allocating demand across ground, air, and intermodal modes. Two structurally novel constraints ¡ª air corridor capacity (C5) and transshipment coupling at LZ nodes (C6) ¡ª together create endogenous feedback between the two networks. Removing either collapses the model to a classical single-network form (¡ì3.5).

2. **Wasserstein DRO for coupled-network location under asymmetric uncertainty.** A two-stage Wasserstein DRO reformulation with joint ambiguity over $(\tilde d, \tilde t_g, \tilde t_a)$. Stage 1 locates facilities; Stage 2 adapts mode assignment and flow allocation to realized scenarios. The $\ell_1$-norm on bounded box support yields a pure MILP with the same size order as the scenario-SP extensive form, while providing distributional-robustness certificates.

3. **A nested Benders decomposition exploiting the dual-network structure.** Master (facility location) $\to$ Ground LP + Air LP linked by transshipment prices $\pi_k$. Air-side feasibility cuts encode the *synergy mechanism*: when corridor capacity is exceeded, the cut forces the master to reopen ground-side facilities ¡ª the mathematical formalization of intermodal coordination without joint network solution. Four acceleration strategies (A1-A4) including structure-specific valid inequalities.

---

# Problem Statement (one paragraph ¡ª use in abstract)

Existing MEDEVAC location models consider only a single transport mode or treat the air network as a trivially unconstrained graph, ignoring the structural sparsity and capacity constraints of real air route networks. No existing method jointly optimizes facility locations and mode assignments on *coupled* dual-mode networks under distributional uncertainty with multiple objectives (coverage, equity, cost). This leads to facility configurations that fail to exploit intermodal synergy and that perform poorly under travel-time and demand perturbations.

---

# Method (one paragraph ¡ª use in abstract)

The approach has three components: (i) a tri-objective MILP on a coupled air--ground network with transshipment-coupling (C6) and air corridor capacity (C5) constraints that create endogenous feedback between the networks; (ii) a Wasserstein DRO reformulation with joint uncertainty over demand and dual travel times, yielding a tractable two-stage MILP via $\ell_1$-norm duality; (iii) a nested Benders decomposition with network-specific ground and air subproblems, structure-specific valid inequalities, and acceleration strategies that close the optimality gap on instances up to $|V_g| = 120$ within minutes.

---

# Expected Conclusions

The intermodal location model produces facility configurations that differ significantly from single-mode and Euclidean-air benchmarks: LZ locations shift toward corridor-accessible areas, and the intermodal mode serves 15--30% of demand. The nested Benders decomposition outperforms direct MILP and standard (monolithic) Benders, with the relative advantage growing with instance size. The DRO solution provides worst-case Golden Hour compliance improvements of 5--15 percentage points over the SP solution and 10--25 points over the deterministic solution under held-out scenarios, at a modest cost premium traceable via the Wasserstein radius $\theta$.

---

**Total estimated paper length:** 7,000--8,500 words (excluding references). *Slightly longer than your original 6,500--8,500 because ¡ì3.5 is new.*

**Recommended figure count:** 10 figures (unchanged).
**Recommended table count:** 9 tables (originally 8; the new one is the reductions table in ¡ì3.5, which is optional).

**Target venues (methodological focus, in preference order):**

1. **European Journal of Operational Research** ¡ª best fit for a methods paper with (a) a novel MILP formulation, (b) a DRO reformulation, and (c) a tailored Benders algorithm. EJOR publishes exactly this profile.
2. **Transportation Research Part E** ¡ª strong fit given the MEDEVAC context and the intermodal angle. Wu et al. 2024 was here.
3. **Computers & Operations Research** ¡ª if reviewers at EJOR or TR-E want more computational emphasis.
4. **Omega** ¡ª good fit given Jenkins et al. 2020; positions the paper as an extension of the MEDEVAC-location thread.

---

# Summary of What Changed from Your Original

| Section | Change | Why |
|---------|--------|-----|
| ¡ì1.1 | Tightened: named three distinguishing elements explicitly. | Reviewer can tick them off. |
| ¡ì1.2 | Promoted "uncertainty in both networks" to a first-class gap. | This is what makes DRO genuinely new in C2. |
| ¡ì2.3 | Added a third slice on "decomposition for DRO"; expanded the asymmetric-uncertainty argument. | Pre-empts "is this just standard DRO?" objection. |
| ¡ì2.4 | Uses C1/C2/C3 labels verbatim, for consistency with ¡ì1.2 and ¡ì6. | Rhetorical consistency. |
| ¡ì3.1 | Clarified MTFs are fixed; $\tau^{\mathrm{ld}}, \tau^{\mathrm{tr}}$ explicit; mode A clarified. | Fixes ambiguities in the original. |
| ¡ì3.2 | Added $\tilde t_a$ to uncertainty vector; explicit three modeling choices. | Aligns with our earlier modeling discussion. |
| ¡ì3.3 | Switched from CV to maximin for F2; dropped (C7) as redundant with $\varepsilon_3$. | Keeps the model Benders-friendly. |
| **¡ì3.5 (NEW)** | Added "Reduction to Canonical Cases" with four formal reductions. | Makes the novelty claim falsifiable; pre-empts hostile review. |
| ¡ì3.4 | Stated three design choices ($\ell_1$, box support, joint ambiguity); stated $\theta \to 0 / \infty$ limits. | These are always asked. |
| ¡ì4.1 | Quantified the nested vs. monolithic size difference explicitly. | Turns qualitative claim into reviewable one. |
| ¡ì4.3 | Named the three actions a feasibility cut forces (a/b/c). | Operationalizes "synergy". |
| ¡ì4.4 | Split (A3) valid inequalities into two named classes, one dual-network-specific. | Demonstrates the accelerations actually exploit structure. |
| ¡ì4.5 | Explicit $\mathcal{O}(\cdot)$ complexity bounds. | Standard in methods venues. |
| ¡ì5.1 | Tied benchmarks B1-B4 to the ¡ì3.5 reductions. | Closes the theory-experiments loop. |
| ¡ì5.2 | Added a fourth solver comparison: nested Benders *without* accelerations. | Isolates architectural gain from engineering gain. |
| ¡ì5.4(B) | Use perturbed distribution for held-out scenarios; 5th-percentile as worst-case. | Honest out-of-sample evaluation. |
| Abstract parts | Consistent C1/C2/C3 wording across ¡ì1.2, ¡ì2.4, ¡ì6, Innovation Points. | Rhetorical free lunch. |
| Expected Conclusions | Added specific numerical ranges (15--30% intermodal share; 5--15pp GH improvement). | Pre-commits to what the experiments should find. |
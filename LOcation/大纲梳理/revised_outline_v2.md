# Revised Paper Outline (v2)
# A Distributionally Robust Location-Allocation Method for Air–Ground Intermodal Medical Evacuation

**Core identity of this paper:** A *location method paper*. The contribution is a new formulation and algorithm for solving the facility location-allocation problem on coupled dual-mode (air + ground) evacuation networks under uncertainty.

**What this paper is NOT about:** It is not about battlefield airspace modeling or scenario construction. The air route network is treated as an exogenous input—a given graph—just as the road network is.

---
---

# CHAPTER OUTLINE WITH TITLE OPTIONS

## Chapter 1 — Introduction

| Option | Title |
|--------|-------|
| A | Introduction |


### Subsection titles

| Sub | Option A | Option B |
|-----|----------|----------|
| 1.1 | Background: Air–Ground Intermodal Medical Evacuation | The Air–Ground Medical Evacuation Location Problem |
| 1.2 | Research Gap and Contributions | Contributions and Paper Organization |

---

## Chapter 2 — Literature Review



### Subsection titles

| Sub | Option A | Option B |
|-----|----------|----------|
| 2.1 | Facility Location Models in Emergency Medical Services | Location-Allocation Models for Medical Evacuation |
| 2.2 | Multimodal and Intermodal Facility Location Problems | Air–Ground Coupled Facility Location in Emergency Services |
| 2.3 | Distributionally Robust Optimization in Facility Location | Uncertainty Modeling in Location Problems |
| 2.4 | Research Gap Synthesis | Summary and Positioning |

---

## Chapter 3 — Problem Description and Model Formulation

| Option | Title |
|--------|-------|
| A | Problem Description and Mathematical Formulation |
| B | The Intermodal MEDEVAC Location-Allocation Model |
| C | Model Formulation for the Dual-Network Location Problem |

### Subsection titles

| Sub | Option A | Option B |
|-----|----------|----------|
| 3.1 | Problem Description and Network Setting | The Air–Ground Coupled Network and Facility Structure |
| 3.2 | Notation, Assumptions, and Decision Variables | Model Preliminaries |
| 3.3 | Deterministic Multi-Objective Formulation | The Tri-Objective Location-Allocation MILP |
| 3.4 | Distributionally Robust Reformulation | DRO Reformulation Under Wasserstein Ambiguity |

---

## Chapter 4 — Solution Methodology

| Option | Title |
|--------|-------|
| A | Solution Methodology |
| B | An Enhanced Benders Decomposition Algorithm |
| C | Decomposition-Based Solution Method for the Dual-Network Location Problem |

### Subsection titles

| Sub | Option A | Option B |
|-----|----------|----------|
| 4.1 | Decomposition Structure | Exploiting the Dual-Network Structure via Benders Decomposition |
| 4.2 | Subproblem Formulation and Dual Analysis | Ground and Air Subproblems: Formulation and Duality |
| 4.3 | Cut Generation: Optimality and Feasibility Cuts | Deriving Network-Specific Benders Cuts |
| 4.4 | Acceleration Strategies | Valid Inequalities and Algorithmic Enhancements |
| 4.5 | Convergence and Complexity | Algorithm Summary and Convergence Properties |

---

## Chapter 5 — Numerical Experiments and Analysis

| Option | Title |
|--------|-------|
| A | Computational Experiments and Analysis |
| B | Numerical Study |
| C | Testing, Results, and Analysis |

### Subsection titles

| Sub | Option A | Option B |
|-----|----------|----------|
| 5.1 | Experimental Setup and Instance Design | Test Instances and Parameter Settings |
| 5.2 | Algorithmic Performance | Computational Efficiency and Scalability |
| 5.3 | Value of the Intermodal Coupling | Comparison with Single-Mode Benchmarks |
| 5.4 | Sensitivity and Robustness Analysis | Parametric Sensitivity and Out-of-Sample Performance |

---

## Chapter 6 — Conclusions

| Option | Title |
|--------|-------|
| A | Conclusions and Future Research |
| B | Conclusions, Limitations, and Extensions |

---
---

# DETAILED SUBSECTION DESIGN

---

## 1.1 — Background: Air–Ground Intermodal Medical Evacuation

| Element | Detail |
|---------|--------|
| **What to write** | Introduce the medical evacuation problem: casualties must be moved from the point of injury to medical treatment facilities (MTFs) within a critical time window (the "Golden Hour"). Two transport modes are available: (i) ground ambulances operating on a road network, and (ii) air ambulances (helicopters) operating on an air route network. These modes differ fundamentally in speed, capacity, cost, and network structure. The central PLANNING QUESTION is a facility location problem: where should intermediate facilities (casualty collection points on the road network, landing zones at the air–ground interface) be located, and how should casualty demand be allocated across the two modes and routed through the coupled network? Emphasize that this is a strategic-level LOCATION decision, distinct from operational-level dispatching and routing. Note that while both road and air networks are taken as given inputs, the location of transshipment facilities (LZs) that couple the two networks is itself a decision—making the problem structurally richer than a standard single-network location problem. |
| **Contribution** | Frames the paper as a facility location problem from the opening paragraph. Establishes that the dual-network coupling through transshipment nodes is what makes this problem structurally distinct. |
| **Word count** | 400–500 words |
| **Figures** | **Figure 1 — Conceptual diagram of the coupled network location problem.** Shows demand nodes, the ground network G_g (road segments), the air network G_a (air corridors), candidate facility locations (CCPs on G_g, LZs at the interface, MTFs), and the three evacuation modes (ground-only, air-only, ground-to-air intermodal). Purpose: immediate visual comprehension of the problem structure. This is the single most important figure—it defines what the paper is about. |
| **Tables** | None |

---

## 1.2 — Research Gap and Contributions

| Element | Detail |
|---------|--------|
| **What to write** | Concisely state the gaps: (1) Existing military MEDEVAC location models consider only a single transport mode (typically air-only with Euclidean distances) and do not model the ground–air coupling or the location of transshipment facilities; (2) Civilian air–ground EMS location models exist but treat the air network as unconstrained and do not account for capacity-limited corridors or the sparsity of the air graph; (3) No existing location model jointly handles multi-objective optimization (coverage, equity, cost) on a coupled dual-mode network under distributional uncertainty in both demand and travel times. Then state THREE methodological contributions: **(C1)** A new multi-objective MILP formulation for the intermodal MEDEVAC location-allocation problem on coupled air–ground networks, with explicit mode-assignment and transshipment-coupling constraints; **(C2)** A distributionally robust optimization (DRO) reformulation using a Wasserstein ambiguity set that simultaneously captures demand and travel-time uncertainty, yielding a tractable second-order cone or mixed-integer formulation; **(C3)** An enhanced Benders decomposition algorithm that exploits the dual-network structure by decomposing into separate ground and air subproblems, with network-specific cuts and acceleration strategies. End with a crisp statement of the research question. |
| **Contribution** | Crystalizes the three methodological novelties. Ensures that a reviewer can immediately verify that each contribution is about the METHOD, not the application scenario. |
| **Word count** | 350–450 words |
| **Figures** | None |
| **Tables** | **Table 1 — Literature positioning table.** Columns: Reference | Location problem? | Air mode? | Ground mode? | Intermodal coupling? | Multi-objective? | Uncertainty treatment | Solution method. Rows: Jenkins et al. (2020), Lejeune & Margot (2018), Grannan et al. (2015), Wu et al. (2024), the air–ground covering model (2019), the Benders multimodal facility location (2025), and "This paper." Purpose: single-glance proof that the contribution does not overlap with existing work. |

---

## 2.1 — Facility Location Models in Emergency Medical Services

| Element | Detail |
|---------|--------|
| **What to write** | Review two sub-streams. (a) **Military MEDEVAC location-allocation**: Jenkins et al. (2020, Omega) — multi-objective robust optimization for MASF location with coverage, efficiency, and robustness objectives; Lejeune & Margot (2018, Management Science) — MINLP with endogenous uncertainty and Golden Hour enforcement; Grannan et al. (2015) — maximum expected covering with two air asset classes; Rodriguez et al. (2023) — joint MEDEVAC with ADP. Identify the shared limitation: all treat the evacuation network as single-mode (air-only) with unconstrained point-to-point distances. None models a road network, transshipment locations, or mode-assignment as decisions. (b) **Civilian EMS location**: classic covering models (MCLP, LSCP), the p-median, equity-oriented models (Wu et al. 2024, TR-E using SA + equity + DRO), dynamic redeployment models. Note that civilian models typically operate on a single road network; the few that incorporate helicopters treat air access as a coverage radius, not as routing on a network. |
| **Contribution** | Documents that existing MEDEVAC location models are single-mode, and civilian EMS models are single-network. The intermodal coupling gap is clear. |
| **Word count** | 550–700 words |
| **Figures** | None |
| **Tables** | None |

---

## 2.2 — Multimodal and Intermodal Facility Location Problems

| Element | Detail |
|---------|--------|
| **What to write** | Review the intermodal facility location literature from transportation/logistics: hub-and-spoke models for intermodal freight (Alumur et al. 2021, EJOR survey on hub location); the capacitated multi-allocation hub location problem with Benders decomposition (de Camargo et al. 2009; Meraklı & Yaman 2016); intermodal hub network design with generalized capacity constraints (2023, TR-B); the Benders decomposition for multimodal facility location with capacity levels (2025, IEEE T-ITS). Also review the air–ground EMS covering model (Sustainability 2019) with four scheduling modes and the vertiport location literature (UAM). Identify the key methodological insight from this stream: intermodal location problems have a natural decomposable structure—decisions on one network (location, flow) affect the other only through transshipment nodes, which makes Benders decomposition a natural algorithmic framework. Note what is still missing: none of these models addresses the medical evacuation context with its time-critical Golden Hour constraint, multi-objective (coverage + equity + cost) structure, AND demand/travel-time uncertainty simultaneously. |
| **Contribution** | Imports methodological ideas (decomposition on coupled networks) from the logistics literature and identifies what additional features the MEDEVAC application demands. |
| **Word count** | 500–650 words |
| **Figures** | None |
| **Tables** | None |

---

## 2.3 — Distributionally Robust Optimization in Facility Location

| Element | Detail |
|---------|--------|
| **What to write** | Review the emerging DRO literature for facility location: Wasserstein-metric ambiguity sets (general theory: Mohajerin Esfahani & Kuhn, 2018; Gao & Kleywegt, 2023); DRO for facility location with chance constraints (2025, Mathematics); DRO for humanitarian logistics under road disruptions (Gao et al. 2024, Operations Research Perspectives); DRO for pre-disaster facility location with Benders (2025, TR-E); Wu et al. (2024, TR-E) on EMS location with SA/equity/DRO. Highlight that Wasserstein DRO + Benders decomposition is a proven combination for two-stage location problems, but has NOT been applied to intermodal medical evacuation on coupled networks. Also note the specific technical challenge in our setting: the uncertainty affects BOTH networks (demand uncertainty changes the load on both; travel-time uncertainty affects ground and air differently), requiring a carefully designed ambiguity set. |
| **Contribution** | Establishes the methodological foundation (DRO + Benders) and shows that its application to the intermodal MEDEVAC location problem is new. |
| **Word count** | 400–550 words |
| **Figures** | None |
| **Tables** | None |

---

## 2.4 — Research Gap Synthesis

| Element | Detail |
|---------|--------|
| **What to write** | Three-sentence synthesis: (1) Military MEDEVAC location models are single-mode and ignore network coupling; (2) intermodal location models from logistics provide the decomposition methodology but lack time-critical medical constraints and uncertainty treatment; (3) DRO-based location models handle uncertainty well but have not been applied to intermodal evacuation. This paper sits at the intersection of all three, contributing a formulation, a DRO reformulation, and a decomposition algorithm tailored to the coupled dual-network MEDEVAC location problem. |
| **Contribution** | Closes the literature review with a precise "gap × method × application" statement. |
| **Word count** | 150–250 words |
| **Figures** | **Figure 2 — Research positioning diagram.** A Venn or matrix diagram showing three literature streams (MEDEVAC location, intermodal facility location, DRO for location) and the paper's position at their intersection. Purpose: visual summary of the gap. |
| **Tables** | None |

---

## 3.1 — Problem Description and Network Setting

| Element | Detail |
|---------|--------|
| **What to write** | Define the problem setting formally but accessibly. There is a ground network G_g = (V_g, E_g) representing roads, with travel times on edges. There is an air network G_a = (V_a, E_a) representing air corridors, with travel times and capacity limits on edges. Both networks are GIVEN as inputs (exogenous). The two networks are coupled at a subset of nodes V_t ⊆ V_g ∩ V_a called transshipment-eligible nodes (candidate landing zones). Demand arises at a set of demand nodes D ⊂ V_g. There are three types of facilities to locate: (i) CCPs (casualty collection points) on V_g — intermediate ground consolidation points; (ii) LZs (landing zones) on V_t — the air–ground interface; (iii) MTFs (medical treatment facilities) — the destination. There are three evacuation modes per demand node: ground-only (D → CCP → MTF via G_g), air-only (D → LZ → MTF via G_a), and intermodal (D → CCP → LZ via G_g, then LZ → MTF via G_a). Each mode yields a different travel time and cost. State the Golden Hour constraint: total evacuation time ≤ T_max. State the key decision: which facilities to open, and how to assign each demand node to a mode and path. |
| **Contribution** | Provides a clean, self-contained problem definition. The critical innovation point is made explicit: the LOCATION of LZ transshipment facilities is itself a decision that shapes the coupling between the two networks. This is structurally different from (a) single-network location and (b) intermodal logistics where hubs are on a shared network. |
| **Word count** | 500–650 words |
| **Figures** | **Figure 3 — The three evacuation modes on the coupled network.** Three panels: (a) ground-only mode: path from demand through CCP to MTF on G_g; (b) air-only mode: path from demand to LZ, then via G_a to MTF; (c) intermodal mode: ground leg from demand to CCP to LZ, then air leg from LZ to MTF. Purpose: the reader can see exactly how the mode-assignment decision works and where the coupling occurs. |
| **Tables** | None |

---

## 3.2 — Notation, Assumptions, and Decision Variables

| Element | Detail |
|---------|--------|
| **What to write** | Present a complete notation table. Sets: demand nodes, candidate CCP locations, candidate LZ locations, MTF locations, ground edges, air edges. Parameters: demand at each node (uncertain), ground travel time on each edge (uncertain), air travel time on each edge, facility opening costs, transport costs, facility capacities, air corridor capacities, Golden Hour time limit T_max. Decision variables: (i) binary y_j^CCP, y_k^LZ — whether to open CCP j or LZ k; (ii) binary z_i^m — mode assignment (m ∈ {ground, air, intermodal}) for demand node i; (iii) continuous flow variables f_g(e), f_a(e) on ground and air edges; (iv) continuous allocation variables x_{ij}, x_{ik} assigning demand i to CCP j or LZ k. State key assumptions: single-period (static); each demand node is assigned to exactly one mode; pre-computed shortest paths on each network can be used to reduce the variable space. |
| **Contribution** | Provides full formal machinery for the model. The key modeling choices (especially the binary mode-assignment variable z_i^m and the flow-coupling constraints at LZs) are what distinguish this formulation from standard location models. |
| **Word count** | 400–500 words |
| **Figures** | None |
| **Tables** | **Table 2 — Notation table.** All sets, parameters, and variables with definitions and domains. Purpose: standard reference for the formulation. |

---

## 3.3 — Deterministic Multi-Objective Formulation

| Element | Detail |
|---------|--------|
| **What to write** | Present the complete deterministic MILP. **Objective 1 — Maximize spatial accessibility (SA):** a weighted sum of demand-node accessibility scores, where accessibility is a decreasing function of total evacuation time (following the gravity-based or floating catchment area approach of Wu et al. 2024). **Objective 2 — Maximize equity:** minimize the coefficient of variation (or Gini coefficient) of SA scores across demand nodes. **Objective 3 — Minimize cost:** facility opening costs + transport operating costs. **Constraints:** (C1) Golden Hour: total travel time for each demand node's assigned path ≤ T_max; (C2) mode assignment: each demand node assigned to exactly one mode; (C3) facility linkage: a demand node can only use a CCP/LZ that is open; (C4) facility capacity: throughput at each CCP, LZ, MTF ≤ its capacity; (C5) air corridor capacity: total flow on each air edge ≤ its capacity; (C6) transshipment coupling: at each open LZ, incoming ground flow = outgoing air flow (flow conservation at the mode-switching node); (C7) budget: total facility cost ≤ B. Discuss multi-objective handling via ε-constraint method: maximize SA subject to equity ≥ ε_1, cost ≤ ε_2. Explain that (C5) and (C6) are what make this formulation distinct from a standard MCLP or p-median; they encode the intermodal coupling. |
| **Contribution** | The core formal artifact. The novelty lies in: (a) the coupling constraint (C6) at transshipment LZs, (b) the air corridor capacity constraint (C5) that creates congestion feedback between the networks, and (c) the tri-objective structure with SA, equity, and cost simultaneously. Show clearly that if G_a is removed, the model reduces to a standard ground-only covering problem; if coupling constraints are removed, it reduces to two independent single-network problems—neither captures the interaction. |
| **Word count** | 700–900 words |
| **Figures** | None |
| **Tables** | None (the notation table in 3.2 supports this section) |

---

## 3.4 — Distributionally Robust Reformulation

| Element | Detail |
|---------|--------|
| **What to write** | The deterministic model in 3.3 assumes known demand and travel times. In practice, both are uncertain: demand locations depend on the operational situation, and ground travel times vary with conditions. Reformulate as a two-stage DRO: **Stage 1 (here-and-now):** facility location decisions (y_j^CCP, y_k^LZ)—these are made before uncertainty is realized. **Stage 2 (wait-and-see):** mode assignment and flow allocation (z, x, f)—these can adapt to the realized scenario. The objective becomes: minimize worst-case expected cost (or maximize worst-case expected SA) over all distributions in an ambiguity set. Construct a **Wasserstein ambiguity set** around an empirical distribution of (demand, travel-time) scenarios. Apply strong duality to convert the inner supremum into a tractable reformulation. Show that for the SA-maximization objective with linear recourse, the DRO reformulates as a mixed-integer program (potentially with second-order cone constraints if the uncertainty enters nonlinearly). State the tractability result: the reformulated problem has the same variable count as the extensive form of a scenario-based stochastic program but provides distributional robustness guarantees. Reference the reformulation techniques from Mohajerin Esfahani & Kuhn (2018) and the facility location DRO literature. |
| **Contribution** | This section delivers **Contribution C2**: the DRO reformulation. The specific novelty is the application of Wasserstein DRO to a coupled dual-network location problem where uncertainty affects both networks simultaneously (demand uncertainty loads both; travel-time uncertainty is network-specific). The two-stage structure (locate first, allocate later) naturally matches the Benders framework of Chapter 4. |
| **Word count** | 600–800 words |
| **Figures** | None |
| **Tables** | None |

---

## 4.1 — Decomposition Structure

| Element | Detail |
|---------|--------|
| **What to write** | Motivate why decomposition is needed: the DRO-reformulated MILP from Section 3.4 is large (binary facility variables × continuous flow variables on two networks × worst-case scenario evaluation). Direct solution by a commercial solver is feasible only for small instances. The key structural observation: once the Stage-1 facility locations (y) are fixed, the Stage-2 allocation problem +
9 BY NETWORK. Specifically: (i) ground flows depend only on G_g and the open CCPs/LZs; (ii) air flows depend only on G_a and the open LZs/MTFs; (iii) the two subproblems are linked only by the flow-conservation constraint at LZ transshipment nodes. This motivates a **Benders decomposition** where the master problem handles the facility location decisions and the subproblem handles the allocation/flow decisions. The critical design choice: decompose the subproblem further into a ground sub-subproblem and an air sub-subproblem, linked by the LZ transshipment flow. This yields a **nested (two-level) Benders decomposition**: Master (location) → Sub-1 (ground allocation) + Sub-2 (air allocation), with linking cuts at the LZ interface. |
| **Contribution** | This section delivers **Contribution C3**: the dual-network-aware Benders structure. The novelty is the nested decomposition that exploits the fact that the two networks interact only through transshipment nodes, yielding smaller, faster subproblems compared to a monolithic Benders where ground and air are lumped together. |
| **Word count** | 500–650 words |
| **Figures** | **Figure 4 — Flowchart of the nested Benders decomposition.** Shows: Master problem (facility location y) → fix y → Ground subproblem (flows on G_g) → Air subproblem (flows on G_a) → LZ coupling check → generate cuts → return to Master. Purpose: makes the algorithm architecture immediately clear and reproducible. |
| **Tables** | None |

---

## 4.2 — Subproblem Formulation and Dual Analysis

| Element | Detail |
|---------|--------|
| **What to write** | Given fixed facility decisions ŷ from the master, formulate: **Ground subproblem:** a linear program (LP) that assigns demand nodes to open CCPs, routes ground flows on G_g, and delivers flow to open LZs (for intermodal demand) or to MTFs (for ground-only demand). Objective: minimize ground transport cost (or maximize ground-side SA). Constraints: Golden Hour (ground leg), CCP capacity, demand satisfaction. **Air subproblem:** an LP that takes the outgoing flow from LZs (determined by the ground subproblem or the coupling) and routes it through G_a to MTFs. Objective: minimize air transport cost. Constraints: Golden Hour (air leg + ground leg combined), air corridor capacity, LZ capacity, MTF capacity. Derive the **dual formulations** of both subproblems explicitly. Show that the dual variables have operational interpretations: the dual of the Golden Hour constraint is the marginal value of additional time; the dual of corridor capacity is the shadow price of airspace congestion; the dual of CCP capacity is the marginal value of expanding a collection point. These duals feed directly into the Benders cuts. |
| **Contribution** | Provides the analytical foundation for cut generation. The dual interpretation of corridor-capacity constraints is unique to this intermodal setting and does not appear in single-network location models. |
| **Word count** | 600–750 words |
| **Figures** | None |
| **Tables** | None |

---

## 4.3 — Cut Generation: Optimality and Feasibility Cuts

| Element | Detail |
|---------|--------|
| **What to write** | Derive the **Benders optimality cuts** from the dual solutions of the ground and air subproblems. Each cut provides a lower bound on the recourse cost as a function of the master's facility decisions. Derive the **Benders feasibility cuts** for the case when a subproblem is infeasible: (a) ground infeasibility occurs when an open CCP set cannot cover all assigned demand within the Golden Hour → the cut forces the master to either open additional CCPs or reassign demand to air mode; (b) air infeasibility occurs when air corridor capacity is insufficient for the assigned air flow → the cut forces the master to shift demand to ground mode, open alternative LZs near less congested corridors, or reduce air-mode assignment. State the key theoretical result: the feasibility cuts from the air subproblem encode the **synergy mechanism**—they transfer information about air-network congestion back to the master, which adjusts ground-network facility decisions in response. This is how the algorithm achieves intermodal coordination without solving the two networks simultaneously. |
| **Contribution** | The cut derivation is the algorithmic core. The feasibility cuts from the air subproblem are the paper's mechanism for formalizing air–ground coordination—they are the mathematical embodiment of "synergy" (协同). |
| **Word count** | 500–650 words |
| **Figures** | None |
| **Tables** | None |

---

## 4.4 — Acceleration Strategies

| Element | Detail |
|---------|--------|
| **What to write** | Standard Benders can be slow. Propose acceleration strategies tailored to the dual-network structure: **(A1) Pareto-optimal cuts:** select the strongest cut from the subproblem dual by solving an auxiliary LP, following Magnanti & Wong (1981). **(A2) Warm-starting the subproblems:** reuse the basis from the previous iteration since consecutive master solutions often differ by only a few facility open/close changes. **(A3) Valid inequalities in the master:** add cover inequalities or connectivity cuts that enforce basic feasibility requirements (e.g., every demand node must be within Golden-Hour distance of at least one open facility on at least one network). **(A4) Scenario bundling for DRO:** when evaluating worst-case scenarios, group similar scenarios to reduce the number of subproblem solves per iteration. Briefly discuss the theoretical impact: (A1)–(A2) reduce the number of Benders iterations; (A3)–(A4) tighten the master's relaxation and reduce subproblem solve time. |
| **Contribution** | Demonstrates algorithmic maturity. The valid inequalities (A3) are specific to the dual-network structure (e.g., "if LZ k is not open, no demand node beyond ground-only range of any MTF can be assigned intermodal mode through k")—these cannot be derived from standard location models. |
| **Word count** | 400–500 words |
| **Figures** | None |
| **Tables** | None |

---

## 4.5 — Algorithm Summary and Convergence

| Element | Detail |
|---------|--------|
| **What to write** | Present the complete algorithm in pseudo-code form. State the convergence guarantee: the algorithm converges to the optimal solution of the DRO-reformulated MILP in a finite number of iterations (standard Benders convergence). Discuss the per-iteration complexity: the master is a MILP (solved by branch-and-cut); each subproblem is an LP (solved in polynomial time). Note that the nested decomposition reduces the LP size compared to a monolithic subproblem (the ground LP has |E_g| flow variables; the air LP has |E_a| flow variables; a monolithic LP would have |E_g| + |E_a|). State the termination criterion: upper bound − lower bound ≤ ε. |
| **Contribution** | Provides a self-contained, reproducible algorithm specification with theoretical guarantees. |
| **Word count** | 300–400 words |
| **Figures** | None |
| **Tables** | **Table 3 — Algorithm pseudo-code.** A numbered-step description of the full procedure. Purpose: enables exact replication. |

---

## 5.1 — Experimental Setup and Instance Design

| Element | Detail |
|---------|--------|
| **What to write** | Describe instance generation. Ground network: random planar graphs of varying size (small: |V_g|=30, medium: |V_g|=60, large: |V_g|=120) with realistic edge travel times (drawn from distributions calibrated to road-type speeds). Air network: sparser graphs (|V_a| = 10–30 nodes, |E_a| = 15–60 edges) with higher speeds but corridor capacity limits. Transshipment-eligible nodes: a subset of V_g ∩ V_a (5–15 candidates). Demand nodes: a subset of V_g. MTFs: 2–5 candidates. Uncertainty: generate 50–200 demand/travel-time scenarios from a base distribution; construct Wasserstein balls of varying radii (θ = 0.01, 0.05, 0.1, 0.2). Benchmarks: (B1) ground-only model (no air network); (B2) air-only model (no ground network); (B3) intermodal model with Euclidean air distances (no air graph structure—mimics prior literature); (B4) the proposed model. Solver: CPLEX or Gurobi for master and subproblems. |
| **Contribution** | Full reproducibility. The benchmark design is critical: B3 (intermodal with Euclidean air) directly tests whether modeling the air network as a structured graph matters for location decisions. |
| **Word count** | 450–550 words |
| **Figures** | **Figure 5 — Example instance.** A map showing a medium-sized instance with the ground network, air network, candidate facilities, and demand nodes. Purpose: grounds the subsequent results visually. |
| **Tables** | **Table 4 — Parameter settings.** Facility costs, capacities, speeds, Golden Hour threshold, Wasserstein radius values, number of scenarios. Purpose: enables replication. |

---

## 5.2 — Algorithmic Performance

| Element | Detail |
|---------|--------|
| **What to write** | Compare the proposed nested Benders decomposition against: (i) direct MILP solution via Gurobi/CPLEX, (ii) a standard (non-nested) Benders decomposition where ground and air are combined in one subproblem, (iii) the proposed method WITHOUT acceleration strategies. Report: wall-clock time, number of iterations, optimality gap at termination, and fraction of time spent in master vs. subproblems. Show that the nested decomposition scales better than the monolithic approach, especially as |E_a| and |E_g| grow. Show that acceleration strategies (A1)–(A4) reduce iteration count by a meaningful factor (e.g., 30–50%). Identify the crossover point: for small instances, direct MILP is faster; for medium and large instances, Benders dominates. |
| **Contribution** | Demonstrates that the proposed algorithm is not just correct but computationally superior to straightforward alternatives. The nested vs. monolithic comparison specifically validates the value of exploiting the dual-network structure. |
| **Word count** | 500–600 words |
| **Figures** | **Figure 6 — Computation time vs. instance size.** Line plot with three curves (direct MILP, standard Benders, nested Benders) showing wall-clock time as instance size increases. Purpose: the visual proof of algorithmic superiority. |
| **Tables** | **Table 5 — Computational performance summary.** Instance size | Direct MILP time | Standard Benders time/iterations | Nested Benders time/iterations | Gap. |

---

## 5.3 — Value of the Intermodal Coupling

| Element | Detail |
|---------|--------|
| **What to write** | This is the most important managerial-insight section. Compare the four benchmarks (B1–B4) on: optimal facility locations (how many CCPs, LZs, MTFs are opened and where), mode split (% demand served by ground/air/intermodal), average evacuation time, Golden Hour compliance rate, SA score, equity measure, and total cost. Key findings to demonstrate: **(F1)** The proposed model (B4) achieves higher Golden Hour compliance and better SA than both single-mode models (B1, B2); **(F2)** B4 opens LZs at different locations than B3 (Euclidean air), because the air graph structure routes air flow through corridors, not straight lines—this causes facility locations to shift toward corridor-accessible areas; **(F3)** The intermodal mode (ground-to-air) is used for a significant fraction of demand, confirming that the coupling is not trivial—some demand nodes are beyond ground-only reach but can reach an LZ by ground, then be airlifted. **(F4)** When air corridor capacity is tight, the model shifts more demand to ground, changing optimal CCP locations—this is the synergy mechanism revealed by the feasibility cuts. |
| **Contribution** | Proves that the intermodal coupling changes location decisions in ways that single-mode or Euclidean-air models cannot capture. Finding F2 directly justifies modeling the air network as a graph (even without explaining how it's constructed—that's the PhD). Finding F4 demonstrates the synergy mechanism. |
| **Word count** | 600–800 words |
| **Figures** | **Figure 7 — Facility location comparison across benchmarks.** Four-panel map: each panel shows optimal facility locations for B1, B2, B3, B4 on the same instance. Highlight differences (e.g., LZs that shift position in B4 vs. B3). Purpose: visual proof that the model produces different, better-adapted location plans. **Figure 8 — Performance metric comparison.** Grouped bar chart: average evacuation time, Golden Hour compliance %, SA, equity, cost for each benchmark. Purpose: quantitative evidence. |
| **Tables** | **Table 6 — Detailed benchmark comparison.** For each benchmark: #CCPs opened, #LZs opened, mode split (%), avg. evacuation time, GH compliance %, SA, equity, cost. |

---

## 5.4 — Sensitivity and Robustness Analysis

| Element | Detail |
|---------|--------|
| **What to write** | Two analyses: **(A) Sensitivity to key parameters:** vary (i) the Golden Hour threshold T_max (45, 60, 75 min), (ii) the air corridor capacity level (low, medium, high), (iii) the facility budget B. For each, report how optimal locations and mode splits change. Show that tighter Golden Hour → more LZs opened (air is faster); tighter air capacity → more CCPs opened (ground absorbs overflow); tighter budget → fewer LZs (they're expensive), with corresponding degradation in GH compliance. **(B) Out-of-sample robustness of the DRO solution:** generate new test scenarios not in the training set. Compare the out-of-sample performance (GH compliance, SA) of the DRO solution vs. (i) a stochastic programming (SP) solution that assumes the empirical distribution is exact, and (ii) a deterministic solution using mean demand/travel time. Show that the DRO solution is more robust: it achieves higher worst-case SA and fewer GH violations when evaluated on unseen scenarios, at a modest increase in average cost. Vary the Wasserstein radius θ and show the cost-of-robustness trade-off. |
| **Contribution** | Part (A) provides operational insights for medical planners. Part (B) validates the DRO methodology: if the DRO solution were not meaningfully more robust than SP or deterministic, the DRO contribution would be hollow. |
| **Word count** | 550–700 words |
| **Figures** | **Figure 9 — Sensitivity of mode split to air corridor capacity.** Stacked bar chart showing % ground / % air / % intermodal as corridor capacity varies. Purpose: directly shows the synergy mechanism—air capacity drives ground decisions. **Figure 10 — Out-of-sample robustness.** Plot of worst-case SA (or GH compliance) vs. Wasserstein radius θ for DRO, SP, and deterministic solutions. Purpose: validates the DRO contribution. |
| **Tables** | **Table 7 — Sensitivity results.** T_max | Air capacity | Budget | #CCPs | #LZs | Mode split | GH compliance. **Table 8 — Out-of-sample comparison.** Method (DRO/SP/Deterministic) | Avg SA | Worst-case SA | GH compliance (mean) | GH compliance (5th percentile). |

---

## 6 — Conclusions and Future Research

| Element | Detail |
|---------|--------|
| **What to write** | Summarize the three methodological contributions (C1: formulation, C2: DRO reformulation, C3: nested Benders algorithm). Summarize the key numerical findings: (1) the intermodal model produces different and superior facility locations compared to single-mode or Euclidean-air benchmarks; (2) the nested Benders decomposition outperforms direct MILP and standard Benders; (3) the DRO solution provides meaningful robustness gains over SP and deterministic approaches. State limitations clearly: the model is single-period (static); the air and ground networks are taken as given; dispatching and real-time re-routing are not addressed. Propose future research: (a) dynamic/multi-period extension where facility locations can be adjusted over time; (b) endogenous network design where air corridor placement is a decision (this is the PhD dissertation direction—mention it as a natural extension); (c) integration with operational-level dispatching models; (d) application to civilian air–ground EMS systems; (e) testing on real-world military planning scenarios. |
| **Contribution** | Provides closure and points toward the PhD dissertation as a natural next step (network construction as a decision), without including that content in this paper. |
| **Word count** | 400–500 words |
| **Figures** | None |
| **Tables** | None |

---
---

# SUMMARY OF THE PAPER'S CORE ELEMENTS

## Innovation Points

1. **A new intermodal location-allocation formulation on coupled networks.** The paper proposes a multi-objective MILP for locating evacuation facilities (CCPs, LZs, MTFs) and allocating demand across ground, air, and intermodal modes on a dual network. The formulation introduces transshipment-coupling constraints at LZ nodes and air corridor capacity constraints that create endogenous feedback between the two networks—a structural feature absent from all prior MEDEVAC location models.

2. **Wasserstein DRO for the dual-network location problem.** A two-stage distributionally robust optimization reformulation simultaneously handles uncertainty in casualty demand and ground travel times. The first stage (facility location) is decided before uncertainty resolves; the second stage (mode assignment, flow allocation) adapts to realized conditions. The Wasserstein ambiguity set provides out-of-sample robustness guarantees.

3. **A nested Benders decomposition algorithm exploiting dual-network structure.** The algorithm decomposes the problem into a master (facility location) and two network-specific subproblems (ground flow, air flow) linked through transshipment nodes. Feasibility cuts from the air subproblem encode the synergy mechanism: when air corridors are congested, the master adjusts ground-side facility decisions. Acceleration strategies (Pareto-optimal cuts, valid inequalities, warm-starting) are tailored to the intermodal structure.

## Problem

Existing MEDEVAC location models consider only a single transport mode or treat the air network as a trivially unconstrained graph, ignoring the structural sparsity and capacity constraints of real air route networks. No existing method jointly optimizes facility locations and mode assignments on coupled dual-mode networks under distributional uncertainty with multiple objectives (coverage, equity, cost). This leads to facility configurations that fail to exploit intermodal synergy.

## Method

The approach has three components: (i) a tri-objective MILP on a coupled air–ground network with transshipment-coupling and capacity constraints; (ii) a Wasserstein DRO reformulation yielding a tractable two-stage mixed-integer program; (iii) a nested Benders decomposition with network-specific subproblems and tailored acceleration strategies.

## Expected Conclusions

The intermodal location model produces facility configurations that differ significantly from single-mode and Euclidean-air benchmarks: LZ locations shift toward corridor-accessible areas, and the intermodal mode serves a non-trivial demand fraction. The nested Benders decomposition outperforms direct MILP and standard Benders, with the advantage growing with instance size. The DRO solution provides measurable robustness gains in Golden Hour compliance under unseen scenarios.

---

**Total estimated paper length:** 6,500–8,500 words (excluding references).
**Recommended figure count:** 10 figures.
**Recommended table count:** 8 tables.
**Target venues (methodological focus):** European Journal of Operational Research, Transportation Research Part E, Computers & Operations Research, Omega.

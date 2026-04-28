# Refined Paper Outline: Dual-Network MEDEVAC Location-Allocation Under Airspace Control Constraints

---

## TASK 1 — Chapter and Subsection Title Options

### Chapter 1 (Introduction)

| Option | Title |
|--------|-------|
| A | Introduction |


### Chapter 2 (Literature Review) — Renaming Options


**Subsection-level options:**

| Subsection | Option A | Option B | Option C |
|------------|----------|----------|----------|
| 2.1 | Review of Military Medical Evacuation Location-Allocation Models 
| 2.2 | Multimodal Emergency Facility Location | Air–Ground Integrated Emergency Service Location | Coupled-Mode Facility Location in Emergency Medical Services |


### Chapter 3 (Air Route Network Construction)

| Option | Title |
|--------|-------|
| A | Air Route Network Construction Under Battlefield Airspace Control |


**Subsection-level options:**

| Subsection | Option A | Option B | Option C |
|------------|----------|----------|----------|
| 3.1 | Airspace Control Doctrine and Its Network Implications |
| 3.2 | Algorithm for Generating the Air Network G_air | Constructing the Air Route Graph: Waypoints, Corridors, and Constraints | A Systematic Procedure for Air Network Generation |
| 3.3 | Properties of the Constructed Network | Structural Analysis: Sparsity, Connectivity, and Comparison with the Euclidean Baseline | Network Characteristics and Baseline Comparis on |

---

### Chapter 4 (方法Methoed)

| Option | Title |
|--------|-------|
方法

**Subsection-level options:**

| Subsection | Option A | Option B | Option C |
|------------|----------|----------|----------|
| 4.1 || Facility Types, Decision Variables, and Evacuation Mode Selection | 
| 4.2 | Multi-Objective MILP Formulation | 
| 4.3 || Handling Uncertainty via Distributionally Robust Optimization | 
| 4.4 | Solution via Benders Decomposition | 

---

### Chapter 5 (Numerical Study)可以变成analizy？

| Option | Title |
|--------|-------|
| A | Computational Experiments and Analysis |
| B | Numerical Study: Scenario Design, Results, and Insights |
| C | Testing, Results, and Managerial Implications |

**Subsection-level options:**

| Subsection | Option A | Option B | Option C |
|------------|----------|----------|----------|
| 5.1 |Test Scenario Construction |
| 5.2 | Value of Modeling Airspace Constraints | Impact of Airspace Constraints on Facility Locations and Evacuation Performance | Constrained vs. Unconstrained Air Network: A Comparative Analysis |
| 5.3 | Pareto Frontier Analysis Across Objectives |
| 5.4 | Sensitivity ？鲁棒性？
| 5.5 |  Algorithmic Efficiency and Scalability | 
---

### Chapter 6 (Conclusion)

|

---
---

## TASK 2 — Detailed Design for Each Subsection

Below, each subsection is specified with: what to write, contribution to the paper, approximate word count, and planned figures/tables.

---

### 1.1 — Background and Motivation

| Element | Detail |
|---------|--------|
| **What to write** | Open with the Golden Hour doctrine and its operational significance. Describe the MEDEVAC chain: Point of Injury → CCP → LZ → MTF. Explain that current large-scale combat operations (LSCO) present a dual challenge: (i) ground evacuation is slow and vulnerable to enemy action, requiring air assets, but (ii) air evacuation operates in contested, capacity-limited airspace—not in an unconstrained sky. Introduce the tension: prior optimization models treat the air network as fully connected (Euclidean), ignoring the reality that helicopters must follow designated corridors (MRRs), avoid restricted operating zones (ROZs), and comply with airspace control orders (ACOs). |
| **Contribution** | Establishes practical relevance and frames the research gap narratively before formalizing it. |
| **Word count** | 400–500 words |
| **Figures** | **Figure 1**: A conceptual illustration of the MEDEVAC chain (demand point → CCP → LZ → MTF) overlaid on a battlefield schematic showing both road segments and air corridors, with restricted zones highlighted. Purpose: gives the reader an immediate visual understanding of the dual-network problem. |
| **Tables** | None |

---

### 1.2 — Research Gap and Contributions

| Element | Detail |
|---------|--------|
| **What to write** | Concisely state the three gaps: (1) no existing MEDEVAC model captures airspace control constraints as a structured air network; (2) no model jointly optimizes facility locations across coupled ground and air networks with mode-assignment decisions; (3) the interplay between airspace capacity and ground evacuation load has not been studied. Then state the paper's contributions (matching the three gaps). End with a crisp research question. |
| **Contribution** | Crystallizes the novelty claims and sets reviewer expectations. |
| **Word count** | 300–400 words |
| **Figures** | None |
| **Tables** | **Table 1**: A positioning table comparing this paper with 5–7 key prior studies (Jenkins et al. 2020; Lejeune & Margot 2018; Grannan et al. 2015; Wu et al. 2024; the two-stage air–ground covering model) across dimensions: air network modeled? airspace constraints? ground network? coupled mode assignment? uncertainty treatment? multi-objective? Purpose: a single-glance proof that the contribution is non-overlapping with existing work. |

---

### 1.3 — Paper Organization

| Element | Detail |
|---------|--------|
| **What to write** | A brief paragraph (3–4 sentences) stating the structure of the remaining chapters. |
| **Contribution** | Reader navigation aid. |
| **Word count** | 80–120 words |
| **Figures** | None |
| **Tables** | None |

---

### 2.1 — Military MEDEVAC Location-Allocation Models

| Element | Detail |
|---------|--------|
| **What to write** | Review the Jenkins et al. stream (2018, 2020, 2021): location-allocation of MASFs, dispatching, approximate dynamic programming. Review Lejeune & Margot (2018): endogenous uncertainty, Golden Hour enforcement, MINLP. Review Grannan et al. (2015): maximum expected covering with two classes of air assets. Review Rodriguez et al. (2023): joint MEDEVAC problem with random forest ADP. Identify the common assumption across all: the air network is treated as unconstrained (point-to-point Euclidean or great-circle). Highlight what each paper optimizes (location, dispatching, routing) and what it omits. |
| **Contribution** | Documents the state of the art in the paper's primary domain and pinpoints the shared gap (no airspace network structure). |
| **Word count** | 500–650 words |
| **Figures** | None |
| **Tables** | None (the positioning table in 1.2 serves this role) |

---

### 2.2 — Air Corridor Network Design and Airspace Optimization
2.2  - 战场空域管控
| Element | Detail |
|---------|--------|
| **What to write** | Review two sub-streams: (a) civil air traffic management — air route network optimization in fragmented airspace (Wang et al. 2017, Chinese Journal of Aeronautics: cellular automata for route planning around PRDs); air corridor planning via MCNF for urban drone delivery (He et al. 2025, TR-E); UAM vertiport location with multimodal integration. (b) Military airspace doctrine — FM 3-52, JP 3-52, the ASTARTE/IMPACT deconfliction programs, MRR definitions. Explain that stream (a) provides graph-construction methods and stream (b) provides the constraint vocabulary, but no one has combined them for MEDEVAC. |
| **Contribution** | Bridges the gap between the ATM/UAM literature (which models airspace as a network) and the MEDEVAC literature (which does not). Justifies borrowing network-construction ideas from civil ATM and adapting them to the military context. |
| **Word count** | 500–650 words | 
| **Figures** | None |
| **Tables** | None |

---

### 2.3 — Multimodal Emergency Facility Location

| Element | Detail |
|---------|--------|
| **What to write** | Review civilian air–ground EMS models: the two-stage covering location model for air–ground rescue (MDPI Sustainability, 2019) with four scheduling modes; Wu et al. (2024, TR-E) on EMS location with SA, equity, and DRO; the Benders decomposition approach for multimodal facility location (IEEE T-ITS, 2025). Distinguish civilian EMS from military MEDEVAC: in civilian settings, the air network is essentially unconstrained (a helicopter can fly anywhere not prohibited by FAA TFRs); in military settings, this assumption fails catastrophically. |
| **Contribution** | Shows that multimodal coupling exists in civilian EMS but that the military context introduces fundamentally different airspace constraints, justifying a new model rather than a mere parameter change. |
| **Word count** | 400–500 words |
| **Figures** | None |
| **Tables** | None |

---

### 2.4 — Research Gap Synthesis

| Element | Detail |
|---------|--------|
| **What to write** | A short, sharp synthesis paragraph. Three streams reviewed: (1) military MEDEVAC optimization—strong models but no airspace network; (2) 战场空域管控（标题中的）—rich methods but not applied to MEDEVAC; (3) civilian multimodal EMS—coupled modes but unrealistic for contested airspace. This paper sits at the intersection of all three. |
| **Contribution** | Closes the literature review with a clear "this is what we do that nobody else has done" statement. |
| **Word count** | 200–300 words |
| **Figures** | **Figure 2**: A Venn diagram or conceptual framework showing the three literature streams and the paper's position at their intersection. Purpose: visual summary of the research gap. |
| **Tables** | None |

---

### 3.1 — Doctrinal Inputs: From ACO/ACP to Graph Elements

| Element | Detail |
|---------|--------|
| **What to write** | Systematically enumerate the airspace control measures (ACMs) from FM 3-52 and JP 3-52 that are relevant to MEDEVAC helicopter operations: (a) Minimum-Risk Routes (MRRs) — designated low-altitude corridors; (b) Restricted Operating Zones (ROZs) — areas closed to flight; (c) High-Density Airspace Control Zones (HIDACZs) — zones with capacity limits; (d) Coordinating Altitude — altitude separation between layers; (e) Airspace Control Orders (ACOs) — time-windowed availability. For each ACM, provide its doctrinal definition and state its graph-theoretic equivalent (edge set, node/edge deletion, edge capacity, edge time-window). This subsection is descriptive and definitional. |
| **Contribution** | This is a key contribution — the first formal mapping from military airspace doctrine to graph-theoretic constructs in the MEDEVAC literature. It provides the "translation rules" that make the air network construction principled rather than ad hoc. |
| **Word count** | 500–650 words |
| **Figures** | None (the mapping is best presented in a table) |
| **Tables** | **Table 2**: Mapping table with columns: Airspace Control Measure | Doctrinal Definition (abbreviated) | Graph-Theoretic Equivalent | Effect on G_air. Rows: MRR, ROZ, HIDACZ, coordinating altitude, ACO time window, threat zone. Purpose: the single most important table in the paper — a reusable reference that other researchers can cite and extend. |

---

### 3.2 — Algorithm for Generating the Air Network G_air

| Element | Detail |
|---------|--------|
| **What to write** | Present a step-by-step algorithm (pseudo-code or numbered procedure) for constructing G_air from operational inputs: (Step 1) Define V_a: place waypoint nodes at all LZs, FARPs, MTF helipads, and MRR intersection/turning points. (Step 2) Define E_a: create directed edges along each designated MRR segment between consecutive waypoints; assign travel time and risk weight to each edge based on distance, terrain, and threat exposure. (Step 3) Apply ROZ deletions: remove all nodes and edges that fall within restricted operating zones. (Step 4) Apply HIDACZ capacity constraints: assign edge capacity c_a(e) to corridors within high-density zones. (Step 5) Apply ACO time windows: assign availability intervals T_a(e) to time-restricted corridors. (Step 6) Apply threat-based weighting: for edges near known enemy air-defense positions, inflate the risk component of the edge weight. The output is G_air = (V_a, E_a, c_a, w_a, T_a). Discuss computational complexity briefly. |
| **Contribution** | Provides a reproducible, algorithmic method for constructing the air network — moving from doctrinal rules (Section 3.1) to a concrete computational object. This is the methodological core of Contribution 1. |
| **Word count** | 600–800 words |
| **Figures** | **Figure 3**: A worked example showing the algorithm applied to a small illustrative battlefield. Panel (a): the raw geographic area with MRR paths, ROZs, and threat zones overlaid. Panel (b): the resulting graph G_air with nodes, edges, deleted regions, and capacity/risk annotations. Panel (c): for comparison, the naive Euclidean "fully connected" air network on the same node set. Purpose: visually demonstrates that G_air is sparse and structurally different from the unconstrained network. This is a critical figure — it should be visually compelling and immediately convey the paper's core idea. |
| **Tables** | None |

---

### 3.3 — Properties of the Constructed Network

| Element | Detail |
|---------|--------|
| **What to write** | Analyze the structural properties of G_air relative to the naive Euclidean network: graph density (|E_a| vs. |V_a|² comparison), average node degree, diameter, connectivity (is G_air connected? if not, what are the implications for reachability?), distribution of edge weights. Discuss how these properties affect the downstream optimization: a sparse, disconnected air network means some demand points can only be served by ground, creating forced mode assignment. Discuss the sensitivity of network structure to the number/placement of ROZs and the width of corridors. |
| **Contribution** | Provides analytical justification for why modeling airspace constraints matters — if G_air were nearly complete, the Euclidean approximation would be harmless; but if G_air is sparse (as it typically is), the approximation introduces significant error. |
| **Word count** | 400–500 words |
| **Figures** | **Figure 4**: Comparative metrics (bar charts or radar plot) showing: number of edges, average degree, network diameter, and average path length for G_air vs. the Euclidean baseline, across 3–4 different airspace constraint severity levels (e.g., permissive, moderate, restrictive). Purpose: quantifies the structural gap between the constrained and unconstrained networks. |
| **Tables** | **Table 3**: Summary statistics of G_air under different airspace control scenarios (number of nodes, edges, density, connected components, average risk-weighted path length). Purpose: provides numerical evidence supporting the qualitative argument that airspace constraints fundamentally alter network structure. |

---

### 4.1 — Decision Structure

| Element | Detail |
|---------|--------|
| **What to write** | Define the facility types and their relationships: CCPs (casualty collection points, located on V_g), LZs (landing zones, located on V_g ∩ V_a — the transshipment interface), MTFs (medical treatment facilities, accessible from both networks). Define the decision variables: binary open/close for each candidate CCP, LZ, MTF; continuous flow variables on ground arcs and air arcs; binary mode-assignment variables (each demand point is assigned to a ground-only, air-only, or ground-to-air path). Define the parameter sets: demand, capacity, cost. Clearly state the three evacuation modes and the path structure for each. |
| **Contribution** | Provides a complete, formal problem definition that is self-contained and unambiguous. The explicit mode-assignment decision is the mechanism through which air–ground synergy is captured. |
| **Word count** | 500–600 words |
| **Figures** | **Figure 5**: A schematic of the three evacuation modes on the coupled network. Mode 1 (ground only): demand → CCP → MTF via G_ground. Mode 2 (air only): demand → LZ → MTF via G_air. Mode 3 (ground-to-air): demand → CCP → LZ (via G_ground) → MTF (via G_air). Purpose: makes the coupling structure immediately clear. |
| **Tables** | **Table 4**: Notation table listing all sets, parameters, and decision variables with their definitions and domains. Purpose: standard reference table for the mathematical formulation. |

---

### 4.2 — Multi-Objective MILP Formulation

| Element | Detail |
|---------|--------|
| **What to write** | Present the complete mathematical program. Objective 1: Maximize spatial accessibility (SA) — e.g., a weighted sum of demand-point-level accessibility scores, where accessibility is a decreasing function of evacuation time. Objective 2: Maximize equity — minimize the variance (or Gini/Theil index) of SA across demand points. Objective 3: Minimize total cost — facility construction/activation costs + transportation costs + helicopter operating costs. Constraints: (a) Golden Hour: total evacuation time from demand point to MTF ≤ 60 min for each assigned path; (b) facility capacity: each CCP, LZ, MTF has a maximum throughput; (c) air corridor capacity: flow on each air edge ≤ c_a(e); (d) time-window: air edge e can only be used during T_a(e); (e) demand satisfaction: each demand point is assigned exactly one mode and path; (f) coupling: flow balance at LZ transshipment nodes (ground inflow = air outflow). Discuss the multi-objective handling: ε-constraint method or weighted-sum with Pareto exploration. |
| **Contribution** | The mathematical formulation is the core technical artifact of the paper. The novel elements are: the air corridor capacity and time-window constraints (absent from all prior MEDEVAC models), and the coupling constraints at LZ nodes (which formalize the air–ground synergy). |
| **Word count** | 700–900 words |
| **Figures** | None (the formulation is self-contained as equations) |
| **Tables** | None (the notation table in 4.1 supports this section) |

---

### 4.3 — Robust Optimization for Demand and Travel Time Uncertainty

| Element | Detail |
|---------|--------|
| **What to write** | Motivate why uncertainty matters: casualty demand locations are unpredictable (determined by enemy action), and ground travel times are stochastic (terrain, enemy interdiction, weather). Define the uncertainty sets: (a) demand uncertainty — a Wasserstein ambiguity set over demand distributions, or a discrete scenario set; (b) travel time uncertainty — budgeted uncertainty set for ground edge travel times. Reformulate the deterministic MILP as a distributionally robust optimization (DRO) problem: maximize worst-case expected SA over the ambiguity set, subject to the same constraints. Show the tractable reformulation (e.g., via strong duality or p-order cone programming, following Wu et al. 2024). If the full DRO is too complex for a short paper, present a simpler robust counterpart (e.g., Bertsimas–Sim budgeted uncertainty) and note the DRO extension as future work. |
| **Contribution** | Addresses the stochastic nature of battlefield conditions. The uncertainty treatment is not the primary innovation (it adapts existing methods) but is necessary for the model to be operationally credible. |
| **Word count** | 500–700 words |
| **Figures** | None |
| **Tables** | None |

---

### 4.4 — Solution via Benders Decomposition

| Element | Detail |
|---------|--------|
| **What to write** | Explain why decomposition is needed: the coupled MILP is large (binary facility decisions × continuous flow on two networks × scenarios). Present the Benders decomposition structure: (Master) facility location and mode-assignment decisions (binary variables); (Subproblem-Ground) given fixed facilities and assignments, optimize ground flows on G_ground; (Subproblem-Air) given fixed facilities and assignments, optimize air flows on G_air subject to corridor capacities and time windows. Derive the optimality and feasibility cuts from the dual of each subproblem. Discuss the key insight: when the air subproblem is infeasible (corridor capacity exceeded), the resulting feasibility cut forces the master to either (i) shift demand to ground mode, (ii) open additional LZs near less congested corridors, or (iii) reduce the load on the binding corridor — this is the formal mechanism of air–ground synergy. Briefly mention acceleration: Pareto-optimal cuts, warm-starting, cut aggregation. |
| **Contribution** | Provides a computationally tractable solution method and, critically, explains how the decomposition structure reveals the synergy between the two networks (via dual prices feeding back from the air subproblem to the master). |
| **Word count** | 600–800 words |
| **Figures** | **Figure 6**: Flowchart of the Benders decomposition algorithm showing the master problem, ground subproblem, air subproblem, cut generation, and convergence check. Purpose: a standard algorithm schematic that makes the procedure reproducible. |
| **Tables** | None |

---

### 5.1 — Instance Generation and Scenario Design

| Element | Detail |
|---------|--------|
| **What to write** | Describe the test scenario: a stylized theater of operations (could be inspired by a publicly available military planning scenario or a synthetic region). Specify: geographic extent (e.g., 100 km × 80 km), number of demand points (e.g., 20–50), candidate CCP locations (e.g., 10–20), candidate LZ locations (e.g., 8–15), candidate MTF locations (e.g., 3–5). Describe the ground network: generated from a road network (grid or random planar graph) with realistic edge travel times. Describe the air network: generated using the algorithm in Section 3.2, with specific numbers of MRRs, ROZs, and HIDACZs. Define the baseline: the same scenario but with an unconstrained (Euclidean) air network. Define parameter settings: facility costs, helicopter operating costs, demand distributions, Golden Hour threshold. |
| **Contribution** | Provides full experimental reproducibility. The baseline definition is critical — it enables the "value of airspace constraints" comparison. |
| **Word count** | 500–600 words |
| **Figures** | **Figure 7**: Map of the test scenario showing the ground network, air network (with corridors, ROZs, threat zones), demand points, and candidate facility locations. Purpose: orients the reader for all subsequent results. |
| **Tables** | **Table 5**: Parameter settings table (facility costs, capacities, helicopter speed, Golden Hour threshold, demand distribution parameters, number of scenarios for uncertainty). Purpose: enables replication. |

---

### 5.2 — Value of Modeling Airspace Constraints

| Element | Detail |
|---------|--------|
| **What to write** | This is the most important experimental section. Compare three models: (A) the proposed dual-network model with full airspace constraints; (B) a single-network ground-only model (no air evacuation); (C) a dual-network model with unconstrained (Euclidean) air network (the "naive" approach used in prior literature). For each, report: optimal facility locations, mode splits (% ground, % air, % mixed), average evacuation time, Golden Hour compliance rate, SA score, equity measure, total cost. Show that Model C over-estimates air accessibility and produces facility configurations that are infeasible or suboptimal when airspace constraints are imposed. Show that Model A finds different, better-adapted facility locations (e.g., LZs near uncongested corridors, CCPs that provide ground backup for demand points unreachable by air). |
| **Contribution** | Directly proves the paper's core thesis: ignoring airspace constraints leads to operationally flawed MEDEVAC plans. This is the "so what" experiment. |
| **Word count** | 600–800 words |
| **Figures** | **Figure 8**: Side-by-side maps showing optimal facility locations under Model A vs. Model C. Highlight locations that differ and explain why (e.g., "Model C places LZ here because it assumes direct air access; Model A shifts the LZ 8 km east to align with an available MRR"). **Figure 9**: Bar chart comparing key performance metrics (average evacuation time, Golden Hour compliance %, SA, equity) across Models A, B, and C. Purpose: the definitive evidence figure. |
| **Tables** | **Table 6**: Detailed comparison of Models A, B, C: number of open facilities by type, mode split percentages, objective function values, Golden Hour violation count. |

---

### 5.3 — Pareto Frontier Analysis

| Element | Detail |
|---------|--------|
| **What to write** | Using the ε-constraint method, trace the Pareto frontier across the three objectives (SA, equity, cost). Present 2D Pareto plots (SA vs. cost; equity vs. cost; SA vs. equity) and discuss the trade-offs. Identify "knee" solutions that offer the best compromise. Discuss how the shape of the Pareto frontier changes when airspace constraints are tightened (e.g., more ROZs, lower corridor capacities) — does the frontier shift inward (worse) and by how much? |
| **Contribution** | Provides decision-support value: military medical planners can use the Pareto frontier to select solutions that match their operational priorities. |
| **Word count** | 400–550 words |
| **Figures** | **Figure 10**: 2D Pareto frontier plots (at least two panels: SA vs. cost, equity vs. cost) with curves for different airspace constraint severity levels. Purpose: shows both the trade-off structure and the sensitivity to airspace conditions. |
| **Tables** | **Table 7**: Selected Pareto-optimal solutions (3–5 representative points) with their objective values and facility configurations. Purpose: gives concrete examples of what each trade-off "looks like" in operational terms. |

---

### 5.4 — Sensitivity to Airspace Degradation

| Element | Detail |
|---------|--------|
| **What to write** | Simulate airspace degradation scenarios: (a) corridor closure — one or more MRRs become unavailable (modeled as edge deletion in G_air); (b) threat escalation — enemy air-defense systems activate, increasing risk weights on certain corridors; (c) capacity reduction — HIDACZs tighten capacity limits due to concurrent air operations. For each scenario, re-solve the model and report how facility locations, mode splits, and performance metrics change. Discuss the operational implication: how resilient is the MEDEVAC plan to airspace disruptions? Does the model automatically shift load to ground when air corridors degrade? |
| **Contribution** | Demonstrates the model's value for contingency planning and robustness analysis — a practical feature that would appeal to military planners. |
| **Word count** | 400–550 words |
| **Figures** | **Figure 11**: A heat map or small-multiple set showing how Golden Hour compliance rate degrades as the number of closed corridors increases, with separate curves for different ground network densities. Purpose: reveals the interaction between air degradation and ground backup capacity. |
| **Tables** | **Table 8**: Degradation scenario results: for each scenario (baseline, 1 corridor closed, 2 closed, threat escalation, capacity reduction), report mode split, average evacuation time, Golden Hour compliance, and change in optimal facility locations (number of facilities that moved). |

---

### 5.5 — Computational Performance

| Element | Detail |
|---------|--------|
| **What to write** | Report solution times for the Benders decomposition algorithm across instance sizes (small: 20 demand points, medium: 50, large: 100). Compare with direct MILP solution via CPLEX/Gurobi. Report number of Benders iterations to convergence, optimality gap at termination, and wall-clock time. Discuss scalability: at what instance size does the decomposition become essential? Briefly note the effect of acceleration strategies (Pareto-optimal cuts, warm-starting). |
| **Contribution** | Establishes computational tractability — necessary for the model to be useful in practice. |
| **Word count** | 300–400 words |
| **Figures** | None |
| **Tables** | **Table 9**: Computational performance table: instance size (demand points × candidate facilities × scenarios) | direct MILP time | Benders time | iterations | gap. Purpose: standard algorithmic benchmarking. |

---

### 6 — Conclusions and Future Research

| Element | Detail |
|---------|--------|
| **What to write** | Summarize the two contributions: (1) a principled method for translating battlefield airspace doctrine into an air route network graph, and (2) a joint location-allocation model on the coupled dual network with multi-objective optimization and robust uncertainty treatment. Summarize the main experimental findings: modeling airspace constraints changes optimal facility locations significantly; ignoring them leads to plans that violate the Golden Hour under realistic conditions; the Benders decomposition is computationally tractable. State limitations: the model is static (single-period); dynamic re-routing and real-time dispatching are not addressed; the threat model is exogenous. Propose future directions: (a) dynamic/multi-period extension (airspace changes over time as the battle evolves); (b) integration with dispatching/routing decisions (operational level, extending Jenkins et al. 2021); (c) incorporation of unmanned MEDEVAC platforms; (d) field validation with military planners. |
| **Contribution** | Closes the paper with a clear summary and actionable next steps. |
| **Word count** | 400–500 words |
| **Figures** | None |
| **Tables** | None |

---
---

## TASK 3 — Summary of the Paper's Core Elements

### Innovation Points

1. **Airspace-to-graph translation method.** This paper is the first to systematically map battlefield airspace control measures (MRRs, ROZs, HIDACZs, ACOs) into a formal network graph G_air with edge capacities, risk weights, and time windows. This transforms the air evacuation problem from a trivially unconstrained point-to-point model into a realistic, capacity-constrained network routing problem.

2. **Coupled dual-network location-allocation model.** A bi-modal MILP is formulated on the coupled ground–air network, with explicit mode-assignment decisions and transshipment coupling at LZ nodes. Air corridor capacity constraints create feedback: when air capacity binds, demand is redirected to ground routes, changing optimal facility locations. This interdependence — formalized via Benders feasibility cuts from the air subproblem — is the mechanism of air–ground synergy.

3. **Quantification of the "airspace gap."** Through controlled experiments comparing constrained vs. unconstrained air networks, the paper demonstrates that ignoring airspace constraints leads to substantially different (and operationally inferior) MEDEVAC plans, providing an evidence-based argument for why this modeling dimension matters.

### Problem

Existing military MEDEVAC location-allocation models treat the air evacuation network as fully connected, ignoring battlefield airspace control constraints (restricted zones, corridor capacities, time windows). This leads to facility configurations that over-estimate air accessibility and may fail to meet the Golden Hour requirement under realistic airspace conditions.

### Method

The approach has three components: (i) a rule-based algorithm that constructs a constrained air route network G_air from airspace doctrine inputs; (ii) a multi-objective (coverage, equity, cost) MILP on the coupled dual network (G_ground, G_air) with robust optimization for demand and travel time uncertainty; and (iii) a Benders decomposition solution method with ground and air subproblems that reveals the synergy structure between the two networks.

### Expected Conclusions

Modeling airspace constraints significantly alters optimal facility locations and mode allocations compared to the unconstrained baseline. Plans derived from unconstrained models exhibit higher Golden Hour violation rates when airspace constraints are imposed post hoc. The proposed model produces more resilient MEDEVAC configurations that gracefully degrade under airspace disruptions by shifting load between air and ground modes. The Benders decomposition approach solves realistic instances within acceptable computation times.

---

**Total estimated paper length:** approximately 7,000–9,000 words (excluding references), consistent with a standard journal article in Transportation Research Part E, Omega, or European Journal of Operational Research.

**Recommended figure count:** 11 figures.
**Recommended table count:** 9 tables.

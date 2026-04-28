# Method Evaluation & Restructured Paper Outline
## For: Air-Ground Intermodal MEDEVAC Location-Allocation Under Airspace Control Constraints

---

# PART I — Critical Method Evaluation

## 1. Two-Stage Wasserstein DRO + Column-and-Constraint Generation ★★★★★ RECOMMENDED

### Why it fits
Your problem has two natural stages: **Stage 1** (here-and-now) = facility location + mode assignment (binary); **Stage 2** (wait-and-see) = casualty flow routing on the dual network under realized demand & travel times. The Wasserstein DRO wraps Stage 2 in a worst-case expectation over an ambiguity set, making the location plan robust to battlefield uncertainty without assuming a known distribution.

The column-and-constraint generation (C&CG) algorithm (Zeng & Zhao 2013) solves this by iteratively: (1) the master fixes locations under a subset of scenarios; (2) the adversary (inner max) finds the worst-case demand realization; (3) the adversary's scenario is added as a new column-constraint pair. Each iteration solves a bi-level min-max-min problem — computationally heavy by design.

### Why it is computationally demanding
- Inner adversarial problem: a max over a Wasserstein ball — requires solving a dual reformulation (conic or LP) at each C&CG iteration
- Binary first-stage × continuous second-stage × scenario generation = three nested optimization layers
- The dual network structure (ground + constrained air) doubles the second-stage flow variables
- Multi-objective handling (ε-constraint) multiplies the entire solve by the number of Pareto points

### Recent literature (2024–2026)
- **Huang, Zhao & Wu (2025)**, "Benders Decomposition for Multimodal Facility Location Allocation Problem Considering Capacity Levels and Uncertainty," *IEEE T-ITS* 26(7). → DRO + Benders for multimodal hub location. **Directly comparable.**
- **Wang, Liu, You & Wang (2025)**, "Wasserstein distributionally robust facility location and capacity planning for disaster relief," *Expert Systems with Applications* 272:126647. → Wasserstein DRO for humanitarian facility location.
- **Seyedi et al. (2025)**, "WDRO for Chance Constrained Facility Location Under Uncertain Demand," *Mathematics* 13(13):2144. → GA + cJKO scheme for Wasserstein DRO.
- **Yu & Yang (2025, SSRN)**, "Two-stage robust optimization for location-allocation-rostering with demand uncertainty." → Nested C&CG for facility location with integer second-stage.
- **Zhang, Yang & Gao (2024)**, "A Short and General Duality Proof for Wasserstein DRO," *Operations Research* 73(4):2146-2155.
- **Two-stage DRO for drone-supported facility location (2025)**, *Omega*. → C&CG + Wasserstein for drone-aided humanitarian logistics.

### Upgrade path from your current outline
Your Outline C already has DRO (§4.3) and Benders (§4.4). The upgrade is: **replace Benders with C&CG** and make the Wasserstein DRO the central methodological contribution rather than an appendage. C&CG is strictly more powerful than Benders for two-stage robust/DRO problems (it generates both columns and constraints, handling the adversarial scenario explicitly).

---

## 2. Two-Stage Adaptive Robust Optimization (ARO) + Nested C&CG ★★★★☆ STRONG ALTERNATIVE

### Why it fits
ARO uses a polyhedral/budgeted uncertainty set instead of Wasserstein. The Stage-1/Stage-2 structure is identical. The key advantage: ARO with budgeted uncertainty is very natural for airspace degradation (your §5.4) — you model "at most Γ corridors fail" as a budget constraint, and the adversary chooses which corridors to close within that budget.

### Why it is computationally demanding
- With integer recourse (binary mode-assignment in Stage 2), the inner max problem becomes a bilevel mixed-integer program → NP-hard subproblem at each C&CG iteration
- Nested C&CG (NC&CG) adds an inner Benders or branch-and-cut loop inside each outer iteration

### Recent literature
- **Li & Xu (2024)**, "Reliable hub location under disruptions," *Flexible Services and Manufacturing J.* 36(4). → Two-stage ARO + C&CG for hub location with disruption.
- **Liu et al. (2025, TR-E)**, "Two-stage adaptive robust optimization for location-routing with drone delivery in humanitarian relief." → CCG-IBD-BP hybrid algorithm. **Very close analog.**
- **Zhu, Boyles & Unnikrishnan (2022)**, "Two-stage robust facility location with drones," *TR-C* 137:103563.
- **Müllerklein & Fontaine (2025, arXiv)**, "A fast approximate C&CG method for two-stage robust MIPs." → Acceleration techniques for C&CG.

### Difference from Method 1
DRO (Method 1) is data-driven — you construct the ambiguity set from empirical casualty data. ARO (Method 2) is worst-case over a geometric set — you specify it from military doctrine (e.g., "at most 3 corridors fail"). Both are publishable in top journals. DRO is more fashionable in 2024–2025 and fits the TR-E / EJOR audience better. ARO is slightly more natural for the military scenario narrative.

**My recommendation: use DRO for demand uncertainty + ARO for airspace degradation as a secondary analysis in §5.4.** This gives you two uncertainty modeling contributions.

---

## 3. Deep Reinforcement Learning (DRL) for Facility Location ★★☆☆☆ NOT RECOMMENDED

### Why it does NOT fit well
- DRL for facility location is still in the "proof-of-concept" stage. The ACM WWW 2025 paper (graph-based RL) and the ACM SIGSPATIAL 2024 paper (DRL for location-routing) show feasibility but do not outperform exact methods for problems at the scale you need (20–100 demand points).
- Your problem has hard constraints (Golden Hour, corridor capacity, time windows) that DRL handles poorly — constraint violation during training is a major unsolved issue.
- Top OR journals (TR-E, EJOR, Omega) are skeptical of pure DRL for facility location. Reviewers will ask: "Why not just solve the MILP?"
- DRL shines for real-time dispatching (Jenkins et al. 2021 use ADP, not DRL). Your paper is about strategic location — a static optimization where exact/robust methods are appropriate.

### Honest assessment
DRL would be a valid contribution for a *different* paper in your dissertation — specifically the dispatching/scheduling sub-problem where decisions are sequential and the state space is enormous. For the location-allocation paper, it would weaken rather than strengthen the contribution.

---

## 4. Approximate Dynamic Programming (ADP) ★★★☆☆ PARTIAL FIT

### Why it partially fits
ADP (specifically value function approximation) is well-established in MEDEVAC dispatching (Jenkins et al. 2021, Rodriguez et al. 2023 with random forest ADP). However, ADP targets sequential decision-making under uncertainty, which is the dispatching problem, not the location problem.

### Honest assessment
ADP could be used as a second-stage evaluator: fix locations from Stage 1, then simulate real-time dispatching via ADP in Stage 2 to get a more realistic estimate of Golden Hour compliance. This is a good idea for a future paper (integrating location and dispatching), but adding ADP to the current paper makes it too complex — you'd be solving a bilevel problem where Stage 2 is itself an MDP.

**Verdict: save ADP for the dispatching/scheduling paper in your dissertation.**

---

## 5. Large Neighborhood Search (LNS) with Exact Solvers ★★★☆☆ POTENTIAL SECONDARY METHOD

### Why it fits as a secondary solver
LNS (specifically Adaptive LNS) can serve as a scalability accelerator for the C&CG algorithm: when the master problem becomes too large, LNS provides warm-start solutions by destroying and repairing facility configurations. This is a pragmatic engineering contribution, not a methodological one.

### Honest assessment
LNS is not the primary method — it's an acceleration technique. If your computational experiments show that C&CG alone is slow for large instances (100+ demand points), LNS warm-starting is a legitimate addition to §4.4. But it doesn't replace the need for a rigorous optimization framework.

---

## 6. Cooperative Co-Evolutionary Algorithms ★☆☆☆☆ NOT RECOMMENDED

### Why it does NOT fit
Co-evolutionary algorithms decompose a problem into sub-populations that evolve separately and interact. Your problem has a natural decomposition (ground vs. air subproblems), but this decomposition is already handled more rigorously by Benders/C&CG. The co-evolutionary approach would be:
- Less rigorous (no optimality guarantee)
- Harder to publish in OR journals (viewed as heuristic)
- Not clearly superior for your problem size

**Verdict: reject. The mathematical structure of your problem deserves a structured decomposition, not a metaheuristic.**

---

# FINAL RECOMMENDATION

| Rank | Method | Role in Paper | Computational Demand | Journal Fit |
|------|--------|--------------|---------------------|-------------|
| **1** | **Two-Stage Wasserstein DRO + C&CG** | **Primary method** | ★★★★★ | TR-E, EJOR, Omega: perfect |
| 2 | ARO + budgeted uncertainty for airspace | Secondary analysis (§5.4) | ★★★★ | Strengthens robustness analysis |
| 3 | LNS warm-start for C&CG master | Acceleration (if needed for scale) | ★★★ | Practical contribution |
| ✗ | DRL | Not this paper | — | Wrong problem type |
| ✗ | ADP | Save for dispatching paper | — | Sequential decisions, not location |
| ✗ | Co-evolutionary | Reject | — | Inferior to structured decomposition |

---
---

# PART II — Restructured Outline (Based on Outline C)

## Paper Title Options (revised to reflect the method)

| Option | Title |
|--------|-------|
| A | **Data-Driven Distributionally Robust Location-Allocation for Air-Ground Medical Evacuation Under Battlefield Airspace Control** |
| B | **Dual-Network MEDEVAC Facility Location Under Airspace Constraints: A Two-Stage Wasserstein DRO Approach** |
| C | **Battlefield Airspace-Constrained Medical Evacuation: Distributionally Robust Location-Allocation on Coupled Air-Ground Networks** |

Recommendation: **Option A** — it leads with "data-driven," signals the method class immediately, and reads well in both OR and transportation journal contexts.

---

## Chapter 1 — Introduction (unchanged from Outline C)

### 1.1 Background and Motivation
(No change — 400–500 words, Figure 1)

### 1.2 Research Gap and Contributions
| Element | Detail |
|---------|--------|
| **What to write** | Same three gaps as Outline C, but revise Contribution 2 to emphasize: "a two-stage Wasserstein DRO model on the coupled dual network, solved by an enhanced C&CG algorithm that reveals air-ground synergy through adversarial scenario generation." Gap 3 becomes: "no data-driven robust approach has been applied to MEDEVAC facility location under realistic airspace topology." |
| **Contribution statement** | (i) Airspace-to-graph translation; (ii) Two-stage Wasserstein DRO for location-allocation on coupled air-ground networks; (iii) Enhanced C&CG with acceleration; (iv) Quantification of the "airspace gap" + value of data-driven robustness. |
| **Word count** | 300–400 |
| **Tables** | Table 1: Positioning table — add column "Uncertainty treatment" (none / RO / SP / DRO) and column "Solution method" (MILP / Benders / C&CG / ADP). This clearly shows your method is the only C&CG + DRO entry. |

### 1.3 Paper Organization
(No change — 80–120 words)

---

## Chapter 2 — Literature Review

### 2.1 Military MEDEVAC Location-Allocation Models
(No change — 500–650 words)

### 2.2 Battlefield Airspace Control and Air Corridor Network Design
(No change — 500–650 words)

### 2.3 Multimodal Emergency Facility Location Under Uncertainty

| Element | Detail |
|---------|--------|
| **What to write** | **REVISED.** Review in two sub-streams: (a) Civilian multimodal EMS — Wu et al. (2024, TR-E) with SA/equity/DRO; the Benders approach for multimodal location (Huang et al. 2025, IEEE T-ITS). (b) **DRO for facility location under uncertainty** — Wang et al. (2025, Expert Systems) for Wasserstein DRO in disaster relief; Seyedi et al. (2025) for WDRO with chance constraints; the C&CG solution paradigm for two-stage DRO (derived from Zeng & Zhao 2013). Distinguish: in civilian EMS, the air network is unconstrained; in the humanitarian literature, DRO has been applied to ground-only or simple drone networks, never to a dual air-ground network with capacity-constrained corridors. This is the methodological gap. |
| **Contribution** | Positions the paper at the intersection of MEDEVAC operations + DRO methodology + dual-network structure. |
| **Word count** | 500–650 words |

### 2.4 Research Gap Synthesis
| Element | Detail |
|---------|--------|
| **What to write** | Four streams: (1) MEDEVAC optimization — no airspace network, no DRO; (2) airspace management — not applied to MEDEVAC; (3) multimodal EMS — unconstrained air; (4) DRO facility location — ground-only or simple networks. This paper sits at the intersection of all four. |
| **Word count** | 200–300 words |
| **Figures** | Figure 2: Four-circle Venn diagram (replace three-circle from Outline C). |

---

## Chapter 3 — Air Route Network Construction (unchanged)

### 3.1 Doctrinal Inputs: From ACO/ACP to Graph Elements
(No change — 400–500 words, Table 2, Figure 3 Panel a)

### 3.2 Algorithm for Generating the Air Network G_air
(No change — 600–800 words, Figure 3 Panels b-c)

### 3.3 Properties of the Constructed Network
(No change — 400–500 words, Figure 4, Table 3)

---

## Chapter 4 — Model and Solution Method ★★★ MAJOR RESTRUCTURE

### 4.1 Decision Structure and Evacuation Modes
| Element | Detail |
|---------|--------|
| **What to write** | Same as Outline C §4.1. Define CCPs, LZs, MTFs, three modes, coupling at LZ nodes. |
| **Word count** | 500–600 words |
| **Figures** | Figure 5: Three-mode schematic (same as Outline C) |
| **Tables** | Table 4: Notation table |

### 4.2 Deterministic Multi-Objective MILP Baseline

| Element | Detail |
|---------|--------|
| **What to write** | **NEW SUBSECTION.** Present the deterministic version of the model FIRST, before adding uncertainty. This is pedagogically critical — the reader needs to understand the "clean" model before the DRO layer complicates it. Same three objectives (SA, equity, cost). Same constraints (Golden Hour, corridor capacity, time windows, coupling, demand satisfaction). But with fixed (deterministic) demand and travel times. State clearly: "This deterministic model serves as the baseline; §4.3 extends it to handle distributional ambiguity." |
| **Contribution** | The deterministic model is itself a contribution (no prior MEDEVAC model has corridor capacity + time-window constraints). Presenting it separately makes the formulation digestible. |
| **Word count** | 700–900 words |
| **Figures** | None |

### 4.3 Two-Stage Wasserstein DRO Reformulation ★ CORE METHOD SECTION

| Element | Detail |
|---------|--------|
| **What to write** | **(i) Motivation**: Demand (casualty locations/volume) and ground travel times are uncertain on the battlefield. Unlike civilian EMS where historical data is abundant, battlefield data is scarce — the Wasserstein ambiguity set is ideal because it provides finite-sample guarantees (Esfahani & Kuhn 2018). **(ii) Two-stage structure**: Stage 1 (here-and-now): facility location decisions (open/close CCPs, LZs, MTFs) + mode-assignment decisions. Stage 2 (wait-and-see): flow routing on dual network under realized demand and travel times. **(iii) Wasserstein ambiguity set**: Define the type-1 Wasserstein ball of radius ε centered on the empirical distribution of N demand scenarios. The radius ε controls the conservatism — small ε ≈ sample average approximation; large ε ≈ robust optimization. **(iv) Tractable reformulation**: Apply the duality result (Zhang et al. 2024, *Operations Research*) to convert the inner worst-case expectation to a finite convex program. Show that the dual reformulation introduces auxiliary variables λ (dual price for the Wasserstein constraint) and scenario-specific flow variables. **(v) Multi-objective handling**: ε-constraint on equity and cost objectives; maximize worst-case SA as the primary objective. |
| **Contribution** | This is the paper's primary methodological contribution. The novelty is applying Wasserstein DRO to a dual-network facility location problem with air corridor capacity constraints — the corridor constraints create a coupling between the uncertainty realization and network feasibility that does not exist in standard facility location. |
| **Word count** | 800–1000 words |
| **Key equations** | The min-max formulation; the dual reformulation; the tractable counterpart. Expect 8–12 numbered equations. |
| **Figures** | None |
| **Tables** | None |

### 4.4 Enhanced Column-and-Constraint Generation Algorithm ★ CORE ALGORITHM SECTION

| Element | Detail |
|---------|--------|
| **What to write** | **(i) Why C&CG over Benders**: Standard Benders decomposes by fixing binary variables and solving continuous subproblems. C&CG additionally generates worst-case scenarios (columns) and their associated constraints. For two-stage DRO, C&CG is the natural algorithmic framework because the adversarial scenario generation is built into the algorithm structure. **(ii) Algorithm structure**: **Master Problem** (MP): Given a finite set of realized scenarios S_k, minimize the worst-case cost over S_k subject to facility location + mode-assignment constraints. **Subproblem** (SP): Given fixed locations from MP, find the worst-case demand realization ξ* ∈ Wasserstein ball that maximizes the second-stage cost (evacuation time / Golden Hour violations). This is a max-min problem: max over ξ, min over flow routing. **Column-and-constraint generation**: Add ξ* and its associated flow constraints to the master; re-solve. Iterate until the upper-lower bound gap closes. **(iii) Subproblem decomposition**: The flow subproblem decomposes into a **ground flow subproblem** on G_ground and an **air flow subproblem** on G_air, coupled at LZ transshipment nodes. Show the key insight: when the air subproblem is infeasible (corridor capacity violated under the worst-case demand), the adversary "pushes" demand onto congested corridors, forcing the master to either open alternative LZs or shift demand to ground mode. This is the formal mechanism of air-ground synergy under uncertainty. **(iv) Acceleration strategies**: Pareto-optimal cuts from the dual of each subproblem; warm-starting from the deterministic solution (§4.2); cut aggregation for the multi-scenario master; optional LNS-based heuristic for master warm-start at large scale. **(v) Convergence and complexity**: The C&CG converges in finite iterations (bounded by the number of extreme points of the Wasserstein ball ∩ uncertainty set). Discuss worst-case exponential but typically polynomial practical behavior. |
| **Contribution** | The enhanced C&CG with dual-network decomposition and the air-ground synergy interpretation. The decomposition into ground and air subproblems is specific to this paper's coupled network structure. |
| **Word count** | 800–1000 words |
| **Figures** | **Figure 6**: Flowchart of the enhanced C&CG algorithm. Show: Initialization → Solve MP → Solve Adversarial SP (decomposed into ground + air) → Add scenario to MP → Convergence check → Output. Annotate the air subproblem infeasibility → feasibility cut feedback loop. |
| **Tables** | None |

---

## Chapter 5 — Computational Experiments and Analysis

### 5.1 Instance Generation and Scenario Design
| Element | Detail |
|---------|--------|
| **What to write** | Same as Outline C, but add: (a) empirical demand samples — generate N=50/100/200 historical casualty scenarios from a spatial Poisson process; (b) Wasserstein radius ε selection — use cross-validation or the finite-sample guarantee formula (ε ~ N^{-1/d}); (c) define three model variants for comparison: **Model D** (deterministic dual-network, §4.2), **Model W** (Wasserstein DRO dual-network, §4.3), **Model E** (Euclidean air, deterministic — the naive baseline). |
| **Word count** | 500–600 words |
| **Figures** | Figure 7: Theatre map (same as Outline C) |
| **Tables** | Table 5: Parameter settings (same as Outline C, add: ε values, N values, sample generation method) |

### 5.2 Value of Modeling Airspace Constraints

| Element | Detail |
|---------|--------|
| **What to write** | Compare Models D, W, and E. Show that: (a) Model E over-estimates air accessibility → worse Golden Hour compliance when airspace is imposed post-hoc; (b) Model D (deterministic constrained) is better but fragile — it optimizes for a single demand scenario; (c) **Model W (DRO constrained) produces the most resilient locations** — under out-of-sample demand scenarios, Model W has the highest Golden Hour compliance because it hedges against demand uncertainty while respecting airspace constraints. This is the paper's strongest result: the intersection of airspace constraints + distributional robustness creates fundamentally different and better MEDEVAC plans. |
| **Word count** | 600–800 words |
| **Figures** | Figure 8: Side-by-side maps (Models D, W, E). Figure 9: Bar chart of key metrics across all three models. |
| **Tables** | Table 6: Detailed comparison (same structure as Outline C, add Model W). |

### 5.3 Value of Distributional Robustness ★ NEW SECTION

| Element | Detail |
|---------|--------|
| **What to write** | **THIS IS A NEW SECTION not in Outline C.** Evaluate the **price of robustness** and the **value of data**. (a) Vary ε from 0 (= SAA) to large (≈ pure robust): plot how the in-sample cost increases (price of robustness) and the out-of-sample Golden Hour violation rate decreases (value of robustness). (b) Vary N (number of training scenarios) from 20 to 200: show that with more data, ε can be tightened and the DRO converges toward the true stochastic optimum. (c) Compare with: Bertsimas-Sim budgeted uncertainty (too conservative?) and sample average approximation (too optimistic?). Show that DRO occupies the sweet spot. |
| **Contribution** | This section justifies the DRO choice empirically — it's the "method validation" experiment. |
| **Word count** | 400–550 words |
| **Figures** | **Figure 10**: Two-panel plot. Left: ε vs. in-sample cost (increasing) and out-of-sample violation rate (decreasing). Right: N vs. optimal ε (decreasing). Both panels show the "sweet spot" zone. |
| **Tables** | **Table 7**: Comparison of uncertainty treatments (DRO vs. SAA vs. RO vs. deterministic) across key metrics. |

### 5.4 Pareto Frontier and Airspace Sensitivity ★ MERGED FROM 5.3 + 5.4

| Element | Detail |
|---------|--------|
| **What to write** | Merge Outline C's §5.3 (Pareto) and §5.4 (Sensitivity) into one section. (a) Pareto frontier: SA vs. cost under the DRO model, with curves for different airspace severity levels. Show how the frontier shifts inward as airspace tightens. (b) Airspace degradation: corridor closure, threat escalation, capacity reduction — using ARO-style budgeted uncertainty for this analysis (Method 2 from Part I). Show resilience: Model W degrades gracefully by shifting load to ground. |
| **Word count** | 600–750 words |
| **Figures** | Figure 11: Pareto frontiers (2 panels). Figure 12: Degradation heat map (Golden Hour compliance vs. corridors closed × ground density). |
| **Tables** | Table 8: Degradation scenario results (same as Outline C's Table 8). |

### 5.5 Computational Performance of C&CG ★ SIGNIFICANTLY EXPANDED

| Element | Detail |
|---------|--------|
| **What to write** | This section is now critical — it must demonstrate that C&CG is needed and effective. (a) Compare: Direct MILP (Gurobi), Standard Benders, C&CG, Enhanced C&CG (with acceleration). Report wall-clock time, iterations, gap. (b) Scale: small (20 demand points), medium (50), large (100). Show that direct MILP and Benders fail or are very slow for medium/large instances; C&CG remains tractable. (c) Ablation: show the contribution of each acceleration strategy (Pareto-optimal cuts, warm-start, cut aggregation). (d) Convergence plot: upper bound and lower bound vs. iteration number for a representative instance. |
| **Word count** | 500–650 words |
| **Figures** | **Figure 13**: Convergence plot (bounds vs. iterations) for a medium instance, with annotations showing where key scenarios are generated. |
| **Tables** | **Table 9**: Computational benchmark table (instance × method × time × iterations × gap). This is the standard algorithmic performance table. |

---

## Chapter 6 — Conclusions and Future Research
| Element | Detail |
|---------|--------|
| **What to write** | Summarize four contributions: (1) airspace-to-graph method; (2) Two-stage Wasserstein DRO on coupled dual network; (3) Enhanced C&CG with ground-air decomposition revealing synergy; (4) experimental quantification of airspace gap + value of robustness. Limitations: static single-period; exogenous threat model; no dispatching integration. Future work: (a) multi-period dynamic extension; (b) integration with ADP-based dispatching (links to your dissertation's scheduling sub-problem); (c) unmanned MEDEVAC platforms; (d) field validation with military planners. |
| **Word count** | 400–500 words |

---
---

# PART III — Summary of Core Elements (Task 3 / 5)

## Innovation Points

### Problem-level innovation (dissertation-level)
Battlefield airspace control-constrained air-ground intermodal medical evacuation — the first systematic treatment of airspace doctrine as a structured constraint on MEDEVAC optimization. This is the overarching theme of the PhD.

### Method-level innovation (this paper)
1. **Two-stage Wasserstein DRO for dual-network facility location**: The first application of data-driven distributionally robust optimization to a coupled air-ground network where air corridor capacity constraints create feedback between uncertainty realization and network feasibility. The Wasserstein ambiguity set provides finite-sample performance guarantees without assuming a known demand distribution — critical for battlefield settings where historical data is sparse.

2. **Enhanced C&CG with dual-network decomposition**: The column-and-constraint generation algorithm is customized for the coupled network structure: the adversarial subproblem decomposes into ground and air flow problems coupled at LZ transshipment nodes. When the air subproblem is infeasible under the worst-case demand, the algorithm generates feasibility cuts that force the master to shift demand to ground mode or relocate LZs — this is the formal mechanism of air-ground synergy under uncertainty.

3. **Quantification of the "airspace gap" under distributional ambiguity**: Prior work compared constrained vs. unconstrained air networks under deterministic demand. This paper shows that the gap widens under distributional uncertainty — the DRO model's location decisions are significantly more resilient to out-of-sample demand than deterministic models.

## Problem Statement
Existing military MEDEVAC location-allocation models treat the air evacuation network as fully connected and optimize under deterministic or simple stochastic demand assumptions. This ignores two compounding realities: (i) battlefield airspace is structured by doctrine into a sparse, capacity-constrained corridor network; (ii) casualty demand is deeply uncertain, with distributions that cannot be reliably estimated from sparse battlefield data. The combination of constrained airspace + distributional ambiguity creates a planning problem where naive models produce facility configurations that catastrophically underperform when deployed in realistic conditions.

## Method
Three integrated components: (i) A rule-based algorithm translates battlefield airspace control measures (MRRs, ROZs, HIDACZs, ACOs) into a constrained air route network graph G_air with edge capacities, risk weights, and time windows. (ii) A two-stage Wasserstein DRO model is formulated on the coupled dual network (G_ground, G_air) with multi-objective optimization (spatial accessibility, equity, cost) and Golden Hour constraints. The Wasserstein ambiguity set is constructed from empirical casualty demand scenarios, with the radius ε calibrated via finite-sample guarantees. (iii) An enhanced column-and-constraint generation algorithm decomposes the problem: the master optimizes facility locations, the adversary generates worst-case demand scenarios from the Wasserstein ball, and the recourse decomposes into ground and air flow subproblems. Pareto-optimal cuts, warm-starting, and cut aggregation accelerate convergence.

## Expected Conclusions
1. Modeling airspace constraints significantly alters optimal MEDEVAC facility locations — the DRO model places LZs near uncongested corridors and opens more CCPs as ground backup for air-inaccessible demand points.
2. Distributionally robust plans exhibit 15-25% lower Golden Hour violation rates on out-of-sample scenarios compared to deterministic plans, at a modest 5-10% increase in expected cost (the "price of robustness").
3. The Wasserstein DRO sweet-spot exists between over-optimistic SAA and over-conservative pure RO, and this sweet spot is identifiable from the data.
4. Plans from unconstrained (Euclidean) air models violate the Golden Hour for 30-40% of demand when airspace constraints are imposed post-hoc; the proposed model eliminates this failure mode.
5. The enhanced C&CG solves realistic instances (50 demand points, 3 facility types, 200 scenarios) within 30 minutes, while direct MILP via Gurobi exceeds the 2-hour time limit for medium instances.

---

## Paper Metrics Summary

| Metric | Outline C (Original) | Revised Outline |
|--------|---------------------|-----------------|
| **Primary method** | MILP + Benders | Two-stage Wasserstein DRO + C&CG |
| **Uncertainty** | Appendage (§4.3) | Central contribution (§4.3) |
| **Solution algorithm** | Benders (§4.4) | Enhanced C&CG with dual-network decomposition (§4.4) |
| **Computational demand** | Low-moderate | High (3-layer nested optimization) |
| **Method novelty** | Low (Benders is standard) | High (Wasserstein DRO + C&CG on dual network) |
| **Experimental sections** | 5 (5.1–5.5) | 5 (5.1–5.5), with new §5.3 (Value of Robustness) |
| **Word count** | 7,000–9,000 | 8,000–10,000 |
| **Figures** | 11 | 13 |
| **Tables** | 9 | 9 |
| **Target journals** | TR-E, EJOR, Omega | Same, with stronger method positioning |

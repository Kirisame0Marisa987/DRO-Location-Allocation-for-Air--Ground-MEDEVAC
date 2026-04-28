# medevac_loc

A research codebase for **Distributionally Robust Location-Allocation in
Air-Ground Intermodal Medical Evacuation**, implementing the hexagonal
architecture described in the architecture spec.

**Status: Phase 4 in progress.** Core methodology (C1-C3) is complete, and
paper-aligned figure/table generation is now wired with a passing test suite:

- **C1** -- Tri-objective MILP on the coupled dual-network (deterministic builder)
- **C2** -- Wasserstein DRO reformulation
- **C3** -- Nested Benders decomposition with oracle-equivalence on tiny instances

## Quick start

```bash
# No installation required -- just numpy, scipy, networkx, matplotlib
# (all standard scientific Python).

# Run the end-to-end smoke test

python Project_structure/medevac_loc/examples/run_tiny.py
# Run from a single JSON config (recommended for reproducible edits)
python Project_structure/medevac_loc/examples/run_with_config.py --config examples/solve_config_template.json

# Solve using a custom JSON map template
python Project_structure/medevac_loc/examples/run_custom_map.py --instance examples/custom_map_template.json

# Desktop software UI (Tkinter, not web)
python Project_structure/medevac_loc/frontend/desktop_app.py

# Phase 2 demo: deterministic + DRO + Benders comparison + OOS evaluation
python Project_structure/medevac_loc/examples/run_phase2.py

# Phase 3 demo: three solvers head-to-head (monolithic, standard, nested)
python Project_structure/medevac_loc/examples/run_phase3.py

# Generate a self-contained HTML report
python Project_structure/medevac_loc/examples/run_with_report.py

# Generate Figure1-10 and Table1-8 aligned with the paper outline
python Project_structure/medevac_loc/examples/generate_paper_outputs.py --mode quick
# (Windows fallback if default python hangs on matplotlib in this workspace)
# D:/python-3.13.7-amd64/python.exe Project_structure/medevac_loc/examples/generate_paper_outputs.py --mode quick
# Figure 10 now uses bootstrap-aggregated OOS evaluation over theta
# (theta grid: 0.01,0.02,0.03,0.05,0.08,0.12,0.16,0.20)
# Complexity profiles:
#   --complexity high     (default, larger node counts)
#   --complexity baseline (legacy sizes)
# High profile sizes:
#   quick -> 40..80 (dense sweep for Figure6)
#   full  -> 50,80,120
# Figure 7 reading notes:
#   Figure7_readability_notes.md

# Frontend utility buttons (desktop + streamlit):
#   Run Tiny Demo / Run Custom Map / Run With Config / Generate HTML Report
#   Run Phase2 Demo / Run Phase3 Demo / Run Tests With Feedback
#   Generate Paper Outputs (quick/full, high/baseline)
# Output files:
#   output/paper_assets/figures/Figure1-10.png
#   output/paper_assets/tables/Table1-8.csv + Table1-8.tex

# Run the full test suite
python -m unittest discover -s tests -v

# Note: solver-heavy L2 tests are auto-skipped when SciPy/HiGHS probe times out.

# Run module-by-module test feedback (with timeout + raw failure logs)
python examples/run_tests_feedback.py

# Optional: launch the Streamlit dashboard
pip install streamlit
streamlit run frontend/streamlit_app.py
```

## Project structure

```
medevac_loc/
|-- src/medevac_loc/
|   |-- domain/                        # Pure core -- no I/O
|   |   |-- entities.py                # Network, Instance, Capacities
|   |   |-- model.py                   # Algebraic Model IR
|   |   |-- builders.py                # build_deterministic_model + route enumerators (C1)
|   |   |-- metrics.py                 # compute_metrics
|   |   |-- scenarios.py               # Scenario, ScenarioSet
|   |   |-- solution.py                # Solution, RunResult, SolverResult
|   |   |-- dro.py                     # apply_wasserstein_dro (C2)
|   |   `-- cuts.py                    # Pure cut generators + stage splitter
|   |-- ports/                         # Abstract interfaces
|   |   |-- solver.py                  # LPSolverPort, MILPSolverPort
|   |   `-- __init__.py                # RNG, Clock, Store, Plotter, Logger
|   |-- adapters/                      # Concrete production implementations
|   |   |-- scipy_solver.py            # ScipyMILPSolver (oracle)
|   |   |-- benders_solver.py          # StandardBendersSolver (Phase 2)
|   |   |-- nested_benders_solver.py   # NestedBendersSolver (C3, Phase 3)
|   |   `-- __init__.py                # NumPy RNG, stores, plotter, logger
|   |-- instance_gen/                  # Layer 1: networks, paths, scenarios
|   |-- usecases/                      # Layer 4: SolveInstance, EvaluateOutOfSample
|   `-- compose.py                     # Composition root
|-- frontend/
|   |-- html_report.py                 # Stdlib-only static report
|   |-- desktop_app.py                 # Tkinter desktop interaction app
|   `-- streamlit_app.py               # Interactive dashboard (optional)
|-- tests/
|   |-- doubles.py                     # Test doubles (mock solver, fake clock, ...)
|   |-- test_l0_entities.py            # 9 tests -- entity validation
|   |-- test_l1_builder.py             # 10 tests -- structural + route guards
|   |-- test_l2_solver.py              # 6 tests -- oracle solve sanity
|   |-- test_l2_phase2.py              # 12 tests -- DRO + standard Benders + OOS
|   |-- test_l2_nested_benders.py      # 9 tests -- Nested Benders oracle equivalence
|   `-- test_l3_usecase.py             # 5 tests -- SolveInstance wiring
|-- examples/
|   |-- run_tiny.py                    # Phase 1 walking-skeleton smoke test
|   |-- run_with_config.py             # Unified config-driven runner
|   |-- solve_config_template.json     # Editable run config template
|   |-- run_custom_map.py              # Solve from custom map JSON
|   |-- custom_map_template.json       # Editable custom map template
|   |-- run_tests_feedback.py          # Per-module test feedback with timeout
|   |-- generate_paper_outputs.py      # Outline-aligned figure/table exporter
|   |-- run_phase2.py                  # DRO + Benders comparison
|   |-- run_phase3.py                  # 3-solver head-to-head
|   `-- run_with_report.py             # Generate HTML report
|-- src/medevac_loc/run_config.py      # Shared run config schema + JSON IO
|-- pyproject.toml
`-- README.md
```

## Unified run config (frontend/backend/test sync)

Use [examples/solve_config_template.json](examples/solve_config_template.json) as
the single source of truth for:

- instance source/path/seed and `k_paths`
- model switches (objective, C5/C6, mode toggles, epsilon constraints)
- solver controls (`time_limit`, `gap_tolerance`)

The same schema is supported by:

- `examples/run_with_config.py`
- `frontend/desktop_app.py` (`Load Config` / `Save Config` buttons)
- `frontend/streamlit_app.py` (`Load run config` upload + `Download current config`)

## Custom map JSON format

Use [examples/custom_map_template.json](examples/custom_map_template.json) as the canonical template.
Required top-level keys:

- `ground`: `nodes` + directed `edges`
- `air`: `nodes` + directed `edges`
- `roles`: `demand`, `ccp`, `lz`, `mtf`
- `base_demand`
- `capacities`: `ccp`, `lz`, `mtf`, `air_corridor`
- `costs`: `open_ccp`, `open_lz` (optional `ground_per_unit`, `air_per_unit`)
- `times` (optional; defaults are applied if omitted)

## What's implemented by phase

### Phase 1 -- walking skeleton

| Layer | Components |
|-------|-----------|
| Domain | Entities, Model IR, tri-objective MILP builder, metrics, scenarios |
| Ports | 7 abstract Protocols |
| Adapters | ScipyMILPSolver (HiGHS via scipy), NumpyRNG, stores, plotter, logger |
| Use cases | SolveInstance |
| Front-end | Stdlib HTML report + Streamlit stub |
| Tests | L0 + L1 + L2 + L3 = 25 tests |

### Phase 2 -- DRO + standard Benders + OOS evaluation

| Component | Purpose |
|-----------|---------|
| `domain/dro.py` | Wasserstein-l1 extensive-form reformulator (C2) |
| `domain/cuts.py` | Pure cut generators + master/subproblem splitter |
| `adapters/benders_solver.py` | StandardBendersSolver |
| `usecases.EvaluateOutOfSample` | section 5.4(B) DRO robustness validation |

### Phase 3 -- nested Benders with oracle equivalence

| Component | Purpose |
|-----------|---------|
| `adapters/nested_benders_solver.py` | **NestedBendersSolver** (C3). No-good enumeration + LP-relaxation pruning. |
| `test_l2_nested_benders.py` | `NestedBenders.solve(I) == Monolithic.solve(I)` on tiny instances |

**Verified results on the tiny instance (3 demands, 2 CCPs, 2 LZs, 1 MTF):**

| Objective | Monolithic | Standard Benders | Nested Benders |
|-----------|-----------|-----------------|----------------|
| max_sa (F1) | 14.9315 | 12.7176 (**14.83% gap**) | 14.9315 (**0.00% gap**) |
| max_equity (F2) | 0.2346 | 0.1653 (**29.53% gap**) | 0.2346 (**0.00% gap**) |
| min_cost (F3) | 50.00 | 50.00 (0.00% gap) | 50.00 (0.00% gap) |

Nested Benders converges in 2 iterations thanks to LP-relaxation early
termination, vs. the 2^4 = 16 iterations in the pure-enumeration worst case.

### Phase 4 -- paper asset reproducibility (implemented)

| Component | Purpose |
|-----------|---------|
| `examples/generate_paper_outputs.py` | One-command export for Figure1-10 and Table1-8 (CSV + LaTeX) |
| `instance_gen/make_synthetic_instance` | Scalable synthetic instances for 30/60/120-node experiments |
| `usecases/EvaluateOutOfSample` + `apply_scenario` | Scenario-applied OOS evaluation with stage-2 re-solve |
| `Figure10` pipeline | OOS robustness frontier + gain vs SP baseline across Wasserstein radii |

## Phase 4 remaining backlog

* **Pareto-optimal cut selection** (Magnanti-Wong) -- sharper cuts, fewer iterations
* **Warm-start LP basis reuse** across Benders iterations
* **Genuine parallel ground+air subproblem solve** -- currently solved as one LP
  (the architectural separation is preserved; implementation is serial)
* **Property-based tests** with `hypothesis`
* **Golden end-to-end regression tests** for paper-reproducibility
* **Gurobi/CPLEX adapters** -- trivial port-of-adapter additions
* **Full Streamlit dashboard** with Pareto explorer and convergence view

## Architectural payoff

Adding a Gurobi adapter, a new equity objective, or a new cut selection
policy is a single-file change that does not touch the domain core.
The oracle pattern (`ScipyMILPSolver` as monolithic oracle vs
`NestedBendersSolver` under test) means every algorithmic claim in the
paper has a corresponding test that exercises it.

## License

(Add your preferred license.)

"""Phase 2 demo: DRO reformulation + Benders + out-of-sample evaluation.

Demonstrates the three methodological contributions:
  C1: Deterministic model with (C5)/(C6) coupling constraints
  C2: Wasserstein DRO reformulation
  C3: Standard Benders decomposition (nested Benders in Phase 3)

Then runs the out-of-sample evaluator (§5.4(B)) to validate DRO robustness.

Usage:
    python examples/run_phase2.py
"""

from __future__ import annotations

import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from medevac_loc.adapters import (
    InMemoryStore, NumpyRNG, ScipyMILPSolver, StandardBendersSolver,
    StructuredLogger, SystemClock,
)
from medevac_loc.domain import ModelConfig, build_deterministic_model, k_y_ccp, k_y_lz, k_z
from medevac_loc.domain.dro import apply_wasserstein_dro
from medevac_loc.instance_gen import make_tiny_instance, precompute_paths, sample_scenarios
from medevac_loc.usecases import EvaluateOutOfSample, SolveInstance, SolveInstanceConfig


def main() -> None:
    log = io.StringIO()
    inst = make_tiny_instance(seed=42)
    paths = precompute_paths(inst, k=1)
    solver_mono = ScipyMILPSolver()
    rng = NumpyRNG(42)
    logger = StructuredLogger(stream=log)
    cap_logger_oos = type("L", (), {
        "event": lambda self, n, **f: None,
        "info": lambda self, n, **f: None,
        "warn": lambda self, n, **f: None,
    })()

    print("=" * 70)
    print("Phase 2 demo -- DRO Air-Ground MEDEVAC Location-Allocation")
    print("=" * 70)

    # ------------------------------------------------------------------ #
    # 1. Deterministic solve (reference)
    # ------------------------------------------------------------------ #
    cfg = ModelConfig(objective="max_sa")
    det_model = build_deterministic_model(inst, paths, cfg)
    det_result = solver_mono.solve(det_model)
    print(f"\n1. Deterministic solve")
    print(f"   vars={det_model.num_variables}  constr={det_model.num_constraints}  "
          f"binary={det_model.num_binary}")
    print(f"   status={det_result.status.value}  obj={det_result.incumbent:.4f}  "
          f"time={det_result.wall_time*1000:.1f}ms")

    # ------------------------------------------------------------------ #
    # 2. DRO solve for varying theta
    # ------------------------------------------------------------------ #
    train_set = sample_scenarios(inst, rng, n=5, demand_cv=0.15, time_cv=0.10)
    print(f"\n2. DRO reformulation ({train_set.n} training scenarios)")

    for theta in [0.0, 0.5, 2.0, 5.0]:
        dro_model = apply_wasserstein_dro(det_model, train_set, theta=theta)
        dro_result = solver_mono.solve(dro_model, time_limit=30.0)
        status = dro_result.status.value
        obj = dro_result.incumbent if dro_result.solution else float("nan")
        print(f"   theta={theta:.1f}: vars={dro_model.num_variables}  "
              f"constr={dro_model.num_constraints}  "
              f"status={status}  obj={obj:.4f}")

    # ------------------------------------------------------------------ #
    # 3. Benders vs monolithic
    # ------------------------------------------------------------------ #
    from medevac_loc.adapters import NestedBendersSolver, NestedBendersConfig
    benders = StandardBendersSolver(
        milp_backend=ScipyMILPSolver(), lp_backend=ScipyMILPSolver(),
        max_iters=30, gap_tol=1e-3,
    )
    nested = NestedBendersSolver(
        milp_backend=ScipyMILPSolver(), lp_backend=ScipyMILPSolver(),
        config=NestedBendersConfig(max_iters=30, gap_tol=1e-4),
    )
    print(f"\n3. Solver comparison (max_sa)")
    bend_result = benders.solve(det_model, time_limit=30.0)
    nest_result = nested.solve(det_model, time_limit=30.0)
    print(f"   Monolithic:      obj={det_result.incumbent:.4f}  "
          f"time={det_result.wall_time*1000:.1f}ms")
    print(f"   Standard Benders:obj={bend_result.incumbent:.4f}  "
          f"time={bend_result.wall_time*1000:.1f}ms  iters={bend_result.iters}")
    print(f"   Nested Benders:  obj={nest_result.incumbent:.4f}  "
          f"time={nest_result.wall_time*1000:.1f}ms  iters={nest_result.iters}")

    # ------------------------------------------------------------------ #
    # 4. Out-of-sample evaluation (§5.4(B))
    # ------------------------------------------------------------------ #
    print(f"\n4. Out-of-sample robustness evaluation")
    test_rng = NumpyRNG(999)
    test_set = sample_scenarios(inst, test_rng, n=10, demand_cv=0.20, time_cv=0.15)

    evaluator = EvaluateOutOfSample(stage2_solver=solver_mono, logger=cap_logger_oos)

    # Evaluate deterministic y*
    y_det = {k: v for k, v in det_result.solution.values.items() if k.startswith("y_")}
    oos_det = evaluator.run(y_det, inst, paths, test_set, cfg, method_label="Deterministic")

    # Evaluate DRO y* (theta=2.0)
    dro2 = apply_wasserstein_dro(det_model, train_set, theta=2.0)
    dro2_result = solver_mono.solve(dro2)
    if dro2_result.solution:
        y_dro = {k: v for k, v in dro2_result.solution.values.items() if k.startswith("y_")}
        oos_dro = evaluator.run(y_dro, inst, paths, test_set, cfg, method_label="DRO(theta=2)")
    else:
        oos_dro = None

    print(f"   {'Method':<20s} {'Avg SA':>10s} {'Worst SA':>10s} "
          f"{'Avg GH%':>10s} {'Worst GH%':>10s}")
    print(f"   {'-'*60}")
    print(f"   {'Deterministic':<20s} {oos_det.avg_sa:10.4f} {oos_det.worst_sa:10.4f} "
          f"{oos_det.avg_gh_compliance:10.2%} {oos_det.worst_gh_compliance:10.2%}")
    if oos_dro:
        print(f"   {'DRO(theta=2.0)':<20s} {oos_dro.avg_sa:10.4f} {oos_dro.worst_sa:10.4f} "
              f"{oos_dro.avg_gh_compliance:10.2%} {oos_dro.worst_gh_compliance:10.2%}")

    print(f"\n   -> DRO provides {'better' if oos_dro and oos_dro.worst_sa >= oos_det.worst_sa else 'similar'} "
          f"worst-case robustness.")
    print()


if __name__ == "__main__":
    main()

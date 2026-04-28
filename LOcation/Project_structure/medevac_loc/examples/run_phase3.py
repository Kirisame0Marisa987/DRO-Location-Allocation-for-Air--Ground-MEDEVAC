"""Phase 3 demo: Nested Benders decomposition vs standard Benders vs monolithic.

Demonstrates Contribution C3 -- the nested Benders with LZ coupling.
Three solvers compared head-to-head on the tiny instance.

Usage:
    python examples/run_phase3.py
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from medevac_loc.adapters import (
    NestedBendersConfig, NestedBendersSolver, ScipyMILPSolver,
    StandardBendersSolver,
)
from medevac_loc.domain import ModelConfig, build_deterministic_model
from medevac_loc.instance_gen import make_tiny_instance, precompute_paths


def main() -> None:
    inst = make_tiny_instance(seed=42)
    paths = precompute_paths(inst, k=1)

    print("=" * 70)
    print("Phase 3 demo -- Solver comparison")
    print("Tiny instance: 3 demands, 2 CCPs, 2 LZs, 1 MTF (2^4 = 16 y configs)")
    print("=" * 70)
    print()

    for obj_name, obj in [("max_sa (F1)", "max_sa"),
                          ("max_equity (F2)", "max_equity"),
                          ("min_cost (F3)", "min_cost")]:
        print(f"--- Objective: {obj_name} ---")
        cfg = ModelConfig(objective=obj)
        model = build_deterministic_model(inst, paths, cfg)

        # Solver 1: Monolithic (oracle)
        mono = ScipyMILPSolver()
        m_res = mono.solve(model)

        # Solver 2: Standard Benders (Phase 2)
        standard = StandardBendersSolver(
            milp_backend=ScipyMILPSolver(), lp_backend=ScipyMILPSolver(),
            max_iters=30, gap_tol=1e-3,
        )
        s_res = standard.solve(model, time_limit=30.0)

        # Solver 3: Nested Benders (Phase 3, the paper's contribution)
        nested = NestedBendersSolver(
            milp_backend=ScipyMILPSolver(), lp_backend=ScipyMILPSolver(),
            config=NestedBendersConfig(max_iters=30, gap_tol=1e-4),
        )
        n_res = nested.solve(model, time_limit=30.0)

        print(f"  {'Solver':<20s} {'obj':>10s} {'time (ms)':>12s} {'iters':>7s} "
              f"{'status':>10s}")
        print(f"  {'-'*65}")
        print(f"  {'Monolithic (oracle)':<20s} {m_res.incumbent:10.4f} "
              f"{m_res.wall_time*1000:12.1f} {'-':>7s} {m_res.status.value:>10s}")
        print(f"  {'Standard Benders':<20s} {s_res.incumbent:10.4f} "
              f"{s_res.wall_time*1000:12.1f} {s_res.iters:>7d} {s_res.status.value:>10s}")
        print(f"  {'Nested Benders (C3)':<20s} {n_res.incumbent:10.4f} "
              f"{n_res.wall_time*1000:12.1f} {n_res.iters:>7d} {n_res.status.value:>10s}")

        nested_gap_vs_oracle = (abs(m_res.incumbent - n_res.incumbent)
                                / max(abs(m_res.incumbent), 1e-9))
        standard_gap_vs_oracle = (abs(m_res.incumbent - s_res.incumbent)
                                  / max(abs(m_res.incumbent), 1e-9))
        print(f"  Gap vs oracle: "
              f"Standard Benders = {standard_gap_vs_oracle:.2%}, "
              f"Nested Benders = {nested_gap_vs_oracle:.2%}")
        print()


if __name__ == "__main__":
    main()

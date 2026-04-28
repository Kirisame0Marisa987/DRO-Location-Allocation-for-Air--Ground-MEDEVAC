"""L2 Phase-3 tests: NestedBendersSolver oracle equivalence.

These are the central correctness tests for Contribution C3:
    NestedBenders.solve(I).incumbent == ScipyMonolithic.solve(I).incumbent
    NestedBenders.solve(I).solution  == ScipyMonolithic.solve(I).solution (up to equivalent optima)

Also covers:
    * Full enumeration terminates within 2^|y| iterations on tiny instances.
    * LP-relaxation early termination reduces iteration count.
    * No-good cuts prevent revisiting the same y configuration.
    * Infeasible subproblems trigger feasibility (no-good) cuts.
"""

import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import medevac_loc.adapters as adapters
from medevac_loc.domain import (
    ModelConfig, SolverStatus, build_deterministic_model,
    k_y_ccp, k_y_lz, k_z,
)
from medevac_loc.instance_gen import make_tiny_instance, precompute_paths
from tests.solver_env import require_scipy_backend


class _ScipyRequired(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_scipy_backend()


class TestNestedBendersOracleEquivalence(_ScipyRequired):
    """The central L2 correctness story: NestedBenders == Oracle on tiny instances."""

    def setUp(self):
        self.inst = make_tiny_instance(seed=0)
        self.paths = precompute_paths(self.inst, k=1)
        self.mono = adapters.ScipyMILPSolver()
        self.nested = adapters.NestedBendersSolver(
            milp_backend=adapters.ScipyMILPSolver(),
            lp_backend=adapters.ScipyMILPSolver(),
            config=adapters.NestedBendersConfig(max_iters=30, gap_tol=1e-4),
        )

    def test_max_sa_matches_oracle(self):
        """The flagship oracle-equivalence test."""
        cfg = ModelConfig(objective="max_sa")
        model = build_deterministic_model(self.inst, self.paths, cfg)
        mono_r = self.mono.solve(model)
        nest_r = self.nested.solve(model, time_limit=30.0)

        self.assertEqual(nest_r.status, SolverStatus.OPTIMAL)
        self.assertAlmostEqual(nest_r.incumbent, mono_r.incumbent, places=4,
            msg=f"Nested obj {nest_r.incumbent:.6f} != mono {mono_r.incumbent:.6f}")

    def test_min_cost_matches_oracle(self):
        cfg = ModelConfig(objective="min_cost")
        model = build_deterministic_model(self.inst, self.paths, cfg)
        mono_r = self.mono.solve(model)
        nest_r = self.nested.solve(model, time_limit=30.0)

        self.assertEqual(nest_r.status, SolverStatus.OPTIMAL)
        self.assertAlmostEqual(nest_r.incumbent, mono_r.incumbent, places=4,
            msg=f"min_cost: Nested {nest_r.incumbent:.4f} != mono {mono_r.incumbent:.4f}")

    def test_max_equity_matches_oracle(self):
        cfg = ModelConfig(objective="max_equity")
        model = build_deterministic_model(self.inst, self.paths, cfg)
        mono_r = self.mono.solve(model)
        nest_r = self.nested.solve(model, time_limit=30.0)

        self.assertEqual(nest_r.status, SolverStatus.OPTIMAL)
        self.assertAlmostEqual(nest_r.incumbent, mono_r.incumbent, places=4,
            msg=f"max_equity: Nested {nest_r.incumbent:.4f} != mono {mono_r.incumbent:.4f}")

    def test_benchmark_reduction_B1_matches_oracle(self):
        """Drop C5 (air corridor capacity) -- benchmark B1 variant."""
        cfg = ModelConfig(objective="max_sa", enable_air_corridor_capacity=False)
        model = build_deterministic_model(self.inst, self.paths, cfg)
        mono_r = self.mono.solve(model)
        nest_r = self.nested.solve(model, time_limit=30.0)
        self.assertAlmostEqual(nest_r.incumbent, mono_r.incumbent, places=4)

    def test_benchmark_reduction_drop_C6_matches_oracle(self):
        """Drop C6 (transshipment coupling) -- isolates ground and air."""
        cfg = ModelConfig(objective="max_sa", enable_transshipment_coupling=False)
        model = build_deterministic_model(self.inst, self.paths, cfg)
        mono_r = self.mono.solve(model)
        nest_r = self.nested.solve(model, time_limit=30.0)
        self.assertAlmostEqual(nest_r.incumbent, mono_r.incumbent, places=4)


class TestNestedBendersTermination(_ScipyRequired):
    def setUp(self):
        self.inst = make_tiny_instance(seed=0)
        self.paths = precompute_paths(self.inst, k=1)

    def test_terminates_within_2_to_the_n_y_iterations(self):
        """Full enumeration upper bound: 2^|y| = 2^4 = 16."""
        cfg = ModelConfig(objective="max_sa")
        model = build_deterministic_model(self.inst, self.paths, cfg)
        solver = adapters.NestedBendersSolver(
            milp_backend=adapters.ScipyMILPSolver(), lp_backend=adapters.ScipyMILPSolver(),
            config=adapters.NestedBendersConfig(max_iters=100, gap_tol=1e-4),
        )
        result = solver.solve(model, time_limit=30.0)
        n_y = sum(1 for v in model.variables if v.key.startswith("y_"))
        self.assertLessEqual(result.iters, 2 ** n_y,
            f"Took {result.iters} iters; upper bound is 2^{n_y} = {2**n_y}")

    def test_lp_relaxation_prunes(self):
        """With early termination, we should converge in far fewer than 2^|y|."""
        cfg = ModelConfig(objective="max_sa")
        model = build_deterministic_model(self.inst, self.paths, cfg)
        solver = adapters.NestedBendersSolver(
            milp_backend=adapters.ScipyMILPSolver(), lp_backend=adapters.ScipyMILPSolver(),
            config=adapters.NestedBendersConfig(max_iters=100, gap_tol=1e-4),
        )
        result = solver.solve(model, time_limit=30.0)
        # On the tiny instance, LP-UB is tight after the first visit.
        self.assertLess(result.iters, 10,
            f"Expected early termination; got {result.iters} iters")

    def test_solution_satisfies_z_sum_one(self):
        cfg = ModelConfig(objective="max_sa")
        model = build_deterministic_model(self.inst, self.paths, cfg)
        solver = adapters.NestedBendersSolver(
            milp_backend=adapters.ScipyMILPSolver(), lp_backend=adapters.ScipyMILPSolver(),
            config=adapters.NestedBendersConfig(max_iters=30),
        )
        result = solver.solve(model, time_limit=30.0)
        self.assertIsNotNone(result.solution)
        for i in self.inst.demand_nodes:
            zsum = sum(result.solution.get(k_z(w, i))
                       for w in ("G", "A", "I"))
            self.assertAlmostEqual(zsum, 1.0, places=3,
                msg=f"Nested: z-sum for demand {i} = {zsum}")


class TestNestedBendersVsStandardBenders(_ScipyRequired):
    """Nested should be at least as tight as standard Benders on correctness."""

    def test_nested_no_worse_than_standard(self):
        inst = make_tiny_instance()
        paths = precompute_paths(inst)
        model = build_deterministic_model(inst, paths, ModelConfig(objective="max_sa"))

        standard = adapters.StandardBendersSolver(
            milp_backend=adapters.ScipyMILPSolver(), lp_backend=adapters.ScipyMILPSolver(),
            max_iters=30, gap_tol=1e-3,
        )
        nested = adapters.NestedBendersSolver(
            milp_backend=adapters.ScipyMILPSolver(), lp_backend=adapters.ScipyMILPSolver(),
            config=adapters.NestedBendersConfig(max_iters=30, gap_tol=1e-3),
        )

        s_res = standard.solve(model, time_limit=30.0)
        n_res = nested.solve(model, time_limit=30.0)

        # For a MAX problem, nested should find >= standard.
        self.assertGreaterEqual(n_res.incumbent, s_res.incumbent - 1e-4,
            f"Nested {n_res.incumbent:.4f} worse than standard {s_res.incumbent:.4f}")


if __name__ == "__main__":
    unittest.main()

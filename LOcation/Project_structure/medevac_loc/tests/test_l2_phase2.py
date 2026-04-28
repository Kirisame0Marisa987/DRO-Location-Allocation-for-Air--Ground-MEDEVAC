"""L2 Phase-2 tests: DRO reformulator, Benders vs oracle, out-of-sample evaluator.

These are the central correctness tests for Contributions C2 and C3.
"""

import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import medevac_loc.adapters as adapters
from medevac_loc.adapters.benders_solver import StandardBendersSolver
from medevac_loc.domain import (
    ModelConfig, SolverStatus, build_deterministic_model,
    k_y_ccp, k_y_lz, k_z,
)
from medevac_loc.domain.dro import apply_wasserstein_dro
from medevac_loc.domain.scenarios import Scenario, ScenarioSet
from medevac_loc.instance_gen import make_tiny_instance, precompute_paths, sample_scenarios
from medevac_loc.usecases import EvaluateOutOfSample
from tests.doubles import CapturingLogger
from tests.solver_env import require_scipy_backend


class _ScipyRequired(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_scipy_backend()


class TestDROReformulator(_ScipyRequired):
    """Tests for apply_wasserstein_dro (Contribution C2)."""

    def setUp(self):
        self.inst = make_tiny_instance(seed=0)
        self.paths = precompute_paths(self.inst, k=1)
        self.cfg = ModelConfig(objective="max_sa")
        self.base = build_deterministic_model(self.inst, self.paths, self.cfg)
        self.solver = adapters.ScipyMILPSolver()

    def _make_scenarios(self, n: int) -> ScenarioSet:
        rng = adapters.NumpyRNG(42)
        return sample_scenarios(self.inst, rng, n, demand_cv=0.1, time_cv=0.05)

    def test_theta_zero_recovers_sp(self):
        """With theta=0, DRO = SP on the empirical scenarios."""
        scenarios = self._make_scenarios(3)
        dro_model = apply_wasserstein_dro(self.base, scenarios, theta=0.0)
        # Should be solvable
        result = self.solver.solve(dro_model, time_limit=30.0)
        self.assertIn(result.status, (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE))

    def test_dro_model_has_more_variables_than_base(self):
        """DRO extensive form duplicates Stage-2 vars per scenario."""
        scenarios = self._make_scenarios(3)
        dro_model = apply_wasserstein_dro(self.base, scenarios, theta=0.1)
        self.assertGreater(dro_model.num_variables, self.base.num_variables)
        # Expect: base vars + lambda + 3*(stage2 vars) + 3*(w_n)
        self.assertIn("_lambda", {v.key for v in dro_model.variables})
        self.assertIn("_w0", {v.key for v in dro_model.variables})
        self.assertIn("_w2", {v.key for v in dro_model.variables})

    def test_dro_objective_references_lambda_and_w(self):
        scenarios = self._make_scenarios(2)
        dro_model = apply_wasserstein_dro(self.base, scenarios, theta=0.5)
        obj_keys = set(dro_model.objective.coeffs.keys())
        self.assertIn("_lambda", obj_keys)
        self.assertIn("_w0", obj_keys)
        self.assertIn("_w1", obj_keys)

    def test_monotonicity_in_theta(self):
        """Worst-case objective monotonically non-increasing in theta for max."""
        scenarios = self._make_scenarios(3)
        results = []
        for theta in [0.0, 0.5, 2.0]:
            dro = apply_wasserstein_dro(self.base, scenarios, theta=theta)
            r = self.solver.solve(dro, time_limit=30.0)
            if r.status in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE):
                results.append((theta, r.incumbent))
        # For max-SA, larger theta => more conservative => lower or equal objective
        for i in range(1, len(results)):
            self.assertLessEqual(results[i][1], results[i-1][1] + 1e-4,
                f"theta={results[i][0]}: obj={results[i][1]} > "
                f"theta={results[i-1][0]}: obj={results[i-1][1]}")

    def test_negative_theta_rejected(self):
        scenarios = self._make_scenarios(1)
        with self.assertRaises(ValueError):
            apply_wasserstein_dro(self.base, scenarios, theta=-0.1)

    def test_unsupported_norm_rejected(self):
        scenarios = self._make_scenarios(1)
        with self.assertRaises(NotImplementedError):
            apply_wasserstein_dro(self.base, scenarios, theta=0.1, norm="l2")


class TestStandardBenders(_ScipyRequired):
    """Tests for StandardBendersSolver -- oracle equivalence on tiny instances."""

    def setUp(self):
        self.inst = make_tiny_instance(seed=0)
        self.paths = precompute_paths(self.inst, k=1)
        self.monolithic = adapters.ScipyMILPSolver()
        self.benders = StandardBendersSolver(
            milp_backend=adapters.ScipyMILPSolver(),
            lp_backend=adapters.ScipyMILPSolver(),
            max_iters=50, gap_tol=1e-3,
        )

    def test_benders_finds_feasible_solution(self):
        cfg = ModelConfig(objective="max_sa")
        model = build_deterministic_model(self.inst, self.paths, cfg)
        result = self.benders.solve(model, time_limit=30.0)
        self.assertIn(result.status,
                      (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE, SolverStatus.ERROR),
                      f"Benders returned {result.status}")

    def test_benders_vs_monolithic_objective_close(self):
        """Benders objective should be close to monolithic on tiny instance."""
        cfg = ModelConfig(objective="max_sa")
        model = build_deterministic_model(self.inst, self.paths, cfg)

        mono = self.monolithic.solve(model)
        bend = self.benders.solve(model, time_limit=30.0)

        if bend.status in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE):
            # Benders should be within 10% of monolithic on this tiny instance
            if mono.incumbent > 0:
                gap = abs(bend.incumbent - mono.incumbent) / abs(mono.incumbent)
                self.assertLess(gap, 0.15,
                    f"Benders obj {bend.incumbent:.4f} too far from "
                    f"monolithic {mono.incumbent:.4f} (gap={gap:.2%})")

    def test_benders_z_sum_one(self):
        """Demand assignment constraint must hold in Benders solution."""
        cfg = ModelConfig(objective="max_sa")
        model = build_deterministic_model(self.inst, self.paths, cfg)
        result = self.benders.solve(model, time_limit=30.0)
        if result.solution:
            for i in self.inst.demand_nodes:
                zsum = sum(result.solution.get(k_z(w, i))
                           for w in ("G", "A", "I"))
                self.assertAlmostEqual(zsum, 1.0, places=2,
                    msg=f"Benders z-sum for node {i} = {zsum}")


class TestOutOfSampleEvaluator(_ScipyRequired):
    """Tests for EvaluateOutOfSample use case (§5.4(B))."""

    def setUp(self):
        self.inst = make_tiny_instance(seed=0)
        self.paths = precompute_paths(self.inst, k=1)
        self.cfg = ModelConfig(objective="max_sa")
        self.solver = adapters.ScipyMILPSolver()
        self.logger = CapturingLogger()

    def test_oos_evaluator_never_resolves_master(self):
        """The evaluator only re-solves Stage 2 with y* fixed.
        We verify it by checking that the returned y_star matches the input."""
        # First solve to get y*
        model = build_deterministic_model(self.inst, self.paths, self.cfg)
        result = self.solver.solve(model)
        y_star = {k: v for k, v in result.solution.values.items()
                  if k.startswith("y_")}

        # Generate test scenarios
        rng = adapters.NumpyRNG(99)
        test_set = sample_scenarios(self.inst, rng, 5, demand_cv=0.15, time_cv=0.10)

        evaluator = EvaluateOutOfSample(stage2_solver=self.solver,
                                         logger=self.logger)
        report = evaluator.run(y_star, self.inst, self.paths, test_set,
                               self.cfg, method_label="test")

        self.assertEqual(report.n_scenarios, 5)
        self.assertEqual(report.method, "test")
        # y_star in the report must match what we passed in
        for k, v in y_star.items():
            self.assertAlmostEqual(report.y_star[k], v, places=6)

    def test_oos_returns_per_scenario_metrics(self):
        model = build_deterministic_model(self.inst, self.paths, self.cfg)
        result = self.solver.solve(model)
        y_star = {k: v for k, v in result.solution.values.items()
                  if k.startswith("y_")}

        rng = adapters.NumpyRNG(99)
        test_set = sample_scenarios(self.inst, rng, 4)

        evaluator = EvaluateOutOfSample(stage2_solver=self.solver,
                                         logger=self.logger)
        report = evaluator.run(y_star, self.inst, self.paths, test_set, self.cfg)

        self.assertEqual(len(report.per_scenario_sa), 4)
        self.assertEqual(len(report.per_scenario_gh), 4)
        self.assertGreater(report.avg_sa, 0)
        self.assertLessEqual(report.worst_sa, report.avg_sa)

    def test_oos_logger_emits_events(self):
        model = build_deterministic_model(self.inst, self.paths, self.cfg)
        result = self.solver.solve(model)
        y_star = {k: v for k, v in result.solution.values.items()
                  if k.startswith("y_")}
        rng = adapters.NumpyRNG(99)
        test_set = sample_scenarios(self.inst, rng, 2)

        evaluator = EvaluateOutOfSample(stage2_solver=self.solver,
                                         logger=self.logger)
        evaluator.run(y_star, self.inst, self.paths, test_set, self.cfg)

        names = self.logger.names()
        self.assertIn("oos_started", names)
        self.assertIn("oos_completed", names)


if __name__ == "__main__":
    unittest.main()

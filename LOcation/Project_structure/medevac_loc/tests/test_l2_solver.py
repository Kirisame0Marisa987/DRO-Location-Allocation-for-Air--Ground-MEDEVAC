"""L2 tests: algorithmic correctness.

Phase 1 has only the *reference monolithic solver* -- the oracle. Phase 2
adds Standard and Nested Benders, and L2 will then assert
NestedBenders.solve == ReferenceMonolithic.solve on tiny instances.

For Phase 1 we exercise the oracle on canonical tiny instances with
hand-checkable properties: feasibility, sensible facility opening, every
demand assigned to exactly one mode (sum-z = 1).
"""

import unittest
import tests  # noqa: F401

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


class TestOracleSolvesTiny(_ScipyRequired):
    def setUp(self):
        self.inst = make_tiny_instance(seed=0)
        self.paths = precompute_paths(self.inst, k=2)
        self.solver = adapters.ScipyMILPSolver()

    def test_max_sa_finds_optimal_or_feasible(self):
        m = build_deterministic_model(self.inst, self.paths,
                                      ModelConfig(objective="max_sa"))
        result = self.solver.solve(m, time_limit=30.0)
        self.assertIn(result.status, (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE),
                      msg=f"Solver returned {result.status}")
        self.assertIsNotNone(result.solution)

    def test_at_least_one_facility_opened(self):
        m = build_deterministic_model(self.inst, self.paths, ModelConfig())
        result = self.solver.solve(m)
        sol = result.solution
        self.assertIsNotNone(sol)
        opened_ccp = sum(1 for j in self.inst.candidate_ccp if sol.get(k_y_ccp(j)) > 0.5)
        opened_lz  = sum(1 for k in self.inst.candidate_lz  if sol.get(k_y_lz(k))  > 0.5)
        self.assertGreater(opened_ccp + opened_lz, 0,
                           "Optimal solution opens no facilities -- impossible.")

    def test_each_demand_node_z_sum_one(self):
        m = build_deterministic_model(self.inst, self.paths, ModelConfig())
        result = self.solver.solve(m)
        sol = result.solution
        self.assertIsNotNone(sol)
        for i in self.inst.demand_nodes:
            zsum = sum(sol.get(k_z(omega, i)) for omega in ("G", "A", "I"))
            self.assertAlmostEqual(zsum, 1.0, places=4,
                                   msg=f"sum z for demand {i} = {zsum}")


class TestBenchmarkReductionConsistent(_ScipyRequired):
    def test_max_sa_C5_off_is_at_least_as_good_as_C5_on(self):
        inst = make_tiny_instance()
        paths = precompute_paths(inst)
        solver = adapters.ScipyMILPSolver()
        on = solver.solve(build_deterministic_model(inst, paths, ModelConfig(
            enable_air_corridor_capacity=True)))
        off = solver.solve(build_deterministic_model(inst, paths, ModelConfig(
            enable_air_corridor_capacity=False)))
        self.assertGreaterEqual(off.incumbent + 1e-6, on.incumbent)


class TestMinCostUsesGroundMode(_ScipyRequired):
    """Regression: min_cost should open only CCP (cheap), skip LZs (expensive),
    and assign demand to ground-only mode. Previously broken because ground
    routes were created without checking CCP->MTF path existence."""

    def test_min_cost_opens_ccp_not_lz(self):
        inst = make_tiny_instance()
        paths = precompute_paths(inst)
        solver = adapters.ScipyMILPSolver()
        result = solver.solve(build_deterministic_model(inst, paths,
                              ModelConfig(objective="min_cost")))
        sol = result.solution
        self.assertIsNotNone(sol)
        n_lz = sum(1 for k in inst.candidate_lz if sol.get(k_y_lz(k)) > 0.5)
        n_ccp = sum(1 for j in inst.candidate_ccp if sol.get(k_y_ccp(j)) > 0.5)
        self.assertEqual(n_lz, 0, "min_cost should avoid expensive LZs")
        self.assertGreater(n_ccp, 0, "min_cost must open at least one CCP")

    def test_min_cost_uses_ground_mode(self):
        inst = make_tiny_instance()
        paths = precompute_paths(inst)
        solver = adapters.ScipyMILPSolver()
        result = solver.solve(build_deterministic_model(inst, paths,
                              ModelConfig(objective="min_cost")))
        sol = result.solution
        z_G_total = sum(sol.get(k_z("G", i)) for i in inst.demand_nodes)
        self.assertAlmostEqual(z_G_total, 3.0, places=2,
                               msg="min_cost should route all demand via ground")


if __name__ == "__main__":
    unittest.main()

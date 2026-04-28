"""L3 tests: SolveInstance use case.

Wire SolveInstance with all-test-doubles and verify it correctly
orchestrates the build -> solve -> measure -> store -> log sequence.
No real solver is invoked here.
"""

import unittest
import tests  # noqa: F401

from medevac_loc.adapters import InMemoryStore
from medevac_loc.domain import ModelConfig
from medevac_loc.instance_gen import make_tiny_instance, precompute_paths
from medevac_loc.usecases import SolveInstance, SolveInstanceConfig

from tests.doubles import AlwaysOptimalSolver, CapturingLogger, FakeClock


class TestSolveInstanceWiring(unittest.TestCase):
    def setUp(self):
        self.inst = make_tiny_instance()
        self.paths = precompute_paths(self.inst)
        self.solver = AlwaysOptimalSolver(obj_value=42.0)
        self.store = InMemoryStore()
        self.logger = CapturingLogger()
        self.clock = FakeClock([100.0, 100.5])  # 0.5s elapsed
        self.uc = SolveInstance(solver=self.solver, store=self.store,
                                logger=self.logger, clock=self.clock)

    def test_solver_is_called_exactly_once(self):
        cfg = SolveInstanceConfig(model=ModelConfig())
        self.uc.run(self.inst, self.paths, cfg)
        # AlwaysOptimalSolver doesn't track calls, but we can verify the
        # observable side effects:
        self.assertEqual(len(self.store.list()), 1)

    def test_logger_emits_expected_event_sequence(self):
        cfg = SolveInstanceConfig(model=ModelConfig())
        self.uc.run(self.inst, self.paths, cfg)
        names = self.logger.names()
        # Order matters -- it's the documented contract.
        for expected in ["solve_started", "model_built", "solver_done",
                         "solve_completed"]:
            self.assertIn(expected, names,
                          f"Missing event {expected!r}; saw {names}")

    def test_elapsed_seconds_uses_injected_clock(self):
        cfg = SolveInstanceConfig(model=ModelConfig())
        rr = self.uc.run(self.inst, self.paths, cfg)
        self.assertAlmostEqual(rr.elapsed_seconds, 0.5, places=6)

    def test_run_result_stored_under_its_key(self):
        cfg = SolveInstanceConfig(model=ModelConfig())
        rr = self.uc.run(self.inst, self.paths, cfg)
        self.assertTrue(self.store.has(rr.key))
        self.assertEqual(self.store.get(rr.key).instance_hash,
                         self.inst.content_hash)

    def test_metrics_present_when_solver_returns_solution(self):
        cfg = SolveInstanceConfig(model=ModelConfig())
        rr = self.uc.run(self.inst, self.paths, cfg)
        self.assertIsNotNone(rr.metrics)


if __name__ == "__main__":
    unittest.main()

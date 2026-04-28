"""L1 tests: synthetic instance generator + scenario application."""

from __future__ import annotations

import unittest

import tests  # noqa: F401

from medevac_loc.domain import Scenario
from medevac_loc.instance_gen import apply_scenario, make_synthetic_instance, precompute_paths


class TestSyntheticInstance(unittest.TestCase):
    def test_generator_builds_valid_instance(self):
        inst = make_synthetic_instance(seed=7, n_ground=30, ccp_count=4, lz_count=4, mtf_count=2)
        self.assertGreaterEqual(len(inst.ground.nodes), 30)
        self.assertGreaterEqual(len(inst.air.nodes), 8)
        self.assertGreater(len(inst.demand_nodes), 0)
        self.assertEqual(len(inst.candidate_ccp), 4)
        self.assertEqual(len(inst.candidate_lz), 4)
        self.assertEqual(len(inst.mtfs), 2)

    def test_paths_exist_for_mode_coverage(self):
        inst = make_synthetic_instance(seed=9, n_ground=30, ccp_count=4, lz_count=4, mtf_count=2)
        paths = precompute_paths(inst, k=2)
        # Each demand should have at least one path to one CCP or one LZ.
        for i in inst.demand_nodes:
            has_ground_leg = any((i, j) in paths.ground for j in inst.candidate_ccp)
            has_air_leg = any((i, k) in paths.ground for k in inst.candidate_lz)
            self.assertTrue(has_ground_leg or has_air_leg, f"demand {i} has no feasible first leg")


class TestApplyScenario(unittest.TestCase):
    def test_apply_scenario_replaces_demand_and_times(self):
        inst = make_synthetic_instance(seed=11, n_ground=30, ccp_count=4, lz_count=4, mtf_count=2)
        ge = inst.ground.edges[0]
        ae = inst.air.edges[0]
        demand_node = inst.demand_nodes[0]

        scen = Scenario(
            demand={k: (inst.base_demand[k] + 3.0) for k in inst.demand_nodes},
            ground_times={(ge.src, ge.dst): ge.travel_time + 5.0},
            air_times={(ae.src, ae.dst): ae.travel_time + 2.0},
        )
        new_inst = apply_scenario(inst, scen)

        self.assertAlmostEqual(new_inst.base_demand[demand_node], inst.base_demand[demand_node] + 3.0)
        new_ge = next(e for e in new_inst.ground.edges if e.src == ge.src and e.dst == ge.dst)
        new_ae = next(e for e in new_inst.air.edges if e.src == ae.src and e.dst == ae.dst)
        self.assertAlmostEqual(new_ge.travel_time, ge.travel_time + 5.0)
        self.assertAlmostEqual(new_ae.travel_time, ae.travel_time + 2.0)


if __name__ == "__main__":
    unittest.main()


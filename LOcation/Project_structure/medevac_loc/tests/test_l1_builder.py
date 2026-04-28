"""L1 tests: model builder.

Structural assertions on the assembled `Model`. These prove that the
benchmark variants (B1-B4) reduce correctly when toggles flip, that the
right number of constraints exist for each family, and that constraint
names follow the documented convention.
"""

import unittest
import tests  # noqa: F401

from medevac_loc.domain import (
    ModelConfig, build_deterministic_model, k_y_ccp, k_y_lz, k_phi, k_f_a,
)
from medevac_loc.instance_gen import make_tiny_instance, precompute_paths


class TestStructuralCounts(unittest.TestCase):
    def setUp(self):
        self.inst = make_tiny_instance(seed=0)
        self.paths = precompute_paths(self.inst, k=2)

    def test_full_model_has_facility_binaries(self):
        m = build_deterministic_model(self.inst, self.paths, ModelConfig())
        keys = {v.key for v in m.variables}
        for j in self.inst.candidate_ccp:
            self.assertIn(k_y_ccp(j), keys)
        for k in self.inst.candidate_lz:
            self.assertIn(k_y_lz(k), keys)

    def test_C5_creates_one_constraint_per_capacitated_air_edge(self):
        m = build_deterministic_model(self.inst, self.paths, ModelConfig())
        c5_names = [c.name for c in m.constraints if c.name.startswith("C5[")]
        # tiny instance: 2 air edges, both have finite capacity
        self.assertEqual(len(c5_names), 2)

    def test_C6_creates_two_constraints_per_LZ(self):
        m = build_deterministic_model(self.inst, self.paths, ModelConfig())
        c6a = [c for c in m.constraints if c.name.startswith("C6a")]
        c6b = [c for c in m.constraints if c.name.startswith("C6b")]
        self.assertEqual(len(c6a), len(self.inst.candidate_lz))
        self.assertEqual(len(c6b), len(self.inst.candidate_lz))

    def test_phi_variable_created_iff_C6_enabled(self):
        m_on = build_deterministic_model(self.inst, self.paths,
                                         ModelConfig(enable_transshipment_coupling=True))
        m_off = build_deterministic_model(self.inst, self.paths,
                                          ModelConfig(enable_transshipment_coupling=False))
        keys_on = {v.key for v in m_on.variables}
        keys_off = {v.key for v in m_off.variables}
        self.assertTrue(any(key.startswith("phi[") for key in keys_on))
        self.assertFalse(any(key.startswith("phi[") for key in keys_off))


class TestBenchmarkReduction(unittest.TestCase):
    """If C5 is disabled, the model has no f_a capacity rows. If C6 is disabled,
    no transshipment coupling rows. These are exactly the benchmark switches B1-B4
    rely on -- the BenchmarkSwitchboard at architecture-spec time."""

    def test_disabling_C5_removes_C5_constraints(self):
        inst = make_tiny_instance()
        paths = precompute_paths(inst)
        cfg = ModelConfig(enable_air_corridor_capacity=False)
        m = build_deterministic_model(inst, paths, cfg)
        c5 = [c for c in m.constraints if c.name.startswith("C5[")]
        self.assertEqual(c5, [])

    def test_disabling_C6_removes_phi_variable_and_C6_constraints(self):
        inst = make_tiny_instance()
        paths = precompute_paths(inst)
        cfg = ModelConfig(enable_transshipment_coupling=False)
        m = build_deterministic_model(inst, paths, cfg)
        c6 = [c for c in m.constraints if c.name.startswith("C6")]
        self.assertEqual(c6, [])
        phi_keys = [v.key for v in m.variables if v.key.startswith("phi[")]
        self.assertEqual(phi_keys, [])


class TestObjectivePresent(unittest.TestCase):
    def test_max_sa_objective_has_q_terms(self):
        inst = make_tiny_instance()
        paths = precompute_paths(inst)
        m = build_deterministic_model(inst, paths, ModelConfig(objective="max_sa"))
        self.assertTrue(any(k.startswith("q_") for k in m.objective.coeffs))


class TestRouteGuards(unittest.TestCase):
    """Verifies that routes are only created when ALL legs have paths."""

    def test_ground_routes_require_both_legs(self):
        from medevac_loc.domain import enumerate_routes_G
        inst = make_tiny_instance()
        paths = precompute_paths(inst)
        rG = enumerate_routes_G(inst, paths, ModelConfig())
        # Every ground route must have both i->j AND j->m ground paths
        for r in rG:
            self.assertIn((r.i, r.j), paths.ground,
                          f"Route G {r.i}->{r.j}->MTF{r.m} has no i->j path")
            self.assertIn((r.j, r.m), paths.ground,
                          f"Route G {r.i}->{r.j}->MTF{r.m} has no j->m path")

    def test_air_routes_require_air_leg(self):
        from medevac_loc.domain import enumerate_routes_A
        inst = make_tiny_instance()
        paths = precompute_paths(inst)
        rA = enumerate_routes_A(inst, paths, ModelConfig())
        for r in rA:
            self.assertIn((r.k, r.m), paths.air,
                          f"Route A via LZ{r.k}->MTF{r.m} has no air path")

    def test_no_q_variables_for_missing_legs(self):
        """If we disabled ground mode, no q_G variables should exist."""
        inst = make_tiny_instance()
        paths = precompute_paths(inst)
        cfg = ModelConfig(enable_ground_mode=False)
        m = build_deterministic_model(inst, paths, cfg)
        q_g_keys = [v.key for v in m.variables if v.key.startswith("q_G[")]
        self.assertEqual(q_g_keys, [])


if __name__ == "__main__":
    unittest.main()

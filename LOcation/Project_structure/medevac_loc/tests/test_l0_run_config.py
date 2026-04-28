"""L0 unit tests: unified run config parsing/validation."""

from __future__ import annotations

import json
import unittest
import uuid
from pathlib import Path

import tests  # noqa: F401

from medevac_loc.run_config import SolveRunConfig, load_run_config, save_run_config

_TMP_ROOT = Path(__file__).resolve().parent / "_tmp"
_TMP_ROOT.mkdir(exist_ok=True)


class TestSolveRunConfigValidation(unittest.TestCase):
    def test_defaults_are_valid(self):
        cfg = SolveRunConfig()
        uc_cfg = cfg.to_solve_instance_config()
        self.assertEqual(uc_cfg.model.objective, "max_sa")
        self.assertTrue(uc_cfg.model.enable_air_corridor_capacity)
        self.assertEqual(uc_cfg.time_limit, 60.0)

    def test_rejects_invalid_objective(self):
        with self.assertRaises(ValueError):
            SolveRunConfig(objective="not-an-objective")

    def test_rejects_all_modes_disabled(self):
        with self.assertRaises(ValueError):
            SolveRunConfig(
                enable_ground_mode=False,
                enable_air_mode=False,
                enable_intermodal_mode=False,
            )

    def test_custom_source_requires_path(self):
        with self.assertRaises(ValueError):
            SolveRunConfig(instance_source="custom", instance_path=None)


class TestSolveRunConfigSerialization(unittest.TestCase):
    def test_roundtrip_save_load(self):
        cfg = SolveRunConfig(
            instance_source="custom",
            instance_path="examples/custom_map_template.json",
            seed=7,
            k_paths=3,
            objective="min_cost",
            enable_c5=False,
            enable_c6=False,
            time_limit=25.0,
            gap_tolerance=1e-3,
        )
        p = _TMP_ROOT / f"cfg_{uuid.uuid4().hex}.json"
        try:
            save_run_config(cfg, p)
            loaded = load_run_config(p)
        finally:
            if p.exists():
                p.unlink()
        self.assertEqual(loaded, cfg)

    def test_from_mapping_accepts_flat_keys(self):
        loaded = SolveRunConfig.from_mapping({
            "instance_source": "tiny",
            "seed": 99,
            "k_paths": 4,
            "objective": "max_equity",
            "enable_c5": False,
            "time_limit": 12.0,
            "gap_tolerance": 1e-3,
        })
        self.assertEqual(loaded.seed, 99)
        self.assertEqual(loaded.k_paths, 4)
        self.assertEqual(loaded.objective, "max_equity")
        self.assertFalse(loaded.enable_c5)
        self.assertEqual(loaded.time_limit, 12.0)
        self.assertEqual(loaded.gap_tolerance, 1e-3)

    def test_from_mapping_parses_boolean_strings(self):
        loaded = SolveRunConfig.from_mapping({
            "model": {
                "enable_c5": "false",
                "enable_c6": "true",
                "enable_ground_mode": "1",
                "enable_air_mode": "0",
                "enable_intermodal_mode": "yes",
            }
        })
        self.assertFalse(loaded.enable_c5)
        self.assertTrue(loaded.enable_c6)
        self.assertTrue(loaded.enable_ground_mode)
        self.assertFalse(loaded.enable_air_mode)
        self.assertTrue(loaded.enable_intermodal_mode)

    def test_load_rejects_non_object_json(self):
        p = _TMP_ROOT / f"bad_{uuid.uuid4().hex}.json"
        try:
            p.write_text(json.dumps(["not", "object"]), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_run_config(p)
        finally:
            if p.exists():
                p.unlink()


if __name__ == "__main__":
    unittest.main()

"""L1 tests: custom map loader and serializer."""

import json
import unittest
from pathlib import Path
import shutil
import uuid

import tests  # noqa: F401

from medevac_loc.instance_gen import load_instance_from_json, make_tiny_instance, save_instance_to_json


class TestCustomMapIO(unittest.TestCase):
    def _workspace_tmpdir(self) -> Path:
        root = Path(__file__).resolve().parent / "_tmp"
        root.mkdir(exist_ok=True)
        path = root / f"case_{uuid.uuid4().hex}"
        path.mkdir()
        self.addCleanup(lambda: shutil.rmtree(path, ignore_errors=True))
        return path

    def test_load_custom_map_json(self):
        payload = {
            "seed": 7,
            "ground": {
                "nodes": [1, 2, 3, 4],
                "edges": [
                    {"src": 1, "dst": 2, "travel_time": 4.0},
                    {"src": 2, "dst": 3, "travel_time": 5.0},
                    {"src": 3, "dst": 4, "travel_time": 6.0},
                    {"src": 2, "dst": 4, "travel_time": 8.0},
                ],
            },
            "air": {
                "nodes": [3, 4],
                "edges": [{"src": 3, "dst": 4, "travel_time": 2.0}],
            },
            "roles": {"demand": [1], "ccp": [2], "lz": [3], "mtf": [4]},
            "base_demand": {"1": 15.0},
            "capacities": {
                "ccp": {"2": 100.0},
                "lz": {"3": 60.0},
                "mtf": {"4": 500.0},
                "air_corridor": [{"src": 3, "dst": 4, "capacity": 50.0}],
            },
            "costs": {"open_ccp": {"2": 10.0}, "open_lz": {"3": 30.0}},
            "times": {"golden_hour": 50.0, "load_at_ccp": 4.0, "transfer_at_lz": 7.0},
        }
        td = self._workspace_tmpdir()
        p = td / "instance.json"
        p.write_text(json.dumps(payload), encoding="utf-8")
        inst = load_instance_from_json(p)
        self.assertEqual(inst.seed, 7)
        self.assertEqual(inst.demand_nodes, (1,))
        self.assertEqual(inst.candidate_ccp, (2,))
        self.assertEqual(inst.candidate_lz, (3,))
        self.assertEqual(inst.mtfs, (4,))
        self.assertAlmostEqual(inst.base_demand[1], 15.0)
        self.assertAlmostEqual(inst.capacities.air_corridor[(3, 4)], 50.0)

    def test_save_then_load_roundtrip(self):
        base = make_tiny_instance(seed=42)
        td = self._workspace_tmpdir()
        p = td / "tiny.json"
        save_instance_to_json(base, p)
        reloaded = load_instance_from_json(p)
        self.assertEqual(base.content_hash, reloaded.content_hash)


if __name__ == "__main__":
    unittest.main()

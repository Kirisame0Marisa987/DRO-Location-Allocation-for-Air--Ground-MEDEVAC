"""L0 unit tests: domain entities.

These tests run in milliseconds and exercise no I/O. They check that the
foundational value types behave correctly under every documented invariant.
"""

import unittest

# Bootstrap path before importing the package.
import tests  # noqa: F401  (package init adds src to sys.path)

from medevac_loc.domain import Edge, Network, Capacities, Costs, TimeConstants, Instance
from medevac_loc.instance_gen import make_tiny_instance


class TestEdge(unittest.TestCase):
    def test_negative_travel_time_rejected(self):
        with self.assertRaises(ValueError):
            Edge(1, 2, -1.0)

    def test_zero_travel_time_allowed(self):
        e = Edge(1, 2, 0.0)
        self.assertEqual(e.travel_time, 0.0)


class TestNetwork(unittest.TestCase):
    def test_duplicate_node_rejected(self):
        with self.assertRaises(ValueError):
            Network((1, 2, 1), (Edge(1, 2, 1.0),))

    def test_edge_with_unknown_node_rejected(self):
        with self.assertRaises(ValueError):
            Network((1, 2), (Edge(1, 99, 1.0),))

    def test_out_edges_correct(self):
        net = Network((1, 2, 3),
                      (Edge(1, 2, 1.0), Edge(1, 3, 2.0), Edge(2, 3, 4.0)))
        self.assertEqual(len(net.out_edges[1]), 2)
        self.assertEqual(len(net.out_edges[2]), 1)
        self.assertEqual(len(net.out_edges[3]), 0)


class TestInstanceValidation(unittest.TestCase):
    def test_lz_must_be_in_both_networks(self):
        g = Network((1, 2), (Edge(1, 2, 1.0),))
        a = Network((3,), ())
        with self.assertRaises(ValueError):
            Instance(
                ground=g, air=a,
                demand_nodes=(1,),
                candidate_ccp=(2,),
                candidate_lz=(2,),  # 2 is in ground but NOT in air -> reject
                mtfs=(3,),
                base_demand={1: 1.0},
                capacities=Capacities({2: 1.0}, {2: 1.0}, {3: 1.0}, {}),
                costs=Costs({2: 1.0}, {2: 1.0}),
                times=TimeConstants(),
            )


class TestContentHash(unittest.TestCase):
    def test_same_seed_same_hash(self):
        a = make_tiny_instance(seed=42)
        b = make_tiny_instance(seed=42)
        self.assertEqual(a.content_hash, b.content_hash)

    def test_different_seed_different_hash(self):
        a = make_tiny_instance(seed=1)
        b = make_tiny_instance(seed=2)
        self.assertNotEqual(a.content_hash, b.content_hash)

    def test_hash_is_short_and_hex(self):
        h = make_tiny_instance().content_hash
        self.assertEqual(len(h), 24)  # 12-byte digest -> 24 hex chars
        int(h, 16)  # must parse as hex


if __name__ == "__main__":
    unittest.main()

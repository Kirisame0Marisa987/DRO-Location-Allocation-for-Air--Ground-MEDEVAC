"""Canonical tiny instance fixture."""

from __future__ import annotations

from medevac_loc.domain import (
    Capacities,
    Costs,
    Edge,
    Instance,
    Network,
    TimeConstants,
)


def make_tiny_instance(seed: int = 0) -> Instance:
    """3 demand nodes, 2 CCPs, 2 LZs, 1 MTF. Hand-checkable optimum."""
    ground_nodes = (1, 2, 3, 4, 5, 6, 7, 8)
    ground_edges = (
        Edge(1, 4, 8.0), Edge(1, 5, 14.0),
        Edge(2, 4, 12.0), Edge(2, 5, 9.0),
        Edge(3, 4, 18.0), Edge(3, 5, 11.0),
        Edge(4, 6, 6.0), Edge(4, 7, 10.0),
        Edge(5, 6, 12.0), Edge(5, 7, 7.0),
        Edge(1, 6, 11.0), Edge(1, 7, 16.0),
        Edge(2, 6, 14.0), Edge(2, 7, 12.0),
        Edge(3, 6, 19.0), Edge(3, 7, 14.0),
        Edge(4, 8, 30.0), Edge(5, 8, 28.0),
    )
    air_nodes = (6, 7, 8)
    air_edges = (
        Edge(6, 8, 9.0),
        Edge(7, 8, 7.0),
    )

    ground = Network(ground_nodes, ground_edges)
    air = Network(air_nodes, air_edges)
    caps = Capacities(
        ccp={4: 100.0, 5: 100.0},
        lz={6: 80.0, 7: 80.0},
        mtf={8: 1000.0},
        air_corridor={(6, 8): 60.0, (7, 8): 60.0},
    )
    costs = Costs(
        open_ccp={4: 50.0, 5: 50.0},
        open_lz={6: 200.0, 7: 200.0},
    )
    return Instance(
        ground=ground,
        air=air,
        demand_nodes=(1, 2, 3),
        candidate_ccp=(4, 5),
        candidate_lz=(6, 7),
        mtfs=(8,),
        base_demand={1: 20.0, 2: 25.0, 3: 15.0},
        capacities=caps,
        costs=costs,
        times=TimeConstants(),
        seed=seed,
    )


__all__ = ["make_tiny_instance"]

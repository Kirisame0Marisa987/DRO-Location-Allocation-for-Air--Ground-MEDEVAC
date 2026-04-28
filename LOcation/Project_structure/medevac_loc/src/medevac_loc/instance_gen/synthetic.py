"""Synthetic instance generator for scalable paper experiments."""

from __future__ import annotations

import math
import random
from typing import Mapping

from medevac_loc.domain import (
    Capacities,
    Costs,
    Edge,
    Instance,
    Network,
    TimeConstants,
)


def make_synthetic_instance(
    *,
    seed: int = 0,
    n_ground: int = 30,
    n_air: int | None = None,
    demand_count: int | None = None,
    ccp_count: int = 4,
    lz_count: int = 4,
    mtf_count: int = 2,
) -> Instance:
    """Build a connected dual-network instance for benchmarking.

    The generator is deterministic under `seed`. It creates:
      * a strongly connected directed ground graph (ring + local shortcuts)
      * a sparse directed air graph with guaranteed LZ->MTF reachability
      * candidate sets for demand / CCP / LZ / MTF
    """
    rng = random.Random(seed)
    n_ground = max(16, int(n_ground))
    n_air = int(n_air if n_air is not None else max(10, round(n_ground * 0.28)))
    n_air = min(max(8, n_air), n_ground)
    demand_count = int(demand_count if demand_count is not None else max(6, round(n_ground * 0.2)))

    if ccp_count < 2:
        raise ValueError("ccp_count must be >= 2")
    if lz_count < 2:
        raise ValueError("lz_count must be >= 2")
    if mtf_count < 1:
        raise ValueError("mtf_count must be >= 1")

    ground_nodes = tuple(range(1, n_ground + 1))
    coords = _sample_coords(ground_nodes, rng)
    ground = Network(ground_nodes, _make_ground_edges(ground_nodes, coords, rng))

    air_node_list = sorted(rng.sample(list(ground_nodes), n_air))
    if len(air_node_list) < lz_count + mtf_count:
        raise ValueError("n_air too small for lz_count + mtf_count")
    candidate_lz = tuple(sorted(rng.sample(air_node_list, lz_count)))
    mtf_pool = [n for n in air_node_list if n not in candidate_lz]
    mtfs = tuple(sorted(rng.sample(mtf_pool, mtf_count)))

    air = Network(tuple(sorted(air_node_list)), _make_air_edges(air_node_list, candidate_lz, mtfs, coords, rng))

    demand_pool = [n for n in ground_nodes if n not in mtfs]
    demand_count = min(demand_count, max(3, len(demand_pool) - ccp_count))
    demand_nodes = tuple(sorted(rng.sample(demand_pool, demand_count)))

    ccp_pool = [n for n in ground_nodes if n not in demand_nodes]
    if len(ccp_pool) < ccp_count:
        ccp_pool = list(ground_nodes)
    candidate_ccp = tuple(sorted(rng.sample(ccp_pool, ccp_count)))

    base_demand = {i: float(rng.randint(8, 28)) for i in demand_nodes}
    total_demand = sum(base_demand.values()) or 1.0

    caps = Capacities(
        ccp={j: max(30.0, total_demand * 0.55) for j in candidate_ccp},
        lz={k: max(24.0, total_demand * 0.45) for k in candidate_lz},
        mtf={m: max(60.0, total_demand * 1.2) for m in mtfs},
        air_corridor={(_e.src, _e.dst): max(12.0, total_demand * rng.uniform(0.25, 0.55))
                      for _e in air.edges},
    )
    costs = Costs(
        open_ccp={j: float(rng.randint(45, 80)) for j in candidate_ccp},
        open_lz={k: float(rng.randint(120, 210)) for k in candidate_lz},
        ground_per_unit=1.0,
        air_per_unit=2.4,
    )

    return Instance(
        ground=ground,
        air=air,
        demand_nodes=demand_nodes,
        candidate_ccp=candidate_ccp,
        candidate_lz=candidate_lz,
        mtfs=mtfs,
        base_demand=base_demand,
        capacities=caps,
        costs=costs,
        times=TimeConstants(golden_hour=60.0, load_at_ccp=5.0, transfer_at_lz=8.0),
        seed=seed,
    )


def _sample_coords(nodes: tuple[int, ...], rng: random.Random) -> Mapping[int, tuple[float, float]]:
    return {n: (rng.random(), rng.random()) for n in nodes}


def _make_ground_edges(
    nodes: tuple[int, ...],
    coords: Mapping[int, tuple[float, float]],
    rng: random.Random,
) -> tuple[Edge, ...]:
    n = len(nodes)
    edge_set: set[tuple[int, int]] = set()

    # Ring to guarantee strong connectivity.
    for idx, src in enumerate(nodes):
        dst = nodes[(idx + 1) % n]
        edge_set.add((src, dst))
        edge_set.add((dst, src))

    # Local geometric shortcuts.
    k_local = 3
    for src in nodes:
        nearest = sorted(
            (dst for dst in nodes if dst != src),
            key=lambda dst: _dist(coords[src], coords[dst]),
        )[:k_local]
        for dst in nearest:
            edge_set.add((src, dst))
            edge_set.add((dst, src))

    # Random long links.
    extra = max(8, n // 2)
    for _ in range(extra):
        src, dst = rng.sample(list(nodes), 2)
        edge_set.add((src, dst))
        if rng.random() < 0.65:
            edge_set.add((dst, src))

    edges: list[Edge] = []
    for src, dst in sorted(edge_set):
        d = _dist(coords[src], coords[dst])
        speed = rng.uniform(0.018, 0.032)  # map-unit/min
        t = max(1.5, d / speed)
        edges.append(Edge(src, dst, round(t, 2)))
    return tuple(edges)


def _make_air_edges(
    air_nodes: list[int],
    lz_nodes: tuple[int, ...],
    mtfs: tuple[int, ...],
    coords: Mapping[int, tuple[float, float]],
    rng: random.Random,
) -> tuple[Edge, ...]:
    edge_set: set[tuple[int, int]] = set()

    # Guarantee direct LZ -> MTF reachability.
    for lz in lz_nodes:
        for mtf in mtfs:
            edge_set.add((lz, mtf))

    # Sparse corridor network among air nodes.
    for src in air_nodes:
        others = [n for n in air_nodes if n != src]
        k = min(2, len(others))
        nearest = sorted(others, key=lambda dst: _dist(coords[src], coords[dst]))[:k]
        for dst in nearest:
            edge_set.add((src, dst))
            if rng.random() < 0.5:
                edge_set.add((dst, src))

    # Random extra corridors.
    for _ in range(max(4, len(air_nodes) // 2)):
        src, dst = rng.sample(air_nodes, 2)
        edge_set.add((src, dst))

    edges: list[Edge] = []
    for src, dst in sorted(edge_set):
        d = _dist(coords[src], coords[dst])
        air_speed = rng.uniform(0.05, 0.09)  # faster than ground
        t = max(0.8, d / air_speed)
        edges.append(Edge(src, dst, round(t, 2)))
    return tuple(edges)


def _dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


__all__ = ["make_synthetic_instance"]


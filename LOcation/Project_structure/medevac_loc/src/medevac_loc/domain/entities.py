"""Domain entities -- frozen value types with no I/O.

These are the foundational data structures of the system. Every entity is:
  * frozen (immutable)
  * hashable (content-addressed)
  * pure (no side effects, no I/O)

Entities are deliberately solver-agnostic: a `Network` is just a graph,
a `Path` is a tuple of edges, an `Instance` is a bundle of all of these.
The MILP/LP representation lives in `domain.model`; entities know nothing
about variables or constraints.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property
from hashlib import blake2b
from typing import Mapping
import json


# --------------------------------------------------------------------------- #
# Network primitives
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class Edge:
    """A directed edge with a base travel time."""
    src: int
    dst: int
    travel_time: float  # base/expected travel time on this edge

    def __post_init__(self) -> None:
        if self.travel_time < 0:
            raise ValueError(f"Negative travel time on edge ({self.src},{self.dst})")


@dataclass(frozen=True)
class Network:
    """An immutable directed graph.

    `nodes` is a tuple of node ids; `edges` is a tuple of `Edge`. We keep both
    explicit (rather than deriving nodes from edges) so the network can have
    isolated nodes -- useful for candidate facility locations not yet wired in.
    """
    nodes: tuple[int, ...]
    edges: tuple[Edge, ...]

    def __post_init__(self) -> None:
        node_set = set(self.nodes)
        if len(node_set) != len(self.nodes):
            raise ValueError("Duplicate node ids in network")
        for e in self.edges:
            if e.src not in node_set or e.dst not in node_set:
                raise ValueError(
                    f"Edge ({e.src},{e.dst}) references unknown node"
                )

    @cached_property
    def out_edges(self) -> Mapping[int, tuple[Edge, ...]]:
        """node -> tuple of edges leaving that node."""
        out: dict[int, list[Edge]] = {n: [] for n in self.nodes}
        for e in self.edges:
            out[e.src].append(e)
        return {n: tuple(es) for n, es in out.items()}

    @cached_property
    def edge_index(self) -> Mapping[tuple[int, int], int]:
        """(src, dst) -> position in `self.edges`. Used for arc-flow indexing."""
        return {(e.src, e.dst): i for i, e in enumerate(self.edges)}


# --------------------------------------------------------------------------- #
# Capacities, costs, parameters
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class Capacities:
    """Throughput capacities per facility node id."""
    ccp: Mapping[int, float]
    lz: Mapping[int, float]
    mtf: Mapping[int, float]
    air_corridor: Mapping[tuple[int, int], float]  # (src, dst) -> capacity


@dataclass(frozen=True)
class Costs:
    """Opening + transport unit costs."""
    open_ccp: Mapping[int, float]
    open_lz: Mapping[int, float]
    ground_per_unit: float = 1.0   # alpha in F3
    air_per_unit: float = 3.0      # beta in F3


@dataclass(frozen=True)
class TimeConstants:
    """Static handling times (minutes)."""
    golden_hour: float = 60.0      # T_max
    load_at_ccp: float = 5.0       # tau^ld
    transfer_at_lz: float = 8.0    # tau^tr


# --------------------------------------------------------------------------- #
# Path -- precomputed routing alternative
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class Path:
    """A precomputed path through one network.

    Stored as a tuple of node ids. The travel time is the sum of edge travel
    times along the path under the *base* parameters; under uncertainty the
    realized travel time is recomputed by summing scenario-perturbed edge times.
    """
    nodes: tuple[int, ...]
    base_travel_time: float

    @property
    def edges(self) -> tuple[tuple[int, int], ...]:
        return tuple((self.nodes[i], self.nodes[i + 1])
                     for i in range(len(self.nodes) - 1))


# --------------------------------------------------------------------------- #
# The Instance bundle
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class Instance:
    """A complete, immutable problem instance.

    All fields are deterministic -- uncertainty is layered on top via
    `ScenarioSet` (see domain.scenarios).

    The `seed` and `content_hash` together let us reproduce or recognize
    any instance bit-exactly six months later.
    """
    ground: Network
    air: Network
    demand_nodes: tuple[int, ...]
    candidate_ccp: tuple[int, ...]
    candidate_lz: tuple[int, ...]
    mtfs: tuple[int, ...]
    base_demand: Mapping[int, float]            # mean demand per demand node
    capacities: Capacities
    costs: Costs
    times: TimeConstants
    seed: int = 0

    def __post_init__(self) -> None:
        gnodes = set(self.ground.nodes)
        anodes = set(self.air.nodes)

        # Demand nodes must live on the ground network.
        for d in self.demand_nodes:
            if d not in gnodes:
                raise ValueError(f"Demand node {d} not in ground network")
        # CCPs are on the ground network.
        for j in self.candidate_ccp:
            if j not in gnodes:
                raise ValueError(f"Candidate CCP {j} not in ground network")
        # LZs are transshipment nodes -- must live in BOTH networks.
        for k in self.candidate_lz:
            if k not in gnodes:
                raise ValueError(f"Candidate LZ {k} not in ground network")
            if k not in anodes:
                raise ValueError(f"Candidate LZ {k} not in air network")
        # MTFs live in the air network (helicopters fly there).
        for m in self.mtfs:
            if m not in anodes:
                raise ValueError(f"MTF {m} not in air network")

    @cached_property
    def content_hash(self) -> str:
        """A stable hex digest derived from the canonical content."""
        return blake2b(self._canonical_bytes(), digest_size=12).hexdigest()

    def _canonical_bytes(self) -> bytes:
        payload = {
            "g_nodes": list(self.ground.nodes),
            "g_edges": [(e.src, e.dst, e.travel_time) for e in self.ground.edges],
            "a_nodes": list(self.air.nodes),
            "a_edges": [(e.src, e.dst, e.travel_time) for e in self.air.edges],
            "demand": list(self.demand_nodes),
            "ccp": list(self.candidate_ccp),
            "lz": list(self.candidate_lz),
            "mtf": list(self.mtfs),
            "base_demand": sorted(self.base_demand.items()),
            "cap_ccp": sorted(self.capacities.ccp.items()),
            "cap_lz": sorted(self.capacities.lz.items()),
            "cap_mtf": sorted(self.capacities.mtf.items()),
            "cap_air": sorted((list(k), v) for k, v in
                              self.capacities.air_corridor.items()),
            "open_ccp": sorted(self.costs.open_ccp.items()),
            "open_lz": sorted(self.costs.open_lz.items()),
            "alpha": self.costs.ground_per_unit,
            "beta": self.costs.air_per_unit,
            "T_max": self.times.golden_hour,
            "tau_ld": self.times.load_at_ccp,
            "tau_tr": self.times.transfer_at_lz,
            "seed": self.seed,
        }
        return json.dumps(payload, sort_keys=True).encode("utf-8")

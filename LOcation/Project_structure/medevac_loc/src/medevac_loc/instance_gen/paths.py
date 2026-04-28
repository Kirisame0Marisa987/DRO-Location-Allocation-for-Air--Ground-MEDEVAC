"""Path precomputation over ground and air networks."""

from __future__ import annotations

from typing import Iterable, Mapping

import networkx as nx

from medevac_loc.domain import Instance, Network, Path, PathCatalog


def precompute_paths(instance: Instance, k: int = 2) -> PathCatalog:
    """Precompute k-shortest simple paths for all relevant OD pairs."""
    g_pairs: list[tuple[int, int]] = []
    g_pairs += [(i, j) for i in instance.demand_nodes for j in instance.candidate_ccp]
    g_pairs += [(i, k0) for i in instance.demand_nodes for k0 in instance.candidate_lz]
    g_pairs += [(j, k0) for j in instance.candidate_ccp for k0 in instance.candidate_lz]
    g_pairs += [(j, m) for j in instance.candidate_ccp for m in instance.mtfs]
    g_pairs += [(i, m) for i in instance.demand_nodes for m in instance.mtfs]

    a_pairs = [(k0, m) for k0 in instance.candidate_lz for m in instance.mtfs]

    return PathCatalog(
        ground=_k_shortest(_to_nx(instance.ground), g_pairs, k),
        air=_k_shortest(_to_nx(instance.air), a_pairs, k),
    )


def _to_nx(net: Network) -> nx.DiGraph:
    graph = nx.DiGraph()
    graph.add_nodes_from(net.nodes)
    for edge in net.edges:
        graph.add_edge(edge.src, edge.dst, weight=edge.travel_time)
    return graph


def _k_shortest(
    graph: nx.DiGraph,
    pairs: Iterable[tuple[int, int]],
    k: int,
) -> Mapping[tuple[int, int], tuple[Path, ...]]:
    out: dict[tuple[int, int], tuple[Path, ...]] = {}
    for source, target in pairs:
        if source == target:
            out[(source, target)] = (Path((source,), 0.0),)
            continue
        if source not in graph or target not in graph:
            continue
        try:
            paths_iter = nx.shortest_simple_paths(graph, source, target, weight="weight")
        except nx.NetworkXNoPath:
            continue
        gathered: list[Path] = []
        for nodes in paths_iter:
            tt = sum(graph[nodes[i]][nodes[i + 1]]["weight"] for i in range(len(nodes) - 1))
            gathered.append(Path(tuple(nodes), tt))
            if len(gathered) >= k:
                break
        if gathered:
            out[(source, target)] = tuple(gathered)
    return out


__all__ = ["precompute_paths"]

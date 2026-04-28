"""Scenario sampling helpers."""

from __future__ import annotations

from medevac_loc.domain import Edge, Instance, Network, Scenario, ScenarioSet


def sample_scenarios(
    instance: Instance,
    rng,
    n: int,
    demand_cv: float = 0.20,
    time_cv: float = 0.15,
) -> ScenarioSet:
    """Generate `n` empirical scenarios via multiplicative noise."""
    scenarios: list[Scenario] = []
    for _ in range(n):
        demand = {
            i: max(0.0, float(rng.normal(base, demand_cv * base, 1)[0]))
            for i, base in instance.base_demand.items()
        }
        gtimes = {
            (edge.src, edge.dst): max(
                0.1, float(rng.normal(edge.travel_time, time_cv * edge.travel_time, 1)[0])
            )
            for edge in instance.ground.edges
        }
        atimes = {
            (edge.src, edge.dst): max(
                0.1, float(rng.normal(edge.travel_time, time_cv * edge.travel_time, 1)[0])
            )
            for edge in instance.air.edges
        }
        scenarios.append(Scenario(demand=demand, ground_times=gtimes, air_times=atimes))
    return ScenarioSet.empirical(tuple(scenarios))


def apply_scenario(instance: Instance, scenario: Scenario) -> Instance:
    """Return a scenario-conditioned instance (same topology, perturbed values)."""
    g_edges = tuple(
        Edge(e.src, e.dst, float(scenario.ground_times.get((e.src, e.dst), e.travel_time)))
        for e in instance.ground.edges
    )
    a_edges = tuple(
        Edge(e.src, e.dst, float(scenario.air_times.get((e.src, e.dst), e.travel_time)))
        for e in instance.air.edges
    )
    return Instance(
        ground=Network(instance.ground.nodes, g_edges),
        air=Network(instance.air.nodes, a_edges),
        demand_nodes=instance.demand_nodes,
        candidate_ccp=instance.candidate_ccp,
        candidate_lz=instance.candidate_lz,
        mtfs=instance.mtfs,
        base_demand={int(k): float(v) for k, v in scenario.demand.items()},
        capacities=instance.capacities,
        costs=instance.costs,
        times=instance.times,
        seed=instance.seed,
    )


__all__ = ["sample_scenarios", "apply_scenario"]

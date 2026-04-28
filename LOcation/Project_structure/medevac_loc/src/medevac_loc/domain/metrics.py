"""compute_metrics -- pure function from (Solution, Instance, routes) to Metrics."""

from __future__ import annotations

from .builders import (
    ModelConfig, PathCatalog, RouteG, RouteA, RouteI,
    enumerate_routes_G, enumerate_routes_A, enumerate_routes_I,
    qg_key, qa_key, qi_key,
)
from .entities import Instance
from .model import k_y_ccp, k_y_lz
from .solution import Metrics, Solution


def compute_metrics(
    sol: Solution,
    inst: Instance,
    paths: PathCatalog,
    cfg: ModelConfig,
) -> Metrics:
    """Derive headline metrics from a solved primal."""
    rG = enumerate_routes_G(inst, paths, cfg)
    rA = enumerate_routes_A(inst, paths, cfg)
    rI = enumerate_routes_I(inst, paths, cfg)
    Tmax = inst.times.golden_hour
    total_demand = sum(inst.base_demand.values()) or 1.0

    sa_per_i: dict[int, float] = {i: 0.0 for i in inst.demand_nodes}
    served_within_T: dict[int, float] = {i: 0.0 for i in inst.demand_nodes}
    mode_load = {"G": 0.0, "A": 0.0, "I": 0.0}

    for r in rG:
        q = sol.get(qg_key(r))
        if q <= 1e-9: continue
        sa_per_i[r.i] += q * r.sa_coeff
        if r.T <= Tmax: served_within_T[r.i] += q * inst.base_demand[r.i]
        mode_load["G"] += q * inst.base_demand[r.i]

    for r in rA:
        q = sol.get(qa_key(r))
        if q <= 1e-9: continue
        sa_per_i[r.i] += q * r.sa_coeff
        if r.T <= Tmax: served_within_T[r.i] += q * inst.base_demand[r.i]
        mode_load["A"] += q * inst.base_demand[r.i]

    for r in rI:
        q = sol.get(qi_key(r))
        if q <= 1e-9: continue
        sa_per_i[r.i] += q * r.sa_coeff
        if r.T <= Tmax: served_within_T[r.i] += q * inst.base_demand[r.i]
        mode_load["I"] += q * inst.base_demand[r.i]

    sa_total = sum(inst.base_demand[i] * sa_per_i[i] for i in inst.demand_nodes)
    sa_min = min(sa_per_i.values()) if sa_per_i else 0.0
    gh_compliance = sum(served_within_T.values()) / total_demand

    n_ccp = sum(1 for j in inst.candidate_ccp if sol.get(k_y_ccp(j)) > 0.5)
    n_lz  = sum(1 for k in inst.candidate_lz  if sol.get(k_y_lz(k))  > 0.5)
    cost_open = sum(inst.costs.open_ccp.get(j, 0) for j in inst.candidate_ccp
                    if sol.get(k_y_ccp(j)) > 0.5)
    cost_open += sum(inst.costs.open_lz.get(k, 0) for k in inst.candidate_lz
                     if sol.get(k_y_lz(k)) > 0.5)

    mode_split = {m: mode_load[m] / total_demand if total_demand else 0 for m in mode_load}

    return Metrics(
        sa_total=sa_total, sa_min=sa_min, cost_total=cost_open,
        golden_hour_compliance=gh_compliance, mode_split=mode_split,
        num_ccp_open=n_ccp, num_lz_open=n_lz,
    )

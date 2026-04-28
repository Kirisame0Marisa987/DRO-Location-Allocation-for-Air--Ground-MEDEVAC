"""build_deterministic_model -- the central pure function of the domain.

PHASE 2 REFINEMENT:
  - Variable creation now guards against missing path legs. A q_G[i,j,m,p]
    variable is only created when BOTH i->j AND j->m ground paths exist.
  - Restructured around "route enumerators" that precompute the set of
    feasible routes, used by both variable creation and constraints.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping

from .entities import Instance, Path
from .model import (
    LinearConstraint, LinearObjective, Model, ObjSense, Sense,
    VarKind, VariableIndex,
    k_y_ccp, k_y_lz, k_z, k_q_g, k_q_a, k_q_i, k_f_a, k_phi, k_eta,
)


@dataclass(frozen=True)
class ModelConfig:
    enable_air_corridor_capacity: bool = True
    enable_transshipment_coupling: bool = True
    enable_intermodal_mode: bool = True
    enable_air_mode: bool = True
    enable_ground_mode: bool = True
    epsilon_equity: float | None = None
    epsilon_cost: float | None = None
    objective: str = "max_sa"
    sa_decay_lambda: float = 0.05
    big_M_capacity: float = 1.0e6


@dataclass(frozen=True)
class PathCatalog:
    ground: Mapping[tuple[int, int], tuple[Path, ...]]
    air: Mapping[tuple[int, int], tuple[Path, ...]]


# --------------------------------------------------------------------------- #
# Route types -- single source of truth for feasible routes
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class RouteG:
    """Ground-only: i -> CCP j (path pg) -> MTF m (path pm)."""
    i: int; j: int; m: int; pg_idx: int; pm_idx: int
    T: float; sa_coeff: float

@dataclass(frozen=True)
class RouteA:
    """Air-mode: i -> LZ k (ground pg) -> MTF m (air pa)."""
    i: int; k: int; m: int; pg_idx: int; pa_idx: int
    T: float; sa_coeff: float

@dataclass(frozen=True)
class RouteI:
    """Intermodal: i -> CCP j (pg1) -> LZ k (pg2) -> MTF m (air pa)."""
    i: int; j: int; k: int; m: int; pg1_idx: int; pg2_idx: int; pa_idx: int
    T: float; sa_coeff: float


def enumerate_routes_G(inst: Instance, paths: PathCatalog,
                       cfg: ModelConfig) -> tuple[RouteG, ...]:
    if not cfg.enable_ground_mode: return ()
    lam = cfg.sa_decay_lambda
    routes: list[RouteG] = []
    for i in inst.demand_nodes:
        for j in inst.candidate_ccp:
            p_ijs = paths.ground.get((i, j), ())
            if not p_ijs: continue
            for m in inst.mtfs:
                p_jms = paths.ground.get((j, m), ())
                if not p_jms: continue
                for pg, p_ij in enumerate(p_ijs):
                    for pm, p_jm in enumerate(p_jms):
                        T = p_ij.base_travel_time + inst.times.load_at_ccp + p_jm.base_travel_time
                        routes.append(RouteG(i, j, m, pg, pm, T, math.exp(-lam * T)))
    return tuple(routes)


def enumerate_routes_A(inst: Instance, paths: PathCatalog,
                       cfg: ModelConfig) -> tuple[RouteA, ...]:
    if not cfg.enable_air_mode: return ()
    lam = cfg.sa_decay_lambda
    routes: list[RouteA] = []
    for i in inst.demand_nodes:
        for k in inst.candidate_lz:
            p_iks = paths.ground.get((i, k), ())
            if not p_iks: continue
            for m in inst.mtfs:
                p_kms = paths.air.get((k, m), ())
                if not p_kms: continue
                for pg, p_ik in enumerate(p_iks):
                    for pa, p_km in enumerate(p_kms):
                        T = p_ik.base_travel_time + inst.times.transfer_at_lz + p_km.base_travel_time
                        routes.append(RouteA(i, k, m, pg, pa, T, math.exp(-lam * T)))
    return tuple(routes)


def enumerate_routes_I(inst: Instance, paths: PathCatalog,
                       cfg: ModelConfig) -> tuple[RouteI, ...]:
    if not cfg.enable_intermodal_mode: return ()
    lam = cfg.sa_decay_lambda
    routes: list[RouteI] = []
    for i in inst.demand_nodes:
        for j in inst.candidate_ccp:
            p_ijs = paths.ground.get((i, j), ())
            if not p_ijs: continue
            for k in inst.candidate_lz:
                p_jks = paths.ground.get((j, k), ())
                if not p_jks: continue
                for m in inst.mtfs:
                    p_kms = paths.air.get((k, m), ())
                    if not p_kms: continue
                    for pg1, p_ij in enumerate(p_ijs):
                        for pg2, p_jk in enumerate(p_jks):
                            for pa, p_km in enumerate(p_kms):
                                T = (p_ij.base_travel_time + inst.times.load_at_ccp
                                     + p_jk.base_travel_time + inst.times.transfer_at_lz
                                     + p_km.base_travel_time)
                                routes.append(RouteI(i, j, k, m, pg1, pg2, pa, T,
                                                     math.exp(-lam * T)))
    return tuple(routes)


def _enabled_modes(cfg: ModelConfig) -> tuple[str, ...]:
    out: list[str] = []
    if cfg.enable_ground_mode:     out.append("G")
    if cfg.enable_air_mode:        out.append("A")
    if cfg.enable_intermodal_mode: out.append("I")
    if not out: raise ValueError("At least one mode must be enabled")
    return tuple(out)


# Variable-key helpers
def qg_key(r: RouteG) -> str: return k_q_g(r.i, r.j, r.m, r.pg_idx * 100 + r.pm_idx)
def qa_key(r: RouteA) -> str: return k_q_a(r.i, r.k, r.m, r.pg_idx * 100 + r.pa_idx)
def qi_key(r: RouteI) -> str: return k_q_i(r.i, r.j, r.k, r.m, r.pg1_idx, r.pg2_idx * 100 + r.pa_idx)


# --------------------------------------------------------------------------- #
# The builder
# --------------------------------------------------------------------------- #

def build_deterministic_model(inst: Instance, paths: PathCatalog,
                              cfg: ModelConfig) -> Model:
    rG = enumerate_routes_G(inst, paths, cfg)
    rA = enumerate_routes_A(inst, paths, cfg)
    rI = enumerate_routes_I(inst, paths, cfg)
    modes = _enabled_modes(cfg)

    vidx = VariableIndex()
    _add_variables(vidx, inst, modes, rG, rA, rI, cfg)

    C: list[LinearConstraint] = []
    C.extend(_golden_hour(inst, rG, rA, rI))
    C.extend(_mode_assignment(inst, modes))
    C.extend(_demand_satisfaction(inst, rG, rA, rI, modes))
    C.extend(_facility_linkage(inst, rG, rA, rI))
    C.extend(_facility_capacity(inst, rG, rA, rI))
    if cfg.enable_air_corridor_capacity:
        C.extend(_air_corridor_capacity(inst))
    if cfg.enable_transshipment_coupling:
        C.extend(_transshipment_coupling(inst, rA, rI))
    C.extend(_maximin_definition(inst, rG, rA, rI))
    if cfg.epsilon_equity is not None:
        C.append(LinearConstraint({k_eta(): 1.0}, Sense.GE, cfg.epsilon_equity, "eps_equity"))
    if cfg.epsilon_cost is not None:
        coeffs = {k_y_ccp(j): inst.costs.open_ccp.get(j, 0.0) for j in inst.candidate_ccp}
        coeffs.update({k_y_lz(k): inst.costs.open_lz.get(k, 0.0) for k in inst.candidate_lz})
        C.append(LinearConstraint(coeffs, Sense.LE, cfg.epsilon_cost, "eps_cost"))

    return Model(
        variables=vidx.freeze(), constraints=tuple(C),
        objective=_build_objective(inst, rG, rA, rI, cfg),
        metadata={"instance_hash": inst.content_hash, "objective": cfg.objective,
                  "C5_on": str(cfg.enable_air_corridor_capacity),
                  "C6_on": str(cfg.enable_transshipment_coupling),
                  "routes_G": str(len(rG)), "routes_A": str(len(rA)), "routes_I": str(len(rI))},
    )


def _add_variables(vidx, inst, modes, rG, rA, rI, cfg):
    for j in inst.candidate_ccp: vidx.add(k_y_ccp(j), VarKind.BINARY, 0, 1)
    for k in inst.candidate_lz:  vidx.add(k_y_lz(k), VarKind.BINARY, 0, 1)
    for i in inst.demand_nodes:
        for w in modes: vidx.add(k_z(w, i), VarKind.CONTINUOUS, 0, 1)
    for r in rG:
        key = qg_key(r)
        if not vidx.has(key): vidx.add(key, VarKind.CONTINUOUS, 0, 1)
    for r in rA:
        key = qa_key(r)
        if not vidx.has(key): vidx.add(key, VarKind.CONTINUOUS, 0, 1)
    for r in rI:
        key = qi_key(r)
        if not vidx.has(key): vidx.add(key, VarKind.CONTINUOUS, 0, 1)
    if cfg.enable_air_corridor_capacity or cfg.enable_transshipment_coupling:
        for e in inst.air.edges: vidx.add(k_f_a(e.src, e.dst), VarKind.CONTINUOUS, 0, float("inf"))
    if cfg.enable_transshipment_coupling:
        for k in inst.candidate_lz: vidx.add(k_phi(k), VarKind.CONTINUOUS, 0, float("inf"))
    vidx.add(k_eta(), VarKind.CONTINUOUS, 0, float("inf"))


# ---- (C1) Golden Hour ---- #
def _golden_hour(inst, rG, rA, rI):
    Tmax = inst.times.golden_hour
    out = []
    for r in rG:
        if r.T > Tmax: out.append(LinearConstraint({qg_key(r): 1}, Sense.EQ, 0, f"C1[{qg_key(r)}]"))
    for r in rA:
        if r.T > Tmax: out.append(LinearConstraint({qa_key(r): 1}, Sense.EQ, 0, f"C1[{qa_key(r)}]"))
    for r in rI:
        if r.T > Tmax: out.append(LinearConstraint({qi_key(r): 1}, Sense.EQ, 0, f"C1[{qi_key(r)}]"))
    return out


# ---- (C2) Mode assignment ---- #
def _mode_assignment(inst, modes):
    return [LinearConstraint({k_z(w, i): 1.0 for w in modes}, Sense.EQ, 1.0, f"C2[{i}]")
            for i in inst.demand_nodes]


# ---- Demand satisfaction ---- #
def _demand_satisfaction(inst, rG, rA, rI, modes):
    out = []
    for i in inst.demand_nodes:
        for w, routes, keyfn in [("G", rG, qg_key), ("A", rA, qa_key), ("I", rI, qi_key)]:
            if w not in modes: continue
            coeffs = {k_z(w, i): -1.0}
            for r in routes:
                if r.i == i: coeffs[keyfn(r)] = coeffs.get(keyfn(r), 0) + 1
            out.append(LinearConstraint(coeffs, Sense.EQ, 0, f"sat_{w}[{i}]"))
    return out


# ---- (C3) Facility linkage ---- #
def _facility_linkage(inst, rG, rA, rI):
    out = []
    for i in inst.demand_nodes:
        for j in inst.candidate_ccp:
            c = {}
            for r in rG:
                if r.i == i and r.j == j: c[qg_key(r)] = c.get(qg_key(r), 0) + 1
            for r in rI:
                if r.i == i and r.j == j: c[qi_key(r)] = c.get(qi_key(r), 0) + 1
            if c: c[k_y_ccp(j)] = -1; out.append(LinearConstraint(c, Sense.LE, 0, f"C3_ccp[{i},{j}]"))
        for k in inst.candidate_lz:
            c = {}
            for r in rA:
                if r.i == i and r.k == k: c[qa_key(r)] = c.get(qa_key(r), 0) + 1
            for r in rI:
                if r.i == i and r.k == k: c[qi_key(r)] = c.get(qi_key(r), 0) + 1
            if c: c[k_y_lz(k)] = -1; out.append(LinearConstraint(c, Sense.LE, 0, f"C3_lz[{i},{k}]"))
    return out


# ---- (C4) Facility capacity ---- #
def _facility_capacity(inst, rG, rA, rI):
    out = []
    for j in inst.candidate_ccp:
        c = {}
        for r in rG:
            if r.j == j: c[qg_key(r)] = c.get(qg_key(r), 0) + inst.base_demand[r.i]
        for r in rI:
            if r.j == j: c[qi_key(r)] = c.get(qi_key(r), 0) + inst.base_demand[r.i]
        if c: c[k_y_ccp(j)] = -inst.capacities.ccp.get(j, 0); out.append(LinearConstraint(c, Sense.LE, 0, f"C4_ccp[{j}]"))
    for k in inst.candidate_lz:
        c = {}
        for r in rA:
            if r.k == k: c[qa_key(r)] = c.get(qa_key(r), 0) + inst.base_demand[r.i]
        for r in rI:
            if r.k == k: c[qi_key(r)] = c.get(qi_key(r), 0) + inst.base_demand[r.i]
        if c: c[k_y_lz(k)] = -inst.capacities.lz.get(k, 0); out.append(LinearConstraint(c, Sense.LE, 0, f"C4_lz[{k}]"))
    for m in inst.mtfs:
        c = {}
        for r in rG:
            if r.m == m: c[qg_key(r)] = c.get(qg_key(r), 0) + inst.base_demand[r.i]
        for r in rA:
            if r.m == m: c[qa_key(r)] = c.get(qa_key(r), 0) + inst.base_demand[r.i]
        for r in rI:
            if r.m == m: c[qi_key(r)] = c.get(qi_key(r), 0) + inst.base_demand[r.i]
        cap = inst.capacities.mtf.get(m, float("inf"))
        if c and cap < float("inf"): out.append(LinearConstraint(c, Sense.LE, cap, f"C4_mtf[{m}]"))
    return out


# ---- (C5) Air corridor capacity ---- #
def _air_corridor_capacity(inst):
    out = []
    for e in inst.air.edges:
        u = inst.capacities.air_corridor.get((e.src, e.dst), float("inf"))
        if u < float("inf"):
            out.append(LinearConstraint({k_f_a(e.src, e.dst): 1}, Sense.LE, u, f"C5[{e.src},{e.dst}]"))
    return out


# ---- (C6) Transshipment coupling ---- #
def _transshipment_coupling(inst, rA, rI):
    out = []
    for k in inst.candidate_lz:
        c: dict[str, float] = {k_phi(k): -1.0}
        for r in rI:
            if r.k == k: c[qi_key(r)] = c.get(qi_key(r), 0) + inst.base_demand[r.i]
        for r in rA:
            if r.k == k: c[qa_key(r)] = c.get(qa_key(r), 0) + inst.base_demand[r.i]
        out.append(LinearConstraint(c, Sense.EQ, 0, f"C6a_inflow_eq_phi[{k}]"))
        c2: dict[str, float] = {k_phi(k): -1.0}
        for e in inst.air.out_edges.get(k, ()):
            c2[k_f_a(e.src, e.dst)] = 1.0
        out.append(LinearConstraint(c2, Sense.EQ, 0, f"C6b_phi_eq_outflow[{k}]"))
    return out


# ---- Maximin ---- #
def _maximin_definition(inst, rG, rA, rI):
    out = []
    for i in inst.demand_nodes:
        c: dict[str, float] = {k_eta(): 1.0}
        for r in rG:
            if r.i == i: c[qg_key(r)] = c.get(qg_key(r), 0) - r.sa_coeff
        for r in rA:
            if r.i == i: c[qa_key(r)] = c.get(qa_key(r), 0) - r.sa_coeff
        for r in rI:
            if r.i == i: c[qi_key(r)] = c.get(qi_key(r), 0) - r.sa_coeff
        out.append(LinearConstraint(c, Sense.LE, 0, f"maximin[{i}]"))
    return out


# ---- Objective ---- #
def _build_objective(inst, rG, rA, rI, cfg):
    if cfg.objective == "max_equity":
        return LinearObjective({k_eta(): 1.0}, ObjSense.MAX)
    if cfg.objective == "min_cost":
        c = {k_y_ccp(j): inst.costs.open_ccp.get(j, 0) for j in inst.candidate_ccp}
        c.update({k_y_lz(k): inst.costs.open_lz.get(k, 0) for k in inst.candidate_lz})
        return LinearObjective(c, ObjSense.MIN)
    c: dict[str, float] = {}
    for r in rG: c[qg_key(r)] = c.get(qg_key(r), 0) + inst.base_demand[r.i] * r.sa_coeff
    for r in rA: c[qa_key(r)] = c.get(qa_key(r), 0) + inst.base_demand[r.i] * r.sa_coeff
    for r in rI: c[qi_key(r)] = c.get(qi_key(r), 0) + inst.base_demand[r.i] * r.sa_coeff
    return LinearObjective(c, ObjSense.MAX)

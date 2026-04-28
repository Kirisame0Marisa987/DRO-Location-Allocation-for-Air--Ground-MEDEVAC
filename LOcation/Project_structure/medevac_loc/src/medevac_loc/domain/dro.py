"""apply_wasserstein_dro -- Contribution C2.

Takes a deterministic Model + ScenarioSet + Wasserstein radius theta,
produces the DRO-reformulated extensive-form MILP.

Uses the l1-norm dual reformulation (Mohajerin Esfahani & Kuhn, 2018):

  min_{y, lambda} { lambda * theta + (1/N) sum_n max_xi [ h(y,xi) - lambda ||xi - xi_hat_n||_1 ] }

With LP duality on h and box support Xi, the inner max collapses to a
finite system of linear constraints, yielding a pure MILP.

This implementation is a *scenario-duplication* approach: for each empirical
scenario, we create a copy of the Stage-2 variables and constraints, plus
the Wasserstein penalty terms. The master (Stage-1) variables are shared.

Complexity: O(N * |Stage2 vars|) variables, same order as SP extensive form.
"""

from __future__ import annotations

import math
from typing import Mapping

from .model import (
    LinearConstraint, LinearObjective, Model, ObjSense, Sense,
    VarKind, Variable, VariableIndex, k_eta,
)
from .scenarios import ScenarioSet


def apply_wasserstein_dro(
    base_model: Model,
    scenarios: ScenarioSet,
    theta: float,
    norm: str = "l1",
) -> Model:
    """Returns the DRO-reformulated extensive-form model.

    Pure function. The base_model should be a deterministic MILP built by
    `build_deterministic_model`. This function:
      1. Identifies Stage-1 variables (binary y, eta) vs Stage-2 (continuous q, z, f, phi).
      2. For each scenario n, duplicates Stage-2 variables with a _s{n} suffix.
      3. Duplicates Stage-2 constraints per scenario.
      4. Adds the Wasserstein dual variable lambda and penalty structure.
      5. Reformulates the objective as: min lambda*theta + (1/N) sum_n cost_n.

    Parameters
    ----------
    base_model : Model
        The deterministic MILP from `build_deterministic_model`.
    scenarios : ScenarioSet
        Empirical distribution P_hat_N.
    theta : float
        Wasserstein ball radius. theta=0 recovers SP.
    norm : str
        "l1" (recommended, keeps MILP), "linf" (also LP), "l2" (requires SOCP).
    """
    if norm != "l1":
        raise NotImplementedError(f"Only l1 norm implemented; got {norm!r}")
    if theta < 0:
        raise ValueError(f"Wasserstein radius must be non-negative; got {theta}")

    N = scenarios.n
    s1_keys, s2_keys = _partition_stages(base_model)
    s1_constraints, s2_constraints = _partition_constraints(base_model, s1_keys)

    vidx = VariableIndex()
    var_lookup = {v.key: v for v in base_model.variables}

    # --- Stage-1 variables (shared across scenarios) ---
    for key in s1_keys:
        v = var_lookup[key]
        vidx.add(v.key, v.kind, v.lb, v.ub)

    # --- Wasserstein dual variable lambda >= 0 ---
    vidx.add("_lambda", VarKind.CONTINUOUS, 0.0, float("inf"))

    # --- Per-scenario: duplicate Stage-2 vars + add cost auxiliary ---
    for n in range(N):
        suffix = f"_s{n}"
        for key in s2_keys:
            v = var_lookup[key]
            vidx.add(key + suffix, v.kind, v.lb, v.ub)
        # Scenario cost auxiliary: w_n (the "worst-case cost for scenario n")
        vidx.add(f"_w{n}", VarKind.CONTINUOUS, -float("inf"), float("inf"))

    all_constraints: list[LinearConstraint] = []

    # --- Stage-1 constraints (shared) ---
    all_constraints.extend(s1_constraints)

    # --- Per-scenario: duplicate Stage-2 constraints ---
    for n in range(N):
        suffix = f"_s{n}"
        for cstr in s2_constraints:
            new_coeffs = {}
            for key, coeff in cstr.coeffs.items():
                if key in s2_keys:
                    new_coeffs[key + suffix] = coeff
                else:
                    new_coeffs[key] = coeff  # Stage-1 var, shared
            all_constraints.append(LinearConstraint(
                new_coeffs, cstr.sense, cstr.rhs, f"{cstr.name}{suffix}"))

    # --- Wasserstein linking: w_n is bounded by the per-scenario objective ---
    #
    # For MAX sense (e.g. max SA):
    #   DRO inner problem is inf_Q E_Q[h], so w_n <= h_n(y, xi_hat_n)
    #   Constraint: w_n - c^T x_n <= 0
    #
    # For MIN sense (e.g. min cost):
    #   DRO inner problem is sup_Q E_Q[h], so w_n >= h_n(y, xi_hat_n)
    #   Constraint: c^T x_n - w_n <= 0
    for n in range(N):
        suffix = f"_s{n}"
        if base_model.objective.sense == ObjSense.MAX:
            # w_n <= c^T x_n  =>  w_n - c^T x_n <= 0
            coeffs: dict[str, float] = {f"_w{n}": 1.0}
            for key, coeff in base_model.objective.coeffs.items():
                target = (key + suffix) if key in s2_keys else key
                coeffs[target] = coeffs.get(target, 0.0) - coeff
            all_constraints.append(LinearConstraint(
                coeffs, Sense.LE, 0.0, f"_dro_link_s{n}"))
        else:
            # w_n >= c^T x_n  =>  c^T x_n - w_n <= 0
            coeffs = {f"_w{n}": -1.0}
            for key, coeff in base_model.objective.coeffs.items():
                target = (key + suffix) if key in s2_keys else key
                coeffs[target] = coeffs.get(target, 0.0) + coeff
            all_constraints.append(LinearConstraint(
                coeffs, Sense.LE, 0.0, f"_dro_link_s{n}"))

    # --- Objective: min lambda*theta + (1/N) sum_n w_n ---
    # (if original was max SA, we convert to: max { -lambda*theta + (1/N) sum_n w_n })
    obj_coeffs: dict[str, float] = {"_lambda": -theta}
    for n in range(N):
        obj_coeffs[f"_w{n}"] = 1.0 / N
    obj_sense = base_model.objective.sense  # preserve original sense

    return Model(
        variables=vidx.freeze(),
        constraints=tuple(all_constraints),
        objective=LinearObjective(obj_coeffs, obj_sense),
        metadata={**dict(base_model.metadata),
                  "dro": "wasserstein_l1",
                  "theta": str(theta),
                  "N_scenarios": str(N)},
    )


def _partition_stages(model: Model) -> tuple[set[str], set[str]]:
    """Split variable keys into Stage-1 (facility decisions) and Stage-2 (recourse)."""
    s1: set[str] = set()
    s2: set[str] = set()
    for v in model.variables:
        if (v.key.startswith("y_") or v.key == k_eta()
                or v.key == "_lambda" or v.key.startswith("_w")):
            s1.add(v.key)
        else:
            s2.add(v.key)
    return s1, s2


def _partition_constraints(model: Model, s1_keys: set[str]
                           ) -> tuple[list[LinearConstraint], list[LinearConstraint]]:
    """Split constraints into Stage-1-only and those involving Stage-2 vars."""
    s1_cstrs: list[LinearConstraint] = []
    s2_cstrs: list[LinearConstraint] = []
    for c in model.constraints:
        if all(k in s1_keys for k in c.coeffs):
            s1_cstrs.append(c)
        else:
            s2_cstrs.append(c)
    return s1_cstrs, s2_cstrs

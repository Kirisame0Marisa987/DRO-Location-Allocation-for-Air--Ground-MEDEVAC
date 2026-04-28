"""Benders cut generators -- pure functions.

A `Cut` is a `LinearConstraint` with provenance metadata. Cut generators
take (dual_solution, fixed_y) and return the cut. They are tested in
isolation by feeding hand-constructed duals and asserting the resulting
inequality coefficients.

Two types:
  * Optimality cut: lower-bounds the recourse cost as a function of y.
  * Feasibility cut: forces the master to change y when the subproblem is infeasible.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .model import (
    LinearConstraint, Model, Sense, VarKind,
    k_y_ccp, k_y_lz, k_eta,
)
from .solution import Solution, SolverStatus


@dataclass(frozen=True)
class Cut:
    """A Benders cut with provenance."""
    constraint: LinearConstraint
    kind: str  # "optimality" or "feasibility"
    iteration: int
    source: str  # "ground", "air", or "combined"


def make_optimality_cut(
    subproblem_obj: float,
    dual_values: Mapping[str, float],
    y_hat: Mapping[str, float],
    master_var_keys: set[str],
    iteration: int = 0,
    source: str = "combined",
) -> Cut:
    """Standard Benders optimality cut from subproblem dual solution.

    The cut is:  theta >= sub_obj + sum_j pi_j * (y_j - y_hat_j)

    where pi_j is the sensitivity of the subproblem objective to the RHS
    change induced by varying y_j. In our formulation, the subproblem
    constraints that reference y are the facility-linkage (C3) and
    capacity (C4) constraints, whose RHS is proportional to y.

    Simplified form (valid for LP subproblems):
      theta >= sub_obj + sum over linking-constraints c of
               dual_c * (new_rhs(y) - rhs_at_y_hat)
    """
    # Build the cut coefficients from the dual solution.
    # theta (the epigraph variable representing recourse cost) is on the LHS.
    coeffs: dict[str, float] = {"_theta_recourse": 1.0}

    # Constant part: sub_obj - sum_j pi_j * y_hat_j (for linking constraints)
    rhs = subproblem_obj

    for cstr_name, dual_val in dual_values.items():
        if abs(dual_val) < 1e-12:
            continue
        # Extract which y-variable this constraint is linked to.
        # Linkage constraints have names like "C3_ccp[i,j]" or "C3_lz[i,k]".
        y_key = _extract_y_from_constraint_name(cstr_name)
        if y_key and y_key in master_var_keys:
            coeffs[y_key] = coeffs.get(y_key, 0.0) - dual_val
            rhs -= dual_val * y_hat.get(y_key, 0.0)

    return Cut(
        constraint=LinearConstraint(coeffs, Sense.GE, rhs,
                                    f"opt_cut_iter{iteration}_{source}"),
        kind="optimality",
        iteration=iteration,
        source=source,
    )


def make_feasibility_cut(
    dual_ray: Mapping[str, float],
    y_hat: Mapping[str, float],
    master_var_keys: set[str],
    iteration: int = 0,
    source: str = "combined",
) -> Cut:
    """Benders feasibility cut from an infeasible subproblem's dual ray.

    When the subproblem is infeasible for a given y_hat, the dual ray
    defines a hyperplane that separates y_hat from feasible y-space:

      sum_j pi_j * y_j >= pi_0  (the "extreme ray" inequality)

    This forces the master to open different facilities.
    """
    coeffs: dict[str, float] = {}
    rhs = 0.0

    for cstr_name, ray_val in dual_ray.items():
        if abs(ray_val) < 1e-12:
            continue
        y_key = _extract_y_from_constraint_name(cstr_name)
        if y_key and y_key in master_var_keys:
            coeffs[y_key] = coeffs.get(y_key, 0.0) + ray_val
            rhs += ray_val * 1.0  # RHS coefficient when y=1

    return Cut(
        constraint=LinearConstraint(coeffs, Sense.GE, rhs,
                                    f"feas_cut_iter{iteration}_{source}"),
        kind="feasibility",
        iteration=iteration,
        source=source,
    )


def _extract_y_from_constraint_name(name: str) -> str | None:
    """Extract the y-variable key from a linking-constraint name."""
    if name.startswith("C3_ccp["):
        # "C3_ccp[i,j]" -> y_ccp[j]
        parts = name.split("[")[1].rstrip("]").split(",")
        if len(parts) >= 2:
            return k_y_ccp(int(parts[1]))
    elif name.startswith("C3_lz["):
        parts = name.split("[")[1].rstrip("]").split(",")
        if len(parts) >= 2:
            return k_y_lz(int(parts[1]))
    elif name.startswith("C4_ccp["):
        j = int(name.split("[")[1].rstrip("]"))
        return k_y_ccp(j)
    elif name.startswith("C4_lz["):
        k = int(name.split("[")[1].rstrip("]"))
        return k_y_lz(k)
    return None


def split_master_subproblem(model: Model) -> tuple[set[str], set[str]]:
    """Partition variable keys into master (Stage-1) and subproblem (Stage-2).

    Master: y_ccp, y_lz (facility-opening binaries), _theta_recourse, _lambda, _w_n
    Subproblem: z, q, f_a, phi, eta

    Note: eta (maximin auxiliary) is a Stage-2 variable because it is
    bounded by the maximin constraints eta <= SA_i, which involve the
    Stage-2 flow variables q. Putting eta in the master would leave it
    unbounded until optimality cuts from the subproblem tighten it.
    """
    master_keys: set[str] = set()
    sub_keys: set[str] = set()
    for v in model.variables:
        if (v.key.startswith("y_")
                or v.key.startswith("_theta")
                or v.key == "_lambda"
                or v.key.startswith("_w")):
            master_keys.add(v.key)
        else:
            sub_keys.add(v.key)
    return master_keys, sub_keys

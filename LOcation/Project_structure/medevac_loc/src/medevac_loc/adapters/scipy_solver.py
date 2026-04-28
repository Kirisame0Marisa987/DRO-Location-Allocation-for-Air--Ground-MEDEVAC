"""SciPy adapter implementing both LPSolverPort and MILPSolverPort.

Uses `scipy.optimize.milp` (HiGHS-backed in scipy >= 1.10) for MILPs and
`scipy.optimize.linprog` for LPs. This is the *reference monolithic adapter*
from the architecture: it hands the entire model as a single block to a
trusted solver, with no decomposition logic. Slow on large instances; fast
and obviously correct on small ones, which is exactly what we want for the
oracle role in L2 tests.
"""

from __future__ import annotations

import time
from typing import Mapping

import numpy as np
from scipy.optimize import linprog, milp, LinearConstraint as SciLC, Bounds

from medevac_loc.domain import (
    Model, ObjSense, Sense, Solution, SolverResult, SolverStatus, VarKind,
)


class ScipyMILPSolver:
    """Implements `MILPSolverPort` (and `LPSolverPort` via `solve`)."""

    def solve(self, model: Model, *,
              time_limit: float | None = None,
              gap_tolerance: float = 1e-4) -> SolverResult:
        return _solve_with_scipy(model, time_limit=time_limit,
                                 gap_tolerance=gap_tolerance,
                                 force_lp=False)

    # LP-only path (treats binaries as continuous in [0,1] -- caller decides).
    def solve_lp(self, model: Model, *,
                 time_limit: float | None = None) -> SolverResult:
        return _solve_with_scipy(model, time_limit=time_limit,
                                 gap_tolerance=1e-9, force_lp=True)


def _solve_with_scipy(model: Model, *, time_limit, gap_tolerance,
                      force_lp: bool) -> SolverResult:
    t0 = time.perf_counter()
    n = model.num_variables
    var_pos = {v.key: i for i, v in enumerate(model.variables)}

    # Objective vector (scipy minimizes; flip sign for max)
    c = np.zeros(n)
    for k, coeff in model.objective.coeffs.items():
        c[var_pos[k]] = coeff
    if model.objective.sense == ObjSense.MAX:
        c = -c

    # Constraint matrix: rows of (A_lb, A_ub) bounds (scipy.milp wants this).
    rows: list[list[float]] = []
    lbs: list[float] = []
    ubs: list[float] = []
    constraint_names: list[str] = []
    for cstr in model.constraints:
        row = [0.0] * n
        for k, coeff in cstr.coeffs.items():
            row[var_pos[k]] += coeff
        rows.append(row)
        constraint_names.append(cstr.name)
        if cstr.sense == Sense.LE:
            lbs.append(-np.inf); ubs.append(cstr.rhs)
        elif cstr.sense == Sense.GE:
            lbs.append(cstr.rhs); ubs.append(np.inf)
        else:  # EQ
            lbs.append(cstr.rhs); ubs.append(cstr.rhs)

    A = np.asarray(rows, dtype=float) if rows else np.zeros((0, n))
    constraints_obj = SciLC(A, np.asarray(lbs), np.asarray(ubs)) if rows else None

    # Variable bounds
    var_lb = np.array([v.lb for v in model.variables])
    var_ub = np.array([v.ub for v in model.variables])
    var_ub = np.where(np.isinf(var_ub), 1e9, var_ub)  # scipy doesn't love +inf

    # Integrality vector
    if force_lp:
        integrality = None
    else:
        integrality = np.array(
            [1 if v.kind in (VarKind.BINARY, VarKind.INTEGER) else 0
             for v in model.variables], dtype=int)

    options: dict[str, object] = {"disp": False}
    if time_limit is not None:
        options["time_limit"] = float(time_limit)

    if integrality is not None and integrality.sum() > 0:
        result = milp(
            c=c,
            constraints=constraints_obj,
            integrality=integrality,
            bounds=Bounds(var_lb, var_ub),
            options=options,
        )
    else:
        result = linprog(
            c=c,
            A_ub=A if rows else None,
            b_ub=np.asarray(ubs) if rows else None,  # for sense reduction
            bounds=list(zip(var_lb, var_ub)),
            method="highs",
            options={"disp": False},
        )
        # linprog has different conventions; emulate milp's result shape.
        class _R:
            x = result.x
            fun = result.fun
            status = result.status
            success = result.success
            message = result.message
            mip_dual_bound = result.fun if result.success else None
            mip_gap = 0.0
        # Use linprog with a single sense: build A_ub, A_lb separately if needed.
        # Simpler: rebuild constraints separately.
        # (We re-route via linprog only when there are no integers.)
        result = _linprog_with_general_constraints(c, model.constraints, var_pos,
                                                   var_lb, var_ub)

    elapsed = time.perf_counter() - t0

    status = _map_status(result)
    primal: Mapping[str, float] = {}
    obj_val = float("nan")

    if status in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE):
        x = np.asarray(result.x)
        primal = {v.key: float(x[i]) for i, v in enumerate(model.variables)}
        obj_val = float(result.fun)
        if model.objective.sense == ObjSense.MAX:
            obj_val = -obj_val

    bound = obj_val
    if hasattr(result, "mip_dual_bound") and result.mip_dual_bound is not None:
        bound = float(result.mip_dual_bound)
        if model.objective.sense == ObjSense.MAX:
            bound = -bound
    gap = abs(obj_val - bound) / (abs(obj_val) + 1e-9) if status != SolverStatus.INFEASIBLE else 0.0

    sol = Solution(values=primal, objective_value=obj_val, status=status) \
        if primal else None

    return SolverResult(
        solution=sol,
        incumbent=obj_val,
        bound=bound,
        gap=gap,
        iters=0,
        wall_time=elapsed,
        status=status,
        log_events=(),
    )


def _linprog_with_general_constraints(c, constraints, var_pos,
                                       var_lb, var_ub):
    """Build separate A_ub/A_eq matrices for linprog (LE/GE/EQ)."""
    n = len(var_pos)
    A_ub_rows, b_ub = [], []
    A_eq_rows, b_eq = [], []
    for cstr in constraints:
        row = [0.0] * n
        for k, coeff in cstr.coeffs.items():
            row[var_pos[k]] += coeff
        if cstr.sense == Sense.LE:
            A_ub_rows.append(row); b_ub.append(cstr.rhs)
        elif cstr.sense == Sense.GE:
            A_ub_rows.append([-x for x in row]); b_ub.append(-cstr.rhs)
        else:  # EQ
            A_eq_rows.append(row); b_eq.append(cstr.rhs)

    A_ub = np.asarray(A_ub_rows) if A_ub_rows else None
    b_ub_arr = np.asarray(b_ub) if A_ub_rows else None
    A_eq = np.asarray(A_eq_rows) if A_eq_rows else None
    b_eq_arr = np.asarray(b_eq) if A_eq_rows else None

    return linprog(
        c=c,
        A_ub=A_ub, b_ub=b_ub_arr,
        A_eq=A_eq, b_eq=b_eq_arr,
        bounds=list(zip(var_lb, var_ub)),
        method="highs",
        options={"disp": False},
    )


def _map_status(result) -> SolverStatus:
    """Translate scipy's status codes to our enum."""
    msg = (getattr(result, "message", "") or "").lower()
    success = bool(getattr(result, "success", False))
    if success:
        return SolverStatus.OPTIMAL
    if "infeasible" in msg:
        return SolverStatus.INFEASIBLE
    if "unbounded" in msg:
        return SolverStatus.UNBOUNDED
    if "time" in msg or "iteration" in msg:
        return SolverStatus.FEASIBLE if getattr(result, "x", None) is not None \
            else SolverStatus.ERROR
    return SolverStatus.ERROR

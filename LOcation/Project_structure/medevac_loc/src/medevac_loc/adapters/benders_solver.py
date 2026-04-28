"""StandardBendersSolver -- classical Benders decomposition.

Implements `MILPSolverPort` so it's swappable with the monolithic ScipyMILPSolver.
This is the "single-subproblem" Benders from the architecture doc.

Phase 2 delivers this. Phase 3 adds NestedBendersSolver (ground + air sub).

Algorithm:
  1. Build master (facility-location y + recourse epigraph theta).
  2. Solve master -> y_hat.
  3. Fix y in the full model -> solve the LP subproblem.
  4. If subproblem infeasible: add feasibility cut, goto 2.
  5. If subproblem feasible: add optimality cut, update bounds, check convergence.
"""

from __future__ import annotations

import time
from typing import Mapping

from medevac_loc.domain.model import (
    LinearConstraint, LinearObjective, Model, ObjSense, Sense,
    Variable, VarKind, VariableIndex,
)
from medevac_loc.domain.solution import Solution, SolverResult, SolverStatus
from medevac_loc.domain.cuts import split_master_subproblem


class StandardBendersSolver:
    """Benders decomposition using a pluggable LP/MILP backend.

    Constructor-injected with an LP solver (for subproblems) and a MILP solver
    (for the master). In Phase 1 both can be ScipyMILPSolver.
    """

    def __init__(self, *, milp_backend, lp_backend,
                 max_iters: int = 100, gap_tol: float = 1e-4) -> None:
        self._milp = milp_backend
        self._lp = lp_backend
        self._max_iters = max_iters
        self._gap_tol = gap_tol

    def solve(self, model: Model, *, time_limit: float | None = None,
              gap_tolerance: float = 1e-4) -> SolverResult:
        t0 = time.perf_counter()
        master_keys, sub_keys = split_master_subproblem(model)
        var_lookup = {v.key: v for v in model.variables}

        # --- Build master problem ---
        master_vidx = VariableIndex()
        for key in sorted(master_keys):
            v = var_lookup[key]
            master_vidx.add(v.key, v.kind, v.lb, v.ub)
        # Add recourse epigraph variable theta
        if not master_vidx.has("_theta_recourse"):
            master_vidx.add("_theta_recourse", VarKind.CONTINUOUS, -1e9, 1e9)

        # Master constraints: only those involving only master vars
        master_cstrs = [c for c in model.constraints
                        if all(k in master_keys or k == "_theta_recourse"
                               for k in c.coeffs)]

        # Master objective: original obj on master vars + theta
        master_obj_coeffs: dict[str, float] = {}
        for k, coeff in model.objective.coeffs.items():
            if k in master_keys:
                master_obj_coeffs[k] = coeff
        # Add theta to the objective
        if model.objective.sense == ObjSense.MAX:
            master_obj_coeffs["_theta_recourse"] = 1.0  # max ... + theta
        else:
            master_obj_coeffs["_theta_recourse"] = 1.0  # min ... + theta

        ub = float("inf")
        lb = float("-inf")
        best_solution: Solution | None = None
        log_events: list[dict] = []
        cut_pool: list[LinearConstraint] = []

        for iteration in range(self._max_iters):
            elapsed = time.perf_counter() - t0
            if time_limit and elapsed > time_limit:
                break

            # --- Solve master ---
            master_model = Model(
                variables=master_vidx.freeze(),
                constraints=tuple(master_cstrs + cut_pool),
                objective=LinearObjective(master_obj_coeffs, model.objective.sense),
            )
            master_result = self._milp.solve(master_model)

            if master_result.status == SolverStatus.INFEASIBLE:
                return SolverResult(None, float("nan"), float("nan"), 0, iteration,
                                    time.perf_counter() - t0, SolverStatus.INFEASIBLE,
                                    tuple(log_events))

            y_hat = master_result.solution.values if master_result.solution else {}
            master_obj = master_result.incumbent

            if model.objective.sense == ObjSense.MAX:
                ub = min(ub, master_obj)
            else:
                lb = max(lb, master_obj)

            # --- Build and solve subproblem (fix y, optimize over Stage-2) ---
            sub_result = self._solve_subproblem(model, var_lookup, master_keys,
                                                sub_keys, y_hat)

            if sub_result.status == SolverStatus.INFEASIBLE:
                # Feasibility cut (simplified: force at least one more facility open)
                coeffs = {}
                for k in sorted(master_keys):
                    if k.startswith("y_"):
                        v = y_hat.get(k, 0)
                        if v > 0.5:
                            coeffs[k] = -1.0
                        else:
                            coeffs[k] = 1.0
                rhs = 1 - sum(1 for k in master_keys
                              if k.startswith("y_") and y_hat.get(k, 0) > 0.5)
                cut_pool.append(LinearConstraint(coeffs, Sense.GE, rhs,
                                                 f"feas_cut_{iteration}"))
                log_events.append({"iter": iteration, "type": "feasibility_cut"})
                continue

            sub_obj = sub_result.incumbent
            # Combine: total = master_y_obj + sub_obj
            master_y_obj = sum(model.objective.coeffs.get(k, 0) * y_hat.get(k, 0)
                               for k in master_keys if k != "_theta_recourse")
            total_obj = master_y_obj + sub_obj

            if model.objective.sense == ObjSense.MAX:
                if total_obj > lb:
                    lb = total_obj
                    best_solution = self._merge_solutions(y_hat, sub_result.solution,
                                                          total_obj)
            else:
                if total_obj < ub:
                    ub = total_obj
                    best_solution = self._merge_solutions(y_hat, sub_result.solution,
                                                          total_obj)

            # --- Optimality cut: theta <= sub_obj (for max) ---
            theta_hat = y_hat.get("_theta_recourse", 0)
            if model.objective.sense == ObjSense.MAX:
                if sub_obj < theta_hat - 1e-6:
                    cut_pool.append(LinearConstraint(
                        {"_theta_recourse": 1.0}, Sense.LE, sub_obj,
                        f"opt_cut_{iteration}"))
            else:
                if sub_obj > theta_hat + 1e-6:
                    cut_pool.append(LinearConstraint(
                        {"_theta_recourse": 1.0}, Sense.GE, sub_obj,
                        f"opt_cut_{iteration}"))

            log_events.append({"iter": iteration, "ub": ub, "lb": lb,
                               "sub_obj": sub_obj, "cuts": len(cut_pool)})

            # Convergence check
            gap = abs(ub - lb) / (abs(ub) + 1e-9) if ub != float("inf") else 1.0
            if gap <= gap_tolerance:
                break

        elapsed = time.perf_counter() - t0
        gap = abs(ub - lb) / (abs(max(abs(ub), abs(lb))) + 1e-9)
        incumbent = lb if model.objective.sense == ObjSense.MAX else ub
        bound = ub if model.objective.sense == ObjSense.MAX else lb

        return SolverResult(
            solution=best_solution,
            incumbent=incumbent, bound=bound, gap=gap,
            iters=len(log_events), wall_time=elapsed,
            status=(SolverStatus.OPTIMAL if gap <= gap_tolerance
                    else SolverStatus.FEASIBLE if best_solution else SolverStatus.ERROR),
            log_events=tuple(log_events),
        )

    def _solve_subproblem(self, model, var_lookup, master_keys, sub_keys, y_hat):
        """Fix y to y_hat, solve the LP over Stage-2 variables."""
        sub_vidx = VariableIndex()
        for key in sorted(sub_keys):
            v = var_lookup[key]
            sub_vidx.add(v.key, VarKind.CONTINUOUS, v.lb, v.ub)

        sub_cstrs = []
        for c in model.constraints:
            involved_sub = any(k in sub_keys for k in c.coeffs)
            if not involved_sub:
                continue
            # Substitute y_hat into the constraint
            new_coeffs = {}
            new_rhs = c.rhs
            for k, coeff in c.coeffs.items():
                if k in sub_keys:
                    new_coeffs[k] = coeff
                elif k in master_keys:
                    new_rhs -= coeff * y_hat.get(k, 0)
            sub_cstrs.append(LinearConstraint(new_coeffs, c.sense, new_rhs, c.name))

        # Subproblem objective: original objective restricted to sub vars
        sub_obj_coeffs = {k: v for k, v in model.objective.coeffs.items() if k in sub_keys}

        sub_model = Model(
            variables=sub_vidx.freeze(),
            constraints=tuple(sub_cstrs),
            objective=LinearObjective(sub_obj_coeffs, model.objective.sense),
        )
        return self._lp.solve(sub_model)

    def _merge_solutions(self, y_hat, sub_sol, total_obj):
        merged = dict(y_hat)
        if sub_sol and sub_sol.values:
            merged.update(sub_sol.values)
        return Solution(merged, total_obj,
                        SolverStatus.OPTIMAL if sub_sol else SolverStatus.FEASIBLE)

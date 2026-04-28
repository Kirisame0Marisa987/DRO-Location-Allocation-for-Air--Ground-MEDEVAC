"""Out-of-sample robustness evaluation use case."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from medevac_loc.domain import (
    Instance,
    Model,
    ModelConfig,
    PathCatalog,
    Solution,
    build_deterministic_model,
    compute_metrics,
)
from medevac_loc.domain.model import LinearConstraint, LinearObjective, VarKind, VariableIndex
from medevac_loc.domain.scenarios import ScenarioSet
from medevac_loc.instance_gen import apply_scenario, precompute_paths


@dataclass(frozen=True)
class OOSReport:
    method: str
    y_star: Mapping[str, float]
    n_scenarios: int
    avg_sa: float
    worst_sa: float
    avg_gh_compliance: float
    worst_gh_compliance: float
    per_scenario_sa: tuple[float, ...]
    per_scenario_gh: tuple[float, ...]


class EvaluateOutOfSample:
    """Re-solves stage 2 for fixed y* over held-out scenarios."""

    def __init__(self, *, stage2_solver, logger) -> None:
        self._solver = stage2_solver
        self._logger = logger

    def run(
        self,
        y_star: Mapping[str, float],
        instance: Instance,
        paths: PathCatalog,
        test_scenarios: ScenarioSet,
        cfg: ModelConfig,
        method_label: str = "DRO",
    ) -> OOSReport:
        self._logger.event("oos_started", method=method_label, n_scenarios=test_scenarios.n)
        k_paths = _infer_k(paths)

        sa_list: list[float] = []
        gh_list: list[float] = []
        for scenario in test_scenarios.scenarios:
            scen_inst = apply_scenario(instance, scenario)
            scen_paths = precompute_paths(scen_inst, k=k_paths)
            scen_model = build_deterministic_model(scen_inst, scen_paths, cfg)
            master_keys = self._master_keys(scen_model)
            sub_model = self._build_stage2_subproblem(scen_model, y_star, master_keys)
            result = self._solver.solve(sub_model)
            if result.solution is None:
                sa_list.append(0.0)
                gh_list.append(0.0)
                continue
            merged_values = dict(y_star)
            merged_values.update(result.solution.values)
            metrics = compute_metrics(
                Solution(merged_values, result.incumbent, result.status),
                scen_inst,
                scen_paths,
                cfg,
            )
            sa_list.append(metrics.sa_total)
            gh_list.append(metrics.golden_hour_compliance)

        self._logger.event(
            "oos_completed",
            method=method_label,
            avg_sa=(sum(sa_list) / len(sa_list) if sa_list else 0.0),
            worst_sa=(min(sa_list) if sa_list else 0.0),
        )
        return OOSReport(
            method=method_label,
            y_star=dict(y_star),
            n_scenarios=test_scenarios.n,
            avg_sa=(sum(sa_list) / len(sa_list) if sa_list else 0.0),
            worst_sa=(min(sa_list) if sa_list else 0.0),
            avg_gh_compliance=(sum(gh_list) / len(gh_list) if gh_list else 0.0),
            worst_gh_compliance=(min(gh_list) if gh_list else 0.0),
            per_scenario_sa=tuple(sa_list),
            per_scenario_gh=tuple(gh_list),
        )

    @staticmethod
    def _master_keys(model: Model) -> set[str]:
        keys = {var.key for var in model.variables if var.key.startswith("y_")}
        keys.add("eta")
        return keys

    @staticmethod
    def _build_stage2_subproblem(
        base_model: Model,
        y_star: Mapping[str, float],
        master_keys: set[str],
    ) -> Model:
        sub_vars = [v for v in base_model.variables if v.key not in master_keys]
        sub_vidx = VariableIndex()
        for var in sub_vars:
            sub_vidx.add(var.key, VarKind.CONTINUOUS, var.lb, var.ub)

        sub_constraints: list[LinearConstraint] = []
        for c in base_model.constraints:
            if all(key in master_keys for key in c.coeffs):
                continue
            new_coeffs: dict[str, float] = {}
            new_rhs = c.rhs
            for key, coeff in c.coeffs.items():
                if key in master_keys:
                    new_rhs -= coeff * y_star.get(key, 0.0)
                else:
                    new_coeffs[key] = coeff
            sub_constraints.append(LinearConstraint(new_coeffs, c.sense, new_rhs, c.name))

        sub_obj = {k: v for k, v in base_model.objective.coeffs.items() if k not in master_keys}
        return Model(
            variables=sub_vidx.freeze(),
            constraints=tuple(sub_constraints),
            objective=LinearObjective(sub_obj, base_model.objective.sense),
        )


__all__ = ["EvaluateOutOfSample", "OOSReport"]


def _infer_k(paths: PathCatalog) -> int:
    values = list(paths.ground.values()) + list(paths.air.values())
    if not values:
        return 1
    return max(1, max(len(v) for v in values))

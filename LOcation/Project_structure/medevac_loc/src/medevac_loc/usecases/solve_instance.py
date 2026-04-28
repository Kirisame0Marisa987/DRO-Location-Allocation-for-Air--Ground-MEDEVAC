"""SolveInstance use case."""

from __future__ import annotations

from dataclasses import dataclass

from medevac_loc.domain import (
    Instance,
    ModelConfig,
    PathCatalog,
    RunResult,
    build_deterministic_model,
    compute_metrics,
)


@dataclass(frozen=True)
class SolveInstanceConfig:
    model: ModelConfig
    time_limit: float | None = None
    gap_tolerance: float = 1e-4


class SolveInstance:
    """Build, solve, measure, store, log."""

    def __init__(self, *, solver, store, logger, clock) -> None:
        self._solver = solver
        self._store = store
        self._logger = logger
        self._clock = clock

    def run(self, instance: Instance, paths: PathCatalog, cfg: SolveInstanceConfig) -> RunResult:
        t0 = self._clock.now()
        self._logger.event(
            "solve_started",
            instance_hash=instance.content_hash,
            objective=cfg.model.objective,
        )

        model = build_deterministic_model(instance, paths, cfg.model)
        self._logger.event(
            "model_built",
            num_vars=model.num_variables,
            num_constraints=model.num_constraints,
            num_binary=model.num_binary,
        )

        sresult = self._solver.solve(
            model,
            time_limit=cfg.time_limit,
            gap_tolerance=cfg.gap_tolerance,
        )
        self._logger.event(
            "solver_done",
            status=sresult.status.value,
            incumbent=sresult.incumbent,
            wall_time=sresult.wall_time,
        )

        metrics = (
            None
            if sresult.solution is None
            else compute_metrics(sresult.solution, instance, paths, cfg.model)
        )

        elapsed = self._clock.now() - t0
        rr = RunResult(
            instance_hash=instance.content_hash,
            config_summary={
                "objective": cfg.model.objective,
                "C5": str(cfg.model.enable_air_corridor_capacity),
                "C6": str(cfg.model.enable_transshipment_coupling),
            },
            solver_result=sresult,
            metrics=metrics,
            elapsed_seconds=elapsed,
        )
        self._store.put(rr.key, rr)
        self._logger.event("solve_completed", key=rr.key, elapsed_seconds=elapsed)
        return rr


__all__ = ["SolveInstance", "SolveInstanceConfig"]

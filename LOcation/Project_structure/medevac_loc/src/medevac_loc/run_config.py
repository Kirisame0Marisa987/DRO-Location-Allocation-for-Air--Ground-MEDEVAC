"""Unified run configuration for CLI scripts and frontends.

One config object drives:
  * instance loading (tiny vs custom JSON)
  * model switches/objective
  * solver time/gap controls
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping
import json

from medevac_loc.domain import ModelConfig
from medevac_loc.usecases import SolveInstanceConfig


_OBJECTIVES = {"max_sa", "max_equity", "min_cost"}
_SOURCES = {"tiny", "custom"}


@dataclass(frozen=True)
class SolveRunConfig:
    """Single source of truth for an end-to-end solve run."""

    instance_source: str = "tiny"
    instance_path: str | None = None
    seed: int = 42
    k_paths: int = 2

    objective: str = "max_sa"
    sa_decay_lambda: float = 0.05
    enable_c5: bool = True
    enable_c6: bool = True
    enable_ground_mode: bool = True
    enable_air_mode: bool = True
    enable_intermodal_mode: bool = True
    epsilon_equity: float | None = None
    epsilon_cost: float | None = None

    time_limit: float | None = 60.0
    gap_tolerance: float = 1e-4

    def __post_init__(self) -> None:
        if self.instance_source not in _SOURCES:
            raise ValueError(f"instance_source must be one of {_SOURCES}")
        if self.instance_source == "custom" and not (self.instance_path or "").strip():
            raise ValueError("instance_path is required when instance_source='custom'")
        if self.k_paths < 1:
            raise ValueError("k_paths must be >= 1")
        if self.objective not in _OBJECTIVES:
            raise ValueError(f"objective must be one of {_OBJECTIVES}")
        if self.sa_decay_lambda <= 0:
            raise ValueError("sa_decay_lambda must be > 0")
        if not any((self.enable_ground_mode, self.enable_air_mode, self.enable_intermodal_mode)):
            raise ValueError("At least one mode must be enabled")
        if self.time_limit is not None and self.time_limit <= 0:
            raise ValueError("time_limit must be > 0 when provided")
        if self.gap_tolerance <= 0:
            raise ValueError("gap_tolerance must be > 0")

    def to_model_config(self) -> ModelConfig:
        return ModelConfig(
            enable_air_corridor_capacity=self.enable_c5,
            enable_transshipment_coupling=self.enable_c6,
            enable_intermodal_mode=self.enable_intermodal_mode,
            enable_air_mode=self.enable_air_mode,
            enable_ground_mode=self.enable_ground_mode,
            epsilon_equity=self.epsilon_equity,
            epsilon_cost=self.epsilon_cost,
            objective=self.objective,
            sa_decay_lambda=self.sa_decay_lambda,
        )

    def to_solve_instance_config(self) -> SolveInstanceConfig:
        return SolveInstanceConfig(
            model=self.to_model_config(),
            time_limit=self.time_limit,
            gap_tolerance=self.gap_tolerance,
        )

    def to_mapping(self) -> dict[str, Any]:
        return {
            "instance": {
                "source": self.instance_source,
                "path": self.instance_path,
                "seed": self.seed,
                "k_paths": self.k_paths,
            },
            "model": {
                "objective": self.objective,
                "sa_decay_lambda": self.sa_decay_lambda,
                "enable_c5": self.enable_c5,
                "enable_c6": self.enable_c6,
                "enable_ground_mode": self.enable_ground_mode,
                "enable_air_mode": self.enable_air_mode,
                "enable_intermodal_mode": self.enable_intermodal_mode,
                "epsilon_equity": self.epsilon_equity,
                "epsilon_cost": self.epsilon_cost,
            },
            "solve": {
                "time_limit": self.time_limit,
                "gap_tolerance": self.gap_tolerance,
            },
        }

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any]) -> "SolveRunConfig":
        # Accept nested config and flat keys for convenience.
        instance_raw = raw.get("instance", {})
        model_raw = raw.get("model", {})
        solve_raw = raw.get("solve", {})

        if not isinstance(instance_raw, Mapping):
            raise ValueError("instance must be an object")
        if not isinstance(model_raw, Mapping):
            raise ValueError("model must be an object")
        if not isinstance(solve_raw, Mapping):
            raise ValueError("solve must be an object")

        def pick(section: Mapping[str, Any], key: str, default: Any) -> Any:
            if key in section:
                return section[key]
            return raw.get(key, default)

        return cls(
            instance_source=str(pick(instance_raw, "source", "tiny")),
            instance_path=pick(instance_raw, "path", None),
            seed=int(pick(instance_raw, "seed", 42)),
            k_paths=int(pick(instance_raw, "k_paths", 2)),
            objective=str(pick(model_raw, "objective", "max_sa")),
            sa_decay_lambda=float(pick(model_raw, "sa_decay_lambda", 0.05)),
            enable_c5=_to_bool(pick(model_raw, "enable_c5", True)),
            enable_c6=_to_bool(pick(model_raw, "enable_c6", True)),
            enable_ground_mode=_to_bool(pick(model_raw, "enable_ground_mode", True)),
            enable_air_mode=_to_bool(pick(model_raw, "enable_air_mode", True)),
            enable_intermodal_mode=_to_bool(pick(model_raw, "enable_intermodal_mode", True)),
            epsilon_equity=_to_opt_float(pick(model_raw, "epsilon_equity", None)),
            epsilon_cost=_to_opt_float(pick(model_raw, "epsilon_cost", None)),
            time_limit=_to_opt_float(pick(solve_raw, "time_limit", 60.0)),
            gap_tolerance=float(pick(solve_raw, "gap_tolerance", 1e-4)),
        )


def load_run_config(path: str | Path) -> SolveRunConfig:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping):
        raise ValueError("Config JSON must be an object")
    return SolveRunConfig.from_mapping(raw)


def save_run_config(cfg: SolveRunConfig, path: str | Path) -> str:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(cfg.to_mapping(), ensure_ascii=True, sort_keys=True, indent=2),
        encoding="utf-8",
    )
    return str(out_path.resolve())


def _to_opt_float(v: Any) -> float | None:
    if v is None:
        return None
    return float(v)


def _to_bool(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    if isinstance(v, str):
        s = v.strip().lower()
        if s in {"1", "true", "yes", "y", "on"}:
            return True
        if s in {"0", "false", "no", "n", "off"}:
            return False
    raise ValueError(f"Invalid boolean value: {v!r}")


__all__ = ["SolveRunConfig", "load_run_config", "save_run_config"]

"""Solution, Metrics, RunResult -- result-side value types."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping
import json


class SolverStatus(str, Enum):
    OPTIMAL = "optimal"
    FEASIBLE = "feasible"  # incumbent within gap, time-limited
    INFEASIBLE = "infeasible"
    UNBOUNDED = "unbounded"
    ERROR = "error"


@dataclass(frozen=True)
class Solution:
    """A primal solution to a Model.

    `values` maps variable key -> primal value.
    """
    values: Mapping[str, float]
    objective_value: float
    status: SolverStatus

    def get(self, key: str, default: float = 0.0) -> float:
        return self.values.get(key, default)


@dataclass(frozen=True)
class Metrics:
    """Computed downstream of a Solution + an Instance."""
    sa_total: float                        # F1 -- weighted SA
    sa_min: float                          # F2 -- maximin equity
    cost_total: float                      # F3
    golden_hour_compliance: float          # fraction of demand within T_max
    mode_split: Mapping[str, float]        # 'G', 'A', 'I' -> demand share
    num_ccp_open: int
    num_lz_open: int


@dataclass(frozen=True)
class SolverResult:
    """What an `MILPSolverPort.solve` call returns. Solver-side bookkeeping."""
    solution: Solution | None
    incumbent: float
    bound: float
    gap: float
    iters: int
    wall_time: float
    status: SolverStatus
    log_events: tuple[Mapping[str, object], ...] = ()


@dataclass(frozen=True)
class RunResult:
    """One end-to-end run: instance + config + solver outcome + metrics.

    This is what gets stored and what reviewers re-derive from. It is
    keyed by `(instance.content_hash, config_hash)` so two identical runs
    produce identical keys -- no accidental duplication, easy caching.
    """
    instance_hash: str
    config_summary: Mapping[str, str]      # human-readable config fingerprint
    solver_result: SolverResult
    metrics: Metrics | None
    elapsed_seconds: float

    @property
    def key(self) -> str:
        cfg = json.dumps(dict(self.config_summary), sort_keys=True)
        cfg_short = cfg[:80].replace(" ", "")
        return f"{self.instance_hash}__{abs(hash(cfg)) % 10**12:012d}"

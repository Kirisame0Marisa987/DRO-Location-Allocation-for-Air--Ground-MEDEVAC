"""Scenarios -- the uncertainty side of the model.

A `Scenario` is one realization of (demand, ground travel time, air travel time).
A `ScenarioSet` is a finite collection that defines an empirical distribution
P_hat_N. Both Stage-2 evaluation and DRO reformulation operate on these.

Phase 1 ships the entity layer only. The DRO reformulator (apply_wasserstein_dro)
arrives in Phase 2.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class Scenario:
    """One realization of (demand, ground edge times, air edge times)."""
    demand: Mapping[int, float]                      # node id -> demand
    ground_times: Mapping[tuple[int, int], float]    # edge -> realized time
    air_times: Mapping[tuple[int, int], float]       # edge -> realized time
    weight: float = 1.0                              # 1/N for empirical

    def __post_init__(self) -> None:
        if self.weight < 0:
            raise ValueError("Scenario weight must be non-negative")


@dataclass(frozen=True)
class ScenarioSet:
    """A finite empirical distribution P_hat_N over scenarios."""
    scenarios: tuple[Scenario, ...]

    @property
    def n(self) -> int:
        return len(self.scenarios)

    @property
    def total_weight(self) -> float:
        return sum(s.weight for s in self.scenarios)

    @classmethod
    def empirical(cls, scenarios: tuple[Scenario, ...]) -> "ScenarioSet":
        """Wrap raw scenarios with uniform 1/N weights."""
        n = len(scenarios)
        if n == 0:
            raise ValueError("Cannot build empirical distribution from empty set")
        w = 1.0 / n
        return cls(tuple(
            Scenario(s.demand, s.ground_times, s.air_times, weight=w)
            for s in scenarios
        ))

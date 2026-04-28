"""Solver ports -- the only abstraction over (MI)LP solvers.

Adapters in `medevac_loc.adapters` (e.g. `scipy_solver`) implement these.
Test doubles in `tests.doubles` (e.g. `ScriptedMILPSolver`) also implement them.
The domain core never imports a concrete solver.
"""

from __future__ import annotations

from typing import Mapping, Protocol, runtime_checkable

from medevac_loc.domain import Model, SolverResult


@runtime_checkable
class LPSolverPort(Protocol):
    """Solves a linear program. Caller guarantees `model` has only continuous vars."""

    def solve(self, model: Model, *,
              time_limit: float | None = None) -> SolverResult: ...

    def solve_with_dual(self, model: Model, *,
                        time_limit: float | None = None
                        ) -> tuple[SolverResult, Mapping[str, float]]:
        """Returns the primal `SolverResult` plus dual values keyed by constraint name."""
        ...


@runtime_checkable
class MILPSolverPort(Protocol):
    """Solves a mixed-integer linear program."""

    def solve(self, model: Model, *,
              time_limit: float | None = None,
              gap_tolerance: float = 1e-4) -> SolverResult: ...

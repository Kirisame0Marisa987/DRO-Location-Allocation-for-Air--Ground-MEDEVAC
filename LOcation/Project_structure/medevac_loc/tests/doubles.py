"""Test doubles -- alternative adapters for use in tests.

Each double conforms to the same Protocol as a production adapter, but
controls behavior precisely so unit tests can verify wiring & decisions
without invoking expensive external systems.
"""

from __future__ import annotations

from typing import Iterable

from medevac_loc.domain import (
    Model, RunResult, Solution, SolverResult, SolverStatus,
)


# --------------------------------------------------------------------------- #
# Solver doubles
# --------------------------------------------------------------------------- #

class ScriptedMILPSolver:
    """Returns pre-canned `SolverResult`s in order. Records every call."""
    def __init__(self, scripted_results: list[SolverResult]) -> None:
        self._scripted = list(scripted_results)
        self.calls: list[tuple[Model, dict]] = []

    def solve(self, model: Model, *, time_limit=None,
              gap_tolerance: float = 1e-4) -> SolverResult:
        self.calls.append((model, {"time_limit": time_limit,
                                   "gap_tolerance": gap_tolerance}))
        if not self._scripted:
            raise RuntimeError("ScriptedMILPSolver: no more results to return")
        return self._scripted.pop(0)


class AlwaysOptimalSolver:
    """Returns a fixed-objective optimal solution where every variable equals 0.

    Useful as a degenerate sanity check: SolveInstance still has to wire it up
    correctly even if the solver produces a trivial answer.
    """
    def __init__(self, obj_value: float = 0.0) -> None:
        self._obj = obj_value

    def solve(self, model: Model, *, time_limit=None,
              gap_tolerance: float = 1e-4) -> SolverResult:
        sol = Solution(values={v.key: 0.0 for v in model.variables},
                       objective_value=self._obj,
                       status=SolverStatus.OPTIMAL)
        return SolverResult(solution=sol, incumbent=self._obj, bound=self._obj,
                            gap=0.0, iters=1, wall_time=0.0,
                            status=SolverStatus.OPTIMAL)


# --------------------------------------------------------------------------- #
# Clock and RNG
# --------------------------------------------------------------------------- #

class FakeClock:
    """Programmable monotonic clock. Each `now()` returns the next scripted value."""
    def __init__(self, sequence: list[float]) -> None:
        self._seq = list(sequence)
    def now(self) -> float:
        if not self._seq:
            raise RuntimeError("FakeClock: ran out of scripted times")
        return self._seq.pop(0)


class DeterministicRNG:
    """Returns a fixed sequence regardless of distribution called.

    For tests that need to assert on exact generated values rather than
    statistical properties.
    """
    def __init__(self, sequence: list[float]) -> None:
        self._seq = list(sequence)
        self._i = 0
    def _next(self, size):
        import numpy as np
        if isinstance(size, int):
            n = size
        else:
            n = 1
            for s in size: n *= s
        out = []
        for _ in range(n):
            if self._i >= len(self._seq): self._i = 0  # cycle
            out.append(self._seq[self._i]); self._i += 1
        arr = np.asarray(out)
        if isinstance(size, tuple): arr = arr.reshape(size)
        return arr
    def normal(self, mean, std, size=1):    return self._next(size)
    def uniform(self, low, high, size=1):   return self._next(size)
    def integers(self, low, high, size=1):  return self._next(size).astype(int)
    def spawn(self): return DeterministicRNG(list(self._seq))


# --------------------------------------------------------------------------- #
# Logger and store doubles
# --------------------------------------------------------------------------- #

class CapturingLogger:
    """Collects emitted events in `events` for test assertions."""
    def __init__(self) -> None:
        self.events: list[tuple[str, str, dict]] = []  # (level, name, fields)

    def info(self, msg: str, **fields: object) -> None:
        self.events.append(("info", msg, dict(fields)))
    def warn(self, msg: str, **fields: object) -> None:
        self.events.append(("warn", msg, dict(fields)))
    def event(self, name: str, **fields: object) -> None:
        self.events.append(("event", name, dict(fields)))

    def names(self) -> list[str]:
        return [n for (_, n, _) in self.events]

    def find(self, name: str) -> dict | None:
        for level, n, fields in self.events:
            if n == name: return fields
        return None

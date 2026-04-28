"""Composition root.

The ONE place that knows about both the use cases and the concrete adapters.
Everything else depends on abstractions only.
"""

from __future__ import annotations

from medevac_loc.adapters import (
    InMemoryStore, FileResultStore, MatplotlibPlotter, NumpyRNG,
    ScipyMILPSolver, StructuredLogger, SystemClock,
)
from medevac_loc.usecases import SolveInstance


def production_solve_instance(
    *, store_path: str | None = None,
    log_stream=None,
) -> SolveInstance:
    """Wire a production-ready SolveInstance use case."""
    store = (FileResultStore(store_path) if store_path else InMemoryStore())
    return SolveInstance(
        solver=ScipyMILPSolver(),
        store=store,
        logger=StructuredLogger(stream=log_stream),
        clock=SystemClock(),
    )
